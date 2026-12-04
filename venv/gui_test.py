'''import tkinter as tk
from tkinter import *
import sqlite3
import hashlib
import secrets
import re

DB_PATH = "marketanalysis_2.db"


class PasswordHasher:
    def __init__(self, rounds: int = 6):
        self.rounds = rounds

    def generate_salt(self) -> str:
        return secrets.token_hex(2)

    def sha256_hash(self, data: bytes) -> bytes:
        return hashlib.sha256(data).digest()

    def mix_state(self, state: int, value: int) -> int:
        state ^= value
        state = ((state << 7) | (state >> (64 - 7))) & ((1 << 64) - 1)
        state = (state * 0x9E3779B97F4A7C15) & ((1 << 64) - 1)
        return state

    def hash_password(self, password: str, salt: str) -> str:
        combined = (password + salt).encode("utf-8")
        hash_bytes = self.sha256_hash(combined)
        state = int.from_bytes(hash_bytes[:8], "big")

        for _ in range(self.rounds):
            for byte in hash_bytes:
                state = self.mix_state(state, byte)
            hash_bytes = self.sha256_hash(state.to_bytes(8, "big"))

        return f"{state:016x}"

    def create_password_record(self, password: str) -> dict:
        salt = self.generate_salt()
        return {
            "salt": salt,
            "hash": self.hash_password(password, salt)
        }

    def verify_password(self, password: str, salt: str, stored_hash: str) -> bool:
        return self.hash_password(password, salt) == stored_hash

class MarketAnalysisApp(Tk):
    def __init__(self):
        super().__init__()
        self.title("Market analysis tool")
        self.geometry('650x650')
        self.conn = sqlite3.connect(DB_PATH)
        self.cursor = self.conn.cursor()
        self.hasher = PasswordHasher()

        self.start_page = StartPage(self)
        self.start_page.pack(fill="both", expand=True)
        
    def show_login_page(self):
        self.start_page.pack_forget()
        self.Login_page = Loginpage(self)
        self.Login_page.pack(fill="both", expand=True)

    def show_signup_page(self):
        self.start_page.pack_forget()
        self.signup_page = SignupPage(self)
        self.signup_page.pack(fill="both", expand=True)


class StartPage(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.welcome = tk.Label(self, text="Hello, Welcome", font=("Arial", 30))
        self.sign_button = tk.Button(self, text="Sign up", width=20, height=2, font=("Arial", 20), command=self.goto_signup_page)
        self.login_button = tk.Button(self, text="Login", width=20, height=2, font=("Arial", 20), command=self.goto_loginpage)
        
        self.welcome.pack(padx=50, pady=50)
        self.sign_button.pack(padx=25, pady=25)
        self.login_button.pack(padx=25, pady=25)
                                                                    
    def goto_loginpage(self):
        self.master.show_login_page()

    def goto_signup_page(self):
        self.master.show_signup_page()


class Loginpage(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.user_username = tk.StringVar()
        self.user_password = tk.StringVar()

        self.username_label = tk.Label(self, text="Username", font=("Arial", 20))
        self.input_username = tk.Entry(self, textvariable=self.user_username, font=("Arial", 20))

        self.password_label = tk.Label(self, text="Password", font=("Arial", 20))
        self.input_password = tk.Entry(self, textvariable=self.user_password, font=("Arial", 20), show="*")

        self.login_button = tk.Button(self, text="Login", font=("Arial", 20), command=self.validate_login)

        self.username_label.grid(column=0, row=0, padx=10, pady=10, sticky="w")
        self.input_username.grid(column=0, row=1, padx=10, pady=10, sticky="w")
        self.password_label.grid(column=0, row=2, padx=10, pady=10, sticky="w")
        self.input_password.grid(column=0, row=3, padx=10, pady=10, sticky="w")
        self.login_button.grid(column=0, row=4, padx=10, pady=20)

    def validate_login(self):
        username = self.user_username.get()
        password = self.user_password.get()

        if not username or not password:
            print("Please enter both username and password.")
            return

        self.master.cursor.execute(
            "SELECT salt, hashedPassword FROM USER WHERE username = ?",
            (username,)
        )
        result = self.master.cursor.fetchone()

        if not result:
            print("User does not exist.")
            return

        salt, stored_hash = result

        if self.master.hasher.verify_password(password, salt, stored_hash):
            print(f"Login successful for user: {username}")
            print("Session token:", secrets.token_hex(16))
        else:
            print("Incorrect password.")


class SignupPage(tk.Frame):
    def __init__(self, master):
        super().__init__(master)

        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.confirm = tk.StringVar()

        tk.Label(self, text="Create Account", font=("Arial", 25)).grid(row=0, column=0, pady=20)

        tk.Label(self, text="Username", font=("Arial", 15)).grid(row=1, column=0, sticky="w", padx=10)
        tk.Entry(self, textvariable=self.username, font=("Arial", 15)).grid(row=2, column=0, padx=10)

        tk.Label(self, text="Password", font=("Arial", 15)).grid(row=3, column=0, sticky="w", padx=10)
        tk.Entry(self, textvariable=self.password, show="*", font=("Arial", 15)).grid(row=4, column=0, padx=10)

        tk.Label(self, text="Confirm Password", font=("Arial", 15)).grid(row=5, column=0, sticky="w", padx=10)
        tk.Entry(self, textvariable=self.confirm, show="*", font=("Arial", 15)).grid(row=6, column=0, padx=10)

        tk.Button(self, text="Create Account", font=("Arial", 15), command=self.create_account).grid(row=7, column=0, pady=20)

    def create_account(self):
        username = self.username.get()
        password = self.password.get()
        confirm = self.confirm.get()

        if not username or not password or not confirm:
            print("Fill all fields.")
            return

        if not re.match(r"^\w+$", username):
            print("Username must be letters, numbers, underscore only.")
            return

        if len(password) < 8:
            print("Password must be at least 8 characters.")
            return

        if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            print("Password must include letters and numbers.")
            return

        if password != confirm:
            print("Passwords do not match.")
            return

        self.master.cursor.execute("SELECT 1 FROM USER WHERE username = ?", (username,))
        if self.master.cursor.fetchone():
            print("Username already exists.")
            return

        record = self.master.hasher.create_password_record(password)

        self.master.cursor.execute(
            "INSERT INTO USER (username, salt, hashedPassword) VALUES (?, ?, ?)",
            (username, record["salt"], record["hash"])
        )
        self.master.conn.commit()

        print("Account created successfully.")


market_analysis = MarketAnalysisApp()
market_analysis.mainloop()'''
