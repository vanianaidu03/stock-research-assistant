import pytest

from app.providers.yahoo_finance import YahooFinanceProvider

CACHED_METHODS = [
    "get_stock_info",
    "get_financials",
    "get_price_history",
    "get_metrics",
    "search_companies",
    "get_news",
]


@pytest.fixture(autouse=True)
def clear_caches():
    """Give every test a fresh cache so tests don't affect each other."""
    for name in CACHED_METHODS:
        getattr(YahooFinanceProvider, name).cache_clear()
    yield
