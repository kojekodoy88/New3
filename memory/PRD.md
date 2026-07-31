# BATAM ASSET HR Intelligence System — Product Record

## Original Problem Statement
Create a complete, production-ready, strictly local and offline BATAM ASSET HR Intelligence System for MEB, ELB, and DEB. It must provide secure local RBAC login, an executive dashboard, validated Excel mass import, Employee 360, and succession/retirement intelligence.

## Architecture Decisions
- Standalone Streamlit multipage application in `/app/batam_asset_hr`.
- SQLite with SQLAlchemy stores all data locally; no HTTP clients, cloud APIs, or internet integrations.
- Passlib/Bcrypt protects local credentials; SQLAlchemy service layer implements authorization and transactional imports.
- Workbook processing uses Pandas and OpenPyXL; Plotly renders local interactive charts.

## User Personas
- Group HR Administrator: controls local users and imports approved HR workbooks.
- Trusted User: reviews group dashboards, Employee 360 profiles, and succession analytics without write access.

## Core Requirements
- One group view across MEB, ELB, and DEB, with optional company scope filtering.
- Secure role-based local login with account lockout after repeated failures.
- Dashboard metrics, PA trends, competency gaps, Employee 360, retirement horizon, and 9-box placement.
- Excel workbook validation, upsert behavior, duplicate protection, company validation, and all-or-nothing local transactions.

## Implemented — 2026-01-01
- Complete structure, local configuration, SQLite SQLAlchemy models, bootstrap procedure, and bcrypt authentication.
- Five protected Streamlit work areas: Dashboard, Employee 360, Succession & Retirement, Mass Data Import, and User Management.
- Approved Excel template generation and secure import for basic data, career history, performance appraisals, and competency matrices.
- Offline-first white, bright-blue, and orange visual system with localhost-only Streamlit configuration.
- Static quality review completed: all requested project, offline, authorization, model, import, and syntax checks passed.

## Prioritized Backlog
### P0
- Set a unique `BATAM_BOOTSTRAP_PASSWORD` in a local `.env` before first use.
### P1
- Add locally stored employee photo upload and an exportable audit log for workbook imports.
- Add per-company personnel administration screens for single-record updates.
### P2
- Add printable local PDF report packs and configurable retirement-age policy.

## Next Tasks
- Place a completed approved workbook into the Mass Data Import workflow.
- Create Trusted User accounts for authorized HR viewers.
