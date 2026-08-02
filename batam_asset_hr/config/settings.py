"""Application configuration for the offline BATAM HR system."""

import os
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = os.getenv(
    "BATAM_DATABASE_URL",
    f"sqlite:///{ROOT_DIR / 'batam_hr.db'}",
)
BOOTSTRAP_EMAIL = os.getenv("BATAM_BOOTSTRAP_EMAIL")
BOOTSTRAP_PASSWORD = os.getenv("BATAM_BOOTSTRAP_PASSWORD")
BOOTSTRAP_NAME = os.getenv("BATAM_BOOTSTRAP_NAME", "Group HR Administrator")

COMPANIES = ("MEB", "ELB", "DEB")
ROLES = ("ADMIN", "HR_EDITOR", "TRUSTED_USER")
RETIREMENT_AGE = 58
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
PHOTO_DIRECTORY = ROOT_DIR / "data" / "employee_photos"
LANDING_MEDIA_DIRECTORY = ROOT_DIR / "data" / "landing_media"
MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_LANDING_IMAGE_BYTES = 10 * 1024 * 1024
MAX_BACKUP_BYTES = 2 * 1024 * 1024 * 1024
MAX_BACKUP_FILES = 10_000
BACKUP_REMINDER_DAYS = 7
