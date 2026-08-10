# BATAM ASSET HR Intelligence System — Product Record

## Original Problem Statement
Create a complete, production-ready, strictly local and offline BATAM ASSET HR Intelligence System for MEB, ELB, and DEB. It must provide secure local RBAC login, executive intelligence, validated Excel imports, Employee 360, succession analytics, local photo management, printable leadership packs, audit history, encrypted recovery, backup reminders, validation, and verification history.

## Architecture Decisions
- Standalone Streamlit multipage application in `/app/batam_asset_hr`.
- SQLite with SQLAlchemy stores all data locally; no HTTP clients, cloud APIs, internet integrations, schedulers, or background services.
- Passlib/Bcrypt protects local credentials; service modules implement authorization, transactions, audit events, encryption, reminders, non-destructive verification, and read-only history queries.
- Workbook processing uses Pandas and OpenPyXL; Plotly renders local interactive charts.
- Employee photos are signature-verified, locally stored files under `data/employee_photos`; only generated filenames are persisted.
- Leadership packs and verification reports are self-contained printable HTML documents.
- `audit_logs` is an append-only SQLite table with indexed UTC timestamps, actor identity, event type, target reference, and bounded non-sensitive details.
- Encrypted backup containers use AES-256-GCM authentication with a per-backup random salt and nonce; a strong creation passphrase is derived via Scrypt and is never persisted.
- Backup reminders, verification summaries, and filtering query only local audit events and render only for Administrators.

## User Personas
- Group HR Administrator: controls local users, approved HR workbooks, photo records, activity history, encrypted backup/recovery, verification, verification history, and data-safety reminders.
- Trusted User: reviews group dashboards, Employee 360 profiles, printable leadership packs, and succession analytics without write access.

## Core Requirements
- One group view across MEB, ELB, and DEB, with optional company scope filtering.
- Secure role-based local login with account lockout after repeated failures.
- Dashboard metrics, PA trends, competency gaps, Employee 360, retirement horizon, and 9-box placement.
- Excel workbook validation, upsert behavior, duplicate protection, company validation, and all-or-nothing local transactions.
- Administrator-only management of local photos; view-only photo access for Trusted Users.
- Downloadable, print-ready workforce and individual Employee 360 leadership packs.
- Indefinitely retained local audit history for logins, imports, photos, reports, user creation, bootstrap, backup, restore, and verification events.
- Administrator-only encrypted backup, restore, non-destructive verification, and full verification history for both the database and employee photo folder.
- Administrator-only local backup status reminder every seven days after the last encrypted backup.

## Implemented — Initial Build
- Complete structure, local configuration, SQLite SQLAlchemy models, bootstrap procedure, and bcrypt authentication.
- Protected Streamlit work areas for Dashboard, Employee 360, Succession & Retirement, Mass Data Import, and User Management.
- Approved Excel template generation and secure import for basic data, career history, performance appraisals, and competency matrices.
- Offline-first white, bright-blue, and orange visual system with localhost-only Streamlit configuration.

## Feature Added — Local Photos, Leadership Reports & Audit Trail
- Administrator-only validated local photo management; Trusted Users have photo viewing only.
- Self-contained printable workforce and individual Employee 360 leadership packs.
- Append-only audit history and Administrator-only, read-only Audit Activity view for logins, imports, photos, reports, users, bootstrap, and data protection events.

## Feature Added — Encrypted Backup, Restore & Reminder
- Administrator-only Backup & Restore page creates one encrypted `.batambak` container for the SQLite database and photo directory.
- AES-256-GCM authenticated encryption, fresh salt/nonce, Scrypt passphrase derivation, strict creation-time passphrase validation, safe archive validation, and recovery copies during restore.
- Backup creation, restoration, rejected restoration attempts, and the seven-day Admin reminder are completely local.

## Feature Added — Backup Verification & History
- Non-destructive verification decrypts only into a temporary local workspace, validates encryption authentication, archive manifest/path safety, photo inventory, SQLite integrity, and required tables, then produces an on-screen outcome and downloadable HTML report.
- Successful and failed verifications are logged locally without passwords, passphrases, keys, or HR record contents.
- Verification History provides Administrators the latest outcome, last checked UTC time, passed/failed totals, and a complete filterable table of all local verification records.
- The summary is read-only, introduces no new backup operation, and is inaccessible to Trusted Users.

## Prioritized Backlog
### P0
- Set a unique `BATAM_BOOTSTRAP_PASSWORD` in a local `.env` before first use.
- Store encrypted backup files and their passphrases separately in secure physical locations.
### P1
- Add per-company personnel administration screens for single-record updates.
- Add optional export of the verification-history table as local CSV for compliance reviews.
### P2
- Add configurable retirement-age policy and configurable local reminder interval.
- Add server-side pagination for very large local verification histories.

## Next Tasks
- Place a completed approved workbook into the Mass Data Import workflow.
- Create Trusted User accounts for authorized HR viewers.
- Create the first encrypted backup after import, verify it, retain its local verification report, and review its status in Verification History.

## Feature Added — Workforce, Talent & Landing Enhancement (2026-08-01)
- Expanded local HR data model and Excel template with Department, Business Unit, Date Join, retirement age/date (58-year policy), last promotion date, career event type, talent assessment, succession plan, competency category, and skill type.
- Added five confirmed Medco Leadership Behavior records: Grow People Capabilities, Take Ownership, Foster Collaboration, Delivery Result, and Sustain Grow.
- Added read-only Talent Mapping workspace with local 9-box plotting, skill-gap count, readiness, talent pool, and Ready Now indication.
- Added Administrator-only Landing Appearance workspace for safe local hero-image upload, replacement, removal, and audit records. Trusted Users can view the configured landing image but cannot manage it.
- Static review passed for imports, retirement calculations, role guards, local image storage, and syntax.

## Next Tasks
- Use the revised Excel template for the first group-wide data import.
- Configure the landing image and then create/verify an encrypted backup that includes all operational HR data.

## Feature Added — Product Branding (2026-08-01)
- Updated the landing login screen, Administrator navigation, and Executive Dashboard with the primary brand: BATAM ASSET PEOPLE INTELLIGENCE PLATFORM.
- Added the approved MEB · ELB · DEB secure workforce, talent, and succession tagline while preserving the white, bright-blue, and orange local visual system.

## Feature Added — Professional Platform Rework (2026-08-02)
- Added three local roles: Administrator, HR Editor for controlled employee entry/import, and read-only Trusted User.
- Expanded employee data model and workbook template for birth place, join/promotion/retirement dates, organisation hierarchy, talent, competency, succession, discipline, certifications, and training.
- Added single-record Employee Data entry, talent mapping with local 9-box/Ready Now logic, and local report downloads in PDF, Word, PowerPoint, and Excel.
- Added Administrator-controlled global White/Dark theme and local landing-image management for BATAM ASSET PEOPLE INTELLIGENCE PLATFORM.
- Verified PDF and Word export visually from the actual export service; static reviews passed for access control, offline-only behavior, imports, themes, and report paths.

## Next Tasks
- Start with a fresh workbook download, then import the new empty HR data structure.
- Create Administrator, HR Editor, and Trusted User accounts with the intended access scope.

## Feature Added — Full English Interface (2026-08-02)
- Translated login, post-login navigation, Employee Data, Landing Appearance, Talent Mapping, and Report Export Center user-facing text into professional English.
- Updated workforce report headers so the on-screen preview plus PDF, Word, PowerPoint, and Excel outputs use English labels.
- Verified all primary page modules are English; corrected the report-export data labels identified during review.

## Feature Added — Department & Company Compare (2026-08-10)
- Added a read-only Department & Company Compare workspace for all authenticated users.
- Users select one Department and 2–3 companies (MEB, ELB, DEB) to compare the exact same department across entities.
- Displays local headcount, average age, average tenure, critical-position count, competency gaps, plus a local visual comparison chart.
- Static verification confirmed same-department SQL filtering, read-only behavior, trusted-user access, and offline-only operation.

## Bug Fix — Active vs Archived Employee Data (2026-08-10)
- Added soft archive fields and safe SQLite migration support for existing employee databases.
- Archived employees and all linked history are excluded from active dashboards, talent mapping, Employee 360, comparisons, reports, photos, and export data while remaining available for Admin restoration.
- Added Administrator-only Employee Archive workspace; archive/restore actions are retained in audit logs.
- Fixed and retested the remaining Leadership Report retirement-horizon leak; archived employees are now excluded from every active report path.

## Feature Added — Permanent Archived-Data Deletion (2026-08-10)
- Added Administrator-only permanent deletion for archived employees with exact DELETE confirmation.
- Permanent deletion removes linked career, PA, competencies, talent, leadership, discipline, certification, training, succession references, and local photo files.
- Audit logs remain retained independently with employee number, full name, and company context after deletion.
- Static verification passed for admin-only access, cascade behavior, succession cleanup, safe photo deletion ordering, confirmation, and audit retention.
