"""
Booking Model
=============
Represents a single booking linking a user to an event,
with quantity tracking and cancellation support.
"""

import uuid
from datetime import datetime


class Booking:
    """Booking data model with status management and serialization."""

    VALID_STATUSES = ("confirmed", "cancelled", "waitlisted")

    def __init__(
        self,
        user_email: str,
        event_id: str,
        qty: int = 1,
        b_id: str = None,
        status: str = "confirmed",
        timestamp: str = None,
        cancel_reason: str = "",
    ):
        self.b_id = b_id or "BK-" + str(uuid.uuid4())[:8].upper()
        self.user_email = user_email.lower().strip()
        self.event_id = event_id
        self.qty = qty
        self.status = status if status in self.VALID_STATUSES else "confirmed"
        self.timestamp = timestamp or datetime.now().isoformat()
        self.cancel_reason = cancel_reason

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------
    def cancel(self, reason: str = "User requested cancellation") -> None:
        """Mark this booking as cancelled."""
        self.status = "cancelled"
        self.cancel_reason = reason

    def confirm(self) -> None:
        """Mark a waitlisted booking as confirmed."""
        self.status = "confirmed"

    def is_active(self) -> bool:
        """Return True if the booking is confirmed (not cancelled)."""
        return self.status == "confirmed"

    def is_waitlisted(self) -> bool:
        """Return True if the booking is on the waitlist."""
        return self.status == "waitlisted"

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialize the booking to a dictionary for JSON storage."""
        return {
            "b_id": self.b_id,
            "user_email": self.user_email,
            "event_id": self.event_id,
            "qty": self.qty,
            "status": self.status,
            "timestamp": self.timestamp,
            "cancel_reason": self.cancel_reason,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Booking":
        """Deserialize a dictionary into a Booking instance."""
        return cls(
            user_email=data["user_email"],
            event_id=data["event_id"],
            qty=data.get("qty", 1),
            b_id=data.get("b_id"),
            status=data.get("status", "confirmed"),
            timestamp=data.get("timestamp"),
            cancel_reason=data.get("cancel_reason", ""),
        )

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        return (
            f"Booking(b_id={self.b_id!r}, user={self.user_email!r}, "
            f"event={self.event_id!r}, qty={self.qty}, status={self.status!r})"
        )

    def __str__(self) -> str:
        status_icon = {
            "confirmed": "✓",
            "cancelled": "✗",
            "waitlisted": "◌",
        }.get(self.status, "?")
        return (
            f"  [{self.b_id}] {status_icon} Event: {self.event_id}\n"
            f"        User      : {self.user_email}\n"
            f"        Qty       : {self.qty}\n"
            f"        Status    : {self.status.upper()}\n"
            f"        Booked at : {self.timestamp}"
        )
