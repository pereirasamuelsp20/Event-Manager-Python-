"""
User Model
==========
Represents a system user (admin or attendee) with hashed
password authentication and booking history tracking.
"""

import uuid
import hashlib


class User:
    """User data model with password hashing via hashlib."""

    VALID_ROLES = ("admin", "user")

    def __init__(
        self,
        name: str,
        email: str,
        password_hash: str = "",
        role: str = "user",
        u_id: str = None,
        bookings: list = None,
        preferences: dict = None,
    ):
        self.u_id = u_id or str(uuid.uuid4())[:8].upper()
        self.name = name
        self.email = email.lower().strip()
        self.password_hash = password_hash
        self.role = role if role in self.VALID_ROLES else "user"
        self.bookings = bookings or []          # list of booking IDs
        self.preferences = preferences or {}    # user preferences dict

    # ------------------------------------------------------------------
    # Password helpers (hashlib)
    # ------------------------------------------------------------------
    @staticmethod
    def hash_password(plain_text: str) -> str:
        """Hash a plain-text password with SHA-256."""
        return hashlib.sha256(plain_text.encode("utf-8")).hexdigest()

    def set_password(self, plain_text: str) -> None:
        """Set this user's password (stores hash only)."""
        self.password_hash = self.hash_password(plain_text)

    def verify_password(self, plain_text: str) -> bool:
        """Verify a plain-text password against the stored hash."""
        return self.password_hash == self.hash_password(plain_text)

    # ------------------------------------------------------------------
    # Booking helpers
    # ------------------------------------------------------------------
    def add_booking(self, booking_id: str) -> None:
        """Track a new booking ID on this user."""
        if booking_id not in self.bookings:
            self.bookings.append(booking_id)

    def remove_booking(self, booking_id: str) -> None:
        """Remove a booking ID from this user."""
        if booking_id in self.bookings:
            self.bookings.remove(booking_id)

    def get_bookings(self) -> list:
        """Return list of booking IDs for this user."""
        return list(self.bookings)

    # ------------------------------------------------------------------
    # Role check
    # ------------------------------------------------------------------
    def is_admin(self) -> bool:
        """Return True if this user has admin role."""
        return self.role == "admin"

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialize the user to a dictionary for JSON storage."""
        return {
            "u_id": self.u_id,
            "name": self.name,
            "email": self.email,
            "password_hash": self.password_hash,
            "role": self.role,
            "bookings": self.bookings,
            "preferences": self.preferences,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        """Deserialize a dictionary into a User instance."""
        return cls(
            name=data["name"],
            email=data["email"],
            password_hash=data.get("password_hash", ""),
            role=data.get("role", "user"),
            u_id=data.get("u_id"),
            bookings=data.get("bookings", []),
            preferences=data.get("preferences", {}),
        )

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        return (
            f"User(u_id={self.u_id!r}, name={self.name!r}, "
            f"email={self.email!r}, role={self.role!r})"
        )

    def __str__(self) -> str:
        return (
            f"  [{self.u_id}] {self.name}\n"
            f"        Email : {self.email}\n"
            f"        Role  : {self.role.upper()}\n"
            f"        Bookings : {len(self.bookings)}"
        )
