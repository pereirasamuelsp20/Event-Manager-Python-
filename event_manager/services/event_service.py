"""
Event Service
=============
CRUD operations for events with search, analytics,
and persistence through the FileHandler.
"""

import logging
from datetime import datetime
from collections import Counter

from ..models.event import Event
from ..storage.file_handler import FileHandler
from ..utils.config import Config
from ..utils.exceptions import EventNotFoundError

logger = logging.getLogger(__name__)


class EventService:
    """Manages all event operations: create, read, update, delete, search."""

    def __init__(self, file_handler: FileHandler):
        self.file_handler = file_handler
        self.events: list[Event] = []
        self._load()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def _load(self) -> None:
        """Load events from JSON file."""
        data = self.file_handler.load(Config.EVENTS_FILE)
        self.events = [Event.from_dict(d) for d in data]
        logger.info(f"Loaded {len(self.events)} events.")

    def _save(self) -> None:
        """Save events to JSON file."""
        data = [e.to_dict() for e in self.events]
        self.file_handler.save(Config.EVENTS_FILE, data)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def create_event(
        self,
        name: str,
        date: str,
        location: str,
        capacity: int,
        category: str = "other",
        description: str = "",
    ) -> Event:
        """Create and persist a new event."""
        event = Event(
            name=name,
            date=date,
            location=location,
            capacity=capacity,
            category=category,
            description=description,
        )
        self.events.append(event)
        self._save()
        logger.info(f"Created event: {event.e_id} — {event.name}")
        return event

    def get_event(self, e_id: str) -> Event:
        """Retrieve an event by ID. Raises EventNotFoundError if missing."""
        for event in self.events:
            if event.e_id == e_id.upper():
                return event
        raise EventNotFoundError(e_id)

    def update_event(self, e_id: str, **kwargs) -> Event:
        """Update an existing event's fields."""
        event = self.get_event(e_id)
        event.update_event(**kwargs)
        self._save()
        logger.info(f"Updated event: {event.e_id}")
        return event

    def delete_event(self, e_id: str) -> bool:
        """Delete an event by ID."""
        try:
            event = self.get_event(e_id)
            self.events.remove(event)
            self._save()
            logger.info(f"Deleted event: {e_id}")
            return True
        except EventNotFoundError:
            return False

    def cancel_event(self, e_id: str) -> Event:
        """Mark an event as cancelled."""
        event = self.get_event(e_id)
        event.cancel_event()
        self._save()
        logger.info(f"Cancelled event: {e_id}")
        return event

    # ------------------------------------------------------------------
    # Query / Search
    # ------------------------------------------------------------------
    def get_all_events(self) -> list[Event]:
        """Return all events."""
        return list(self.events)

    def get_active_events(self) -> list[Event]:
        """Return only active events."""
        return [e for e in self.events if e.status == "active"]

    def get_available_events(self) -> list[Event]:
        """Return active events with available seats."""
        return [e for e in self.events if e.is_available()]

    def search_by_name(self, query: str) -> list[Event]:
        """Search events by name (case-insensitive partial match)."""
        q = query.lower().strip()
        return [e for e in self.events if q in e.name.lower()]

    def search_by_date(self, date_str: str) -> list[Event]:
        """Search events by date (partial match on date string)."""
        return [e for e in self.events if date_str in e.date]

    def search_by_location(self, query: str) -> list[Event]:
        """Search events by location (case-insensitive partial match)."""
        q = query.lower().strip()
        return [e for e in self.events if q in e.location.lower()]

    def search_by_category(self, category: str) -> list[Event]:
        """Filter events by category."""
        return [e for e in self.events if e.category == category.lower()]

    def search_events(self, query: str) -> list[Event]:
        """General search across name, location, and category."""
        q = query.lower().strip()
        return [
            e for e in self.events
            if q in e.name.lower()
            or q in e.location.lower()
            or q in e.category.lower()
        ]

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------
    def total_events(self) -> int:
        """Return total number of events."""
        return len(self.events)

    def total_active(self) -> int:
        """Return number of active events."""
        return len(self.get_active_events())

    def most_popular_events(self, limit: int = 5) -> list[Event]:
        """Return events sorted by booked seats (descending)."""
        sorted_events = sorted(
            self.events, key=lambda e: e.booked_seats, reverse=True
        )
        return sorted_events[:limit]

    def events_by_category(self) -> dict:
        """Return count of events per category."""
        return dict(Counter(e.category for e in self.events))

    def booking_trend_by_date(self, bookings: list) -> dict:
        """Group booking counts by date for trend analysis."""
        trend = {}
        for b in bookings:
            date_key = b.timestamp[:10] if hasattr(b, "timestamp") else "unknown"
            trend[date_key] = trend.get(date_key, 0) + 1
        return dict(sorted(trend.items()))

    def total_revenue_estimate(self) -> int:
        """Return total booked seats across all events (as a proxy for revenue)."""
        return sum(e.booked_seats for e in self.events)

    def low_stock_events(self, threshold: int = None) -> list[Event]:
        """Return active events with seats below the threshold."""
        if threshold is None:
            threshold = Config.LOW_STOCK_THRESHOLD
        return [
            e for e in self.events
            if e.status == "active" and 0 < e.available_seats() < threshold
        ]

    def upcoming_events(self, hours: int = 24) -> list[Event]:
        """Return events happening within the next *hours* hours."""
        from ..utils.helpers import Helpers
        return [
            e for e in self.events
            if e.status == "active" and Helpers.is_within_hours(e.date, hours)
        ]

    # ------------------------------------------------------------------
    # Seat management (called by BookingService)
    # ------------------------------------------------------------------
    def book_seats(self, e_id: str, qty: int = 1) -> bool:
        """Book seats on an event and persist. Returns True on success."""
        event = self.get_event(e_id)
        if event.book_seats(qty):
            self._save()
            return True
        return False

    def release_seats(self, e_id: str, qty: int = 1) -> None:
        """Release seats on an event (after cancellation) and persist."""
        try:
            event = self.get_event(e_id)
            event.release_seats(qty)
            self._save()
        except EventNotFoundError:
            logger.warning(f"Cannot release seats — event {e_id} not found.")
