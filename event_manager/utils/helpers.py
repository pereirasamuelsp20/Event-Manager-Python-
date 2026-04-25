"""
Helpers
=======
Utility functions for ID generation, date formatting,
and display formatting used across the application.
"""

import uuid
import os
from datetime import datetime


class Helpers:
    """Static helper methods for common operations."""

    @staticmethod
    def generate_id(prefix: str = "") -> str:
        """Generate a short unique ID with optional prefix."""
        short = str(uuid.uuid4())[:8].upper()
        return f"{prefix}{short}" if prefix else short

    @staticmethod
    def format_date(iso_string: str) -> str:
        """Format an ISO date string into a human-readable format."""
        try:
            dt = datetime.fromisoformat(iso_string)
            return dt.strftime("%d %b %Y, %I:%M %p")
        except (ValueError, TypeError):
            return iso_string

    @staticmethod
    def parse_date(date_str: str, fmt: str = "%Y-%m-%d %H:%M") -> datetime:
        """Parse a date string into a datetime object."""
        return datetime.strptime(date_str.strip(), fmt)

    @staticmethod
    def now_iso() -> str:
        """Return current datetime as ISO string."""
        return datetime.now().isoformat()

    @staticmethod
    def is_within_hours(date_str: str, hours: int) -> bool:
        """Check if a date is within *hours* from now."""
        try:
            dt = datetime.strptime(date_str.strip(), "%Y-%m-%d %H:%M")
            delta = dt - datetime.now()
            return 0 < delta.total_seconds() <= hours * 3600
        except (ValueError, TypeError):
            return False

    @staticmethod
    def is_past(date_str: str) -> bool:
        """Check if a date string is in the past."""
        try:
            dt = datetime.strptime(date_str.strip(), "%Y-%m-%d %H:%M")
            return dt < datetime.now()
        except (ValueError, TypeError):
            return False

    # ------------------------------------------------------------------
    # CLI display helpers
    # ------------------------------------------------------------------
    @staticmethod
    def clear_screen() -> None:
        """Clear the terminal screen."""
        os.system("cls" if os.name == "nt" else "clear")

    @staticmethod
    def print_header(title: str, width: int = 60) -> None:
        """Print a formatted section header."""
        print()
        print("═" * width)
        print(f"  {title.upper()}")
        print("═" * width)

    @staticmethod
    def print_subheader(title: str, width: int = 60) -> None:
        """Print a formatted sub-header."""
        print()
        print(f"─── {title} " + "─" * max(0, width - len(title) - 5))

    @staticmethod
    def print_success(msg: str) -> None:
        """Print a success message."""
        print(f"\n  ✓ {msg}")

    @staticmethod
    def print_error(msg: str) -> None:
        """Print an error message."""
        print(f"\n  ✗ {msg}")

    @staticmethod
    def print_warning(msg: str) -> None:
        """Print a warning message."""
        print(f"\n  ⚠ {msg}")

    @staticmethod
    def print_info(msg: str) -> None:
        """Print an info message."""
        print(f"\n  ℹ {msg}")

    @staticmethod
    def print_menu(options: list, title: str = "Menu") -> None:
        """Print a numbered menu."""
        Helpers.print_header(title)
        for i, option in enumerate(options, 1):
            print(f"    [{i}] {option}")
        print()

    @staticmethod
    def get_input(prompt: str, default: str = "") -> str:
        """Get user input with an optional default value."""
        if default:
            display = f"  {prompt} [{default}]: "
        else:
            display = f"  {prompt}: "
        value = input(display).strip()
        return value if value else default

    @staticmethod
    def confirm(prompt: str) -> bool:
        """Ask a yes/no confirmation question."""
        answer = input(f"  {prompt} (y/n): ").strip().lower()
        return answer in ("y", "yes")

    @staticmethod
    def print_table(headers: list, rows: list, col_widths: list = None) -> None:
        """Print a simple formatted table."""
        if not col_widths:
            col_widths = []
            for i, h in enumerate(headers):
                max_w = len(str(h))
                for row in rows:
                    if i < len(row):
                        max_w = max(max_w, len(str(row[i])))
                col_widths.append(min(max_w + 2, 40))

        # Header row
        header_line = "  "
        sep_line = "  "
        for i, h in enumerate(headers):
            w = col_widths[i] if i < len(col_widths) else 15
            header_line += str(h).ljust(w)
            sep_line += "─" * w
        print(header_line)
        print(sep_line)

        # Data rows
        for row in rows:
            line = "  "
            for i, cell in enumerate(row):
                w = col_widths[i] if i < len(col_widths) else 15
                line += str(cell)[:w - 1].ljust(w)
            print(line)
