# BATAM ASSET HR Intelligence System

An **offline-only**, local HR intelligence application for the MEB, ELB, and DEB group. It does not call internet APIs and stores its data in a local SQLite database.

## Folder structure

```text
batam_asset_hr/
├── .streamlit/config.toml
├── config/                 # local settings and visual styling
├── database/               # SQLite engine and safe bootstrap setup
├── models/                 # SQLAlchemy HR entities
├── pages/                  # Streamlit dashboard and work areas
├── services/               # login, audit, backup, analytics, photos, reports, and Excel import logic
├── data/employee_photos/   # local administrator-managed employee photos
├── .env.example            # local-only first administrator variables
├── app.py                  # protected application entry point
└── requirements.txt
```

## Local setup

1. Copy `.env.example` to `.env`.
2. Replace `BATAM_BOOTSTRAP_PASSWORD` with a long, unique password before the first run.
3. Install the packages from a local trusted package source: `pip install -r requirements.txt`.
4. Start only on the local machine: `streamlit run app.py`.

The initial administrator is created only when both `BATAM_BOOTSTRAP_EMAIL` and `BATAM_BOOTSTRAP_PASSWORD` are set in `.env`. The database file is created locally as `batam_hr.db`.

## Access roles

- **Administrator**: Uses dashboards, profiles, succession analytics, workbook import, and local user management.
- **Trusted User**: Uses dashboards, profiles, report packs, and succession analytics in read-only mode.

## Local employee photos

Administrators can add, replace, and remove verified PNG, JPEG, and WEBP photo files through **Employee Photos**. Files are limited to 5 MB and saved only under `data/employee_photos/`. Trusted Users can view photos in **Employee 360**, but cannot change them.

## Printable leadership packs

Both roles can create **Leadership Reports** for a workforce scope or an individual employee. Each report downloads as a self-contained local HTML file with print styling and a built-in print command, allowing leadership to print it or save a local PDF without sending HR data to another service.

## Local audit activity

The SQLite `audit_logs` table retains activity indefinitely. It captures login outcomes, successful or rejected mass imports, local photo changes, report creation, and local user creation without recording passwords or photo contents. Only Administrators can view the read-only **Audit Activity** page.

## Encrypted backup and restore

Only Administrators can use **Backup & Restore**. Each downloadable `.batambak` file contains the local SQLite database and employee photo folder inside one AES-256-GCM encrypted archive. A unique salt and a passphrase-derived Scrypt key protect every backup; the passphrase is requested each time and is never written to disk, the database, or `.env`.

Restoring validates the encrypted container, archive paths, SQLite integrity, and required tables before it replaces local data. The workflow keeps an in-process recovery copy of the existing database and photo directory if replacement cannot complete, then signs the user out after a successful restore.

After restoration, the application creates any current tables missing from an older backup before it writes the restore activity event. Keep the application version aligned with the backup version whenever possible, especially when restoring data from a much older release.

Administrators also see a local dashboard indicator based on the most recent `BACKUP_CREATED` audit event. It shows immediately when no encrypted backup exists, becomes due seven days after the last backup, and is not shown to Trusted Users.

The optional **Verify encrypted backup** tab decrypts a selected backup only into a temporary local workspace. It authenticates the encrypted container, validates the archive manifest and photo inventory, checks SQLite integrity and required tables, then provides an on-screen outcome and a downloadable self-contained HTML report. Verification never restores or changes active HR data.

The **Verification history** tab provides Administrators with the latest verification result, last check time, passed/failed totals, and a full filterable local history table. It reads the indefinitely retained audit trail only and does not modify backup or HR data.

## Excel import

Download the approved workbook from **Mass Data Import**. The importer recognizes these worksheets:

- `basic_employee_data`
- `career_history`
- `performance_appraisals`
- `competency_matrix`

Each workbook is validated first, rejects invalid company codes, avoids duplicate employee creation, and commits all changes as one SQLite transaction.
