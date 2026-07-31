# BATAM ASSET HR Intelligence System — Product Record

## Original Problem Statement
Create a complete, production-ready, strictly local and offline BATAM ASSET HR Intelligence System for MEB, ELB, and DEB. It must provide secure local RBAC login, an executive dashboard, validated Excel mass import, Employee 360, succession/retirement intelligence, local photo management, printable leadership packs, and audit history.

## Architecture Decisions
- Standalone Streamlit multipage application in `/app/batam_asset_hr`.
- SQLite with SQLAlchemy stores all data locally; no HTTP clients, cloud APIs, or internet integrations.
- Passlib/Bcrypt protects local credentials; service modules implement authorization, transactions, and audit events.
- Workbook processing uses Pandas and OpenPyXL; Plotly renders local interactive charts.
- Employee photos are signature-verified, locally stored files under `data/employee_photos`; only generated filenames are persisted.
- Leadership packs are self-contained printable HTML documents with embedded, downscaled local photo previews.
- `audit_logs` is an append-only SQLite table with indexed UTC timestamps, actor identity, event type, target reference, and bounded non-sensitive details.

## User Personas
- Group HR Administrator: controls local users, approved HR workbooks, employee photo records, and activity history.
- Trusted User: reviews group dashboards, Employee 360 profiles, printable leadership packs, and succession analytics without write access.

## Core Requirements
- One group view across MEB, ELB, and DEB, with optional company scope filtering.
- Secure role-based local login with account lockout after repeated failures.
- Dashboard metrics, PA trends, competency gaps, Employee 360, retirement horizon, and 9-box placement.
- Excel workbook validation, upsert behavior, duplicate protection, company validation, and all-or-nothing local transactions.
- Administrator-only management of local photos; view-only photo access for Trusted Users.
- Downloadable, print-ready workforce and individual Employee 360 leadership packs.
- Indefinitely retained local audit history for logins, imports, photos, reports, user creation, and system bootstrap events.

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
- Audit details are human-readable in the Admin view and bounded to prevent oversized log records.

## Prioritized Backlog
### P0
- Set a unique `BATAM_BOOTSTRAP_PASSWORD` in a local `.env` before first use.
### P1
- Add per-company personnel administration screens for single-record updates.
- Add a local, encrypted backup-and-restore workflow for the SQLite database and employee photo directory.
### P2
- Add configurable retirement-age policy and scheduled local backup reminders.

## Next Tasks
- Place a completed approved workbook into the Mass Data Import workflow.
- Create Trusted User accounts for authorized HR viewers.
- Use Leadership Reports to generate workforce and individual review packs, then review activity in Audit Activity.
