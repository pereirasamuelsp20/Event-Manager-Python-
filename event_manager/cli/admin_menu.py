"""
Admin Menu
==========
Terminal interface for admin operations: event CRUD,
dashboard, analytics, search, and report exports.
"""

import logging
from ..utils.helpers import Helpers
from ..utils.config import Config
from ..storage.validators import Validators
from ..reports.export import ReportExporter

logger = logging.getLogger(__name__)


class AdminMenu:
    """Admin CLI dashboard and event management interface."""

    def __init__(self, event_service, booking_service, alert_service):
        self.event_service = event_service
        self.booking_service = booking_service
        self.alert_service = alert_service
        self.exporter = ReportExporter()

    # ------------------------------------------------------------------
    # Main menu
    # ------------------------------------------------------------------
    def show(self) -> None:
        """Display the admin main menu loop."""
        while True:
            Helpers.print_menu([
                "Dashboard Overview",
                "Create Event",
                "Edit Event",
                "Delete Event",
                "Cancel Event",
                "View All Events",
                "Search Events",
                "View All Bookings",
                "Analytics",
                "Export Reports",
                "Back to Main Menu",
            ], title="Admin Panel")

            choice = Helpers.get_input("Select option")
            if choice == "1":
                self._dashboard()
            elif choice == "2":
                self._create_event()
            elif choice == "3":
                self._edit_event()
            elif choice == "4":
                self._delete_event()
            elif choice == "5":
                self._cancel_event()
            elif choice == "6":
                self._view_all_events()
            elif choice == "7":
                self._search_events()
            elif choice == "8":
                self._view_all_bookings()
            elif choice == "9":
                self._analytics()
            elif choice == "10":
                self._export_reports()
            elif choice == "11":
                break
            else:
                Helpers.print_error("Invalid option. Please try again.")

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    def _dashboard(self) -> None:
        """Show overview: total events, bookings, revenue."""
        Helpers.print_header("Admin Dashboard")
        total_events = self.event_service.total_events()
        active_events = self.event_service.total_active()
        total_bookings = self.booking_service.total_bookings()
        confirmed = self.booking_service.total_confirmed()
        cancelled = self.booking_service.total_cancelled()
        waitlisted = self.booking_service.total_waitlisted()
        seats = self.booking_service.total_seats_booked()

        print(f"\n    Total Events       : {total_events}")
        print(f"    Active Events      : {active_events}")
        print(f"    ─────────────────────────────")
        print(f"    Total Bookings     : {total_bookings}")
        print(f"    Confirmed          : {confirmed}")
        print(f"    Cancelled          : {cancelled}")
        print(f"    Waitlisted         : {waitlisted}")
        print(f"    ─────────────────────────────")
        print(f"    Total Seats Booked : {seats}")

        # Low stock warnings
        low = self.event_service.low_stock_events()
        if low:
            Helpers.print_warning(f"{len(low)} event(s) have low seat availability:")
            for e in low:
                print(f"      - {e.name}: {e.available_seats()} seats left")

        smtp_status = "Configured" if Config.smtp_configured() else "Not configured"
        print(f"\n    Email Alerts       : {smtp_status}")
        input("\n  Press Enter to continue...")

    # ------------------------------------------------------------------
    # Event CRUD
    # ------------------------------------------------------------------
    def _create_event(self) -> None:
        """Interactive event creation flow."""
        Helpers.print_header("Create New Event")

        name = Helpers.get_input("Event name")
        if not Validators.validate_non_empty(name):
            Helpers.print_error("Event name cannot be empty.")
            return

        date = Helpers.get_input("Date & time (YYYY-MM-DD HH:MM)")
        if not Validators.validate_future_date(date):
            Helpers.print_error("Invalid date. Use format: YYYY-MM-DD HH:MM (must be future).")
            return

        location = Helpers.get_input("Location")
        if not Validators.validate_non_empty(location):
            Helpers.print_error("Location cannot be empty.")
            return

        capacity = Helpers.get_input("Capacity (seats)")
        if not Validators.validate_positive_int(capacity):
            Helpers.print_error("Capacity must be a positive integer.")
            return

        # Category selection
        cats = ", ".join(c.title() for c in Event.VALID_CATEGORIES)
        print(f"\n    Categories: {cats}")
        category = Helpers.get_input("Category", "other").lower()

        description = Helpers.get_input("Description (optional)", "")

        if Helpers.confirm("Create this event?"):
            try:
                event = self.event_service.create_event(
                    name=Validators.sanitize_string(name),
                    date=date.strip(),
                    location=Validators.sanitize_string(location),
                    capacity=int(capacity),
                    category=category,
                    description=description,
                )
                Helpers.print_success(f"Event created: {event.e_id} — {event.name}")
            except Exception as e:
                Helpers.print_error(f"Failed to create event: {e}")
                logger.error(f"Event creation error: {e}")

    def _edit_event(self) -> None:
        """Edit an existing event."""
        Helpers.print_header("Edit Event")
        self._list_events_short()

        e_id = Helpers.get_input("Event ID to edit")
        try:
            event = self.event_service.get_event(e_id)
            print(f"\n  Current details:")
            print(event)

            print("\n  Leave blank to keep current value.")
            name = Helpers.get_input("New name", event.name)
            date = Helpers.get_input("New date (YYYY-MM-DD HH:MM)", event.date)
            location = Helpers.get_input("New location", event.location)
            capacity = Helpers.get_input("New capacity", str(event.capacity))
            category = Helpers.get_input("New category", event.category)
            description = Helpers.get_input("New description", event.description)

            if not Validators.validate_positive_int(capacity):
                Helpers.print_error("Capacity must be a positive integer.")
                return

            if Helpers.confirm("Save changes?"):
                self.event_service.update_event(
                    e_id,
                    name=name, date=date, location=location,
                    capacity=int(capacity), category=category,
                    description=description,
                )
                Helpers.print_success("Event updated successfully.")
        except Exception as e:
            Helpers.print_error(str(e))

    def _delete_event(self) -> None:
        """Delete an event."""
        Helpers.print_header("Delete Event")
        self._list_events_short()

        e_id = Helpers.get_input("Event ID to delete")
        try:
            event = self.event_service.get_event(e_id)
            print(f"\n  Event: {event.name}")
            bookings = self.booking_service.get_event_bookings(e_id, active_only=True)
            if bookings:
                Helpers.print_warning(
                    f"This event has {len(bookings)} active booking(s). "
                    "They will be cancelled."
                )
            if Helpers.confirm("Are you sure you want to DELETE this event?"):
                self.booking_service.cancel_all_for_event(e_id)
                self.event_service.delete_event(e_id)
                Helpers.print_success("Event deleted.")
        except Exception as e:
            Helpers.print_error(str(e))

    def _cancel_event(self) -> None:
        """Cancel an event and notify all attendees."""
        Helpers.print_header("Cancel Event")
        self._list_events_short()

        e_id = Helpers.get_input("Event ID to cancel")
        try:
            event = self.event_service.get_event(e_id)
            print(f"\n  Event: {event.name}")
            if Helpers.confirm("Cancel this event? All bookings will be cancelled."):
                # Cancel all bookings first
                count = self.booking_service.cancel_all_for_event(e_id)
                # Notify attendees
                if self.alert_service:
                    bookings = self.booking_service.get_event_bookings(e_id)
                    emails_sent = set()
                    for b in bookings:
                        if b.user_email not in emails_sent:
                            try:
                                self.alert_service.send_event_cancelled(
                                    b.user_email, event
                                )
                                emails_sent.add(b.user_email)
                            except Exception:
                                pass
                # Mark event cancelled
                self.event_service.cancel_event(e_id)
                Helpers.print_success(
                    f"Event cancelled. {count} booking(s) were also cancelled."
                )
        except Exception as e:
            Helpers.print_error(str(e))

    # ------------------------------------------------------------------
    # View / Search
    # ------------------------------------------------------------------
    def _view_all_events(self) -> None:
        """Display all events."""
        Helpers.print_header("All Events")
        events = self.event_service.get_all_events()
        if not events:
            Helpers.print_info("No events found.")
        else:
            for event in events:
                print(event)
                print()
        input("\n  Press Enter to continue...")

    def _list_events_short(self) -> None:
        """Print a compact list of events."""
        events = self.event_service.get_all_events()
        if not events:
            Helpers.print_info("No events in the system.")
            return
        headers = ["ID", "Name", "Date", "Status", "Seats"]
        rows = [
            [e.e_id, e.name[:25], e.date, e.status, f"{e.booked_seats}/{e.capacity}"]
            for e in events
        ]
        Helpers.print_table(headers, rows)

    def _search_events(self) -> None:
        """Search events by name, date, or location."""
        Helpers.print_header("Search Events")
        Helpers.print_menu([
            "Search by name",
            "Search by date",
            "Search by location",
            "Search by category",
            "General search",
        ], title="Search Options")

        choice = Helpers.get_input("Select search type")
        query = Helpers.get_input("Search query")
        if not query:
            Helpers.print_error("Search query cannot be empty.")
            return

        results = []
        if choice == "1":
            results = self.event_service.search_by_name(query)
        elif choice == "2":
            results = self.event_service.search_by_date(query)
        elif choice == "3":
            results = self.event_service.search_by_location(query)
        elif choice == "4":
            results = self.event_service.search_by_category(query)
        elif choice == "5":
            results = self.event_service.search_events(query)

        if results:
            Helpers.print_success(f"Found {len(results)} result(s):")
            for e in results:
                print(e)
                print()
        else:
            Helpers.print_info("No events matched your search.")
        input("\n  Press Enter to continue...")

    def _view_all_bookings(self) -> None:
        """View all bookings with search option."""
        Helpers.print_header("All Bookings")
        bookings = self.booking_service.get_all_bookings()
        if not bookings:
            Helpers.print_info("No bookings found.")
            input("\n  Press Enter to continue...")
            return

        headers = ["Booking ID", "User", "Event", "Qty", "Status"]
        rows = [
            [b.b_id, b.user_email[:25], b.event_id, b.qty, b.status]
            for b in bookings
        ]
        Helpers.print_table(headers, rows)

        print(f"\n    Total: {len(bookings)} booking(s)")

        if Helpers.confirm("\nSearch within bookings?"):
            query = Helpers.get_input("Search (ID / email / event)")
            results = self.booking_service.search_bookings(query)
            if results:
                for b in results:
                    print(b)
                    print()
            else:
                Helpers.print_info("No matches found.")

        input("\n  Press Enter to continue...")

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------
    def _analytics(self) -> None:
        """Show analytics: popular events, booking trends, categories."""
        Helpers.print_header("Analytics")

        # Most popular events
        Helpers.print_subheader("Most Popular Events (by bookings)")
        popular = self.event_service.most_popular_events(5)
        if popular:
            headers = ["#", "Event", "Booked", "Capacity"]
            rows = [
                [i, e.name[:30], e.booked_seats, e.capacity]
                for i, e in enumerate(popular, 1)
            ]
            Helpers.print_table(headers, rows)
        else:
            print("    No data available.")

        # Events by category
        Helpers.print_subheader("Events by Category")
        categories = self.event_service.events_by_category()
        if categories:
            for cat, count in sorted(categories.items()):
                bar = "█" * count
                print(f"    {cat.title():<15} {bar} ({count})")
        else:
            print("    No data available.")

        # Booking trend
        Helpers.print_subheader("Booking Trend (by date)")
        all_bookings = self.booking_service.get_all_bookings()
        trend = self.event_service.booking_trend_by_date(all_bookings)
        if trend:
            max_val = max(trend.values()) if trend else 1
            for date, count in trend.items():
                bar_len = int((count / max_val) * 30)
                bar = "▓" * bar_len
                print(f"    {date}  {bar} ({count})")
        else:
            print("    No booking data yet.")

        input("\n  Press Enter to continue...")

    # ------------------------------------------------------------------
    # Export Reports
    # ------------------------------------------------------------------
    def _export_reports(self) -> None:
        """Export reports menu."""
        Helpers.print_header("Export Reports")
        Helpers.print_menu([
            "Export Events (CSV)",
            "Export Events (TXT)",
            "Export Bookings (CSV)",
            "Export Bookings (TXT)",
            "Export Revenue (CSV)",
            "Export Full Summary (TXT)",
            "Back",
        ], title="Export Options")

        choice = Helpers.get_input("Select export type")
        events = self.event_service.get_all_events()
        bookings = self.booking_service.get_all_bookings()

        path = ""
        if choice == "1":
            path = self.exporter.export_events_csv(events)
        elif choice == "2":
            path = self.exporter.export_events_txt(events)
        elif choice == "3":
            path = self.exporter.export_bookings_csv(bookings)
        elif choice == "4":
            path = self.exporter.export_bookings_txt(bookings)
        elif choice == "5":
            path = self.exporter.export_revenue_csv(events)
        elif choice == "6":
            path = self.exporter.export_summary_txt(events, bookings)
        elif choice == "7":
            return

        if path:
            Helpers.print_success(f"Report exported to:\n    {path}")
        elif choice != "7":
            Helpers.print_error("Export failed. Check logs for details.")

        input("\n  Press Enter to continue...")


# Needed for category display in _create_event
from ..models.event import Event
