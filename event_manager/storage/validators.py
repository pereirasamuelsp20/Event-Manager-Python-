"""
Validators
==========
Input validation utilities for dates, emails, integers,
and non-empty fields. Used across CLI and services.
"""

import re
from datetime import datetime


class Validators:
    """Static validation methods for user input."""

    EMAIL_REGEX = re.compile(
        r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    )

    @staticmethod
    def validate_email(email: str) -> bool:
        """Return True if the email has a valid format."""
        if not email or not isinstance(email, str):
            return False
        return bool(Validators.EMAIL_REGEX.match(email.strip()))

    @staticmethod
    def validate_date(date_str: str, fmt: str = "%Y-%m-%d %H:%M") -> bool:
        """Return True if the date string matches the expected format."""
        if not date_str or not isinstance(date_str, str):
            return False
        try:
            datetime.strptime(date_str.strip(), fmt)
            return True
        except ValueError:
            return False

    @staticmethod
    def validate_future_date(date_str: str, fmt: str = "%Y-%m-%d %H:%M") -> bool:
        """Return True if the date is valid AND in the future."""
        if not Validators.validate_date(date_str, fmt):
            return False
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            return dt > datetime.now()
        except ValueError:
            return False

    @staticmethod
    def validate_positive_int(value: str) -> bool:
        """Return True if value can be parsed as a positive integer."""
        try:
            return int(value) > 0
        except (ValueError, TypeError):
            return False

    @staticmethod
    def validate_non_empty(value: str) -> bool:
        """Return True if value is a non-empty string."""
        return isinstance(value, str) and len(value.strip()) > 0

    @staticmethod
    def validate_choice(value: str, choices: tuple) -> bool:
        """Return True if value is one of the allowed choices."""
        return value.strip().lower() in choices

    @staticmethod
    def sanitize_string(value: str) -> str:
        """Strip and collapse whitespace in a string."""
        if not isinstance(value, str):
            return ""
        return " ".join(value.split())
