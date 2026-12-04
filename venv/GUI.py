# GUI application for market analysis.
# Imported modules: regex, tkinter for GUI, messagebox for dialogs, yfinance for stock data, matplotlib for charts, custom modules for data and auth.
import re
import tkinter as tk
from tkinter import messagebox

import yfinance as yf
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from data_retrival import DataRetrieval
from data_plotting import StockDataPlotter
from database import DatabaseManager
from hashingalgorithm import AuthBackend

# Database path
DB_PATH = "marketanalysis_2.db"

# UI theme colors
COLORS = {
    "bg": "#000000",
    "card": "#FFFFFF",
    "card_border": "#D9E2EC",
    "text": "#19326C",
    "muted": "#5B667A",
    "accent": "#0B7285",
    "accent_hover": "#0A6171",
    "neutral": "#E7EDF2",
    "neutral_hover": "#D6E0E8",
    "input_bg": "#F8FAFC",
    "input_border": "#C8D4E0",
    "focus": "#0B7285",
    "danger": "#B42318",
    "success": "#0F8A5F",
}

# UI fonts
FONT_TITLE = ("SF Pro Display", 32, "bold")
FONT_HEADING = ("SF Pro Display", 22, "bold")
FONT_BODY = ("Avenir Next", 12)
FONT_LABEL = ("Avenir Next", 11)
FONT_BUTTON = ("Avenir Next", 12, "bold")
FONT_SMALL = ("Avenir Next", 10)


class MarketAnalysisApp(tk.Tk):
    '''Main application class for market analysis tool.'''
    def __init__(self):
        '''Initialize the main application window.'''
        super().__init__()
        # Set window title
        self.title("Market Analysis Tool")
        # Set window size and minimum size
        self.geometry("1020x700")
        self.minsize(900, 620)
        # Configure background color
        self.configure(bg=COLORS["bg"])

        # Initialize database schema
        DatabaseManager()
        # Create auth backend
        self.auth = AuthBackend(DB_PATH)
        # Create data retrieval service
        self.data = DataRetrieval(DB_PATH)

        # Set current user to None
        self.current_user_id = None
        self.current_username = None

        # Show start page
        self.show_start_page()
        # Bind close event
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        '''Handle window close event.'''
        # Close auth and data connections
        self.auth.close()
        self.data.close()
        # Destroy window
        self.destroy()

    def clear_window(self):
        '''Clear all widgets from the window.'''
        for child in self.winfo_children():
            child.destroy()

    def show_start_page(self):
        '''Show the start page.'''
        self.clear_window()
        StartPage(self).pack(fill="both", expand=True)

    def show_login_page(self):
        '''Show the login page.'''
        self.clear_window()
        LoginPage(self).pack(fill="both", expand=True)

    def show_signup_page(self):
        '''Show the signup page.'''
        self.clear_window()
        SignupPage(self).pack(fill="both", expand=True)

    def show_portfolio_page(self):
        '''Show the portfolio page.'''
        self.clear_window()
        PortfolioPage(self).pack(fill="both", expand=True)

    def show_stock_detail_page(self, stock_item):
        '''Show the stock detail page for given stock.'''
        self.clear_window()
        StockDetailPage(self, stock_item).pack(fill="both", expand=True)


class BasePage(tk.Frame):
    '''Base page class for common UI elements.'''
    def __init__(self, master):
        '''Initialize the base page with background decorations.'''
        super().__init__(master, bg=COLORS["bg"])

        # Create canvas for background decorations
        self.decor = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0, bd=0)
        self.decor.place(relx=0, rely=0, relwidth=1, relheight=1)
        # Bind configure event to draw background
        self.decor.bind("<Configure>", self._draw_background)

        # Create content frame
        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.place(relx=0.5, rely=0.5, anchor="center")

    def _draw_background(self, event):
        '''Draw the background ovals.'''
        self.decor.delete("all")
        w, h = event.width, event.height
        self.decor.create_oval(w - 260, -110, w + 110, 240, fill="#DDEAF2", outline="")
        self.decor.create_oval(-170, h - 260, 220, h + 120, fill="#E3EEF5", outline="")

    def create_card(self, parent, width=500):
        '''Create a card frame with styling.'''
        card = tk.Frame(
            parent,
            bg=COLORS["card"],
            highlightbackground=COLORS["card_border"],
            highlightthickness=1,
            bd=0,
            padx=34,
            pady=28,
        )
        if width:
            card.configure(width=width)
        return card

    def create_label(self, parent, text, font=FONT_LABEL, fg=None, pady=(0, 8)):
        '''Create a label with styling.'''
        label = tk.Label(
            parent,
            text=text,
            font=font,
            bg=COLORS["card"],
            fg=fg or COLORS["muted"],
            anchor="w",
        )
        label.pack(fill="x", pady=pady)
        return label

    def create_entry(self, parent, textvariable=None, show=None):
        '''Create an entry field with styling.'''
        entry = tk.Entry(
            parent,
            textvariable=textvariable,
            font=FONT_BODY,
            bg=COLORS["input_bg"],
            fg=COLORS["text"],
            relief="flat",
            insertbackground=COLORS["text"],
            highlightthickness=1,
            highlightbackground=COLORS["input_border"],
            highlightcolor=COLORS["focus"],
            bd=0,
            show=show,
        )
        entry.pack(fill="x", ipady=10)
        return entry

    def create_button(self, parent, text, command, primary=True, pady=(0, 0)):
        '''Create a button with styling and hover effects.'''
        bg = COLORS["accent"] if primary else COLORS["neutral"]
        hover = COLORS["accent_hover"] if primary else COLORS["neutral_hover"]

        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=FONT_BUTTON,
            bg=bg,
            fg=COLORS["text"],
            activebackground=hover,
            activeforeground=COLORS["text"],
            relief="flat",
            bd=0,
            padx=16,
            pady=12,
            cursor="hand2",
        )
        btn.pack(fill="x", pady=pady)
        # Bind hover events
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
        return btn


class StartPage(BasePage):
    '''Start page for the welcome screen.'''
    def __init__(self, master):
        '''Initialize the start page with title and buttons.'''
        super().__init__(master)
        shell = tk.Frame(self.content, bg=COLORS["bg"])
        shell.pack()

        tk.Label(shell, text="Market Analysis", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(0, 12))
        tk.Label(shell, text="Secure account access with live portfolio intelligence.", font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["muted"]).pack(pady=(0, 24))

        card = self.create_card(shell)
        card.pack()

        self.create_label(card, "Welcome", font=FONT_HEADING, fg=COLORS["text"], pady=(0, 8))
        self.create_label(card, "Sign in or create a new account to continue.", font=FONT_BODY, pady=(0, 24))
        self.create_button(card, "Log In", master.show_login_page, primary=True, pady=(0, 10))
        self.create_button(card, "Create Account", master.show_signup_page, primary=False)


class LoginPage(BasePage):
    '''Login page for user authentication.'''
    def __init__(self, master):
        '''Initialize the login page with form fields.'''
        super().__init__(master)
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        card = self.create_card(self.content)
        card.pack()
        self.create_label(card, "Log In", font=FONT_HEADING, fg=COLORS["text"], pady=(0, 8))
        self.create_label(card, "Access your account and portfolio.", font=FONT_BODY, pady=(0, 22))
        self.create_label(card, "Username")
        self.create_entry(card, self.username)
        self.create_label(card, "Password", pady=(16, 8))
        password_entry = self.create_entry(card, self.password, show="*")
        self.status = tk.Label(card, text="", font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["danger"], anchor="w")
        self.status.pack(fill="x", pady=(12, 12))
        self.create_button(card, "Log In", self.validate_login, primary=True, pady=(0, 10))
        self.create_button(card, "Back", master.show_start_page, primary=False)
        password_entry.bind("<Return>", lambda _e: self.validate_login())

    def validate_login(self):
        '''Validate the login credentials.'''
        username = self.username.get().strip()
        password = self.password.get()

        if not username or not password:
            self.status.config(text="Please enter both username and password.", fg=COLORS["danger"])
            return

        if not self.master.auth.user_exists(username):
            self.status.config(text="User does not exist.", fg=COLORS["danger"])
            return

        user_id = self.master.auth.verify_login(username, password)
        if user_id is not None:
            self.master.current_username = username
            self.master.current_user_id = user_id
            self.status.config(text="Login successful.", fg=COLORS["success"])
            self.after(350, self.master.show_portfolio_page)
        else:
            self.status.config(text="Incorrect password.", fg=COLORS["danger"])


class SignupPage(BasePage):
    '''Signup page for creating new accounts.'''
    def __init__(self, master):
        '''Initialize the signup page with form fields.'''
        super().__init__(master)
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.confirm = tk.StringVar()
        card = self.create_card(self.content)
        card.pack()
        self.create_label(card, "Create Account", font=FONT_HEADING, fg=COLORS["text"], pady=(0, 8))
        self.create_label(card, "Password must be at least 8 chars with letters and numbers.", font=FONT_BODY, pady=(0, 22))
        self.create_label(card, "Username")
        self.create_entry(card, self.username)
        self.create_label(card, "Password", pady=(16, 8))
        self.create_entry(card, self.password, show="*")
        self.create_label(card, "Confirm Password", pady=(16, 8))
        confirm_entry = self.create_entry(card, self.confirm, show="*")
        self.status = tk.Label(card, text="", font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["danger"], anchor="w")
        self.status.pack(fill="x", pady=(12, 12))
        self.create_button(card, "Create Account", self.create_account, primary=True, pady=(0, 10))
        self.create_button(card, "Back", master.show_start_page, primary=False)
        confirm_entry.bind("<Return>", lambda _e: self.create_account())

    def create_account(self):
        '''Create a new user account.'''
        username = self.username.get().strip()
        password = self.password.get()
        confirm = self.confirm.get()
        if not username or not password or not confirm:
            self.status.config(text="Fill all fields.", fg=COLORS["danger"])
            return
        if not re.match(r"^\w+$", username):
            self.status.config(text="Username: letters, numbers, underscore only.", fg=COLORS["danger"])
            return
        if len(password) < 8:
            self.status.config(text="Password must be at least 8 characters.", fg=COLORS["danger"])
            return
        if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            self.status.config(text="Password must include letters and numbers.", fg=COLORS["danger"])
            return
        if password != confirm:
            self.status.config(text="Passwords do not match.", fg=COLORS["danger"])
            return
        if self.master.auth.user_exists(username):
            self.status.config(text="Username already exists.", fg=COLORS["danger"])
            return
        self.master.auth.create_user_account(username, password)
        self.status.config(text="Account created. Redirecting to login...", fg=COLORS["success"])
        self.after(600, self.master.show_login_page)


class PortfolioPage(BasePage):
    '''Portfolio page for managing user stocks.'''
    def __init__(self, master):
        '''Initialize the portfolio page with search and list widgets.'''
        super().__init__(master)

        wrapper = tk.Frame(self.content, bg=COLORS["bg"])
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text=f"Portfolio • {master.current_username}", font=FONT_HEADING, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(0, 14))

        actions = tk.Frame(wrapper, bg=COLORS["bg"])
        actions.pack(fill="x", pady=(0, 12))

        tk.Button(actions, text="Back", command=master.show_start_page, font=FONT_SMALL, bg=COLORS["neutral"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=8, activebackground=COLORS["neutral_hover"], activeforeground=COLORS["text"]).pack(side="left")
        tk.Button(actions, text="Refresh", command=self.refresh_portfolio, font=FONT_SMALL, bg=COLORS["neutral"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=8, activebackground=COLORS["neutral_hover"], activeforeground=COLORS["text"]).pack(side="left", padx=(8, 0))
        tk.Button(actions, text="Open Stock Page", command=self.open_selected_stock, font=FONT_SMALL, bg=COLORS["neutral"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=8, activebackground=COLORS["neutral_hover"], activeforeground=COLORS["text"]).pack(side="left", padx=(8, 0))
        tk.Button(actions, text="Delete Selected Stock", command=self.delete_selected_stock, font=FONT_SMALL, bg=COLORS["neutral"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=8, activebackground=COLORS["neutral_hover"], activeforeground=COLORS["text"]).pack(side="left", padx=(8, 0))
        tk.Button(actions, text="Delete User", command=self.delete_user_account, font=FONT_SMALL, bg=COLORS["danger"], fg="#FFFFFF", relief="flat", bd=0, padx=12, pady=8, activebackground="#9C1F14", activeforeground="#FFFFFF").pack(side="right")

        top_card = self.create_card(wrapper, width=820)
        top_card.pack(fill="x", pady=(0, 10))

        self.create_label(top_card, "Search Stock", font=FONT_BODY, fg=COLORS["text"], pady=(0, 8))

        search_row = tk.Frame(top_card, bg=COLORS["card"])
        search_row.pack(fill="x")

        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search_row,
            textvariable=self.search_var,
            font=FONT_BODY,
            bg=COLORS["input_bg"],
            fg=COLORS["text"],
            relief="flat",
            insertbackground=COLORS["text"],
            highlightthickness=1,
            highlightbackground=COLORS["input_border"],
            highlightcolor=COLORS["focus"],
        )
        self.search_entry.pack(side="left", fill="x", expand=True, ipady=9)

        tk.Button(search_row, text="Search", command=self.search_stock, font=FONT_SMALL, bg=COLORS["accent"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=10, activebackground=COLORS["accent_hover"], activeforeground=COLORS["text"]).pack(side="left", padx=(8, 0))

        self.dropdown = tk.Listbox(top_card, height=5, font=FONT_SMALL, bg=COLORS["input_bg"], fg=COLORS["text"], selectbackground="#CFE8EC", relief="flat")
        self.dropdown.pack(fill="x", pady=(10, 8))
        self.dropdown.bind("<<ListboxSelect>>", self.select_stock)

        tk.Button(top_card, text="Add Selected Stock", command=self.add_selected_stock, font=FONT_SMALL, bg=COLORS["neutral"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=10, activebackground=COLORS["neutral_hover"], activeforeground=COLORS["text"]).pack(anchor="w")

        self.search_status = tk.Label(top_card, text="", font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["danger"], anchor="w")
        self.search_status.pack(fill="x", pady=(10, 0))

        filter_row = tk.Frame(top_card, bg=COLORS["card"])
        filter_row.pack(fill="x", pady=(12, 0))

        self.filter_var = tk.StringVar()
        tk.Entry(filter_row, textvariable=self.filter_var, font=FONT_SMALL, bg=COLORS["input_bg"], fg=COLORS["text"], relief="flat", insertbackground=COLORS["text"], highlightthickness=1, highlightbackground=COLORS["input_border"], highlightcolor=COLORS["focus"]).pack(side="left", fill="x", expand=True, ipady=8)
        tk.Button(filter_row, text="Find In Portfolio", command=self.search_portfolio, font=FONT_SMALL, bg=COLORS["neutral"], fg=COLORS["text"], relief="flat", bd=0, padx=12, pady=9, activebackground=COLORS["neutral_hover"], activeforeground=COLORS["text"]).pack(side="left", padx=(8, 0))

        list_card = self.create_card(wrapper, width=820)
        list_card.pack(fill="both", expand=True)

        self.create_label(list_card, "Your Portfolio", font=FONT_BODY, fg=COLORS["text"], pady=(0, 8))

        self.portfolio_list = tk.Listbox(list_card, font=FONT_SMALL, bg=COLORS["input_bg"], fg=COLORS["text"], relief="flat", selectbackground="#CFE8EC")
        self.portfolio_list.pack(fill="both", expand=True)
        self.portfolio_list.bind("<Double-Button-1>", lambda _e: self.open_selected_stock())

        self.selected_search_result = None
        self.portfolio_items = []
        self.refresh_portfolio()

    def search_stock(self):
        '''Search for stocks based on the query.'''
        query = self.search_var.get().strip()
        self.dropdown.delete(0, tk.END)
        self.search_status.config(text="", fg=COLORS["danger"])

        if not query:
            self.search_status.config(text="Enter a stock ticker or company name.")
            return

        try:
            results = self.master.data.stock_search(query)
        except Exception as err:
            self.search_status.config(text=f"Search failed: {err}")
            return

        if not results:
            self.search_status.config(text="No matching stocks found.")
            return

        for ticker, company in results:
            self.dropdown.insert(tk.END, f"{ticker} - {company}")

    def select_stock(self, _event):
        '''Handle stock selection from the dropdown.'''
        picked = self.dropdown.curselection()
        if picked:
            self.selected_search_result = self.dropdown.get(picked[0]).split(" - ")[0]

    def add_selected_stock(self):
        '''Add the selected stock to the portfolio.'''
        ticker = self.selected_search_result
        if not ticker:
            self.search_status.config(text="Select a stock from the list first.", fg=COLORS["danger"])
            return

        user_id = self.master.current_user_id
        try:
            existing = self.master.data.get_portfolio_for_ticker(user_id, ticker)
            portfolio_id = existing if existing else self.master.data.create_portfolio(user_id, ticker)
            self.master.data.insert_historical_data(portfolio_id, user_id, ticker)
            self.master.data.update_portfolio_metrics(portfolio_id)
        except Exception as err:
            self.search_status.config(text=f"Could not add stock: {err}", fg=COLORS["danger"])
            return

        self.search_status.config(text=f"{ticker} added/updated successfully.", fg=COLORS["success"])
        self.refresh_portfolio()

    def refresh_portfolio(self):
        '''Refresh the portfolio list.'''
        self.portfolio_list.delete(0, tk.END)
        self.portfolio_items = []
        user_id = self.master.current_user_id

        try:
            rows = self.master.data.get_user_portfolio(user_id)
            ranked = self.master.data._quicksort_by_volatility(rows)
        except Exception as err:
            self.portfolio_list.insert(tk.END, f"Failed to load portfolio: {err}")
            return

        if not ranked:
            self.portfolio_list.insert(tk.END, "No stocks in portfolio yet.")
            return

        self.portfolio_items = ranked
        for idx, item in enumerate(ranked, start=1):
            price = f"{item['currentPrice']:.2f}" if item["currentPrice"] is not None else "N/A"
            vol = f"{item['volatility']:.4f}" if item["volatility"] is not None else "N/A"
            self.portfolio_list.insert(tk.END, f"{idx}. {item['ticker']} | Price: {price} | Volatility: {vol}")

    def delete_selected_stock(self):
        '''Delete the selected stock from the portfolio.'''
        picked = self.portfolio_list.curselection()
        if not picked or not self.portfolio_items:
            self.search_status.config(text="Select a stock from your portfolio first.", fg=COLORS["danger"])
            return

        selected_index = picked[0]
        if selected_index >= len(self.portfolio_items):
            self.search_status.config(text="Select a valid stock entry.", fg=COLORS["danger"])
            return

        item = self.portfolio_items[selected_index]
        ticker = item["ticker"]
        portfolio_id = item["portfolioID"]

        confirmed = messagebox.askyesno(
            "Delete Stock",
            f"Delete {ticker} from your portfolio?",
            parent=self,
        )
        if not confirmed:
            return

        try:
            removed = self.master.data.remove_stock_for_user(self.master.current_user_id, portfolio_id)
        except Exception as err:
            self.search_status.config(text=f"Could not delete stock: {err}", fg=COLORS["danger"])
            return

        if not removed:
            self.search_status.config(text="Could not find that stock for this user.", fg=COLORS["danger"])
            return

        self.search_status.config(text=f"{ticker} deleted from portfolio.", fg=COLORS["success"])
        self.refresh_portfolio()

    def open_selected_stock(self):
        '''Open the detail page for the selected stock.'''
        picked = self.portfolio_list.curselection()
        if not picked or not self.portfolio_items:
            self.search_status.config(text="Select a stock from your portfolio first.", fg=COLORS["danger"])
            return

        index = picked[0]
        if index >= len(self.portfolio_items):
            self.search_status.config(text="Select a valid stock entry.", fg=COLORS["danger"])
            return

        self.master.show_stock_detail_page(self.portfolio_items[index])

    def delete_user_account(self):
        '''Delete the current user account.'''
        user_id = self.master.current_user_id
        username = self.master.current_username
        if user_id is None:
            self.search_status.config(text="No active user session.", fg=COLORS["danger"])
            return

        confirmed = messagebox.askyesno(
            "Delete User",
            f"Delete user '{username}' and all portfolio data?",
            parent=self,
        )
        if not confirmed:
            return

        try:
            self.master.data.delete_user_account(user_id)
        except Exception as err:
            self.search_status.config(text=f"Could not delete user: {err}", fg=COLORS["danger"])
            return

        self.master.current_user_id = None
        self.master.current_username = None
        self.master.show_start_page()

    def search_portfolio(self):
        '''Search for a stock in the portfolio.'''
        query = self.filter_var.get().strip()
        if not query:
            return

        try:
            matches = self.master.data.search_portfolio_tickers(query, self.master.current_user_id)
        except Exception as err:
            self.search_status.config(text=f"Portfolio search failed: {err}", fg=COLORS["danger"])
            return

        if not matches:
            self.search_status.config(text="Ticker not found in your portfolio.", fg=COLORS["danger"])
            return

        target = matches[0].upper()
        for idx in range(self.portfolio_list.size()):
            text = self.portfolio_list.get(idx).upper()
            if f"{target} " in text or f"{target}|" in text:
                self.portfolio_list.selection_clear(0, tk.END)
                self.portfolio_list.selection_set(idx)
                self.portfolio_list.see(idx)
                self.search_status.config(text=f"Found {target} in portfolio.", fg=COLORS["success"])
                return


class StockDetailPage(BasePage):
    '''Stock detail page for viewing individual stock data.'''
    def __init__(self, master, stock_item):
        '''Initialize the stock detail page with data and chart.'''
        super().__init__(master)
        self.content.place_configure(relwidth=0.98, relheight=0.95)

        self.stock_item = stock_item
        self.ticker = stock_item["ticker"]
        self.portfolio_id = stock_item["portfolioID"]
        self.range_var = tk.StringVar(value="1Y")
        self.chart_canvas = None

        wrapper = tk.Frame(self.content, bg=COLORS["bg"])
        wrapper.pack(fill="both", expand=True)

        header = tk.Frame(wrapper, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, 10))

        tk.Button(
            header,
            text="Back to Portfolio",
            command=self.master.show_portfolio_page,
            font=FONT_SMALL,
            bg=COLORS["neutral"],
            fg=COLORS["text"],
            relief="flat",
            bd=0,
            padx=12,
            pady=8,
            activebackground=COLORS["neutral_hover"],
            activeforeground=COLORS["text"],
        ).pack(side="left")

        tk.Label(
            header,
            text=f"Individual Stock Page • {self.ticker}",
            font=FONT_HEADING,
            bg=COLORS["bg"],
            fg=COLORS["text"],
        ).pack(side="left", padx=(10, 0))

        info_card = self.create_card(wrapper, width=980)
        info_card.pack(fill="x", pady=(0, 10))

        self.create_label(info_card, "Abstracted Stock Data", font=FONT_BODY, fg=COLORS["text"], pady=(0, 10))
        self.company_label = tk.Label(info_card, text=f"Company: {self.ticker}", font=FONT_LABEL, bg=COLORS["card"], fg=COLORS["muted"], anchor="w")
        self.company_label.pack(fill="x", pady=(0, 8))

        self.metric_labels = {}
        metric_keys = ["Current Price", "Open", "High", "Low", "Close", "Volume"]
        metric_grid = tk.Frame(info_card, bg=COLORS["card"])
        metric_grid.pack(fill="x")
        for i, key in enumerate(metric_keys):
            lbl = tk.Label(metric_grid, text=f"{key}: N/A", font=FONT_LABEL, bg=COLORS["card"], fg=COLORS["muted"], anchor="w")
            r, c = divmod(i, 3)
            lbl.grid(row=r, column=c, sticky="w", padx=8, pady=5)
            metric_grid.grid_columnconfigure(c, weight=1)
            self.metric_labels[key] = lbl

        chart_card = self.create_card(wrapper, width=980)
        chart_card.pack(fill="both", expand=True)
        self.create_label(chart_card, "Historical Stock Data + Forecast", font=FONT_BODY, fg=COLORS["text"], pady=(0, 10))

        controls = tk.Frame(chart_card, bg=COLORS["card"])
        controls.pack(fill="x", pady=(0, 8))
        tk.Label(controls, text="Range:", font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["text"]).pack(side="left", padx=(0, 6))
        tk.OptionMenu(controls, self.range_var, "1M", "6M", "YTD", "1Y", "ALL", command=lambda _v: self.render_chart()).pack(side="left")
        tk.Button(
            controls,
            text="Refresh Chart",
            command=self.render_chart,
            font=FONT_SMALL,
            bg=COLORS["neutral"],
            fg=COLORS["text"],
            relief="flat",
            bd=0,
            padx=12,
            pady=8,
            activebackground=COLORS["neutral_hover"],
            activeforeground=COLORS["text"],
        ).pack(side="left", padx=(8, 0))

        self.chart_status = tk.Label(chart_card, text="", font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["muted"], anchor="w")
        self.chart_status.pack(fill="x", pady=(0, 8))

        self.chart_host = tk.Frame(chart_card, bg=COLORS["card"])
        self.chart_host.pack(fill="both", expand=True)

        self.load_abstracted_data()
        self.render_chart()

    def _fmt_price(self, value):
        '''Format the price value.'''
        try:
            return f"${float(value):.2f}"
        except Exception:
            return "N/A"

    def _fmt_volume(self, value):
        '''Format the volume value.'''
        try:
            return f"{int(value):,}"
        except Exception:
            return "N/A"

    def load_abstracted_data(self):
        '''Load the stock data from yfinance or database.'''
        latest = None
        company_text = f"Company: {self.ticker}"
        try:
            tk_obj = yf.Ticker(self.ticker)
            info = tk_obj.info
            long_name = info.get("longName") or info.get("shortName")
            if long_name:
                company_text = f"Company: {long_name} ({self.ticker})"
            hist = tk_obj.history(period="5d", interval="1d")
            if not hist.empty:
                latest = hist.iloc[-1]
        except Exception:
            latest = None

        if latest is None:
            self.master.data.cursor.execute(
                """
                SELECT Open, High, Low, Close, Volume
                FROM STOCK_PLOTTING
                WHERE portfolioID = ?
                ORDER BY DateID DESC
                LIMIT 1
                """,
                (self.portfolio_id,),
            )
            row = self.master.data.cursor.fetchone()
            if row:
                latest = {
                    "Open": row[0],
                    "High": row[1],
                    "Low": row[2],
                    "Close": row[3],
                    "Volume": row[4],
                }

        self.company_label.config(text=company_text)
        if latest is None:
            self.metric_labels["Current Price"].config(text="Current Price: N/A")
            self.metric_labels["Open"].config(text="Open: N/A")
            self.metric_labels["High"].config(text="High: N/A")
            self.metric_labels["Low"].config(text="Low: N/A")
            self.metric_labels["Close"].config(text="Close: N/A")
            self.metric_labels["Volume"].config(text="Volume: N/A")
            return

        close_val = latest["Close"] if isinstance(latest, dict) else latest.get("Close")
        self.metric_labels["Current Price"].config(text=f"Current Price: {self._fmt_price(close_val)}")
        self.metric_labels["Open"].config(text=f"Open: {self._fmt_price(latest['Open'] if isinstance(latest, dict) else latest.get('Open'))}")
        self.metric_labels["High"].config(text=f"High: {self._fmt_price(latest['High'] if isinstance(latest, dict) else latest.get('High'))}")
        self.metric_labels["Low"].config(text=f"Low: {self._fmt_price(latest['Low'] if isinstance(latest, dict) else latest.get('Low'))}")
        self.metric_labels["Close"].config(text=f"Close: {self._fmt_price(close_val)}")
        self.metric_labels["Volume"].config(text=f"Volume: {self._fmt_volume(latest['Volume'] if isinstance(latest, dict) else latest.get('Volume'))}")

    def render_chart(self):
        '''Render the stock chart with historical data and forecast.'''
        plotter = StockDataPlotter(DB_PATH)
        fig = plotter.build_portfolio_figure(
            portfolio_id=self.portfolio_id,
            ticker_label=self.ticker,
            range_label=self.range_var.get(),
            include_forecast=True,
            future_days=30,
        )
        self.chart_status.config(text=plotter.last_status)

        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()

        self.chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_host)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)


if __name__ == "__main__":
    # Run the main application
    app = MarketAnalysisApp()
    app.mainloop()





"""
BEGIN PortfolioSearchProcess

    INPUT searchTicker
    
    // Start of the loop
    FOR EACH item IN portfolioList
        
        // 1. Check if we have more items to look at
        IF all items have been checked (End of list reached) THEN
            DISPLAY "Error: Ticker Not Found"
            EXIT Process
        END IF

        // 2. Compare the current item
        IF currentItem.ticker EQUALS searchTicker THEN
            HIGHLIGHT item FOR user
            EXIT Process
        ELSE
            // 3. Move forward if no match
            MOVE to next item in list
            REPEAT loop
        END IF

    END FOR

END PortfolioSearchProcess"""