import os
import sqlite3
from datetime import datetime, timedelta

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import yfinance as yf
from matplotlib.patches import Rectangle

from regression import Regression


class StockDataPlotter:
    """
    A class for plotting stock data using candlestick charts from SQLite or Yahoo Finance.
    """

    def __init__(self, db_path="marketanalysis_2.db"):
        """
        Initializes the plotter with database path and empty data frame.
        """
        self.db_path = self._resolve_db_path(db_path)
        self.df = pd.DataFrame()
        self.last_status = "Ready"

    def _resolve_db_path(self, db_path):
        """
        Resolves the database path by checking absolute, local, or fallback locations.
        """
        if os.path.isabs(db_path):
            return db_path

        local = os.path.join(os.getcwd(), db_path)
        if os.path.exists(local):
            return local

        fallback = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", db_path))
        return fallback

    def load_from_sqlite(self, portfolio_id=None):
        """
        Loads stock data from SQLite database, optionally filtered by portfolio ID.
        """
        try:
            con = sqlite3.connect(self.db_path)
            if portfolio_id is None:
                query = """
                    SELECT DateID, Open, High, Low, Close
                    FROM STOCK_PLOTTING
                    ORDER BY DateID
                """
                self.df = pd.read_sql_query(query, con)
            else:
                query = """
                    SELECT DateID, Open, High, Low, Close
                    FROM STOCK_PLOTTING
                    WHERE portfolioID = ?
                    ORDER BY DateID
                """
                self.df = pd.read_sql_query(query, con, params=(portfolio_id,))
            con.close()
        except Exception as exc:
            self.df = pd.DataFrame()
            self.last_status = f"SQLite load failed: {exc}"
            return

        if self.df.empty:
            self.last_status = "No rows found in STOCK_PLOTTING."
            return

        self.df["DateID"] = pd.to_datetime(self.df["DateID"], errors="coerce")
        self.df = self.df.dropna(subset=["DateID", "High"]).sort_values("DateID")
        self.last_status = f"Loaded {len(self.df)} rows from SQLite."
    def fetch_from_yfinance(self, ticker):
        """
        Fetches stock data from Yahoo Finance for the given ticker.
        """
        try:
            downloaded = yf.Ticker(ticker).history(period="10y", interval="1d")
            if downloaded.empty:
                self.last_status = f"No Yahoo data for ticker: {ticker}"
                return

            downloaded = downloaded.reset_index()
            self.df = downloaded[["Date", "Open", "High", "Low", "Close"]].rename(columns={"Date": "DateID"})
            self.df["DateID"] = pd.to_datetime(self.df["DateID"], errors="coerce")
            self.df = self.df.dropna(subset=["DateID", "High"]).sort_values("DateID")
            self.last_status = f"Loaded {len(self.df)} rows from Yahoo for {ticker}."
        except Exception as exc:
            self.last_status = f"Yahoo load failed: {exc}"

    def get_filtered_data(self, range_label="ALL"):
        """
        Filters the data based on the specified date range label.
        """
        if self.df.empty:
            return self.df

        end_date = self.df["DateID"].max()
        label = range_label.upper()

        if label == "1M":
            start_date = end_date - timedelta(days=30)
        elif label == "6M":
            start_date = end_date - timedelta(days=182)
        elif label == "YTD":
            start_date = datetime(end_date.year, 1, 1)
        elif label == "1Y":
            start_date = end_date - timedelta(days=365)
        else:
            return self.df

        return self.df[self.df["DateID"] >= start_date]

    def build_figure(self, range_label="ALL", ticker_label=None, forecast_df=None):
        """
        Builds a candlestick chart figure with optional forecast data.
        """
        fig, ax = plt.subplots(figsize=(9, 4.8), dpi=100)  # I set a fixed size for consistency across displays

        if self.df.empty:
            ax.set_title("No data available")
            return fig

        plot_df = self.get_filtered_data(range_label)
        if plot_df.empty:
            ax.set_title("No data available for selected range")
            return fig

        date_nums = mdates.date2num(plot_df["DateID"].to_numpy())  # Convert dates to numbers for matplotlib plotting
        if len(date_nums) > 1:
            candle_width = min(0.8, (date_nums[1] - date_nums[0]) * 0.7)  # I calculate width based on date spacing to avoid overlap
        else:
            candle_width = 0.6  # Default width for single data point

        for x, open_p, high_p, low_p, close_p in zip(
            date_nums,
            plot_df["Open"],
            plot_df["High"],
            plot_df["Low"],
            plot_df["Close"],
        ):
            up_candle = close_p >= open_p  # Green for up, red for down candles
            color = "green" if up_candle else "red"

            ax.vlines(x, low_p, high_p, color=color, linewidth=1)  # Draw the wick (high-low line)
            body_bottom = min(open_p, close_p)
            body_height = abs(close_p - open_p)
            if body_height == 0:
                body_height = 0.001  # I added a tiny height to make doji candles visible

            rect = Rectangle(
                (x - candle_width / 2, body_bottom),
                candle_width,
                body_height,
                facecolor=color,
                edgecolor=color,
                alpha=0.75,  # Semi-transparent for better layering
            )
            ax.add_patch(rect)  # Add the candle body

        # Highlight peak and dip for easier interpretation.
        peak_idx = plot_df["High"].idxmax()
        dip_idx = plot_df["Low"].idxmin()
        peak_row = plot_df.loc[peak_idx]
        dip_row = plot_df.loc[dip_idx]
        ax.scatter(
            mdates.date2num(pd.to_datetime(peak_row["DateID"])),
            peak_row["High"],
            color="green",
            s=55,
            marker="^",
            label="Peak",
            zorder=5,  # I used zorder to ensure the markers are on top
        )
        ax.scatter(
            mdates.date2num(pd.to_datetime(dip_row["DateID"])),
            dip_row["Low"],
            color="red",
            s=55,
            marker="v",
            label="Dip",
            zorder=5,
        )

        x_min = float(date_nums.min())
        x_max = float(date_nums.max())
        y_min = float(plot_df["Low"].min())
        y_max = float(plot_df["High"].max())

        if forecast_df is not None and not forecast_df.empty:
            forecast_x = mdates.date2num(pd.to_datetime(forecast_df["DateID"]).to_numpy())
            ax.plot(
                forecast_x,
                forecast_df["PredictedClose"],
                linestyle="--",
                linewidth=2,
                color="#1f77b4",
                label="Predicted Closing Price",
            )  # Dashed line for forecast to distinguish from actual data
            x_min = min(x_min, float(forecast_x.min()))
            x_max = max(x_max, float(forecast_x.max()))
            y_min = min(y_min, float(forecast_df["PredictedClose"].min()))
            y_max = max(y_max, float(forecast_df["PredictedClose"].max()))  # Adjust axes to include forecast range

        title_ticker = f"{ticker_label} " if ticker_label else ""
        ax.set_title(f"{title_ticker}Candlestick Chart ({range_label.upper()})")
        ax.set_xlabel("Date")
        ax.set_ylabel("Price")
        ax.xaxis_date()  # Tells matplotlib that this is a date axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))  # Format dates as Year-Month

        x_pad = candle_width * 2  # Padding to prevent the candles from touching edges
        y_pad = max((y_max - y_min) * 0.05, 0.01)  # 5% padding or minimum 0.01
        ax.set_xlim(x_min - x_pad, x_max + x_pad)
        ax.set_ylim(y_min - y_pad, y_max + y_pad)

        fig.autofmt_xdate()  # Automatically format x-axis dates for readability
        ax.grid(True, alpha=0.3)  # Light grid for reference
        ax.legend(loc="best")  # Place legend in best position
        fig.tight_layout()  # Adjust layout to fit everything nicely
        return fig

    def build_portfolio_figure(
        self,
        portfolio_id,
        ticker_label=None,
        range_label="ALL",
        include_forecast=True,
        future_days=30,
    ):
        """
        Builds a portfolio figure with optional regression forecast.
        """
        self.load_from_sqlite(portfolio_id=portfolio_id)
        if self.df.empty:
            return self.build_figure(range_label=range_label, ticker_label=ticker_label)

        forecast_df = None
        if include_forecast:
            try:
                model = Regression(
                    db_path=self.db_path,
                    portfolio_id=portfolio_id,
                    future_days=future_days,
                )
                forecast_df, _ = model.run()
            except Exception as exc:
                self.last_status = f"{self.last_status} Regression skipped: {exc}"

        return self.build_figure(range_label=range_label, ticker_label=ticker_label, forecast_df=forecast_df)

    def show_plot(self, range_label="ALL", ticker="AAPL"):
        """
        Displays the candlestick plot for the specified range and ticker.
        """
        self.load_from_sqlite()
        if self.df.empty:
            self.fetch_from_yfinance(ticker)

        fig = self.build_figure(range_label=range_label, ticker_label=ticker)
        fig.show()
        plt.show()


def prompt_range_label():
    """
    Prompts the user to select a date range label.
    """
    valid_ranges = {"1M", "6M", "YTD", "1Y", "ALL"}
    selected = input("Choose date range (1M, 6M, YTD, 1Y, ALL): ").strip().upper()
    if selected in valid_ranges:
        return selected
    print("Invalid range, defaulting to ALL.")
    return "ALL"


if __name__ == "__main__":
    plotter = StockDataPlotter()
    chosen_range = prompt_range_label()
    plotter.show_plot(range_label=chosen_range, ticker="AAPL")
