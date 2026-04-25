"""
Custom Exceptions
=================
Application-specific exceptions for clean error handling
across the event management system.
"""


class EventNotFoundError(Exception):
    """Raised when an event ID does not exist in the system."""

    def __init__(self, event_id: str = ""):
        self.event_id = event_id
        msg = f"Event not found: '{event_id}'" if event_id else "Event not found"
        super().__init__(msg)


class BookingConflictError(Exception):
    """Raised when a booking conflicts with an existing one
    (e.g. user already booked for the same event)."""

    def __init__(self, message: str = "Booking conflict detected"):
        super().__init__(message)


class BookingLimitReachedError(Exception):
    """Raised when a user exceeds the maximum bookings allowed
    for a single event or overall."""

    def __init__(self, limit: int = 0):
        self.limit = limit
        msg = f"Booking limit reached (max {limit})" if limit else "Booking limit reached"
        super().__init__(msg)


class UserNotFoundError(Exception):
    """Raised when a user email/ID does not exist in the system."""

    def __init__(self, identifier: str = ""):
        self.identifier = identifier
        msg = f"User not found: '{identifier}'" if identifier else "User not found"
        super().__init__(msg)


class AuthenticationError(Exception):
    """Raised when login credentials are invalid."""

    def __init__(self, message: str = "Invalid email or password"):
        super().__init__(message)


class InsufficientSeatsError(Exception):
    """Raised when there are not enough seats for a booking."""

    def __init__(self, available: int = 0, requested: int = 0):
        self.available = available
        self.requested = requested
        msg = f"Only {available} seat(s) available, but {requested} requested"
        super().__init__(msg)
