import pytest
from fastapi.testclient import TestClient

from app import main
from app.models.financials import Financials
from app.models.history import PriceHistory, PricePoint
from app.models.metrics import Metrics
from app.models.stock import Stock


class FakeService:
    """Replaces StockService so the API tests never touch Yahoo."""

    def get_stock(self, ticker):
        if ticker == "ZZZZ":
            raise ValueError("no data")
        return Stock(
            ticker=ticker,
            company_name="Apple Inc.",
            current_price=190.5,
            sector="Technology",
            market_cap=3.0e12,
        )

    def get_financials(self, ticker):
        if ticker == "ZZZZ":
            raise ValueError("no data")
        return Financials(ticker=ticker, revenue=None, net_income=1.0e11)

    def get_metrics(self, ticker):
        return Metrics(
            ticker=ticker,
            pe_ratio=30.5,
            eps=6.2,
            dividend_yield=0.5,
            fifty_two_week_high=200.0,
            fifty_two_week_low=150.0,
        )

    def get_price_history(self, ticker, period="1y"):
        return PriceHistory(
            ticker=ticker,
            period=period,
            prices=[
                PricePoint(date="2026-01-02", close=100.0),
                PricePoint(date="2026-01-03", close=101.5),
            ],
        )

    def get_news(self, ticker):
        return [
            {
                "title": "Profit surges",
                "publisher": "Reuters",
                "link": "https://example.com/1",
                "sentiment": "Positive",
            }
        ]

    def search_companies(self, query):
        return [
            {"symbol": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "type": "EQUITY"}
        ]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "stock_service", FakeService())
    return TestClient(main.app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_get_stock(client):
    response = client.get("/stocks/AAPL")
    assert response.status_code == 200
    data = response.json()
    assert data["ticker"] == "AAPL"
    assert data["company_name"] == "Apple Inc."
    assert data["market_cap"] == 3.0e12


def test_ticker_is_trimmed_and_uppercased(client):
    assert client.get("/stocks/aapl").json()["ticker"] == "AAPL"


def test_unknown_ticker_returns_404(client):
    response = client.get("/stocks/zzzz")
    assert response.status_code == 404
    assert "ZZZZ" in response.json()["detail"]


def test_missing_financial_values_are_null(client):
    data = client.get("/stocks/AAPL/financials").json()
    assert data["revenue"] is None
    assert data["net_income"] == 1.0e11


def test_metrics(client):
    data = client.get("/stocks/AAPL/metrics").json()
    assert data["pe_ratio"] == 30.5
    assert data["fifty_two_week_high"] == 200.0


def test_history_defaults_to_one_year(client):
    data = client.get("/stocks/AAPL/history").json()
    assert data["period"] == "1y"
    assert len(data["prices"]) == 2


def test_history_accepts_a_valid_period(client):
    assert client.get("/stocks/AAPL/history?period=5y").json()["period"] == "5y"


def test_history_rejects_an_invalid_period(client):
    assert client.get("/stocks/AAPL/history?period=2y").status_code == 422


def test_news_includes_sentiment(client):
    articles = client.get("/stocks/AAPL/news").json()
    assert articles[0]["sentiment"] == "Positive"


def test_search_returns_matches(client):
    results = client.get("/search?q=apple").json()
    assert results[0]["symbol"] == "AAPL"
    assert results[0]["name"] == "Apple Inc."


def test_search_requires_a_query(client):
    assert client.get("/search").status_code == 422


def test_search_rejects_a_very_long_query(client):
    assert client.get("/search?q=" + "a" * 61).status_code == 422


def test_cors_allows_the_frontend_origin(client):
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_blocks_other_origins(client):
    response = client.get("/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers
