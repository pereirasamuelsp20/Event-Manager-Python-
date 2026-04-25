# Delta Olympiad Event Management System

A terminal-based Python event management system where admins can create, manage, and monitor events while the system automatically sends email alerts to attendees for booking confirmations, event reminders, cancellations, and event updates.

---

## Features

### Event & Booking Engine
- **Create, edit, delete** events with time-slot selection
- **Booking with seat management** — automatically adjusts available tickets
- **Cancel bookings** with auto-refund codes
- **Smart search & filter** by name, date, location, category
- **Waitlist system** — auto-assigns seats when they become available

### Email Alert System
- **Booking confirmation** email sent immediately on booking
- **24-hour reminder** emails via background scheduler thread
- **Low stock warning** sent to admin when < 5 seats remain
- **Cancellation notice** sent to all attendees if event is cancelled
- **Graceful degradation** — system works fully without SMTP configured

### Admin Dashboard
- Overview: total events, bookings, revenue dashboard
- Analytics: most popular events, booking trend by date, category breakdown
- Export reports to **CSV** and **TXT** using the `csv` module
- Search events by name, date, or location

### User System
- **Register/Login** with hashed passwords using `hashlib`
- User profile page with preferences
- View personal booking history
- Waitlist system: auto-assign once seats are available

---

## Package Structure

```
event_manager/
├── models/           ← Core data classes
│   ├── event.py         Event with capacity management
│   ├── user.py          User with password hashing
│   └── booking.py       Booking with status tracking
├── services/         ← Business logic
│   ├── event_service.py    CRUD + search + analytics
│   ├── booking_service.py  Book + cancel + waitlist
│   └── alert_service.py    Email + background scheduler
├── storage/          ← Data layer (JSON)
│   ├── file_handler.py     Safe JSON read/write
│   └── validators.py       Input validation
├── cli/              ← Terminal interfaces
│   ├── admin_menu.py       Admin dashboard & CRUD
│   └── user_menu.py        User portal & bookings
├── reports/          ← Export functionality
│   └── export.py           CSV & TXT reports
├── utils/            ← Utilities
│   ├── config.py           Central configuration
│   ├── helpers.py          Display & formatting
│   └── exceptions.py       Custom exceptions
├── data/             ← Auto-generated JSON storage
├── main.py           ← Entry point
└── .env.example      ← SMTP config template
```

---

## Setup & Installation

### 1. Prerequisites
- Python 3.10+ (uses `X | None` type hints)

### 2. Install optional dependency
```bash
pip install python-dotenv
```
> **Note:** `python-dotenv` is optional. Without it, set environment variables directly.

### 3. Configure email alerts (optional)
```bash
cp event_manager/.env.example event_manager/.env
```
Edit `.env` and fill in your Gmail App Password credentials.
See: [Google App Passwords](https://support.google.com/accounts/answer/185833)

### 4. Run the application
```bash
python event_manager/main.py
```
Or as a module:
```bash
python -m event_manager.main
```

---

## Default Admin Credentials

| Field    | Value                    |
|----------|--------------------------|
| Email    | admin@deltaolympiad.com  |
| Password | admin123                 |

> Change these after first login via the admin panel.

---

## Python Libraries Used

| Library | Purpose |
|---------|---------|
| `smtplib` + `email.mime` | HTML-formatted emails via Gmail SMTP |
| `threading` + `time` | Background reminder scheduler |
| `json` | Data persistence |
| `csv` | Report exports |
| `hashlib` | Password hashing (SHA-256) |
| `logging` | Error logging to `errors.log` |
| `uuid` | Unique ID generation |
| `datetime` | Date/time handling |
| `os` | File system operations |
| `re` | Email validation |
| `python-dotenv` | Environment variable loading (optional) |

---

## Error Handling

- All file I/O wrapped in `try/except` — handles `FileNotFoundError` / `JSONDecodeError`
- SMTP errors caught gracefully — alert failures never crash the booking flow
- Input validation: dates, email format, integer seats, non-empty fields
- `logging` writes errors to `errors.log` with timestamps
- Custom exceptions:
  - `EventNotFoundError`
  - `BookingConflictError`
  - `BookingLimitReachedError`
  - `AuthenticationError`
  - `InsufficientSeatsError`
  - `UserNotFoundError`

---

## OOP Classes

### `Event`
Attributes: `e_id`, `name`, `date`, `location`, `capacity`, `booked_seats`, `category`, `status`
Methods: `is_available()`, `to_dict()`, `from_dict()`, `check_capacity()`, `update_event()`, `book_seats()`, `release_seats()`

### `Booking`
Attributes: `b_id`, `user_email`, `event_id`, `timestamp`, `status`, `qty`
Methods: `cancel()`, `confirm()`, `to_dict()`, `from_dict()`

### `User`
Attributes: `u_id`, `name`, `email`, `password_hash`, `role`, `bookings`
Methods: `verify_password()`, `set_password()`, `to_dict()`, `from_dict()`, `get_bookings()`

### `AlertService`
Methods: `send_confirmation()`, `send_reminder()`, `send_cancellation()`, `check_low_stock()`, `start_scheduler()`

---

## License

Built for the Delta Olympiad competition.
