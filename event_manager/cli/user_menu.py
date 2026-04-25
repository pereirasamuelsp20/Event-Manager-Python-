"""
User Menu
=========
Terminal interface for regular users: registration, login,
event browsing, booking, cancellation, and profile management.
"""

import logging
from ..utils.helpers import Helpers
from ..storage.validators import Validators
from ..models.user import User
from ..storage.file_handler import FileHandler
from ..utils.config import Config
from ..utils.exceptions import (
    AuthenticationError,
    BookingConflictError,
    BookingLimitReachedError,
    EventNotFoundError,
    InsufficientSeatsError,
)

logger = logging.getLogger(__name__)


class UserMenu:
    """User CLI for registration, login, browsing, and booking."""

    def __init__(self, file_handler: FileHandler, event_service, booking_service):
        self.file_handler = file_handler
        self.event_service = event_service
        self.booking_service = booking_service
        self.users: list[User] = []
        self.current_user: User | None = None
        self._load_users()

    # ------------------------------------------------------------------
    # User persistence
    # ------------------------------------------------------------------
    def _load_users(self) -> None:
        """Load users from JSON."""
        data = self.file_handler.load(Config.USERS_FILE)
        self.users = [User.from_dict(d) for d in data]
        logger.info(f"Loaded {len(self.users)} users.")

    def _save_users(self) -> None:
        """Save users to JSON."""
        data = [u.to_dict() for u in self.users]
        self.file_handler.save(Config.USERS_FILE, data)

    def _find_user_by_email(self, email: str) -> User | None:
        """Find a user by email address."""
        email = email.lower().strip()
        for u in self.users:
            if u.email == email:
                return u
        return None

    # ------------------------------------------------------------------
    # Auth flow
    # ------------------------------------------------------------------
    def auth_menu(self) -> bool:
        """Show login/register menu. Returns True if user is authenticated."""
        while True:
            Helpers.print_menu([
                "Login",
                "Register",
                "Back to Main Menu",
            ], title="User Authentication")

            choice = Helpers.get_input("Select option")
            if choice == "1":
                if self._login():
                    return True
            elif choice == "2":
                if self._register():
                    return True
            elif choice == "3":
                return False
            else:
                Helpers.print_error("Invalid option.")

    def _login(self) -> bool:
        """User login flow."""
        Helpers.print_header("Login")
        email = Helpers.get_input("Email")
        password = Helpers.get_input("Password")

        if not Validators.validate_email(email):
            Helpers.print_error("Invalid email format.")
            return False

        user = self._find_user_by_email(email)
        if not user:
            Helpers.print_error("No account found with that email.")
            return False

        if not user.verify_password(password):
            Helpers.print_error("Invalid password.")
            logger.warning(f"Failed login attempt: {email}")
            return False

        self.current_user = user
        Helpers.print_success(f"Welcome back, {user.name}!")
        return True

    def _register(self) -> bool:
        """User registration flow."""
        Helpers.print_header("Register")

        name = Helpers.get_input("Full name")
        if not Validators.validate_non_empty(name):
            Helpers.print_error("Name cannot be empty.")
            return False

        email = Helpers.get_input("Email")
        if not Validators.validate_email(email):
            Helpers.print_error("Invalid email format.")
            return False

        if self._find_user_by_email(email):
            Helpers.print_error("An account with that email already exists.")
            return False

        password = Helpers.get_input("Password")
        if not password or len(password) < 4:
            Helpers.print_error("Password must be at least 4 characters.")
            return False

        confirm_pw = Helpers.get_input("Confirm password")
        if password != confirm_pw:
            Helpers.print_error("Passwords do not match.")
            return False

        user = User(
            name=Validators.sanitize_string(name),
            email=email,
            role="user",
        )
        user.set_password(password)
        self.users.append(user)
        self._save_users()

        self.current_user = user
        Helpers.print_success(f"Account created! Welcome, {user.name}.")
        logger.info(f"New user registered: {user.email}")
        return True

    def logout(self) -> None:
        """Log out the current user."""
        if self.current_user:
            Helpers.print_info(f"Logged out: {self.current_user.name}")
            self.current_user = None

    # ------------------------------------------------------------------
    # Main user menu
    # ------------------------------------------------------------------
    def show(self) -> None:
        """Display the user menu loop (must be logged in)."""
        if not self.current_user:
            Helpers.print_error("You must be logged in.")
            return

        while True:
            Helpers.print_menu([
                "Browse Events",
                "Book an Event",
                "Cancel a Booking",
                "My Bookings",
                "My Profile",
                "Search Events",
                "Logout",
            ], title=f"Welcome, {self.current_user.name}")

            choice = Helpers.get_input("Select option")
            if choice == "1":
                self._browse_events()
            elif choice == "2":
                self._book_event()
            elif choice == "3":
                self._cancel_booking()
            elif choice == "4":
                self._my_bookings()
            elif choice == "5":
                self._my_profile()
            elif choice == "6":
                self._search_events()
            elif choice == "7":
                self.logout()
                break
            else:
                Helpers.print_error("Invalid option.")

    # ------------------------------------------------------------------
    # Browse / Search
    # ------------------------------------------------------------------
    def _browse_events(self) -> None:
        """Show available events."""
        Helpers.print_header("Available Events")
        events = self.event_service.get_available_events()
        if not events:
            Helpers.print_info("No events available right now.")
        else:
            for event in events:
                print(event)
                print()
        input("\n  Press Enter to continue...")

    def _search_events(self) -> None:
        """Search events by keyword."""
        Helpers.print_header("Search Events")
        query = Helpers.get_input("Search (name, location, or category)")
        if not query:
            Helpers.print_error("Please enter a search term.")
            return

        results = self.event_service.search_events(query)
        if results:
            Helpers.print_success(f"Found {len(results)} result(s):")
            for e in results:
                print(e)
                print()
        else:
            Helpers.print_info("No events matched your search.")
        input("\n  Press Enter to continue...")

    # ------------------------------------------------------------------
    # Booking
    # ------------------------------------------------------------------
    def _book_event(self) -> None:
        """Interactive booking flow."""
        Helpers.print_header("Book an Event")

        # Show available events
        events = self.event_service.get_available_events()
        if not events:
            Helpers.print_info("No events available for booking.")
            return

        headers = ["ID", "Event", "Date", "Location", "Available"]
        rows = [
            [e.e_id, e.name[:25], e.date, e.location[:20], e.available_seats()]
            for e in events
        ]
        Helpers.print_table(headers, rows)

        e_id = Helpers.get_input("\nEvent ID to book")
        qty = Helpers.get_input("Number of seats", "1")

        if not Validators.validate_positive_int(qty):
            Helpers.print_error("Quantity must be a positive integer.")
            return

        qty = int(qty)
        try:
            event = self.event_service.get_event(e_id)
            print(f"\n  Event    : {event.name}")
            print(f"  Date     : {event.date}")
            print(f"  Location : {event.location}")
            print(f"  Seats    : {qty}")

            if not event.check_capacity(qty):
                avail = event.available_seats()
                if avail == 0:
                    Helpers.print_warning("No seats available.")
                else:
                    Helpers.print_warning(
                        f"Only {avail} seat(s) available."
                    )
                if Helpers.confirm("Join the waitlist instead?"):
                    booking = self.booking_service.book_event(
                        self.current_user.email, e_id, qty
                    )
                    self.current_user.add_booking(booking.b_id)
                    self._save_users()
                    Helpers.print_info(
                        f"Added to waitlist: {booking.b_id}\n"
                        "    You'll be notified when seats become available."
                    )
                return

            if Helpers.confirm("Confirm booking?"):
                booking = self.booking_service.book_event(
                    self.current_user.email, e_id, qty
                )
                self.current_user.add_booking(booking.b_id)
                self._save_users()
                if booking.is_active():
                    Helpers.print_success(
                        f"Booking confirmed!\n"
                        f"    Booking ID : {booking.b_id}\n"
                        f"    Event      : {event.name}\n"
                        f"    Seats      : {qty}"
                    )
                else:
                    Helpers.print_info(
                        f"Added to waitlist: {booking.b_id}"
                    )

        except BookingConflictError as e:
            Helpers.print_error(str(e))
        except BookingLimitReachedError as e:
            Helpers.print_error(str(e))
        except EventNotFoundError as e:
            Helpers.print_error(str(e))
        except Exception as e:
            Helpers.print_error(f"Booking failed: {e}")
            logger.error(f"Booking error: {e}")

    def _cancel_booking(self) -> None:
        """Cancel one of the user's bookings."""
        Helpers.print_header("Cancel a Booking")
        bookings = self.booking_service.get_user_bookings(
            self.current_user.email, active_only=True
        )
        if not bookings:
            Helpers.print_info("You have no active bookings to cancel.")
            return

        headers = ["Booking ID", "Event", "Qty", "Status"]
        rows = [
            [b.b_id, b.event_id, b.qty, b.status]
            for b in bookings
        ]
        Helpers.print_table(headers, rows)

        b_id = Helpers.get_input("\nBooking ID to cancel")
        reason = Helpers.get_input("Reason (optional)", "User requested cancellation")

        if Helpers.confirm("Are you sure you want to cancel this booking?"):
            try:
                booking = self.booking_service.cancel_booking(b_id, reason)
                self.current_user.remove_booking(b_id)
                self._save_users()
                Helpers.print_success(f"Booking {booking.b_id} has been cancelled.")
            except Exception as e:
                Helpers.print_error(str(e))

    # ------------------------------------------------------------------
    # My Bookings / Profile
    # ------------------------------------------------------------------
    def _my_bookings(self) -> None:
        """View current user's booking history."""
        Helpers.print_header("My Bookings")
        bookings = self.booking_service.get_user_bookings(self.current_user.email)
        if not bookings:
            Helpers.print_info("You have no bookings yet.")
        else:
            for b in bookings:
                # Try to get event name
                try:
                    event = self.event_service.get_event(b.event_id)
                    event_name = event.name
                except EventNotFoundError:
                    event_name = b.event_id
                print(f"\n  [{b.b_id}] {event_name}")
                print(f"        Qty       : {b.qty}")
                print(f"        Status    : {b.status.upper()}")
                print(f"        Booked at : {Helpers.format_date(b.timestamp)}")
            print(f"\n    Total: {len(bookings)} booking(s)")
        input("\n  Press Enter to continue...")

    def _my_profile(self) -> None:
        """View and update user profile."""
        Helpers.print_header("My Profile")
        user = self.current_user
        print(user)

        if Helpers.confirm("\nUpdate your profile?"):
            Helpers.print_subheader("Update Profile")
            print("  Leave blank to keep current value.\n")

            new_name = Helpers.get_input("Name", user.name)
            new_pw = Helpers.get_input("New password (blank to keep)", "")

            changed = False
            if new_name != user.name:
                user.name = Validators.sanitize_string(new_name)
                changed = True

            if new_pw:
                if len(new_pw) < 4:
                    Helpers.print_error("Password must be at least 4 characters.")
                else:
                    confirm_pw = Helpers.get_input("Confirm new password")
                    if new_pw == confirm_pw:
                        user.set_password(new_pw)
                        changed = True
                        Helpers.print_success("Password updated.")
                    else:
                        Helpers.print_error("Passwords do not match.")

            if changed:
                self._save_users()
                Helpers.print_success("Profile updated.")
            else:
                Helpers.print_info("No changes made.")

        input("\n  Press Enter to continue...")

    # ------------------------------------------------------------------
    # Admin user management (for creating default admin)
    # ------------------------------------------------------------------
    def ensure_admin_exists(self) -> None:
        """Create the default admin user if none exists."""
        admins = [u for u in self.users if u.is_admin()]
        if not admins:
            admin = User(
                name=Config.DEFAULT_ADMIN_NAME,
                email=Config.DEFAULT_ADMIN_EMAIL,
                role="admin",
            )
            admin.set_password(Config.DEFAULT_ADMIN_PASSWORD)
            self.users.append(admin)
            self._save_users()
            logger.info("Default admin user created.")

    def authenticate_admin(self) -> bool:
        """Authenticate admin credentials."""
        Helpers.print_header("Admin Login")
        email = Helpers.get_input("Admin email")
        password = Helpers.get_input("Admin password")

        user = self._find_user_by_email(email)
        if user and user.is_admin() and user.verify_password(password):
            self.current_user = user
            Helpers.print_success(f"Welcome, Admin {user.name}!")
            return True
        else:
            Helpers.print_error("Invalid admin credentials.")
            logger.warning(f"Failed admin login: {email}")
            return False
