import sqlite3
import bcrypt
from pathlib import Path
from datetime import datetime, timedelta
from models import Customer, Driver, Administrator, BookingStatus

BOOKING_TIME_BLOCK = timedelta(hours = 2) # How long a booking occupies a driver.
ROLE_CLASSES = {
    "Customer" : Customer,
    "Driver": Driver,
    "Administrator" : Administrator
}

_CUSTOMER_BOOKING_SELECT = """
    SELECT 
        b.booking_id, 
        b.pick_up, 
        b.drop_off, 
        b.start_datetime, 
        b.status, 
        COALESCE (d.first_name || ' ' || d.last_name, 'Unassigned') AS driver_name,
        COALESCE (d.phone, 'Unassigned') as driver_phone
    FROM booking b
    LEFT JOIN user d ON d.user_id = b.driver_id
    WHERE b.customer_id = ?
"""

_DRIVER_BOOKING_SELECT = """
    SELECT 
        b.booking_id, 
        b.pick_up, 
        b.drop_off, 
        b.start_datetime, 
        b.status, 
        c.first_name || ' ' || c.last_name AS customer_name,
        COALESCE (c.phone, 'Unassigned') as customer_phone
    FROM booking b
    JOIN user c ON c.user_id = b.customer_id
    WHERE b.driver_id = ?
"""

_ADMIN_BOOKING_SELECT = """
    SELECT 
        b.booking_id, 
        b.pick_up, 
        b.drop_off, 
        b.start_datetime, 
        b.status, 
        COALESCE (d.first_name || ' ' || d.last_name, 'Unassigned') AS driver_name

    FROM booking b
    LEFT JOIN user d ON d.user_id = b.driver_id
    WHERE b.status = ?
    ORDER BY b.start_datetime ASC
"""

class DuplicateAccountError(Exception):
    """Email or phone is already registered."""

class BookingError(Exception):
    """Booking cannot be registered."""

class DatabaseManager:
    def __init__(self, db_name="taxi_booking.db"):
        self._connection = sqlite3.connect(db_name)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")

        schema = Path(__file__).with_name("schema.sql")
        self._connection.executescript(schema.read_text("utf-8"))

    def authenticate(self, email, password):
        row = self._connection.execute("SELECT * FROM user WHERE email = ?", (email,)).fetchone()
        if row is None:
            return None

        if not bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
            return None

        return self._build_user(row)
        


    def _build_user(self, row):
        cls = ROLE_CLASSES[row["role"]]
        common = (row["user_id"], row["first_name"], row["last_name"], row["email"], row["password_hash"], row["phone"])

        if cls == Customer:
            return cls(*common, row["address"], self)
        return cls(*common, self)
        


    # Checks whether the specified email address is already registered in the database.
    def email_exists(self, email):
        row = self._connection.execute(
            "SELECT 1 FROM user WHERE email = ?", (email,)
        ).fetchone()
        return row is not None


        
    # Register a new customer in the database.
    def register_customer(self, first_name, last_name, email, password, phone, address):
        password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        
        sql = ("INSERT INTO user (first_name, last_name, email, password_hash, phone, address, role) VALUES (?, ?, ?, ?, ?, ?, 'Customer') RETURNING *")

        try:
            with self._connection:
                row = self._connection.execute(sql, (first_name, last_name, email, password_hash, phone, address)).fetchone()

        except sqlite3.IntegrityError as error:
            raise DuplicateAccountError("That email or phone number is already registered") from error

        return self._build_user(row)



    def create_booking(self, pick_up, drop_off, start_datetime, customer_id):
                
        sql = ("INSERT INTO booking (pick_up, drop_off, start_datetime, customer_id) VALUES (?, ?, ?, ?)")

        try:
            with self._connection:
                self._connection.execute(sql, (pick_up, drop_off, start_datetime, customer_id))

        except sqlite3.IntegrityError as error:
            raise BookingError("There was a problem creating this booking.") from error
        ...

    def get_upcoming_bookings(self, customer_id):
        #now = datetime.now().isoformat(sep=" ", timespec="minutes")
        return self._connection.execute(
            _CUSTOMER_BOOKING_SELECT + """
            AND b.status != ?
            ORDER BY b.start_datetime ASC
            """, (customer_id, BookingStatus.CANCELLED)).fetchall()
    """
    _BOOKING_SELECT + 
    AND b.start_datetime >= ? AND b.status != 'Cancelled'
    ORDER BY b.start_datetime ASC
    , (customer_id, now)).fetchall()
    """

    def get_customer_booking_history(self, customer_id):
        now = datetime.now().isoformat(sep=" ", timespec="minutes")
        return self._connection.execute(
            _CUSTOMER_BOOKING_SELECT + """
            AND (b.start_datetime < ? OR b.status = ?)
            ORDER BY b.start_datetime ASC
            """,(customer_id, now, BookingStatus.CANCELLED)).fetchall()


    def cancel_booking(self, booking_id, customer_id):
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE booking
                SET status = ?
                WHERE booking_id = ?
                AND customer_id = ?
                AND status != ?
                """, (BookingStatus.CANCELLED, booking_id, customer_id, BookingStatus.CANCELLED),
        )
        return cursor.rowcount == 1
        ...


    def get_all_upcoming_bookings(self):
        #now = datetime.now().isoformat(sep=" ", timespec="minutes")
        return self._connection.execute(
            _ADMIN_BOOKING_SELECT, (BookingStatus.PENDING_DRIVER_ASSIGNMENT,)).fetchall()
    """
    _CUSTOMER_BOOKING_SELECT + 
    AND b.start_datetime >= ? AND b.status != 'Cancelled'
    ORDER BY b.start_datetime ASC
    , (customer_id, now)).fetchall()
    """

    def get_available_drivers(self, start_datetime):

        window_start = (start_datetime - BOOKING_TIME_BLOCK).isoformat(sep = " ", timespec = "minutes")
        window_end = (start_datetime + BOOKING_TIME_BLOCK).isoformat(sep = " ", timespec = "minutes")

        return self._connection.execute(
            """
            SELECT u.user_id, u.first_name || ' ' || u.last_name AS name, u.phone
            FROM user u
            WHERE u.role = 'Driver'
            AND NOT EXISTS (
                SELECT 1 FROM booking b
                WHERE b.driver_id = u.user_id
                AND b.status = ?
                AND b.start_datetime > ?
                AND b.start_datetime < ?)   
            
            """, (BookingStatus.DRIVER_ASSIGNED, window_start, window_end)).fetchall()

    def assign_driver(self, driver_id, booking_id):
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE booking
                SET driver_id = ?, STATUS = ?
                WHERE booking_id = ? and STATUS = ?
                """,(driver_id, BookingStatus.DRIVER_ASSIGNED, booking_id, BookingStatus.PENDING_DRIVER_ASSIGNMENT))
        return cursor.rowcount == 1

    def view_assigned_bookings(self, driver_id):
        return self._connection.execute(
            _DRIVER_BOOKING_SELECT + """
            AND b.status != ? OR b.status != ?
            ORDER BY b.start_datetime ASC
            """, (driver_id, BookingStatus.CANCELLED, BookingStatus.COMPLETED)).fetchall()

    def complete_booking(self, booking_id, driver_id):
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE booking
                SET status = ?
                WHERE booking_id = ?
                AND driver_id = ?
                AND status = ?
                """, (BookingStatus.COMPLETED, booking_id, driver_id, BookingStatus.DRIVER_ASSIGNED))
        return cursor.rowcount == 1
        ...


    def get_driver_booking_history(self, driver_id):
        now = datetime.now().isoformat(sep=" ", timespec="minutes")
        return self._connection.execute(
            _DRIVER_BOOKING_SELECT + """
            AND (b.start_datetime < ? OR b.status = ?)
            ORDER BY b.start_datetime ASC
            """,(driver_id, now, BookingStatus.CANCELLED)).fetchall()
    
    def get_driver_bookings(self, driver):
        ...

    def get_drivers(self):
        ...

    def close(self):
        self._connection.close()

