from app.providers.yahoo_finance import YahooFinanceProvider


class StockService:

    def __init__(self):
        self.provider = YahooFinanceProvider()

    def get_stock(self, ticker: str):
        return self.provider.get_stock_info(ticker)