"""Read-only verification history derived from local audit records."""

import json
from datetime import timezone

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.models import AuditLog


SUCCESS_EVENT = "BACKUP_VERIFIED"
FAILURE_EVENT = "BACKUP_VERIFICATION_FAILED"
VERIFICATION_EVENTS = (SUCCESS_EVENT, FAILURE_EVENT)


def summary(session: Session) -> dict:
    latest = session.scalar(
        select(AuditLog)
        .where(AuditLog.event_type.in_(VERIFICATION_EVENTS))
        .order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc())
    )
    passed = session.scalar(select(func.count()).where(AuditLog.event_type == SUCCESS_EVENT)) or 0
    failed = session.scalar(select(func.count()).where(AuditLog.event_type == FAILURE_EVENT)) or 0
    return {"latest": latest, "passed": passed, "failed": failed}


def history_frame(session: Session, outcome: str | None = None) -> pd.DataFrame:
    query = select(AuditLog).where(AuditLog.event_type.in_(VERIFICATION_EVENTS))
    if outcome == "Passed":
        query = query.where(AuditLog.event_type == SUCCESS_EVENT)
    elif outcome == "Failed":
        query = query.where(AuditLog.event_type == FAILURE_EVENT)
    logs = list(session.scalars(query.order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc())))
    return pd.DataFrame(
        [
            {
                "Date & time (UTC)": _utc(log.occurred_at),
                "Result": "Passed" if log.event_type == SUCCESS_EVENT else "Failed",
                "Administrator": log.actor_name or log.actor_email or "Unknown",
                "Fingerprint": _details(log.details).get("fingerprint", "—"),
                "Photo files": _details(log.details).get("photo_files", "—"),
                "Details": _details(log.details).get("reason", "Authenticated verification completed"),
            }
            for log in logs
        ]
    )


def _details(raw_details: str | None) -> dict:
    if not raw_details:
        return {}
    try:
        value = json.loads(raw_details)
    except json.JSONDecodeError:
        return {"reason": raw_details}
    return value if isinstance(value, dict) else {"reason": str(value)}


def _utc(timestamp):
    if timestamp and timestamp.tzinfo is None:
        return timestamp.replace(tzinfo=timezone.utc)
    return timestamp
