import math
import statistics
import sqlite3

class Volatlity:
    '''Class for calculating volatility from database prices.'''
    def __init__(self, db_path, ticker):
        '''Initialize the class with database path and ticker.'''
        # Set database path and ticker
        self.db_path = db_path
        self.ticker = ticker
        # Load closing prices from database
        self.closing_prices = self._load_closing_prices_from_db()
        # Calculate logarithmic returns
        self.log_returns = self._calculate_log_returns()

    def _load_closing_prices_from_db(self):
        '''Load closing prices from database, trying different tables if needed.'''
        # Connect to database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if 'stock_prices' table exists
        cursor.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='stock_prices';"
        )
        has_stock_prices = cursor.fetchone() is not None

        if has_stock_prices:
            # Query the stock_prices table
            cursor.execute(
                """
                SELECT close_price
                FROM stock_prices
                WHERE ticker = ?
                ORDER BY date ASC
                """,
                (self.ticker,),
            )
            prices = [row[0] for row in cursor.fetchall()]
        else:
            # Fall back to STOCK_PLOTTING table
            cursor.execute(
                """
                SELECT s.Close
                FROM STOCK_PLOTTING s
                JOIN PORTFOLIO p ON p.portfolioID = s.portfolioID
                WHERE p.ticker = ?
                ORDER BY s.DateID ASC
                """,
                (self.ticker,),
            )
            prices = [row[0] for row in cursor.fetchall()]

        # Close connection
        conn.close()
        if not prices:
            raise ValueError(
                f"No closing prices found for ticker '{self.ticker}' in database '{self.db_path}'."
            )
        return prices

    def _calculate_log_returns(self):
        '''Compute logarithmic returns from closing prices.'''
        returns = []
        for i in range(1, len(self.closing_prices)):
            # Skip invalid prices
            if self.closing_prices[i - 1] <= 0 or self.closing_prices[i] <= 0:
                continue
            # Calculate log return
            r = math.log(self.closing_prices[i] / self.closing_prices[i - 1])
            returns.append(r)
        return returns


    @staticmethod
    def _log_returns_from_prices(prices):
        '''Calculate log returns from a list of prices.'''
        returns = []
        for i in range(1, len(prices)):
            prev_price = prices[i - 1]
            curr_price = prices[i]
            if prev_price <= 0 or curr_price <= 0:
                continue
            returns.append(math.log(curr_price / prev_price))
        return returns

    @staticmethod
    def rolling_from_prices(prices, window=30):
        '''Compute rolling volatilities from prices using specified window.'''
        log_returns = Volatlity._log_returns_from_prices(prices)
        if len(log_returns) < window:
            return []

        volatilities = []
        for i in range(window, len(log_returns) + 1):
            window_slice = log_returns[i - window:i]
            if len(window_slice) < 2:
                continue
            std_dev = statistics.stdev(window_slice)
            annualised_vol = std_dev * math.sqrt(252)
            volatilities.append(annualised_vol)
        return volatilities

    @staticmethod
    def latest_from_prices(prices, window=30):
        '''Get the latest volatility from prices.'''
        vols = Volatlity.rolling_from_prices(prices, window=window)
        return vols[-1] if vols else None

    def rolling_volatility(self, window=30):
        '''Calculate rolling historical volatility using moving window.'''
        volatilities = []

        if len(self.log_returns) < window:
            return []

        for i in range(window, len(self.log_returns) + 1):
            window_slice = self.log_returns[i - window:i]

            if len(window_slice) < 2:
                continue

            std_dev = statistics.stdev(window_slice)

            # Annualise the volatility
            annualised_vol = std_dev * math.sqrt(252)
            volatilities.append(annualised_vol)

        return volatilities

    def latest_volatility(self, window=30):
        '''Return the most recent rolling volatility value.'''
        vols = self.rolling_volatility(window)
        return vols[-1] if vols else None


if __name__ == "__main__":
    # Set database path and ticker for testing
    DATABASE_PATH = "marketanalysis_2.db"   
    TICKER = "AAPL"              

    # Create instance of the class
    vol = Volatlity(DATABASE_PATH, TICKER)

    # Print some results
    print("Loaded prices:", len(vol.closing_prices))
    print("Latest annualised volatility:", vol.latest_volatility())
    print("All rolling volatilities:", vol.rolling_volatility())





"""
# The main function to start the sort
FUNCTION sortPortfolioByVolatility(portfolioList)
    IF length of portfolioList is less than or equal to 1 THEN
        RETURN portfolioList
    END IF

    # Step 1: Pick a pivot (middle item)
    pivot = portfolioList[middle index]
    
    # Step 2: Create three groups
    higher = all stocks with volatility GREATER than pivot
    equal = all stocks with volatility EQUAL to pivot
    lower = all stocks with volatility LESS than pivot

    # Step 3: Recurse and combine for descending order
    # (Higher goes first to put the most volatile at the top)
    sortedList = join(sortPortfolioByVolatility(higher), equal, sortPortfolioByVolatility(lower))
    
    RETURN sortedList
END FUNCTION"""