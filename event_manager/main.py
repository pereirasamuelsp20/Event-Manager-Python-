"""
Delta Olympiad Event Management System
=======================================
Entry point: initializes services, sets up logging,
starts the background scheduler, and launches the CLI.

Usage:
    python -m event_manager.main
    python main.py
"""

import logging
import sys
import os

# Ensure the parent directory is on the path so imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from event_manager.utils.config import Config
from event_manager.utils.helpers import Helpers
from event_manager.storage.file_handler import FileHandler
from event_manager.services.alert_service import AlertService
from event_manager.services.event_service import EventService
from event_manager.services.booking_service import BookingService
from event_manager.cli.admin_menu import AdminMenu
from event_manager.cli.user_menu import UserMenu


# ======================================================================
# Logging setup
# ======================================================================
def setup_logging() -> None:
    """Configure logging to file and console."""
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.FileHandler(Config.LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    # Reduce noise from external libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)


# ======================================================================
# Application class
# ======================================================================
class Application:
    """Main application controller."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Initialize storage
        self.file_handler = FileHandler(Config.DATA_DIR)

        # Initialize services
        self.alert_service = AlertService()
        self.event_service = EventService(self.file_handler)
        self.booking_service = BookingService(
            self.file_handler, self.event_service, self.alert_service
        )

        # Initialize CLI menus
        self.user_menu = UserMenu(
            self.file_handler, self.event_service, self.booking_service
        )
        self.admin_menu = AdminMenu(
            self.event_service, self.booking_service, self.alert_service
        )

        # Ensure default admin exists
        self.user_menu.ensure_admin_exists()

    def start(self) -> None:
        """Start the application."""
        self.logger.info("Application starting...")

        # Start background scheduler for reminders
        if Config.smtp_configured():
            self.alert_service.start_scheduler(
                self.event_service, self.booking_service
            )
            self.logger.info("Email alerts enabled — scheduler running.")
        else:
            self.logger.info(
                "SMTP not configured — email alerts disabled. "
                "Set SMTP_EMAIL and SMTP_PASSWORD in .env to enable."
            )

        # Launch main menu
        self._main_menu()

    def _main_menu(self) -> None:
        """Main application menu loop."""
        while True:
            Helpers.clear_screen()
            self._print_banner()

            Helpers.print_menu([
                "User Portal   (Browse & Book Events)",
                "Admin Panel   (Manage Events & Analytics)",
                "Exit",
            ], title="Main Menu")

            choice = Helpers.get_input("Select option")

            if choice == "1":
                self._user_flow()
            elif choice == "2":
                self._admin_flow()
            elif choice == "3":
                self._exit()
                break
            else:
                Helpers.print_error("Invalid option. Please try again.")
                input("\n  Press Enter to continue...")

    def _user_flow(self) -> None:
        """Handle the user authentication and menu flow."""
        if self.user_menu.auth_menu():
            self.user_menu.show()

    def _admin_flow(self) -> None:
        """Handle admin authentication and menu flow."""
        if self.user_menu.authenticate_admin():
            self.admin_menu.show()

    def _exit(self) -> None:
        """Clean shutdown."""
        self.alert_service.stop_scheduler()
        print()
        Helpers.print_header("Goodbye!")
        print("    Thank you for using Delta Olympiad Event Manager.")
        print("    All data has been saved.\n")
        self.logger.info("Application shutdown.")

    @staticmethod
    def _print_banner() -> None:
        """Print the application banner."""
        banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║       DELTA OLYMPIAD EVENT MANAGEMENT SYSTEM             ║
    ║       ──────────────────────────────────────             ║
    ║       Create • Manage • Book • Track Events              ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
        """
        print(banner)


# ======================================================================
# Entry point
# ======================================================================
def main():
    """Entry point for the application."""
    setup_logging()
    try:
        app = Application()
        app.start()
    except KeyboardInterrupt:
        print("\n\n  Application interrupted. Goodbye!")
        sys.exit(0)
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        print(f"\n  Fatal error: {e}")
        print("  Check errors.log for details.")
        sys.exit(1)


if __name__ == "__main__":
    main()
