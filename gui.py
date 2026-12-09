import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from email_validator import validate_email, EmailNotValidError
import phonenumbers
from pathlib import Path
from dataclasses import astuple, is_dataclass
from PIL import Image, ImageTk
from database import DatabaseManager, DuplicateAccountError, BookingError
from models import Customer, Driver, Administrator



DARK = "#0c0f13"
YELLOW = "#ffc61a"
LIGHT = "#ffffff"
WHITE = "#ffffff"
FONT = "Arial"


def setup_style():
    # Recolour buttons and headings.
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(".", background=LIGHT, font=(FONT, 10))
    style.configure("TFrame", background=LIGHT)
    style.configure("TLabel", background=LIGHT)
    style.configure("Title.TLabel", font=(FONT, 22, "bold"), foreground=DARK)
    style.configure("Sub.TLabel", font=(FONT, 11), foreground="#555555")


    style.configure("TButton", padding=6, font=(FONT, 10))
    style.configure("Main.TButton", background=YELLOW, foreground=DARK, font=(FONT, 10, "bold"), padding=8)
    style.map("Main.TButton", background=[("active", "#ffcb2e")])

    style.configure("TEntry", padding=5)

    style.configure("Treeview", rowheight=26, background=WHITE, fieldbackground=WHITE, font=(FONT, 10))
    style.configure("Treeview.Heading", background=DARK, foreground=WHITE, font=(FONT, 10, "bold"), padding=5)
    style.map("Treeview.Heading", background=[("active", DARK)])
    style.map("Treeview", background=[("selected", YELLOW)], foreground=[("selected", DARK)])

    style.configure("TNotebook", background=LIGHT)
    style.configure("TNotebook.Tab", padding=(14, 6), font=(FONT, 10))
    style.map("TNotebook.Tab", background=[("selected", YELLOW)])


def create_treeview(parent, columns):
    tree = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings", selectmode="browse")
    
    for key, heading, width in columns:
        tree.heading(key, text=heading)
        tree.column(key, width=width, anchor="w")
    return tree


def fill_tree(tree, rows):
    tree.delete(*tree.get_children())
    for row in rows:
        values = astuple(row) if is_dataclass(row) else tuple(row)

        # First column must be the ID
        tree.insert("", "end", iid=str(values[0]), values=values)
        

def get_selected_id(tree):
    chosen = tree.selection()
    if not chosen:
        messagebox.showwarning("Nothing selected", "Please select a row first.")
        return None
    return int(chosen[0])


def get_date_time(date_text, time_text):
    try:
        date = datetime.strptime(date_text.strip(), "%d/%m/%Y").date()
        time = datetime.strptime(time_text.strip().upper(), "%I:%M %p").time()
    except ValueError:
        messagebox.showerror("Invalid input", "Use DD/MM/YYYY for the date and HH:MM AM/PM for the time.")
        return None

    when = datetime.combine(date, time)
    if when <= datetime.now():
        messagebox.showerror("Invalid input", "The booking must be in the future.")
        return None
    return when

def get_phone(phone_text):
    try:
        number = phonenumbers.parse(phone_text, "TT")
    except phonenumbers.NumberParseException:
        number = None

    if number is None or not phonenumbers.is_possible_number(number):
        messagebox.showerror("Invalid phone number.", "Enter a valid phone number, e.g. '350-3458'." )
        return None
    #Store phone number in one standard format so duplicate numbers are detected reliably.
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


CUSTOMER_COLUMNS = [("id", "ID", 50), ("pick_up", "Pick-up", 160),
                    ("drop_off", "Drop-off", 160), ("when", "Date & Time", 130),
                    ("status", "Status", 160), ("driver", "Driver", 120),
                    ("phone", "Driver Phone", 100)]

DRIVER_COLUMNS = [("id", "ID", 50), ("pick_up", "Pick-up", 160),
                  ("drop_off", "Drop-off", 160), ("when", "Date & Time", 130),
                  ("status", "Status", 160), ("customer", "Customer", 120),
                  ("phone", "Customer Phone", 100)]

ADMINISTRATOR_COLUMNS = [("id", "ID", 50), ("pick_up", "Pick-up", 150),
                 ("drop_off", "Drop-off", 150), ("when", "Date & Time", 130),
                 ("status", "Status", 150), ("driver", "Driver", 100), ("phone", "Driver Phone", 100)]

DRIVER_LIST_COLUMNS = [("id", "ID", 50), ("name", "Name", 150), ("phone", "Phone", 100)]


class EasiTaxiApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EasiTaxi")
        self.geometry("980x560")
        self.configure(bg=LIGHT)
        setup_style()

        logo_path = Path(__file__).resolve().parent / "EasiTaxi_logo.png"
        with Image.open(logo_path) as img:
            resized_logo = img.resize((120, 120), Image.Resampling.LANCZOS)
            self.EasiTaxi_logo = ImageTk.PhotoImage(resized_logo)

        self.iconphoto(False, self.EasiTaxi_logo)

        self.db = DatabaseManager("easitaxi.db")
        self.user = None
        self.current = None

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show(LoginFrame)

    def show(self, frame_class):
        if self.current is not None:
            self.current.destroy()
        self.current = frame_class(self, self)
        self.current.pack(fill="both", expand=True)

    def login_as(self, user):
        self.user = user
        if isinstance(user, Customer):
            self.show(CustomerDashboard)
        elif isinstance(user, Driver):
            self.show(DriverDashboard)
        elif isinstance(user, Administrator):
            self.show(AdministratorDashboard)

    def logout(self):
        self.user = None
        self.show(LoginFrame)

    def on_close(self):
        self.db.close()
        self.destroy()


class LoginFrame(ttk.Frame):
    def __init__(self, parent, app: EasiTaxiApp):
        super().__init__(parent)
        self.app = app

        # yellow strip at the top
        tk.Frame(self, bg=YELLOW, height=8).pack(fill="x")

        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(box, image=self.app.EasiTaxi_logo).grid(row=0, column=0, columnspan=2, pady=(0, 5))
        ttk.Label(box, text="Please log in to continue", style="Sub.TLabel").grid(row=1, column=0, columnspan=2, pady=(0, 20))

        ttk.Label(box, text="Email").grid(row=2, column=0, sticky="e", padx=8, pady=6)
        self.email_entry = ttk.Entry(box, width=32)
        self.email_entry.grid(row=2, column=1, pady=6)

        ttk.Label(box, text="Password").grid(row=3, column=0, sticky="e", padx=8, pady=6)
        self.password_entry = ttk.Entry(box, width=32, show="*")
        self.password_entry.grid(row=3, column=1, pady=6)

        ttk.Button(box, text="Login", style="Main.TButton", command=self.login).grid(row=4, column=0, columnspan=2, pady=(18, 6), sticky="ew")
        ttk.Button(box, text="Register as a customer", command=lambda: app.show(RegisterFrame)).grid(row=5, column=0, columnspan=2, sticky="ew")

        self.password_entry.bind("<Return>", lambda e: self.login())
        self.email_entry.focus()

    def login(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        user = self.app.db.authenticate(email, password)
        if user is None:
            messagebox.showerror("Login failed", "Invalid email or password.")
            return
        self.app.login_as(user)


class RegisterFrame(ttk.Frame):
    FIELDS = [("first_name", "First name"), ("last_name", "Last name"),
              ("address", "Address"), ("phone", "Phone"), ("email", "Email"),
              ("password", "Password"), ("confirm", "Confirm password")]

    def __init__(self, parent, app: EasiTaxiApp):
        super().__init__(parent)
        self.app = app
        self.entries = {}

        tk.Frame(self, bg=YELLOW, height=8).pack(fill="x")

        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(box, text="Customer Registration", style="Title.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 18))

        row = 1
        for key, label in self.FIELDS:
            ttk.Label(box, text=label).grid(row=row, column=0, sticky="e", padx=8, pady=4)
            if key == "password" or key == "confirm":
                entry = ttk.Entry(box, width=34, show="*")
            else:
                entry = ttk.Entry(box, width=34)
            entry.grid(row=row, column=1, pady=4)
            self.entries[key] = entry
            row += 1

        ttk.Button(box, text="Register", style="Main.TButton", command=self.register_customer).grid(row=row, column=0, columnspan=2, pady=(18, 6), sticky="ew")
        ttk.Button(box, text="Back to login", command=lambda: app.show(LoginFrame)).grid(row=row + 1, column=0, columnspan=2, sticky="ew")

    def register_customer(self):
        data = {}
        for key, entry in self.entries.items():
            data[key] = entry.get().strip()

        data["password"] = self.entries["password"].get()
        data["confirm"] = self.entries["confirm"].get()

        if not all(data.values()):
            messagebox.showerror("Missing details", "Please fill in every field.")
            return

        try:
            validate_email(data["email"], check_deliverability=False)
        except EmailNotValidError:
            messagebox.showerror("Invalid email", "Please enter a valid email address.")
            return

        if self.app.db.email_exists(data["email"]):
            messagebox.showerror("Email in use", "That email is already registered.")
            return

        if data["password"] != data["confirm"]:
            messagebox.showerror("Password mismatch", "The passwords do not match.")
            return

        phone = get_phone(data["phone"])
        if phone is None:
            return

        if self.app.db.phone_exists(phone):
            messagebox.showerror("Phone is in use.", "That phone number is already registered. Please use a different phone number.")
            return

        data["phone"] = phone

        try:
            user = self.app.db.register_customer(data["first_name"], data["last_name"], data["email"], data["password"], data["phone"], data["address"])
        except DuplicateAccountError as error:
            messagebox.showerror("Registration failed", str(error))
            return

        messagebox.showinfo("Welcome", "Registration successful.")
        self.app.login_as(user)


def build_header(frame, role):
    bar = tk.Frame(frame, bg=DARK)
    bar.pack(fill="x")
    tk.Label(bar, text=role + ": " + frame.app.user._first_name, bg=DARK, fg=WHITE, font=(FONT, 14, "bold")).pack(side="left", padx=15, pady=12)
    ttk.Button(bar, text="Logout", command=frame.app.logout).pack(side="right", padx=15)
    tk.Frame(frame, bg=YELLOW, height=4).pack(fill="x")


class CustomerDashboard(ttk.Frame):
    def __init__(self, parent, app: EasiTaxiApp):
        super().__init__(parent)
        self.app = app
        build_header(self, "Customer")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self.refresh())

        self.build_book_tab()
        self.build_bookings_tab()
        self.build_history_tab()
        self.refresh()

    def build_book_tab(self):
        tab = ttk.Frame(self.notebook, padding=25)
        self.notebook.add(tab, text="Book a Taxi")

        self.book_entries = {}
        fields = [("pick_up", "Pick-up location"), ("drop_off", "Drop-off location"), ("date", "Date (DD/MM/YYYY)"), ("time", "Time (HH:MM AM/PM)")]

        for i, (key, label) in enumerate(fields):
            ttk.Label(tab, text=label).grid(row=i, column=0, sticky="e", padx=8, pady=7)
            entry = ttk.Entry(tab, width=40)
            entry.grid(row=i, column=1, sticky="w", pady=7)
            self.book_entries[key] = entry

        ttk.Button(tab, text="Book taxi", style="Main.TButton", command=self.book_taxi).grid(row=len(fields), column=1, sticky="w", pady=15)

    def build_bookings_tab(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="My Bookings")
        self.upcoming_tree = create_treeview(tab, CUSTOMER_COLUMNS)
        self.upcoming_tree.pack(fill="both", expand=True)
        ttk.Button(tab, text="Cancel selected booking", command=self.cancel_booking).pack(pady=8)

    def build_history_tab(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="History")
        self.history_tree = create_treeview(tab, CUSTOMER_COLUMNS)
        self.history_tree.pack(fill="both", expand=True)

    def refresh(self):
        db = self.app.db
        user_id = self.app.user.user_id
        fill_tree(self.upcoming_tree, db.get_upcoming_bookings(user_id))
        fill_tree(self.history_tree, db.get_customer_booking_history(user_id))

    def book_taxi(self):
        pick_up = self.book_entries["pick_up"].get().strip()
        drop_off = self.book_entries["drop_off"].get().strip()
        if not pick_up or not drop_off:
            messagebox.showerror("Missing details", "Enter both pick-up and drop-off locations.")
            return

        when = get_date_time(self.book_entries["date"].get(), self.book_entries["time"].get())
        if when is None:
            return

        when_text = when.isoformat(sep=" ", timespec="minutes")

        try:
            self.app.db.create_booking(pick_up, drop_off, when_text, self.app.user.user_id)
        except BookingError as error:
            messagebox.showerror("Booking failed", str(error))
            return

        messagebox.showinfo("Booked", "Your booking has been confirmed.")
        for entry in self.book_entries.values():
            entry.delete(0, "end")
        self.refresh()

    def cancel_booking(self):
        booking_id = get_selected_id(self.upcoming_tree)
        if booking_id is None:
            return
        if not messagebox.askyesno("Cancel booking", "Cancel booking #" + str(booking_id) + "?"):
            return

        if self.app.db.cancel_booking(booking_id, self.app.user.user_id):
            messagebox.showinfo("Cancelled", "Booking cancelled.")
        else:
            messagebox.showerror("Error", "That booking cannot be cancelled.")
        self.refresh()


class DriverDashboard(ttk.Frame):
    def __init__(self, parent, app: EasiTaxiApp):
        super().__init__(parent)
        self.app = app
        build_header(self, "Driver")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self.refresh())

        assigned_tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(assigned_tab, text="Assigned Bookings")
        self.assigned_tree = create_treeview(assigned_tab, DRIVER_COLUMNS)
        self.assigned_tree.pack(fill="both", expand=True)
        ttk.Button(assigned_tab, text="Mark selected as completed", command=self.complete_booking).pack(pady=8)

        history_tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(history_tab, text="History")
        self.history_tree = create_treeview(history_tab, DRIVER_COLUMNS)
        self.history_tree.pack(fill="both", expand=True)

        self.refresh()

    def refresh(self):
        db = self.app.db
        user_id = self.app.user.user_id
        fill_tree(self.assigned_tree, db.get_assigned_bookings(user_id))
        fill_tree(self.history_tree, db.get_driver_booking_history(user_id))

    def complete_booking(self):
        booking_id = get_selected_id(self.assigned_tree)
        if booking_id is None:
            return

        if self.app.db.complete_booking(booking_id, self.app.user.user_id):
            messagebox.showinfo("Completed", "Booking marked as completed.")
        else:
            messagebox.showerror("Error", "That booking cannot be completed.")
        self.refresh()


class AdministratorDashboard(ttk.Frame):
    def __init__(self, parent, app: EasiTaxiApp):
        super().__init__(parent)
        self.app = app
        self.pending_bookings = {}
        build_header(self, "Administrator")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(1, weight=1)

        ttk.Label(body, text="Bookings awaiting a driver", font=(FONT, 11, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 5))
        ttk.Label(body, text="Available drivers for the selected booking", font=(FONT, 11, "bold")).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 5))

        self.booking_tree = create_treeview(body, ADMINISTRATOR_COLUMNS)
        self.booking_tree.grid(row=1, column=0, sticky="nsew")
        self.booking_tree.bind("<<TreeviewSelect>>", self.book_taxi_selected)

        self.driver_tree = create_treeview(body, DRIVER_LIST_COLUMNS)
        self.driver_tree.grid(row=1, column=1, sticky="nsew", padx=(10, 0))

        ttk.Button(body, text="Assign selected driver", style="Main.TButton", command=self.assign_driver).grid(row=2, column=0, columnspan=2, pady=12)

        self.refresh()

    def refresh(self):
        rows = self.app.db.get_all_upcoming_bookings()
        self.pending_bookings = {}
        for row in rows:
            self.pending_bookings[row.booking_id] = row
        fill_tree(self.booking_tree, rows)
        fill_tree(self.driver_tree, [])

    def book_taxi_selected(self, event):
        chosen = self.booking_tree.selection()
        if not chosen:
            return
        booking = self.pending_bookings[int(chosen[0])]
        when = datetime.fromisoformat(booking.start_datetime)
        fill_tree(self.driver_tree, self.app.db.get_available_drivers(when))

    def assign_driver(self):
        booking_id = get_selected_id(self.booking_tree)
        if booking_id is None:
            return
        driver_id = get_selected_id(self.driver_tree)
        if driver_id is None:
            return


        if self.app.db.assign_driver(driver_id, booking_id):
            messagebox.showinfo("Assigned", "Driver successfully assigned.")
        else:
            messagebox.showerror("Error", "Driver cannot be assigned to that booking.")
        self.refresh()





def main():
    app = EasiTaxiApp()
    app.mainloop()

if __name__ == "__main__":
    main()