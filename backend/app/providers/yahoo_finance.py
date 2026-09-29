from app.models.stock import Stock
import yfinance as yf


class YahooFinanceProvider:

    def get_stock_info(self, ticker: str):

        stock = yf.Ticker(ticker)

        info = stock.info

        return Stock(
            ticker=ticker.upper(),
            company_name=info.get("longName"),
            current_price=info.get("currentPrice"),
            sector=info.get("sector")
        )