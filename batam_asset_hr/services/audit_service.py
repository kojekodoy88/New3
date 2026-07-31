"""Append-only local audit records without sensitive credential data."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import AuditLog, User
from config.settings import BACKUP_REMINDER_DAYS


MAX_DETAILS_CHARS = 2_000


def record_event(
    session: Session,
    event_type: str,
    actor: User | None = None,
    *,
    actor_email: str | None = None,
    target_type: str | None = None,
    target_reference: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Stage an audit record in the caller's current transaction."""
    serialized_details = json.dumps(details, default=str, ensure_ascii=True) if details else None
    if serialized_details and len(serialized_details) > MAX_DETAILS_CHARS:
        serialized_details = json.dumps(
            {"truncated": True, "summary": serialized_details[: MAX_DETAILS_CHARS - 80]},
            ensure_ascii=True,
        )
    log = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else None,
        actor_email=actor.email if actor else actor_email,
        event_type=event_type,
        target_type=target_type,
        target_reference=target_reference,
        details=serialized_details,
    )
    session.add(log)
    return log


def recent_activity(session: Session, event_type: str | None = None) -> pd.DataFrame:
    query = select(AuditLog).order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc())
    if event_type:
        query = query.where(AuditLog.event_type == event_type)
    logs = list(session.scalars(query))
    return pd.DataFrame(
        [
            {
                "Date & time (UTC)": item.occurred_at,
                "Actor": item.actor_name or item.actor_email or "Unknown",
                "Activity": item.event_type.replace("_", " ").title(),
                "Target": " · ".join(part for part in [item.target_type, item.target_reference] if part) or "—",
                "Details": _readable_details(item.details),
            }
            for item in logs
        ]
    )


def backup_reminder_status(session: Session) -> dict:
    """Return an Admin dashboard reminder based on the last local backup event."""
    last_backup = session.scalar(
        select(AuditLog)
        .where(AuditLog.event_type == "BACKUP_CREATED")
        .order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc())
    )
    if not last_backup:
        return {"state": "missing", "last_backup": None, "days_since": None, "days_until_due": 0}
    occurred_at = last_backup.occurred_at
    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=timezone.utc)
    days_since = max(0, (datetime.now(timezone.utc) - occurred_at).days)
    return {
        "state": "due" if days_since >= BACKUP_REMINDER_DAYS else "current",
        "last_backup": occurred_at,
        "days_since": days_since,
        "days_until_due": max(0, BACKUP_REMINDER_DAYS - days_since),
    }


def _readable_details(details: str | None) -> str:
    if not details:
        return "—"
    try:
        values = json.loads(details)
    except json.JSONDecodeError:
        return details
    if not isinstance(values, dict):
        return str(values)
    return " · ".join(f"{key.replace('_', ' ').title()}: {value}" for key, value in values.items())
