from app.providers.yahoo_finance import YahooFinanceProvider
from app.services.sentiment_service import SentimentService
from app.models.research import Research
from app.models.summary import Summary
from app.models.comparison import Comparison


class StockService:

    def __init__(self):
        self.provider = YahooFinanceProvider()
        self.sentiment = SentimentService()

    def get_stock(self, ticker: str):
        return self.provider.get_stock_info(ticker)

    def get_financials(self, ticker: str):
        return self.provider.get_financials(ticker)

    def get_price_history(self, ticker: str, period: str = "1y"):
        return self.provider.get_price_history(ticker, period)

    def get_metrics(self, ticker: str):
        return self.provider.get_metrics(ticker)

    def search_companies(self, query: str):
        return self.provider.search_companies(query)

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
        # The company name helps filter out unrelated stories. It's optional,
        # so a failure here just means less precise filtering.
        try:
            company_name = self.provider.get_stock_info(ticker).company_name
        except Exception:
            company_name = None

        articles = self.provider.get_news(ticker, company_name)

        for article in articles:
            text = f"{article.get('title') or ''} {article.get('summary') or ''}"
            article["sentiment"] = self.sentiment.analyze(text).capitalize()

        return articles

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
