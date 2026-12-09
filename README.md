# EasiTaxi: A Taxi Booking System

## 1. Introduction

EasiTaxi is a taxi booking system written in Python. It supports three types of user (customer, driver and administrator) and provides both a command line interface (CLI) and a graphical user interface (GUI). Both interfaces use the same SQLite database.

## 2. Functionality

| User | Functions |
|---|---|
| Customer | Register, log in, create bookings, view upcoming bookings and booking history, cancel bookings |
| Driver | View assigned bookings, mark bookings as completed, view booking history (GUI only) |
| Administrator | Assign available drivers to pending bookings |

## 3. System Design

| File | Responsibility |
|---|---|
| `models.py` | Domain classes, booking statuses and CLI dashboards |
| `database.py` | Database access through the `DatabaseManager` class |
| `cli.py` | Command line entry point, login and registration |
| `gui.py` | Tkinter graphical interface |
| `schema.sql` | Database schema |

`Customer`, `Driver` and `Administrator` inherit from the abstract class `User`, and each implements its own `view_dashboard` method for the CLI. `Booking` is an immutable data class representing a booking retrieved from the database.

## 4. Business Rules

- A new booking must be scheduled for a future date and time.
- A driver is unavailable if they have an assigned booking starting less than two hours before or after the requested time.
- Only pending bookings may be assigned to a driver.
- A booking cannot be marked as completed before its scheduled start.
- Email addresses and telephone numbers must not already be registered.

## 5. Data Validation and Security

Passwords are stored as salted bcrypt hashes. SQL statements that receive user input use parameter placeholders to prevent SQL injection. Email addresses are checked for valid format. Telephone numbers are checked for plausibility, with Trinidad and Tobago as the default region, and stored in E.164 format.

## 6. Installation and Execution

Python 3.11 or later is required. Install the dependencies:

```
python -m pip install bcrypt pillow email-validator phonenumbers tabulate pwinput
```

Run either interface from the project folder:

```
python gui.py
python cli.py
```

The files `schema.sql` and `EasiTaxi_logo.png` must be in the project folder. The database file, `easitaxi.db`, is created automatically.

Dates are entered as `DD/MM/YYYY` and times as `HH:MM AM/PM`.

## 7. Test Accounts

| Role | Email | Password |
|---|---|---|
| Driver | driver1@gmail.com | password |
| Administrator | admin1@gmail.com | password |

Customer accounts can be created through the registration screen.

## 8. Limitations and Future Work

- Driver and administrator accounts cannot be created through either interface.
- Assigned bookings cannot be reassigned to another driver.
- Driver booking history is not available in the CLI.
- Some validation logic is repeated between the two interfaces.
- The project does not include automated tests.
