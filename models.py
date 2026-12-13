from __future__ import annotations
from enum import StrEnum
from dataclasses import dataclass, astuple
from abc import ABC, abstractmethod
from datetime import date, datetime
from textwrap import dedent
from typing import TYPE_CHECKING
from tabulate import tabulate

# Imported only for type hints which avoids a circular import.
if TYPE_CHECKING:
    from database import DatabaseManager


CUSTOMER_DASH = """\
Please indicate your selection by choosing the appropriate number from the list below.
1) Book Taxi
2) View Bookings
3) View Booking History
4) Cancel Booking
5) Logout

Enter: """

DRIVER_DASH = """\
Please indicate your selection by choosing the appropriate number from the list below.
1) View Assigned Bookings
2) View Previous Assigned Bookings
3) Logout

Enter: """

ADMINISTRATOR_DASH = """\
Please indicate your selection by choosing the appropriate number from the list below.
1) Assign driver to booking
2) Logout

Enter: """

def get_required(prompt):
    """Prompt until something is entered."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This field cannot be blank.")


class BookingError(Exception):
    """Booking cannot be registered."""


class BookingStatus(StrEnum):
    """Stages a booking can be in."""
    PENDING_DRIVER_ASSIGNMENT = "Pending Driver Assignment"
    DRIVER_ASSIGNED = "Driver Assigned"
    CANCELLED = "Cancelled"
    COMPLETED = "Completed"


@dataclass(frozen=True)
class Booking:
    """Details of a single taxi booking."""

    booking_id: int
    pick_up: str
    drop_off: str
    start_datetime: str
    status: str
    name: str
    phone: str

    def has_started(self):
        return datetime.fromisoformat(self.start_datetime) <= datetime.now()


class User(ABC):
    """Abstract base class for everyone who can log in."""
    def __init__(self, user_id, first_name, last_name, email, password_hash, phone, db: DatabaseManager):
        
        self._user_id = user_id
        self._first_name = first_name
        self._last_name = last_name
        self._email = email
        self._password_hash = password_hash
        self._phone = phone
        self._db = db

    @property
    def user_id(self):
        return self._user_id

    # Each subclass must provide it's own dashboard.
    @abstractmethod
    def view_dashboard(self):
        ...

    def _choose_booking(self, bookings, prompt):
        valid_ids = {b.booking_id for b in bookings}
        while True:
            choice = input(prompt).strip()
            if choice == "0":
                return None
            if choice.isdecimal() and int(choice) in valid_ids:
                return next(b for b in bookings if b.booking_id == int(choice))
            print("Invalid input. Please try again.")


class Customer(User):
    """A customer user that can book, view and cancel taxis."""
    def __init__(self, user_id, first_name, last_name, email, password_hash, phone, address, db: DatabaseManager):
        super().__init__(user_id, first_name, last_name, email, password_hash, phone, db)
        self._address = address
    
    def view_dashboard(self):
        print(f"Welcome {self._first_name}")

        while True:
            match input(CUSTOMER_DASH):
                case "1":
                    self.book_taxi()
                case "2":
                    self.view_bookings()
                case "3":
                    self.view_booking_history()
                case "4":
                    self.cancel_booking()
                case "5":
                    break
                case _:
                    print("Invalid Input. Please try again")
                
    def book_taxi(self):

        while True:
            pick_up = get_required("Please enter your desired pick-up location: ")
            drop_off = get_required("Please enter your desired drop-off location: ")
            start_date = self._get_date()
            start_time = self._get_time()


            while True:
                print(dedent(f"""
                Please review your booking details:
                Pick Up Location: {pick_up}
                Drop-off Location: {drop_off}
                Date: {start_date}
                Time: {start_time}
                
                Please indicate your selection by choosing the appropriate number from the list below.
                1) Confirm
                2) Restart Booking Process
                3) Return to Menu

                Enter: """))
                choice = input()
                match choice:
                    case "1":
                        start_datetime = datetime.combine(start_date, start_time)
                        if start_datetime <= datetime.now():
                            print("The booking must be in the future.")
                            break
                        try:
                            self._db.create_booking(pick_up, drop_off, start_datetime.isoformat(sep=" ", timespec="minutes"), self.user_id)
                        except BookingError as error:
                            return print(error)
                        return print("Booking was successfully created.\n")
                    case "2":
                        break
                    case "3":
                        return
                    case _:
                        print("Invalid Input. Please try again")

    def view_bookings(self):
        bookings = self._db.get_upcoming_bookings(self.user_id,)
        if not bookings:
            return print("You currently have no upcoming bookings.")
        else:
            table = [astuple(booking) for booking in bookings]
            print(tabulate(table, headers=["Booking ID", "Pick-up Location", "Drop-off Location", "Date & Time", "Booking Status", "Driver", "Driver Phone"], tablefmt="grid"))


    def view_booking_history(self):

        bookings = self._db.get_customer_booking_history(self.user_id)
        if not bookings:
            return print("You currently have no booking history.")
        else:
            table = [astuple(booking) for booking in bookings]
            print(tabulate(table, headers=["Booking ID", "Pick-up Location", "Drop-off Location", "Date & Time", "Booking Status", "Driver", "Driver Phone"], tablefmt="grid"))
        

    def cancel_booking(self):
        bookings = self._db.get_upcoming_bookings(self.user_id,)
        if not bookings:
            return print("You currently have no upcoming bookings.")
        else:
            table = [astuple(booking) for booking in bookings]
            print(tabulate(table, headers=["Booking ID", "Pick-up Location", "Drop-off Location", "Date & Time", "Booking Status", "Driver", "Driver Phone"], tablefmt="grid"))
            booking = self._choose_booking(bookings, "Please select a booking to cancel (0 to go back).\nEnter: ")
            if booking is None:
                return None
            if self._db.cancel_booking(booking.booking_id, self.user_id):
                print("Booking cancelled.")
            else:
                print("That booking cannot be cancelled.")

    def _get_date(self):
        while True:
            date = input("Please enter the booking date (DD/MM/YYYY).\nExample - '21/11/2027'.\nEnter: ")
            try:
                booking_date = datetime.strptime(date, "%d/%m/%Y").date()
                return booking_date
            except ValueError:
                print("Invalid date entered. Example - '21/11/2027' ")

    def _get_time(self):
        while True:
            time = input("Please enter the booking time (HH:MM AM/PM).\nExample - '2:30 AM'.\nEnter: ")
            try:
                booking_time = datetime.strptime(time, "%I:%M %p").time()
                return booking_time
            except ValueError:
                print("Invalid time entered. Example - '2:30 PM'")


class Driver(User):
    """A driver user who can view and complete assigned bookings."""
    def __init__(self, user_id, first_name, last_name, email, password_hash, phone, db: DatabaseManager):
        super().__init__(user_id, first_name, last_name, email, password_hash, phone, db)


    def view_dashboard(self):
        print(f"Welcome {self._first_name}")
    
        while True:
            match input(DRIVER_DASH):
                case "1":
                    self.view_assigned_bookings()
                case "2":
                    self.view_booking_history()
                case "3":
                    return
                case _:
                    print("Invalid Input. Please try again")

    def view_assigned_bookings(self):
        bookings = self._db.get_assigned_bookings(self.user_id)
        if not bookings:
            return print("You currently have no assigned bookings.")
        else:
            table = [astuple(booking) for booking in bookings]
            print(tabulate(table, headers=["Booking ID", "Pick-up Location", "Drop-off Location", "Date & Time", "Booking Status", "Customer", "Phone"], tablefmt="grid"))

            booking = self._choose_booking(bookings, "Please select a booking to mark as completed (0 to go back).\nEnter: ")
            if booking is None:
                return

            # A trip cannot be completed before it has started.
            if not booking.has_started():
                print("Booking cannot be completed before it's scheduled start")
                return

            if self._db.complete_booking(booking.booking_id, self.user_id):
                print("Booking successfully completed.")
            else:
                print("Booking cannot be completed.")

    def view_booking_history(self):
        bookings = self._db.get_driver_booking_history(self.user_id)
        if not bookings:
            return print("You currently have no previous assigned booking history.")
        else:
            table = [astuple(booking) for booking in bookings]
            print(tabulate(table, headers=["Booking ID", "Pick-up Location", "Drop-off Location", "Date & Time", "Booking Status", "Customer", "Customer Phone"], tablefmt="grid"))

class Administrator(User):
    """An administrator user who assigns drivers to bookings."""
    def __init__(self, user_id, first_name, last_name, email, password_hash, phone, db: DatabaseManager):
        super().__init__(user_id, first_name, last_name, email, password_hash, phone, db)

    def view_dashboard(self):
        print(f"Welcome {self._first_name}")
    
        while True:
            match input(ADMINISTRATOR_DASH):
                case "1":
                    self.assign_driver()
                case "2":
                    return
                case _:
                    print("Invalid Input. Please try again")

    def assign_driver(self):
        bookings = self._db.get_all_upcoming_bookings()
        if not bookings:
            return print("There are currently no upcoming bookings to assign.")
        else:
            table = [astuple(booking) for booking in bookings]
            print(tabulate(table, headers=["Booking ID", "Pick-up Location", "Drop-off Location", "Date & Time", "Booking Status", "Driver", "Driver Phone"], tablefmt="grid"))

            booking = self._choose_booking(bookings, "Please select a booking to assign a driver (0 to go back).\nEnter: ")
            if booking is None:
                return

            start = datetime.fromisoformat(booking.start_datetime)

            # Availability depends on the booking's start time.
            drivers = self._db.get_available_drivers(start)
            if not drivers:
                print("No drivers are currently available at that time.")
                return

            print(tabulate((tuple(d) for d in drivers), headers = ["Driver ID", "Name", "Phone"], tablefmt ="grid"))

            driver= self._choose_driver(drivers, "Please select a driver to assign to the selected booking. (0 to go back).\nEnter: ")

            if driver is None:
                return
            if self._db.assign_driver(driver["user_id"], booking.booking_id):
                print("Driver successfully assigned.")
            else:
                print("Driver cannot be assigned.")
    
    def _choose_driver(self, drivers, prompt):
        valid_driver_ids = {d["user_id"] for d in drivers}
        while True:
            choice = input(prompt).strip()
            if choice == "0":
                return
            elif choice.isdecimal() and int(choice) in valid_driver_ids:
                return next(d for d in drivers if d["user_id"] == int(choice))
            print("Invalid input. Please try again.")




