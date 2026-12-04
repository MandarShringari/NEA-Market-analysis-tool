import sqlite3
import yfinance as yf
from volatlilty_caluclator import Volatlity

class DataRetrieval:
    # This class handles all the data retrieval and manipulation for our market analysis app
    def __init__(self, db_path):
        """Initializes the database connection."""
        # Set up the database connection and cursor
        self.db_path = db_path
        self.connect_db = sqlite3.connect(db_path)
        self.cursor = self.connect_db.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON;")

    def stock_search(self, ticker):
        """Searches for stocks in the STOCK_LIST table through database queries."""
        # This method searches for stocks in the STOCK_LIST table based on ticker or company name
        query = """
        SELECT DISTINCT tickername, companyname
        FROM STOCK_LIST
        WHERE tickername LIKE ? OR companyname LIKE ?;
        """
        like_value = f"%{ticker}%"

        # I used parameterised queries to make it more secure
        self.cursor.execute(query, (like_value, like_value))
        results = self.cursor.fetchall()

        # I get the ticker from the database instead of using raw user input
        if results:
            db_ticker = results[0][0]
            self.company = yf.Ticker(db_ticker)
            try:
                self.company_name = self.company.info.get("symbol", None)
            except Exception:
                self.company_name = None
        else:
            self.company_name = None

        return results

    def search_portfolio_tickers(self, ticker_query="", user_id=None):
        """Searches for tickers in the user's portfolio."""
        # This searches for tickers already in the user's portfolio
        # If user_id is given, it only returns that user's tickers
        like_value = f"%{ticker_query.upper()}%"

        if user_id is None:
            query = """
            SELECT DISTINCT ticker
            FROM PORTFOLIO
            WHERE UPPER(ticker) LIKE ?
            ORDER BY ticker ASC;
            """
            self.cursor.execute(query, (like_value,))
        else:
            query = """
            SELECT DISTINCT ticker
            FROM PORTFOLIO
            WHERE userID = ?
              AND UPPER(ticker) LIKE ?
            ORDER BY ticker ASC;
            """
            self.cursor.execute(query, (user_id, like_value))

        return [row[0] for row in self.cursor.fetchall()]

    def get_portfolio_for_ticker(self, user_id, ticker):
        """Gets the portfolio ID for a specific ticker and user."""
        self.cursor.execute(
            """
            SELECT portfolioID
            FROM PORTFOLIO
            WHERE userID = ? AND UPPER(ticker) = UPPER(?)
            ORDER BY portfolioID ASC
            LIMIT 1;
            """,
            (user_id, ticker)
        )
        row = self.cursor.fetchone()
        return row[0] if row else None

    def ensure_portfolio_exists(self, portfolioID, user_id, ticker):
        """Ensures the portfolio entry exists before adding data."""
        self.cursor.execute(
            "SELECT userID, ticker FROM PORTFOLIO WHERE portfolioID = ?;",
            (portfolioID,)
        )
        exists = self.cursor.fetchone()

        if exists:
            existing_user_id, existing_ticker = exists
            if existing_user_id != user_id or existing_ticker.upper() != ticker.upper():
                raise ValueError(
                    f"portfolioID {portfolioID} belongs to {existing_ticker} for another user or ticker."
                )
            return

        self.cursor.execute(
            """
            INSERT INTO PORTFOLIO (portfolioID, userID, ticker, stockName)
            VALUES (?, ?, ?, ?);
            """,
            (portfolioID, user_id, ticker, ticker)
        )

        self.connect_db.commit()

    def create_portfolio(self, user_id, ticker):
        """Creates a new portfolio entry for a user and ticker."""
        self.cursor.execute(
            """
            INSERT INTO PORTFOLIO (userID, ticker, stockName)
            VALUES (?, ?, ?);
            """,
            (user_id, ticker, ticker)
        )
        self.connect_db.commit()
        return self.cursor.lastrowid

    def insert_historical_data(self, portfolioID, user_id, ticker):
        """Inserts historical stock data from yfinance into the database."""
        # This inserts historical stock data from yfinance into the database
        # First, make sure the portfolio exists
        self.ensure_portfolio_exists(portfolioID, user_id, ticker)
        # I use yfinance Ticker object because it's more stable
        ticker_obj = yf.Ticker(ticker)

        # Get historical price data for the last year
        hist = ticker_obj.history(period="1y", interval="1d")

        # Check if we got any data
        if hist.empty:
            raise ValueError(
                f"Invalid ticker or no historical data available for '{ticker}'."
            )
        insert_query = """
            INSERT OR IGNORE INTO STOCK_PLOTTING
            (DateID, portfolioID, Open, Close, High, Low, Volume)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """
        rows = []
        for date, row in hist.iterrows():
            rows.append((
                date.date(),                 # DateID
                int(portfolioID),             # portfolioID (FK + PK)
                float(row["Open"]),
                float(row["Close"]),
                float(row["High"]),
                float(row["Low"]),
                float(row["Volume"])
            ))
        try:
            self.cursor.executemany(insert_query, rows)
            self.connect_db.commit()
            print("Inserted/ignored rows attempted:", len(rows))

            self.cursor.execute(
                "SELECT COUNT(*) FROM STOCK_PLOTTING WHERE portfolioID=?;",
                (portfolioID,)
            )
            print("Rows now in DB for portfolio:", self.cursor.fetchone()[0])
        except sqlite3.IntegrityError as e:
            raise RuntimeError(f"Insert failed due to constraints: {e}")

    def _get_closing_prices(self, portfolioID):
        """Helper method to get closing prices for a portfolio."""
        self.cursor.execute(
            """
            SELECT Close
            FROM STOCK_PLOTTING
            WHERE portfolioID = ?
            ORDER BY DateID ASC;
            """,
            (portfolioID,)
        )
        return [float(row[0]) for row in self.cursor.fetchall()]
    
    # I added the function to calculate the volatility and update portfolio metrics
    def calculate_latest_volatility(self, portfolioID, window=30):
        """Calculates the latest volatility for a portfolio."""
        prices = self._get_closing_prices(portfolioID)
        return Volatlity.latest_from_prices(prices, window=window)

    def update_portfolio_metrics(self, portfolioID):
        """Updates the current price and volatility in the portfolio table."""
        prices = self._get_closing_prices(portfolioID)
        current_price = prices[-1] if prices else None
        volatility = self.calculate_latest_volatility(portfolioID)

        self.cursor.execute(
            """
            UPDATE PORTFOLIO
            SET currentPrice = ?,
                volatility = ?,
                timestamp = CURRENT_TIMESTAMP
            WHERE portfolioID = ?;
            """,
            (current_price, volatility, portfolioID)
        )
        self.connect_db.commit()
        return current_price, volatility

    def get_user_portfolio(self, user_id):
        """Retrieves all portfolio items for a user."""
        self.cursor.execute(
            """
            SELECT portfolioID, ticker, stockName, currentPrice, volatility, timestamp
            FROM PORTFOLIO
            WHERE userID = ?;
            """,
            (user_id,)
        )
        rows = self.cursor.fetchall()
        return [
            {
                "portfolioID": row[0],
                "ticker": row[1],
                "stockName": row[2],
                "currentPrice": row[3],
                "volatility": row[4],
                "timestamp": row[5],
            }
            for row in rows
        ]

    def _quicksort_by_volatility(self, items):
        """Sorts portfolio items by volatility using quicksort."""
        if len(items) <= 1:
            return items
        pivot = items[len(items) // 2]
        pivot_vol = pivot["volatility"] if pivot["volatility"] is not None else -1.0

        higher = []
        equal = []
        lower = []
        for item in items:
            item_vol = item["volatility"] if item["volatility"] is not None else -1.0
            if item_vol > pivot_vol:
                higher.append(item)
            elif item_vol < pivot_vol:
                lower.append(item)
            else:
                equal.append(item)
        return self._quicksort_by_volatility(higher) + equal + self._quicksort_by_volatility(lower)
    def print_portfolio_section_with_ranking(self, user_id):
        """Prints the portfolio ranked by volatility."""
        portfolio_rows = self.get_user_portfolio(user_id)
        ranked_rows = self._quicksort_by_volatility(portfolio_rows)

        print("\n=== PORTFOLIO SECTION (Ranked by Volatility using Quicksort) ===")
        if not ranked_rows:
            print("No stocks in portfolio.")
            return

        for rank, item in enumerate(ranked_rows, start=1):
            vol_text = f"{item['volatility']:.6f}" if item["volatility"] is not None else "N/A"
            price_text = f"{item['currentPrice']:.2f}" if item["currentPrice"] is not None else "N/A"
            print(
                f"{rank}. {item['ticker']} | PortfolioID: {item['portfolioID']} | "
                f"Price: {price_text} | Volatility: {vol_text}"
            )     

    def remove_stock(self, portfolioID):
        """Removes a stock from the portfolio and its plotting data."""
        # This removes a stock from the portfolio and its plotting data
        self.cursor.execute("DELETE FROM PORTFOLIO WHERE portfolioID = ?;", (portfolioID,))
        self.cursor.execute("DELETE FROM STOCK_PLOTTING WHERE portfolioID = ?;", (portfolioID,))
        self.connect_db.commit()

    def remove_stock_for_user(self, user_id, portfolioID):
        """Removes a stock for a specific user."""
        self.cursor.execute(
            """
            SELECT 1
            FROM PORTFOLIO
            WHERE portfolioID = ?
              AND userID = ?
            LIMIT 1;
            """,
            (portfolioID, user_id),
        )
        if self.cursor.fetchone() is None:
            return False

        self.cursor.execute("DELETE FROM STOCK_PLOTTING WHERE portfolioID = ?;", (portfolioID,))
        self.cursor.execute("DELETE FROM PORTFOLIO WHERE portfolioID = ? AND userID = ?;", (portfolioID, user_id))
        self.connect_db.commit()
        return True

    def delete_user_account(self, user_id):
        """Deletes a user's entire account and all their data."""
        self.cursor.execute("SELECT portfolioID FROM PORTFOLIO WHERE userID = ?;", (user_id,))
        portfolio_ids = [row[0] for row in self.cursor.fetchall()]

        for portfolio_id in portfolio_ids:
            self.cursor.execute("DELETE FROM STOCK_PLOTTING WHERE portfolioID = ?;", (portfolio_id,))

        self.cursor.execute("DELETE FROM PORTFOLIO WHERE userID = ?;", (user_id,))
        self.cursor.execute("DELETE FROM USER WHERE userID = ?;", (user_id,))
        self.connect_db.commit()
        return True

    def close(self):
        """Closes the database connection."""
        # This closes the database connection
        self.connect_db.close()
