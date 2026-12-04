import sqlite3
import os
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score
from pandas.tseries.holiday import USFederalHolidayCalendar
from pandas.tseries.offsets import CustomBusinessDay

class Regression:
    """
    The class for performing linear regression on stock closing prices to predict future values.
    """
    def __init__(self, db_path=None, portfolio_id=1, future_days=30):
        """
        Initializes the regression model with database path, portfolio ID, and prediction days.
        """
        self.db_path = db_path or self._default_db_path()
        self.conn = sqlite3.connect(self.db_path)
        self.future_days = future_days
        self.portfolio_id = portfolio_id
        self.query = """
        SELECT DateID, Close
        FROM STOCK_PLOTTING
        WHERE portfolioID = ?
        ORDER BY DateID ASC
        """
        self.trading_day_offset = CustomBusinessDay(calendar=USFederalHolidayCalendar())  # I use this to generate only trading days for predictions

    def _default_db_path(self):
        """
        Determines the default database path by checking local and parent directories.
        """
        local = os.path.join(os.getcwd(), "marketanalysis_2.db")
        parent = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "marketanalysis_2.db"))
        if os.path.exists(local):
            return local
        return parent
    def preprocessing(self):
        """
        Loads and preprocesses stock data from the database, adding previous close prices.
        """
        self.df = pd.read_sql_query(self.query, self.conn, params=(self.portfolio_id,))
        self.conn.close()
        if self.df.empty:
            raise ValueError("No stock data found for the selected portfolio.")
        self.df["DateID"] = pd.to_datetime(self.df["DateID"], errors="coerce")
        self.df = self.df.dropna(subset=["DateID"]).reset_index(drop=True)
        self.df['Prev_Close'] = self.df['Close'].shift(1)  # I shift close prices to create lag feature for regression
        self.df = self.df.dropna().reset_index(drop=True)
        if len(self.df) < 2:
            raise ValueError("Not enough rows to train the regression model.")
    def model_training(self):
        """
        Trains a linear regression model on the preprocessed data and evaluates it.
        """
        X = self.df[['Prev_Close']].values  # I use previous close as the feature for simplicity
        y = self.df['Close'].values
        split_index = int(len(X) * 0.8)  # 80-20 train-test split, a common choice
        if split_index == 0 or split_index >= len(X):
            raise ValueError("Not enough data to create train/test split.")
        X_train, X_test = X[:split_index], X[split_index:]
        y_train, y_test = y[:split_index], y[split_index:]

        self.model = LinearRegression()  # I choose linear regression for its simplicity and interpretability
        self.model.fit(X_train, y_train)
        y_pred = self.model.predict(X_test)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        print("Model Evaluation")
        print(f"Mean Squared Error: {mse:.4f}")
        print(f"R^2 Score: {r2:.4f}")
        return {"mse": mse, "r2": r2}
    def closingprice_predict(self):
        """
        Generates future closing price predictions using recursive forecasting.
        """
        self.future_predictions = []
        last_close = self.df['Close'].iloc[-1]
        for _ in range(self.future_days):
            next_price = self.model.predict(np.array([[last_close]]))[0]  # I use recursive prediction to chain forecasts
            self.future_predictions.append(next_price)
            last_close = next_price  # Update for next prediction

    def get_future_prediction_frame(self):
        """
        Creates a DataFrame with future dates and predicted closing prices.
        """
        if not hasattr(self, "future_predictions"):
            raise ValueError("Run closingprice_predict() before requesting prediction data.")
        last_date = self.df['DateID'].iloc[-1]
        self.future_dates = pd.date_range(
            start=last_date + self.trading_day_offset,
            periods=self.future_days,
            freq=self.trading_day_offset  # I use business days to skip weekends and holidays
        )
        return pd.DataFrame({
            "DateID": self.future_dates,
            "PredictedClose": self.future_predictions,
        })

    def run(self):
        """
        Executes the full regression pipeline: preprocessing, training, prediction, and returns results.
        """
        self.preprocessing()
        metrics = self.model_training()
        self.closingprice_predict()
        predictions = self.get_future_prediction_frame()
        return predictions, metrics

    def print_predictions(self):
        """
        Prints the future predicted closing prices in a readable format.
        """
        if not hasattr(self, "future_dates"):
            self.get_future_prediction_frame()
        print(f"\nNext {self.future_days} Trading Days Predicted Closing Prices:")
        for i, (date, price) in enumerate(zip(self.future_dates, self.future_predictions), start=1):
            print(f"Day {i} ({date.date()}): {price:.2f}")

if __name__ == "__main__":
    model = Regression()
    model.run()
    model.print_predictions()



'''
# Hashing the password
FUNCTION hashPassword(password)
    salt = generateRandomString(16)
    combined = concatenate(password, salt)
    hashValue = SHA256(combined)
    storedValue = concatenate(salt, "$", hashValue)
    RETURN storedValue
END FUNCTION

# Verifying the password
FUNCTION verifyPassword(inputPassword, storedValue)
    splitValues = split(storedValue, "$")
    salt = splitValues[0]
    storedHash = splitValues[1]

    combined = concatenate(inputPassword, salt)
    newHash = SHA256(combined)

    IF newHash = storedHash THEN
        RETURN True
    ELSE
        RETURN False
    END IF
END FUNCTION'''