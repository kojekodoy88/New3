"""Small SQLite compatibility migrations for existing local installations."""

from sqlalchemy import inspect, text

from database.connection import engine


EMPLOYEE_COLUMNS = {
    "is_archived": "BOOLEAN NOT NULL DEFAULT 0",
    "archived_at": "DATETIME",
}


def apply_local_migrations() -> None:
    inspector = inspect(engine)
    if "employees" not in inspector.get_table_names():
        return
    existing_columns = {column["name"] for column in inspector.get_columns("employees")}
    with engine.begin() as connection:
        for column, definition in EMPLOYEE_COLUMNS.items():
            if column not in existing_columns:
                connection.execute(text(f"ALTER TABLE employees ADD COLUMN {column} {definition}"))