"""
Event Model
===========
Represents a single event with capacity management,
serialization, and status tracking.
"""

import uuid
from datetime import datetime


class Event:
    """Core event data model with seat management and serialization."""

    VALID_STATUSES = ("active", "cancelled", "completed")
    VALID_CATEGORIES = (
        "conference", "workshop", "seminar", "webinar",
        "concert", "sports", "meetup", "other"
    )

    def __init__(
        self,
        name: str,
        date: str,
        location: str,
        capacity: int,
        category: str = "other",
        e_id: str = None,
        booked_seats: int = 0,
        status: str = "active",
        description: str = "",
        created_at: str = None,
    ):
        self.e_id = e_id or str(uuid.uuid4())[:8].upper()
        self.name = name
        self.date = date  # stored as ISO string "YYYY-MM-DD HH:MM"
        self.location = location
        self.capacity = capacity
        self.booked_seats = booked_seats
        self.category = category if category in self.VALID_CATEGORIES else "other"
        self.status = status if status in self.VALID_STATUSES else "active"
        self.description = description
        self.created_at = created_at or datetime.now().isoformat()

    # ------------------------------------------------------------------
    # Capacity helpers
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        """Check if the event has available seats and is active."""
        return self.status == "active" and self.booked_seats < self.capacity

    def check_capacity(self, qty: int = 1) -> bool:
        """Return True if *qty* seats can still be booked."""
        return self.status == "active" and (self.booked_seats + qty) <= self.capacity

    def available_seats(self) -> int:
        """Return the number of remaining seats."""
        return max(0, self.capacity - self.booked_seats)

    def book_seats(self, qty: int = 1) -> bool:
        """Attempt to book *qty* seats. Returns True on success."""
        if self.check_capacity(qty):
            self.booked_seats += qty
            return True
        return False

    def release_seats(self, qty: int = 1) -> None:
        """Release *qty* seats (e.g. after a cancellation)."""
        self.booked_seats = max(0, self.booked_seats - qty)

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------
    def update_event(self, **kwargs) -> None:
        """Update event fields from keyword arguments."""
        allowed = {
            "name", "date", "location", "capacity",
            "category", "status", "description",
        }
        for key, value in kwargs.items():
            if key in allowed:
                if key == "category" and value not in self.VALID_CATEGORIES:
                    continue
                if key == "status" and value not in self.VALID_STATUSES:
                    continue
                setattr(self, key, value)

    def cancel_event(self) -> None:
        """Mark event as cancelled."""
        self.status = "cancelled"

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialize the event to a dictionary for JSON storage."""
        return {
            "e_id": self.e_id,
            "name": self.name,
            "date": self.date,
            "location": self.location,
            "capacity": self.capacity,
            "booked_seats": self.booked_seats,
            "category": self.category,
            "status": self.status,
            "description": self.description,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        """Deserialize a dictionary into an Event instance."""
        return cls(
            name=data["name"],
            date=data["date"],
            location=data["location"],
            capacity=data["capacity"],
            category=data.get("category", "other"),
            e_id=data.get("e_id"),
            booked_seats=data.get("booked_seats", 0),
            status=data.get("status", "active"),
            description=data.get("description", ""),
            created_at=data.get("created_at"),
        )

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        return (
            f"Event(e_id={self.e_id!r}, name={self.name!r}, "
            f"date={self.date!r}, seats={self.booked_seats}/{self.capacity})"
        )

    def __str__(self) -> str:
        status_icon = {"active": "●", "cancelled": "✗", "completed": "✓"}.get(
            self.status, "?"
        )
        return (
            f"  [{self.e_id}] {status_icon} {self.name}\n"
            f"        Date     : {self.date}\n"
            f"        Location : {self.location}\n"
            f"        Category : {self.category.title()}\n"
            f"        Seats    : {self.booked_seats}/{self.capacity} booked"
            f"  ({self.available_seats()} left)\n"
            f"        Status   : {self.status.upper()}"
        )
