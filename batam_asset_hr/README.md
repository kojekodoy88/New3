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
├── services/               # login, analytics, and Excel import logic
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
- **Trusted User**: Uses dashboards, profiles, and succession analytics in read-only mode.

## Excel import

Download the approved workbook from **Mass Data Import**. The importer recognizes these worksheets:

- `basic_employee_data`
- `career_history`
- `performance_appraisals`
- `competency_matrix`

Each workbook is validated first, rejects invalid company codes, avoids duplicate employee creation, and commits all changes as one SQLite transaction.
