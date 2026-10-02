from app.providers.yahoo_finance import YahooFinanceProvider
from app.models.research import Research
from app.models.summary import Summary
from app.models.comparison import Comparison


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

    def get_summary(self, ticker: str):

        stock = self.provider.get_stock_info(ticker)

        financials = self.provider.get_financials(ticker)

        summary_text = (
            f"{stock.company_name} operates in the "
            f"{stock.sector} sector. "
            f"The company has a market capitalization of "
            f"{stock.market_cap}. "
            f"Latest revenue reported is "
            f"{financials.revenue}."
        )

        return Summary(
            summary=summary_text
        )

    def compare_stocks(
        self,
        ticker1: str,
        ticker2: str
    ):

        stock1 = self.provider.get_stock_info(ticker1)

        stock2 = self.provider.get_stock_info(ticker2)

        return Comparison(
            stock_1=stock1.model_dump(),
            stock_2=stock2.model_dump()
        )