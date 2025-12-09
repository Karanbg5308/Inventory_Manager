from tkinter import Tk, Frame, Label, Entry, Button, StringVar, messagebox, Toplevel
from utils.db import InventoryDB

class LoginWindow:
    def __init__(self, master, on_login_success):
        self.master = master
        self.on_login_success = on_login_success
        self.db = InventoryDB()
        self.master.title("Login")

        self.frame = Frame(self.master, padx=10, pady=10)
        self.frame.pack()

        self.username_var = StringVar()
        self.password_var = StringVar()

        Label(self.frame, text="Username:").grid(row=0, column=0, pady=5)
        Entry(self.frame, textvariable=self.username_var).grid(row=0, column=1)

        Label(self.frame, text="Password:").grid(row=1, column=0, pady=5)
        Entry(self.frame, textvariable=self.password_var, show="*").grid(row=1, column=1)

        Button(self.frame, text="Login", command=self.login).grid(row=2, column=0, columnspan=2, pady=10)

    def login(self):
        username = self.username_var.get()
        password = self.password_var.get()

        if not username or not password:
            messagebox.showerror("Login Failed", "Username and password cannot be empty.")
            return

        if self.db.verify_user(username, password):
            self.on_login_success()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")