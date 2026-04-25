"""
Configuration
=============
Central configuration for file paths, SMTP settings,
constants, and environment variable loading.
Uses python-dotenv when available; falls back gracefully.
"""

import os

# Try to load .env file — graceful if python-dotenv is not installed
try:
    from dotenv import load_dotenv
    # Look for .env in the project root (two levels up from this file)
    _env_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        ".env"
    )
    load_dotenv(_env_path)
except ImportError:
    pass  # python-dotenv not installed — use environment variables directly


class Config:
    """Central configuration singleton."""

    # ------------------------------------------------------------------
    # Paths
    # ------------------------------------------------------------------
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")

    # JSON file names
    EVENTS_FILE = "events.json"
    USERS_FILE = "users.json"
    BOOKINGS_FILE = "bookings.json"
    WAITLIST_FILE = "waitlist.json"

    # Log file
    LOG_FILE = os.path.join(BASE_DIR, "errors.log")

    # Reports directory
    REPORTS_DIR = os.path.join(BASE_DIR, "reports_output")

    # ------------------------------------------------------------------
    # SMTP / Email (loaded from environment / .env)
    # ------------------------------------------------------------------
    SMTP_EMAIL = os.getenv("SMTP_EMAIL", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

    # ------------------------------------------------------------------
    # App constants
    # ------------------------------------------------------------------
    LOW_STOCK_THRESHOLD = 5             # warn admin when seats < this
    REMINDER_HOURS_BEFORE = 24          # send reminder this many hours before
    SCHEDULER_INTERVAL_SECONDS = 60     # check reminders every 60 seconds
    MAX_BOOKINGS_PER_USER = 10          # per-event booking limit

    # ------------------------------------------------------------------
    # Default admin credentials (created on first run)
    # ------------------------------------------------------------------
    DEFAULT_ADMIN_NAME = "Admin"
    DEFAULT_ADMIN_EMAIL = "admin@deltaolympiad.com"
    DEFAULT_ADMIN_PASSWORD = "admin123"

    @classmethod
    def smtp_configured(cls) -> bool:
        """Return True if SMTP credentials are present."""
        return bool(cls.SMTP_EMAIL and cls.SMTP_PASSWORD)
