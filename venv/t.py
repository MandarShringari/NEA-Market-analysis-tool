'''import sqlite3
import yfinance as yf

class DataRetrieval:
    def __init__(self, db_path):
        self.db_path = db_path
        self.connect_db = sqlite3.connect(db_path)
        self.cursor = self.connect_db.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON;")

    def stock_search(self, ticker):
        query = """SELECT * FROM STOCK_LIST WHERE tickername LIKE ? OR companyname LIKE ?;"""
        like_value = f"%{ticker}%"
        #Parameterised queries were used to improve security and prevent malicious SQL input.
        self.cursor.execute(query, (like_value, like_value))
        results = self.cursor.fetchall()
        # Use ticker from database result instead of raw user input
        if results:
            db_ticker = results[0][1]  
            self.company = yf.Ticker(db_ticker)
            try:
                # prepares an API request and safely retrieves the ticker symbol
                self.company_name = self.company.info.get('symbol', None)
            except Exception:
                self.company_name = None
        else:
            self.company_name = None
        return results

    def ensure_portfolio_exists(self, portfolioID, ticker):
        # Check if portfolio exists
        self.cursor.execute(
            "SELECT 1 FROM PORTFOLIO WHERE portfolioID = ?;",
            (portfolioID,)
        )
        exists = self.cursor.fetchone()

        if exists:
            return

        # Ensure at least one user exists (minimal safe default)
        self.cursor.execute("SELECT userID FROM USER LIMIT 1;")
        user = self.cursor.fetchone()

        if user is None:
            self.cursor.execute(
                "INSERT INTO USER (username, salt, hashedPassword) VALUES (?, ?, ?);",
                ("default_user", 0, "placeholder")
            )
            user_id = self.cursor.lastrowid
        else:
            user_id = user[0]

        # Create the missing portfolio
        self.cursor.execute(
            """
            INSERT INTO PORTFOLIO (userID, ticker, stockName)
            VALUES (?, ?, ?);
            """,
            (user_id, ticker, ticker)
        )

        self.connect_db.commit()

    def insert_historical_data(self, portfolioID, ticker):
        # Ensure FK target exists before inserting historical data
        self.ensure_portfolio_exists(portfolioID, ticker)
        # Use yfinance Ticker object (more stable than download)
        ticker_obj = yf.Ticker(ticker)

        # Get historical price data
        hist = ticker_obj.history(period="1y", interval="1d")

        # Guard against empty results
        if hist.empty:
            raise ValueError(f"No historical data returned for ticker: {ticker}")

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

    def close(self):
        self.connect_db.close()
        
        

db_path = "/Users/veereshshringari/Documents/Mandar Project /NEA Project/marketanalysis_2.db"

# Tables MUST already exist before this runs
q = DataRetrieval(db_path)
q.insert_historical_data(portfolioID=1, ticker="AAPL")
q.close()'''







'''import time
import pandas as pd 
import yfinance as yf 
import plotly.graph_objects as go
import sqlite3
#basic idea of sketching would work 
class Stockdata ():
    def __init__(self):
        con = sqlite3.connect('marketanalysis_2.db')
        self.df = pd.read_sql_query("SELECT DateID,Open,High,Low,Close FROM STOCK_PLOTTING",con)
        self.fig = go.Figure(data=[go.Candlestick(x=self.df['DateID'],
                open=self.df['Open'],
                high=self.df['High'],
                low=self.df['Low'],
                close=self.df['Close'])])
        self.fig.show()
    def updated_plotting(self):
        while True:
           time.sleep(1)
           target = yf.Ticker("AAPL")
           self.current_price = target.fast_info['last_price']
Stockdata()'''



'''import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score

class Regression:
    def __init__ (self):
        self.conn = sqlite3.connect("marketanalysis_2.db")
        # links to the data in the database 
        self.portfolio_id = 1  
        self.query = """
        SELECT DateID, Close
        FROM STOCK_PLOTTING
        WHERE portfolioID = ?
        ORDER BY DateID ASC
        """
    def preprocessing (self):
        self.df = pd.read_sql_query(self.query, self.conn, params=(self.portfolio_id,))
        self.conn.close()
        if self.df.empty:
            raise ValueError("No stock data found for the selected portfolio.")
        self.df["DateID"] = pd.to_datetime(self.df["DateID"], errors="coerce")
        self.df = self.df.dropna(subset=["DateID"]).reset_index(drop=True)
        self.df['Prev_Close'] = self.df['Close'].shift(1)
        self.df = self.df.dropna().reset_index(drop=True)
        if len(self.df) < 2:
            raise ValueError("Not enough rows to train the regression model.")
        
    def model_training(self):
        X = self.df[['Prev_Close']].values
        y = self.df['Close'].values
        split_index = int(len(X) * 0.8)
        if split_index == 0 or split_index >= len(X):
            raise ValueError("Not enough data to create train/test split.")
        X_train, X_test = X[:split_index], X[split_index:]
        y_train, y_test = y[:split_index], y[split_index:]

        self.model = LinearRegression()
        self.model.fit(X_train, y_train)
        y_pred = self.model.predict(X_test)

        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        print("Model Evaluation")
        print(f"Mean Squared Error: {mse:.4f}")
        print(f"R^2 Score: {r2:.4f}")

    def closingprice_predict(self):
        self.future_days = 7
        self.future_predictions = []
        last_close = self.df['Close'].iloc[-1]
        for _ in range(self.future_days):
            next_price = self.model.predict(np.array([[last_close]]))[0]
            self.future_predictions.append(next_price)
            last_close = next_price  # recursive prediction

    def plotting_prediction(self):
        plt.figure()

        # plot historical data using DateID
        plt.plot(self.df['DateID'], self.df['Close'], label="Historical Closing Price")

        # Generate future dates from the final observed date.
        last_date = self.df['DateID'].iloc[-1]
        future_dates = pd.date_range(
            start=last_date + pd.Timedelta(days=1),
            periods=self.future_days,
            freq="D"
        )

        plt.plot(
            future_dates,
            self.future_predictions,
            linestyle='dashed',
            label="Predicted Closing Price (7 Days)"
        )

        plt.xlabel("Date")
        plt.ylabel("Closing Price")
        plt.title("Stock Closing Price Prediction (7 Days Ahead)")
        plt.legend()
        plt.grid(True)
        plt.show()

        print("\nNext 7 Days Predicted Closing Prices:")
        for i, price in enumerate(self.future_predictions, start=1):
            print(f"Day {i}: {price:.2f}")


if __name__ == "__main__":
    model = Regression()
    model.preprocessing()
    model.model_training()
    model.closingprice_predict()
    model.plotting_prediction()'''



import sqlite3
import math
import statistics

class Volatility:

    def __init__(self, db_path):
        self.db_path = db_path
        self.prices = self.load_prices()
        self.returns = self.calculate_log_returns()

    def load_prices(self):
        """Load Apple (AAPL) closing prices from the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT s.Close
            FROM STOCK_PLOTTING s
            JOIN PORTFOLIO p ON p.portfolioID = s.portfolioID
            WHERE p.ticker = 'AAPL'
            ORDER BY s.DateID ASC
        """)

        prices = [row[0] for row in cursor.fetchall()]
        conn.close()

        return prices

    def calculate_log_returns(self):
        """Calculate log returns"""
        returns = []

        for i in range(1, len(self.prices)):
            r = math.log(self.prices[i] / self.prices[i-1])
            returns.append(r)

        return returns

    def calculate_volatility(self):
        """Calculate annualised volatility"""
        std_dev = statistics.stdev(self.returns)
        volatility = std_dev * math.sqrt(252)
        return volatility


if __name__ == "__main__":

    DATABASE_PATH = "marketanalysis_2.db"

    vol = Volatility(DATABASE_PATH)

    print("Number of prices:", len(vol.prices))
    print("Annualised volatility:", vol.calculate_volatility())