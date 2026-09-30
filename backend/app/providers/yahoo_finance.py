from app.models.stock import Stock
from app.models.financials import Financials
import yfinance as yf


class YahooFinanceProvider:

    def get_stock_info(self, ticker: str):

        stock = yf.Ticker(ticker)
        info = stock.info

        return Stock(
            ticker=ticker.upper(),
            company_name=info.get("longName"),
            current_price=info.get("currentPrice"),
            sector=info.get("sector"),
            industry=info.get("industry"),
            market_cap=info.get("marketCap"),
            country=info.get("country"),
            website=info.get("website"),
            employee_count=info.get("fullTimeEmployees")
        )

    def get_financials(self, ticker: str):

        stock = yf.Ticker(ticker)

        financials = stock.financials

        if financials.empty:
            return Financials(ticker=ticker.upper())

        latest = financials.iloc[:, 0]

        return Financials(
            ticker=ticker.upper(),
            revenue=latest.get("Total Revenue"),
            gross_profit=latest.get("Gross Profit"),
            net_income=latest.get("Net Income")
        )

    def get_news(self, ticker: str):

        stock = yf.Ticker(ticker)

        news = stock.news

        results = []

        for article in news[:5]:

            content = article.get("content", {})

            provider = content.get("provider", {})

            canonical_url = content.get("canonicalUrl", {})

            results.append({
                "title": content.get("title"),
                "publisher": provider.get("displayName"),
                "link": canonical_url.get("url")
            })

        return results