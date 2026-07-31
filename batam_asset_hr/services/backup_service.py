"""Passphrase-encrypted local backup and restore for HR data and photo files."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import secrets
import shutil
import sqlite3
import struct
import tempfile
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from sqlalchemy.engine import make_url

from config.settings import DATABASE_URL, MAX_BACKUP_BYTES, MAX_BACKUP_FILES, PHOTO_DIRECTORY
from database.connection import Base, SessionLocal, engine
from services.audit_service import record_event


MAGIC = b"BATAMHRB1"
SALT_BYTES = 16
NONCE_BYTES = 12
KEY_BYTES = 32
SCRYPT_N = 2**17
SCRYPT_R = 8
SCRYPT_P = 1
logger = logging.getLogger(__name__)


def validate_passphrase(passphrase: str) -> str | None:
    if len(passphrase) < 16:
        return "Backup passphrase must be at least 16 characters."
    if not any(character.isupper() for character in passphrase):
        return "Backup passphrase must include an uppercase letter."
    if not any(character.islower() for character in passphrase):
        return "Backup passphrase must include a lowercase letter."
    if not any(character.isdigit() for character in passphrase):
        return "Backup passphrase must include a number."
    return None


def create_encrypted_backup(passphrase: str) -> tuple[bytes, dict]:
    _validate_passphrase(passphrase)
    database = _database_path()
    with tempfile.TemporaryDirectory(prefix="batam-backup-") as temporary:
        snapshot = Path(temporary) / "database.sqlite"
        _snapshot_database(database, snapshot)
        archive, photo_count = _create_archive(snapshot)
    encrypted = _encrypt_archive(archive, passphrase)
    return encrypted, {"photo_files": photo_count, "archive_bytes": len(encrypted)}


def restore_encrypted_backup(payload: bytes, passphrase: str, actor_email: str) -> dict:
    _validate_passphrase(passphrase)
    try:
        archive = _decrypt_archive(payload, passphrase)
        with tempfile.TemporaryDirectory(prefix="batam-restore-") as temporary:
            staging = Path(temporary)
            database_source, photo_source, metadata = _validate_and_stage_archive(archive, staging)
            summary = _replace_local_data(database_source, photo_source, staging, actor_email, metadata)
        return summary
    except Exception as error:
        _record_restore_event("BACKUP_RESTORE_REJECTED", actor_email, {"reason": str(error)[:500]})
        raise


def verify_encrypted_backup(payload: bytes, passphrase: str) -> dict:
    """Verify a backup without changing the active database or photo directory."""
    _validate_passphrase(passphrase)
    archive = _decrypt_archive(payload, passphrase)
    with tempfile.TemporaryDirectory(prefix="batam-verify-") as temporary:
        staging = Path(temporary)
        database, photos, metadata = _validate_and_stage_archive(archive, staging)
        database_summary = _database_summary(database)
        photo_count = len([entry for entry in photos.iterdir() if entry.is_file()])
    return {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "created_at": metadata.get("created_at", "Unknown"),
        "photo_files": photo_count,
        "archive_bytes": len(payload),
        "database_bytes": database_summary["database_bytes"],
        "employees": database_summary["employees"],
        "users": database_summary["users"],
        "audit_records": database_summary["audit_records"],
        "fingerprint": hashlib.sha256(payload).hexdigest(),
    }


def _database_path() -> Path:
    url = make_url(DATABASE_URL)
    if url.drivername != "sqlite" or not url.database:
        raise RuntimeError("Encrypted backup is available only for the local SQLite database.")
    return Path(url.database).resolve()


def _snapshot_database(source: Path, target: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError("The local SQLite database does not exist yet.")
    source_connection = sqlite3.connect(source)
    target_connection = sqlite3.connect(target)
    try:
        source_connection.backup(target_connection)
    finally:
        target_connection.close()
        source_connection.close()


def _create_archive(database_snapshot: Path) -> tuple[bytes, int]:
    output = BytesIO()
    photos = [entry for entry in PHOTO_DIRECTORY.iterdir() if entry.is_file()] if PHOTO_DIRECTORY.is_dir() else []
    manifest = {
        "format": "batam-hr-backup",
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "photo_files": len(photos),
    }
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=True))
        archive.write(database_snapshot, "database.sqlite")
        for photo in photos:
            archive.write(photo, f"photos/{photo.name}")
    return output.getvalue(), len(photos)


def _encrypt_archive(archive: bytes, passphrase: str) -> bytes:
    salt = secrets.token_bytes(SALT_BYTES)
    nonce = secrets.token_bytes(NONCE_BYTES)
    header = json.dumps(
        {
            "version": 1,
            "salt": base64.b64encode(salt).decode("ascii"),
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "kdf": "scrypt",
            "n": SCRYPT_N,
            "r": SCRYPT_R,
            "p": SCRYPT_P,
        },
        separators=(",", ":"),
    ).encode("utf-8")
    ciphertext = AESGCM(_derive_key(passphrase, salt)).encrypt(nonce, archive, MAGIC + header)
    return MAGIC + struct.pack(">I", len(header)) + header + ciphertext


def _decrypt_archive(payload: bytes, passphrase: str) -> bytes:
    if len(payload) > MAX_BACKUP_BYTES or not payload.startswith(MAGIC):
        raise ValueError("This is not a valid BATAM encrypted backup file.")
    position = len(MAGIC)
    if len(payload) < position + 4:
        raise ValueError("The backup file header is incomplete.")
    header_length = struct.unpack(">I", payload[position : position + 4])[0]
    header_start = position + 4
    header_end = header_start + header_length
    if header_length > 2_048 or header_end > len(payload):
        raise ValueError("The backup file header is invalid.")
    try:
        header = json.loads(payload[header_start:header_end])
        salt = base64.b64decode(header["salt"], validate=True)
        nonce = base64.b64decode(header["nonce"], validate=True)
    except (KeyError, ValueError, json.JSONDecodeError) as error:
        raise ValueError("The backup file header is invalid.") from error
    if header.get("version") != 1 or len(salt) != SALT_BYTES or len(nonce) != NONCE_BYTES:
        raise ValueError("The backup file format is unsupported.")
    try:
        return AESGCM(_derive_key(passphrase, salt)).decrypt(nonce, payload[header_end:], MAGIC + payload[header_start:header_end])
    except InvalidTag as error:
        raise ValueError("Unable to decrypt this backup. Check the passphrase and file.") from error


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=KEY_BYTES, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P).derive(passphrase.encode("utf-8"))


def _validate_and_stage_archive(archive: bytes, staging: Path) -> tuple[Path, Path, dict]:
    try:
        with zipfile.ZipFile(BytesIO(archive)) as bundle:
            contents = bundle.infolist()
            if len(contents) > MAX_BACKUP_FILES or sum(item.file_size for item in contents) > MAX_BACKUP_BYTES:
                raise ValueError("The backup contents exceed safe limits.")
            names = {item.filename for item in contents}
            if "manifest.json" not in names or "database.sqlite" not in names:
                raise ValueError("The backup is missing required data.")
            for item in contents:
                _validate_archive_member(item)
            metadata = json.loads(bundle.read("manifest.json"))
            if metadata.get("format") != "batam-hr-backup" or metadata.get("version") != 1:
                raise ValueError("The backup manifest is unsupported.")
            database = staging / "database.sqlite"
            database.write_bytes(bundle.read("database.sqlite"))
            photos = staging / "photos"
            photos.mkdir()
            for item in contents:
                if item.filename.startswith("photos/"):
                    (photos / Path(item.filename).name).write_bytes(bundle.read(item.filename))
    except (zipfile.BadZipFile, OSError, json.JSONDecodeError) as error:
        raise ValueError("The decrypted backup contents are invalid.") from error
    _validate_database(database)
    photo_count = len([entry for entry in photos.iterdir() if entry.is_file()])
    if metadata.get("photo_files") != photo_count:
        raise ValueError("The backup photo inventory does not match its manifest.")
    return database, photos, metadata


def _validate_archive_member(member: zipfile.ZipInfo) -> None:
    path = Path(member.filename)
    if member.is_dir():
        raise ValueError("The backup contains an unsupported directory entry.")
    if member.filename in {"manifest.json", "database.sqlite"}:
        return
    if len(path.parts) != 2 or path.parts[0] != "photos" or path.name != member.filename.split("/", 1)[1]:
        raise ValueError("The backup contains an unsafe file path.")
    if member.external_attr >> 16 & 0o170000 == 0o120000:
        raise ValueError("The backup contains an unsupported symbolic link.")


def _validate_database(database: Path) -> None:
    connection = sqlite3.connect(database)
    try:
        result = connection.execute("PRAGMA integrity_check").fetchone()
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        connection.close()
    if not result or result[0] != "ok" or not {"users", "employees"}.issubset(tables):
        raise ValueError("The backup database failed validation.")


def _database_summary(database: Path) -> dict:
    connection = sqlite3.connect(database)
    try:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        employees = connection.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        users = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        audit_records = connection.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0] if "audit_logs" in tables else 0
    finally:
        connection.close()
    return {
        "database_bytes": database.stat().st_size,
        "employees": employees,
        "users": users,
        "audit_records": audit_records,
    }


def _replace_local_data(database_source: Path, photo_source: Path, staging: Path, actor_email: str, metadata: dict) -> dict:
    database_target = _database_path()
    original_database = staging / "original.sqlite"
    original_photos = staging / "original_photos"
    removed_photos = staging / "removed_photos"
    has_original_database = database_target.is_file()
    if has_original_database:
        _snapshot_database(database_target, original_database)
    if PHOTO_DIRECTORY.is_dir():
        shutil.copytree(PHOTO_DIRECTORY, original_photos)
    engine.dispose()
    replacement_database = staging / "replacement.sqlite"
    shutil.copy2(database_source, replacement_database)
    database_replaced = False
    try:
        replacement_database.replace(database_target)
        database_replaced = True
        if PHOTO_DIRECTORY.is_dir():
            PHOTO_DIRECTORY.replace(removed_photos)
        PHOTO_DIRECTORY.parent.mkdir(parents=True, exist_ok=True)
        photo_source.replace(PHOTO_DIRECTORY)
    except Exception as error:
        if database_replaced and database_target.exists():
            database_target.unlink()
        if original_database.exists():
            original_database.replace(database_target)
        if PHOTO_DIRECTORY.exists():
            shutil.rmtree(PHOTO_DIRECTORY)
        if original_photos.exists():
            original_photos.replace(PHOTO_DIRECTORY)
        elif removed_photos.exists():
            removed_photos.replace(PHOTO_DIRECTORY)
        raise RuntimeError("Restore could not be completed; the original local data was restored.") from error
    Base.metadata.create_all(bind=engine)
    _record_restore_event("BACKUP_RESTORED", actor_email, {"photo_files": metadata.get("photo_files", 0)})
    return {"photo_files": metadata.get("photo_files", 0)}


def _record_restore_event(event_type: str, actor_email: str, details: dict) -> None:
    session = None
    try:
        session = SessionLocal()
        record_event(session, event_type, actor_email=actor_email, target_type="Encrypted Backup", details=details)
        session.commit()
    except Exception:
        logger.exception("Unable to write local backup audit event")
    finally:
        if session:
            session.close()


def _validate_passphrase(passphrase: str) -> None:
    message = validate_passphrase(passphrase)
    if message:
        raise ValueError(message)
