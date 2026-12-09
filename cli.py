"""Command line interface menus for logging in and registering for EasiTaxi"""

from database import DatabaseManager, DuplicateAccountError
from pwinput import pwinput
from email_validator import validate_email, EmailNotValidError
import phonenumbers
from models import get_required

MENU = """
Welcome User
Please indicate your selection by choosing the appropriate number from the list below.
1) Login
2) Register
3) Quit

Enter: """

CONFIRM_REGISTER_MENU = """
Welcome to the registration screen.
Please select the appropriate option.
1) Continue
2) Back

Enter: """


def get_phone(db: DatabaseManager):
    """Prompt until a possible, unused phone number is entered then return it"""
    while True:
        phone = input("Please enter your phone number: ")
        try:
            number = phonenumbers.parse(phone, "TT")
        except phonenumbers.NumberParseException:
            print("Invalid phone number. Please try again")
            continue

        if not phonenumbers.is_possible_number(number):
            print("Invalid phone number. Please try again")
            continue

        phone = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)

        if db.phone_exists(phone):
            print("Phone number already exists. Please try again.")
            continue

        return phone

def get_new_email(db: DatabaseManager):
    """Prompt until a validly formatted, unregistered email is entered."""
    while True:
        email = input("Please enter your email address: ")
        try:
            validate_email(email, check_deliverability=False)
            
        except EmailNotValidError:
            print(f"Invalid email. Please try again")
            continue
        if db.email_exists(email):
            print("Email already registered. Please try again")
            continue
        print("Email available.")
        return email

def get_new_password():
    """Ask for a password twice and return it once both entries match."""

    while True:
        password = pwinput("Enter your password: ")
        if not password:
            print("Password cannot be empty.")
            continue

        if password == pwinput("Confirm password: "):
            return password
        print("Password does not match. Please try again")
        
def login(db: DatabaseManager):
    """Prompt for credentials until they match, then opens the user's dashboard."""
    while True:
        print("Please enter your login credentials (0 to go back).")

        email = input("Please enter your email: ").strip()
        if email == "0":
            return
        
        password = pwinput("Please enter your password: ")
        user = db.authenticate(email, password)
        if user is None:
            print("Invalid credentials.")
        else:
            print("Login Successful.\n")
            user.view_dashboard()
            
            break      

def confirm_registration(db : DatabaseManager):
    """Let the user continue to registration or go back."""
    while True:
        choice = input(CONFIRM_REGISTER_MENU)
        if choice == "1":
            register(db)
            return
        elif choice == "2":
            return
        else:
            print("Invalid input.\nPlease indicate your selection by choosing the appropriate number from the list")
            continue

def register(db: DatabaseManager):
    """Get a new customer's details and create their account."""
    print("Please enter the correct registration information below.")
    first_name = get_required("Enter your first name: ")
    last_name = get_required("Enter your last name: ")
    address = get_required("Enter your address: ")
    phone = get_phone(db)
    email = get_new_email(db)
    password = get_new_password()

    try:
        
        user = db.register_customer(first_name, last_name, email, password, phone, address)
        print("Registration Successful.\n")
        user.view_dashboard()
    except DuplicateAccountError as error:
        print(error)

def main():
    """Open the database, run the program and close the database afterwards."""
    db = DatabaseManager("easitaxi.db")
    try:
        run_program(db)

    finally:
        db.close()
    
def run_program(db: DatabaseManager):
    """Show the main menu until the user chooses to quit."""
    while True:
        choice = input(MENU)
        if choice in starting_menu:
            starting_menu[choice](db)

        
        elif choice == "3":
            print("Goodbye!")
            break

        else:
            print("Invalid Input. Please try again")
            continue 

starting_menu = {
    "1" : login,
    "2" : confirm_registration
}

if __name__ == "__main__":
    main()


