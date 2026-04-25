"""
Report Exporter
===============
Export events, bookings, and analytics to CSV and TXT
using the built-in csv module.
"""

import csv
import os
import logging
from datetime import datetime

from ..utils.config import Config

logger = logging.getLogger(__name__)


class ReportExporter:
    """Export system data to CSV and TXT files."""

    def __init__(self):
        self.output_dir = Config.REPORTS_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    def _filepath(self, name: str, ext: str) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{name}_{ts}.{ext}")

    # ------------------------------------------------------------------
    # CSV exports
    # ------------------------------------------------------------------
    def export_events_csv(self, events: list) -> str:
        """Export events list to CSV. Returns file path."""
        path = self._filepath("events_report", "csv")
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Event ID", "Name", "Date", "Location",
                    "Category", "Capacity", "Booked", "Available", "Status"
                ])
                for e in events:
                    writer.writerow([
                        e.e_id, e.name, e.date, e.location,
                        e.category, e.capacity, e.booked_seats,
                        e.available_seats(), e.status
                    ])
            logger.info(f"Events CSV exported: {path}")
            return path
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return ""

    def export_bookings_csv(self, bookings: list) -> str:
        """Export bookings list to CSV. Returns file path."""
        path = self._filepath("bookings_report", "csv")
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Booking ID", "User Email", "Event ID",
                    "Qty", "Status", "Timestamp"
                ])
                for b in bookings:
                    writer.writerow([
                        b.b_id, b.user_email, b.event_id,
                        b.qty, b.status, b.timestamp
                    ])
            logger.info(f"Bookings CSV exported: {path}")
            return path
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return ""

    def export_revenue_csv(self, events: list) -> str:
        """Export revenue summary (booked seats per event) to CSV."""
        path = self._filepath("revenue_report", "csv")
        try:
            total = 0
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Event ID", "Name", "Booked Seats", "Capacity"])
                for e in events:
                    writer.writerow([e.e_id, e.name, e.booked_seats, e.capacity])
                    total += e.booked_seats
                writer.writerow([])
                writer.writerow(["", "TOTAL", total, ""])
            logger.info(f"Revenue CSV exported: {path}")
            return path
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return ""

    # ------------------------------------------------------------------
    # TXT exports
    # ------------------------------------------------------------------
    def export_events_txt(self, events: list) -> str:
        """Export events list to formatted TXT. Returns file path."""
        path = self._filepath("events_report", "txt")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("=" * 70 + "\n")
                f.write("  EVENTS REPORT\n")
                f.write(f"  Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}\n")
                f.write("=" * 70 + "\n\n")
                for e in events:
                    f.write(str(e) + "\n")
                    f.write("-" * 50 + "\n")
                f.write(f"\nTotal Events: {len(events)}\n")
            logger.info(f"Events TXT exported: {path}")
            return path
        except Exception as e:
            logger.error(f"TXT export failed: {e}")
            return ""

    def export_bookings_txt(self, bookings: list) -> str:
        """Export bookings list to formatted TXT. Returns file path."""
        path = self._filepath("bookings_report", "txt")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("=" * 70 + "\n")
                f.write("  BOOKINGS REPORT\n")
                f.write(f"  Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}\n")
                f.write("=" * 70 + "\n\n")
                for b in bookings:
                    f.write(str(b) + "\n")
                    f.write("-" * 50 + "\n")
                f.write(f"\nTotal Bookings: {len(bookings)}\n")
            logger.info(f"Bookings TXT exported: {path}")
            return path
        except Exception as e:
            logger.error(f"TXT export failed: {e}")
            return ""

    def export_summary_txt(self, events: list, bookings: list) -> str:
        """Export a full summary report to TXT."""
        path = self._filepath("summary_report", "txt")
        try:
            active = [e for e in events if e.status == "active"]
            confirmed = [b for b in bookings if b.status == "confirmed"]
            cancelled_b = [b for b in bookings if b.status == "cancelled"]
            total_seats = sum(b.qty for b in confirmed)

            with open(path, "w", encoding="utf-8") as f:
                f.write("=" * 70 + "\n")
                f.write("  SYSTEM SUMMARY REPORT\n")
                f.write(f"  Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}\n")
                f.write("=" * 70 + "\n\n")
                f.write(f"  Total Events       : {len(events)}\n")
                f.write(f"  Active Events      : {len(active)}\n")
                f.write(f"  Total Bookings     : {len(bookings)}\n")
                f.write(f"  Confirmed Bookings : {len(confirmed)}\n")
                f.write(f"  Cancelled Bookings : {len(cancelled_b)}\n")
                f.write(f"  Total Seats Booked : {total_seats}\n")
                f.write("\n" + "-" * 70 + "\n")
                f.write("  TOP EVENTS BY BOOKINGS\n")
                f.write("-" * 70 + "\n\n")
                sorted_e = sorted(events, key=lambda x: x.booked_seats, reverse=True)
                for e in sorted_e[:10]:
                    f.write(f"    {e.name:<30} {e.booked_seats}/{e.capacity} seats\n")
            logger.info(f"Summary TXT exported: {path}")
            return path
        except Exception as e:
            logger.error(f"TXT export failed: {e}")
            return ""
