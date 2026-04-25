"""
Booking Service
===============
Handles booking creation, cancellation, waitlist management,
and smart search/filtering across all bookings.
"""

import logging

from ..models.booking import Booking
from ..storage.file_handler import FileHandler
from ..utils.config import Config
from ..utils.exceptions import (
    BookingConflictError,
    BookingLimitReachedError,
    EventNotFoundError,
    InsufficientSeatsError,
)

logger = logging.getLogger(__name__)


class BookingService:
    """Manages all booking operations with waitlist support."""

    def __init__(self, file_handler, event_service, alert_service=None):
        self.file_handler = file_handler
        self.event_service = event_service
        self.alert_service = alert_service
        self.bookings = []
        self.waitlist = []
        self._load()

    def _load(self):
        data = self.file_handler.load(Config.BOOKINGS_FILE)
        self.bookings = [Booking.from_dict(d) for d in data]
        wl = self.file_handler.load(Config.WAITLIST_FILE)
        self.waitlist = [Booking.from_dict(d) for d in wl]
        logger.info(f"Loaded {len(self.bookings)} bookings, {len(self.waitlist)} waitlisted.")

    def _save_bookings(self):
        self.file_handler.save(Config.BOOKINGS_FILE, [b.to_dict() for b in self.bookings])

    def _save_waitlist(self):
        self.file_handler.save(Config.WAITLIST_FILE, [b.to_dict() for b in self.waitlist])

    def book_event(self, user_email, event_id, qty=1):
        """Book an event. If full, add to waitlist."""
        event = self.event_service.get_event(event_id)

        # Check duplicate
        existing = self._find_active_booking(user_email, event_id)
        if existing:
            raise BookingConflictError(
                f"You already have an active booking ({existing.b_id}) for '{event.name}'."
            )

        # Check limit
        user_bookings = self.get_user_bookings(user_email, active_only=True)
        if len(user_bookings) >= Config.MAX_BOOKINGS_PER_USER:
            raise BookingLimitReachedError(Config.MAX_BOOKINGS_PER_USER)

        # Try to book
        if event.check_capacity(qty):
            self.event_service.book_seats(event_id, qty)
            booking = Booking(user_email=user_email, event_id=event_id, qty=qty)
            self.bookings.append(booking)
            self._save_bookings()
            logger.info(f"Booking confirmed: {booking.b_id}")

            if self.alert_service:
                try:
                    self.alert_service.send_confirmation(user_email, event, booking)
                except Exception as e:
                    logger.error(f"Confirmation email failed: {e}")

            if self.alert_service and event.available_seats() < Config.LOW_STOCK_THRESHOLD:
                try:
                    self.alert_service.check_low_stock(event)
                except Exception as e:
                    logger.error(f"Low stock alert failed: {e}")

            return booking
        else:
            return self._add_to_waitlist(user_email, event_id, qty)

    def _add_to_waitlist(self, user_email, event_id, qty):
        booking = Booking(user_email=user_email, event_id=event_id, qty=qty, status="waitlisted")
        self.waitlist.append(booking)
        self._save_waitlist()
        logger.info(f"Added to waitlist: {booking.b_id}")
        return booking

    def cancel_booking(self, b_id, reason=""):
        """Cancel a booking by ID. Releases seats and processes waitlist."""
        booking = self._find_booking_by_id(b_id)
        if not booking:
            raise EventNotFoundError(f"Booking '{b_id}' not found")

        if not booking.is_active():
            logger.warning(f"Booking {b_id} is already {booking.status}")
            return booking

        booking.cancel(reason or "User requested cancellation")
        self.event_service.release_seats(booking.event_id, booking.qty)
        self._save_bookings()
        logger.info(f"Cancelled booking: {b_id}")

        self._process_waitlist(booking.event_id)

        if self.alert_service:
            try:
                event = self.event_service.get_event(booking.event_id)
                self.alert_service.send_cancellation(booking.user_email, event, booking)
            except Exception as e:
                logger.error(f"Cancellation email failed: {e}")

        return booking

    def cancel_all_for_event(self, event_id):
        """Cancel all bookings for an event."""
        count = 0
        for b in self.bookings:
            if b.event_id == event_id.upper() and b.is_active():
                b.cancel("Event cancelled by admin")
                count += 1
        self.waitlist = [w for w in self.waitlist if w.event_id != event_id.upper()]
        self._save_bookings()
        self._save_waitlist()
        logger.info(f"Cancelled {count} bookings for event {event_id}")
        return count

    def _process_waitlist(self, event_id):
        """Fulfill waitlisted bookings when seats free up."""
        try:
            event = self.event_service.get_event(event_id)
        except EventNotFoundError:
            return

        fulfilled = []
        for wl in self.waitlist:
            if wl.event_id != event_id.upper():
                continue
            if event.check_capacity(wl.qty):
                self.event_service.book_seats(event_id, wl.qty)
                wl.confirm()
                self.bookings.append(wl)
                fulfilled.append(wl)
                logger.info(f"Waitlist fulfilled: {wl.b_id}")
                if self.alert_service:
                    try:
                        self.alert_service.send_confirmation(wl.user_email, event, wl)
                    except Exception:
                        pass

        for fb in fulfilled:
            self.waitlist.remove(fb)
        if fulfilled:
            self._save_bookings()
            self._save_waitlist()

    # -- Query methods --
    def get_all_bookings(self):
        return list(self.bookings)

    def get_user_bookings(self, user_email, active_only=False):
        results = [b for b in self.bookings if b.user_email == user_email.lower().strip()]
        if active_only:
            results = [b for b in results if b.is_active()]
        return results

    def get_event_bookings(self, event_id, active_only=False):
        results = [b for b in self.bookings if b.event_id == event_id.upper()]
        if active_only:
            results = [b for b in results if b.is_active()]
        return results

    def get_waitlist_for_event(self, event_id):
        return [b for b in self.waitlist if b.event_id == event_id.upper()]

    def _find_booking_by_id(self, b_id):
        for b in self.bookings:
            if b.b_id == b_id.upper() or b.b_id == b_id:
                return b
        return None

    def _find_active_booking(self, user_email, event_id):
        for b in self.bookings:
            if (b.user_email == user_email.lower().strip()
                    and b.event_id == event_id.upper()
                    and b.is_active()):
                return b
        return None

    def search_bookings(self, query):
        q = query.lower().strip()
        return [b for b in self.bookings
                if q in b.b_id.lower() or q in b.user_email.lower() or q in b.event_id.lower()]

    def filter_by_status(self, status):
        return [b for b in self.bookings if b.status == status.lower()]

    # -- Stats --
    def total_bookings(self):
        return len(self.bookings)

    def total_confirmed(self):
        return len([b for b in self.bookings if b.is_active()])

    def total_cancelled(self):
        return len([b for b in self.bookings if b.status == "cancelled"])

    def total_waitlisted(self):
        return len(self.waitlist)

    def total_seats_booked(self):
        return sum(b.qty for b in self.bookings if b.is_active())
