# BATAM ASSET HR Intelligence System — Product Record

## Original Problem Statement
Create a complete, production-ready, strictly local and offline BATAM ASSET HR Intelligence System for MEB, ELB, and DEB. It must provide secure local RBAC login, an executive dashboard, validated Excel mass import, Employee 360, succession/retirement intelligence, local photo management, printable leadership packs, audit history, and protected recovery.

## Architecture Decisions
- Standalone Streamlit multipage application in `/app/batam_asset_hr`.
- SQLite with SQLAlchemy stores all data locally; no HTTP clients, cloud APIs, or internet integrations.
- Passlib/Bcrypt protects local credentials; service modules implement authorization, transactions, and audit events.
- Workbook processing uses Pandas and OpenPyXL; Plotly renders local interactive charts.
- Employee photos are signature-verified, locally stored files under `data/employee_photos`; only generated filenames are persisted.
- Leadership packs are self-contained printable HTML documents with embedded, downscaled local photo previews.
- `audit_logs` is an append-only SQLite table with indexed UTC timestamps, actor identity, event type, target reference, and bounded non-sensitive details.
- Encrypted backup containers use AES-256-GCM authentication with a per-backup random salt and nonce; a strong passphrase is derived via Scrypt and is never persisted.

## User Personas
- Group HR Administrator: controls local users, approved HR workbooks, employee photo records, activity history, and encrypted backup/recovery.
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

## Implemented — Initial Build
- Complete structure, local configuration, SQLite SQLAlchemy models, bootstrap procedure, and bcrypt authentication.
- Protected Streamlit work areas for Dashboard, Employee 360, Succession & Retirement, Mass Data Import, and User Management.
- Approved Excel template generation and secure import for basic data, career history, performance appraisals, and competency matrices.
- Offline-first white, bright-blue, and orange visual system with localhost-only Streamlit configuration.

## Feature Added — Local Photos & Leadership Reports
- Administrator-only Photo Management page for validated PNG, JPEG, and WEBP files (maximum 5 MB), atomic writes, safe replacement, and safe removal.
- Employee 360 displays existing locally stored photographs to all authorized users without exposing management controls to Trusted Users.
- Leadership Reports page creates workforce intelligence packs for BATAM Group or a company, plus individual Employee 360 packs.
- Packs are self-contained local HTML with print styling and a print command; embedded profile previews are downscaled before inclusion.

## Feature Added — Local Audit Trail
- Added an indefinitely retained `audit_logs` SQLite table and an Administrator-only, read-only Audit Activity page.
- Tracks successful, failed, blocked, and locked-account login outcomes without storing passwords, hashes, tokens, or session data.
- Tracks successful/rejected mass imports, photo saves/removals, report downloads, local user creation, and bootstrap administrator events.
- Failed imports write their audit record in a new transaction after the HR data transaction is rolled back.

## Feature Added — Encrypted Backup & Restore
- Added an Administrator-only Backup & Restore page that creates a single encrypted `.batambak` file containing a consistent SQLite snapshot, photo folder, and manifest.
- Uses AES-256-GCM authenticated encryption, fresh salt/nonce per backup, Scrypt passphrase derivation, strict passphrase validation, and no passphrase persistence.
- Restore verifies container authentication, safe archive paths, size limits, manifest version, SQLite integrity, and required tables before replacing data.
- Restore keeps recovery copies of the prior database and photo directory and rolls them back if replacement fails; successful restores sign out the active user.
- Backup creation, restoration, and rejected restoration attempts are written to local audit history without secrets.

## Prioritized Backlog
### P0
- Set a unique `BATAM_BOOTSTRAP_PASSWORD` in a local `.env` before first use.
- Store encrypted backup files and their passphrases separately in secure physical locations.
### P1
- Add per-company personnel administration screens for single-record updates.
- Add a local backup reminder indicator that does not schedule or transmit anything automatically.
### P2
- Add configurable retirement-age policy and optional locally generated backup verification report.

## Next Tasks
- Place a completed approved workbook into the Mass Data Import workflow.
- Create Trusted User accounts for authorized HR viewers.
- Create an encrypted backup after importing initial data, store its passphrase separately, and verify recovery on a non-production copy.
