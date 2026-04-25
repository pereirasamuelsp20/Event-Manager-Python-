"""
Alert Service
=============
Email alerts via Gmail SMTP with graceful degradation.
Background thread scheduler for 24-hour reminders.
"""

import os
import smtplib
import logging
import threading
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from ..utils.config import Config

logger = logging.getLogger(__name__)


class AlertService:
    """Handles email notifications with graceful fallback when SMTP is not configured."""

    def __init__(self):
        self._scheduler_running = False
        self._scheduler_thread = None

    # ------------------------------------------------------------------
    # SMTP check
    # ------------------------------------------------------------------
    def _can_send(self) -> bool:
        """Return True if SMTP credentials are configured."""
        if not Config.smtp_configured():
            logger.warning("Alert skipped: SMTP credentials not configured.")
            return False
        return True

    def _send_email(self, to_email: str, subject: str, html_body: str) -> bool:
        """Send an HTML email via SMTP. Returns True on success."""
        if not self._can_send():
            return False
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = Config.SMTP_EMAIL
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.attach(MIMEText(html_body, "html"))

            with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(Config.SMTP_EMAIL, Config.SMTP_PASSWORD)
                server.sendmail(Config.SMTP_EMAIL, to_email, msg.as_string())

            logger.info(f"Email sent to {to_email}: {subject}")
            return True
        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP auth error: {e}")
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error sending to {to_email}: {e}")
        except ConnectionError as e:
            logger.error(f"Connection error sending email: {e}")
        except Exception as e:
            logger.error(f"Unexpected email error: {e}")
        return False

    # ------------------------------------------------------------------
    # Alert methods
    # ------------------------------------------------------------------
    def send_confirmation(self, user_email: str, event, booking) -> bool:
        """Send booking confirmation email."""
        subject = f"Booking Confirmed — {event.name}"
        html = f"""
        <html><body style="font-family:Arial,sans-serif;padding:20px;">
        <h2 style="color:#2d6a4f;">Booking Confirmed!</h2>
        <p>Your booking for <strong>{event.name}</strong> has been confirmed.</p>
        <table style="border-collapse:collapse;margin:15px 0;">
            <tr><td style="padding:5px 15px;font-weight:bold;">Booking ID</td>
                <td style="padding:5px 15px;">{booking.b_id}</td></tr>
            <tr><td style="padding:5px 15px;font-weight:bold;">Event</td>
                <td style="padding:5px 15px;">{event.name}</td></tr>
            <tr><td style="padding:5px 15px;font-weight:bold;">Date</td>
                <td style="padding:5px 15px;">{event.date}</td></tr>
            <tr><td style="padding:5px 15px;font-weight:bold;">Location</td>
                <td style="padding:5px 15px;">{event.location}</td></tr>
            <tr><td style="padding:5px 15px;font-weight:bold;">Seats</td>
                <td style="padding:5px 15px;">{booking.qty}</td></tr>
        </table>
        <p style="color:#666;">Thank you for booking with Delta Olympiad Event Manager!</p>
        </body></html>
        """
        return self._send_email(user_email, subject, html)

    def send_cancellation(self, user_email: str, event, booking) -> bool:
        """Send booking cancellation notice."""
        subject = f"Booking Cancelled — {event.name}"
        html = f"""
        <html><body style="font-family:Arial,sans-serif;padding:20px;">
        <h2 style="color:#d32f2f;">Booking Cancelled</h2>
        <p>Your booking <strong>{booking.b_id}</strong> for
        <strong>{event.name}</strong> has been cancelled.</p>
        <p><strong>Reason:</strong> {booking.cancel_reason}</p>
        <p style="color:#666;">If this was a mistake, please rebook through the system.</p>
        </body></html>
        """
        return self._send_email(user_email, subject, html)

    def send_reminder(self, user_email: str, event) -> bool:
        """Send 24-hour event reminder email."""
        subject = f"Reminder: {event.name} is tomorrow!"
        html = f"""
        <html><body style="font-family:Arial,sans-serif;padding:20px;">
        <h2 style="color:#1565c0;">Event Reminder</h2>
        <p>This is a reminder that <strong>{event.name}</strong>
        is happening soon!</p>
        <table style="border-collapse:collapse;margin:15px 0;">
            <tr><td style="padding:5px 15px;font-weight:bold;">Date</td>
                <td style="padding:5px 15px;">{event.date}</td></tr>
            <tr><td style="padding:5px 15px;font-weight:bold;">Location</td>
                <td style="padding:5px 15px;">{event.location}</td></tr>
        </table>
        <p style="color:#666;">See you there!</p>
        </body></html>
        """
        return self._send_email(user_email, subject, html)

    def send_event_cancelled(self, user_email: str, event) -> bool:
        """Notify attendee that the entire event has been cancelled."""
        subject = f"Event Cancelled — {event.name}"
        html = f"""
        <html><body style="font-family:Arial,sans-serif;padding:20px;">
        <h2 style="color:#d32f2f;">Event Cancelled</h2>
        <p>We regret to inform you that <strong>{event.name}</strong>
        scheduled for {event.date} has been cancelled.</p>
        <p>Your booking has been automatically cancelled.</p>
        <p style="color:#666;">We apologize for the inconvenience.</p>
        </body></html>
        """
        return self._send_email(user_email, subject, html)

    def check_low_stock(self, event) -> bool:
        """Send low-stock warning to admin when seats < threshold."""
        if event.available_seats() >= Config.LOW_STOCK_THRESHOLD:
            return False
        subject = f"Low Stock Alert: {event.name}"
        html = f"""
        <html><body style="font-family:Arial,sans-serif;padding:20px;">
        <h2 style="color:#ff8f00;">Low Seat Availability</h2>
        <p>Event <strong>{event.name}</strong> has only
        <strong>{event.available_seats()}</strong> seat(s) remaining.</p>
        <p>Threshold: {Config.LOW_STOCK_THRESHOLD} seats</p>
        </body></html>
        """
        admin_email = Config.DEFAULT_ADMIN_EMAIL
        return self._send_email(admin_email, subject, html)

    # ------------------------------------------------------------------
    # Background scheduler
    # ------------------------------------------------------------------
    def start_scheduler(self, event_service, booking_service) -> None:
        """Start background thread that checks for upcoming reminders."""
        if self._scheduler_running:
            return
        self._scheduler_running = True
        self._scheduler_thread = threading.Thread(
            target=self._scheduler_loop,
            args=(event_service, booking_service),
            daemon=True,
        )
        self._scheduler_thread.start()
        logger.info("Reminder scheduler started.")

    def stop_scheduler(self) -> None:
        """Stop the background scheduler."""
        self._scheduler_running = False
        logger.info("Reminder scheduler stopped.")

    def _scheduler_loop(self, event_service, booking_service) -> None:
        """Background loop: check for events within 24h and send reminders."""
        reminded = set()  # track (event_id, email) already reminded
        while self._scheduler_running:
            try:
                upcoming = event_service.upcoming_events(
                    Config.REMINDER_HOURS_BEFORE
                )
                for event in upcoming:
                    bookings = booking_service.get_event_bookings(
                        event.e_id, active_only=True
                    )
                    for b in bookings:
                        key = (event.e_id, b.user_email)
                        if key not in reminded:
                            self.send_reminder(b.user_email, event)
                            reminded.add(key)
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
            time.sleep(Config.SCHEDULER_INTERVAL_SECONDS)
