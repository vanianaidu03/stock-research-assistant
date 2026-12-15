import pandas as pd

from app.providers import yahoo_finance
from app.providers.yahoo_finance import YahooFinanceProvider

# What Yahoo returned to the Render server in the logs
RATE_LIMITED_INFO = {"trailingPegRatio": None}


class WorkingFast:
    last_price = 200.0
    market_cap = 3.0e12
    year_high = 250.0
    year_low = 150.0


class BrokenFast:
    @property
    def last_price(self):
        raise RuntimeError("blocked")

    market_cap = None
    year_high = None
    year_low = None


class SearchWithApple:
    def __init__(self, *args, **kwargs):
        self.quotes = [
            {
                "symbol": "AAPL",
                "longname": "Apple Inc.",
                "sector": "Technology",
                "industry": "Consumer Electronics",
                "quoteType": "EQUITY",
            }
        ]


class EmptySearch:
    def __init__(self, *args, **kwargs):
        self.quotes = []


def make_ticker(info, fast):
    class FakeTicker:
        def __init__(self, symbol):
            self.symbol = symbol

        @property
        def info(self):
            return info

        fast_info = fast

        financials = pd.DataFrame(
            {pd.Timestamp("2025-09-30"): {"Diluted EPS": 8.0, "Total Revenue": 4.0e11}}
        )

        dividends = pd.Series(
            [0.25, 0.25, 0.25, 0.25],
            index=pd.DatetimeIndex(
                ["2025-02-10", "2025-05-12", "2025-08-11", "2025-11-10"],
                tz="America/New_York",
            ),
        )

    return FakeTicker


def use_fakes(monkeypatch, info, fast, search):
    monkeypatch.setattr(yahoo_finance.yf, "Ticker", make_ticker(info, fast))
    monkeypatch.setattr(yahoo_finance.yf, "Search", search)


def test_stock_info_uses_fallback_when_yahoo_info_is_empty(monkeypatch):
    use_fakes(monkeypatch, RATE_LIMITED_INFO, WorkingFast(), SearchWithApple)

    stock = YahooFinanceProvider().get_stock_info("AAPL")

    assert stock.company_name == "Apple Inc."
    assert stock.current_price == 200.0
    assert stock.market_cap == 3.0e12
    assert stock.sector == "Technology"
    assert stock.industry == "Consumer Electronics"


def test_metrics_are_rebuilt_from_fallback_sources(monkeypatch):
    use_fakes(monkeypatch, RATE_LIMITED_INFO, WorkingFast(), SearchWithApple)

    metrics = YahooFinanceProvider().get_metrics("AAPL")

    assert metrics.eps == 8.0
    assert metrics.pe_ratio == 25.0  # price 200 / EPS 8
    assert metrics.dividend_yield == 0.5  # $1.00 a year on a $200 price
    assert metrics.fifty_two_week_high == 250.0
    assert metrics.fifty_two_week_low == 150.0


def test_normal_info_is_used_when_yahoo_responds(monkeypatch):
    info = {"longName": "Apple Inc. (from info)", "currentPrice": 190.0, "sector": "Tech"}
    use_fakes(monkeypatch, info, BrokenFast(), EmptySearch)

    stock = YahooFinanceProvider().get_stock_info("AAPL")

    assert stock.company_name == "Apple Inc. (from info)"
    assert stock.current_price == 190.0


def test_unknown_ticker_still_raises_when_nothing_is_found(monkeypatch):
    use_fakes(monkeypatch, {}, BrokenFast(), EmptySearch)

    try:
        YahooFinanceProvider().get_stock_info("ZZZZ99")
        raised = False
    except ValueError:
        raised = True

    assert raised
