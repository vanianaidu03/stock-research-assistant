from app.providers.yahoo_finance import YahooFinanceProvider
from app.models.research import Research


class StockService:

    def __init__(self):
        self.provider = YahooFinanceProvider()

    def get_stock(self, ticker: str):
        return self.provider.get_stock_info(ticker)

    def get_financials(self, ticker: str):
        return self.provider.get_financials(ticker)

    def get_research(self, ticker: str):

        stock = self.provider.get_stock_info(ticker)
        financials = self.provider.get_financials(ticker)

        return Research(
            ticker=stock.ticker,
            company_name=stock.company_name,
            sector=stock.sector,
            current_price=stock.current_price,
            market_cap=stock.market_cap,
            revenue=financials.revenue,
            net_income=financials.net_income
        )

    def get_news(self, ticker: str):
        return self.provider.get_news(ticker)