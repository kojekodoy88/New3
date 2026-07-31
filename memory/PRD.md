# BATAM ASSET HR Intelligence System — Product Record

## Original Problem Statement
Create a complete, production-ready, strictly local and offline BATAM ASSET HR Intelligence System for MEB, ELB, and DEB. It must provide secure local RBAC login, executive intelligence, validated Excel imports, Employee 360, succession analytics, local photo management, printable leadership packs, audit history, encrypted recovery, and data-safety guidance.

## Architecture Decisions
- Standalone Streamlit multipage application in `/app/batam_asset_hr`.
- SQLite with SQLAlchemy stores all data locally; no HTTP clients, cloud APIs, internet integrations, schedulers, or background services.
- Passlib/Bcrypt protects local credentials; service modules implement authorization, transactions, audit events, encryption, and read-only reminder calculations.
- Workbook processing uses Pandas and OpenPyXL; Plotly renders local interactive charts.
- Employee photos are signature-verified, locally stored files under `data/employee_photos`; only generated filenames are persisted.
- Leadership packs are self-contained printable HTML documents with embedded, downscaled local photo previews.
- `audit_logs` is an append-only SQLite table with indexed UTC timestamps, actor identity, event type, target reference, and bounded non-sensitive details.
- Encrypted backup containers use AES-256-GCM authentication with a per-backup random salt and nonce; a strong passphrase is derived via Scrypt and is never persisted.
- Backup reminders query only local `BACKUP_CREATED` audit events and render only for Administrators.

## User Personas
- Group HR Administrator: controls local users, approved HR workbooks, photo records, activity history, encrypted backup/recovery, and data-safety reminders.
- Trusted User: reviews group dashboards, Employee 360 profiles, printable leadership packs, and succession analytics without write access.

## Core Requirements
- One group view across MEB, ELB, and DEB, with optional company scope filtering.
- Secure role-based local login with account lockout after repeated failures.
- Dashboard metrics, PA trends, competency gaps, Employee 360, retirement horizon, and 9-box placement.
- Excel workbook validation, upsert behavior, duplicate protection, company validation, and all-or-nothing local transactions.
- Administrator-only management of local photos; view-only photo access for Trusted Users.
- Downloadable, print-ready workforce and individual Employee 360 leadership packs.
- Indefinitely retained local audit history for logins, imports, photos, reports, user creation, and system bootstrap events.
- Administrator-only encrypted backup and restore for both the database and employee photo folder.
- Administrator-only local backup status reminder every seven days after the last encrypted backup.

## Implemented — Initial Build
- Complete structure, local configuration, SQLite SQLAlchemy models, bootstrap procedure, and bcrypt authentication.
- Protected Streamlit work areas for Dashboard, Employee 360, Succession & Retirement, Mass Data Import, and User Management.
- Approved Excel template generation and secure import for basic data, career history, performance appraisals, and competency matrices.
- Offline-first white, bright-blue, and orange visual system with localhost-only Streamlit configuration.

## Feature Added — Local Photos, Leadership Reports & Audit Trail
- Administrator-only validated local photo management; Trusted Users have photo viewing only.
- Self-contained printable workforce and individual Employee 360 leadership packs.
- Append-only audit history and Administrator-only, read-only Audit Activity view for logins, imports, photos, reports, users, and system bootstrap events.

## Feature Added — Encrypted Backup, Restore & Reminder
- Administrator-only Backup & Restore page creates one encrypted `.batambak` container for the SQLite database and photo directory.
- AES-256-GCM authenticated encryption, fresh salt/nonce, Scrypt passphrase derivation, strict passphrase validation, safe archive validation, and recovery copies during restore.
- Backup creation, restoration, and rejected restoration attempts are recorded locally without secrets.
- Administrator dashboard now shows backup status from local audit records: no backup, due after seven days, or current with the exact UTC backup time and days remaining.
- Trusted Users do not see the reminder, and the indicator performs no automatic backup or external communication.

## Prioritized Backlog
### P0
- Set a unique `BATAM_BOOTSTRAP_PASSWORD` in a local `.env` before first use.
- Store encrypted backup files and their passphrases separately in secure physical locations.
### P1
- Add per-company personnel administration screens for single-record updates.
- Add an optional local backup verification report generated only when an Administrator requests it.
### P2
- Add configurable retirement-age policy and configurable local reminder interval.

## Next Tasks
- Place a completed approved workbook into the Mass Data Import workflow.
- Create Trusted User accounts for authorized HR viewers.
- Create the first encrypted backup after import, store its passphrase separately, and use the Admin dashboard indicator to maintain the seven-day backup rhythm.
