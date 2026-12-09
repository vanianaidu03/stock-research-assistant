import os
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.models.stock import Stock
from app.models.financials import Financials
from app.models.history import PriceHistory
from app.models.metrics import Metrics
from app.models.search import SearchResult
from app.models.research import Research
from app.models.summary import Summary
from app.models.comparison import Comparison

from app.services.stock_service import StockService

app = FastAPI()

# Allowed frontend origins. Override in production with e.g.
# CORS_ORIGINS=https://your-frontend.vercel.app
origins = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

stock_service = StockService()


def clean(ticker: str) -> str:
    """Normalize a ticker: trim whitespace and uppercase."""
    return ticker.strip().upper()


def not_found(symbol: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail=f"No data found for '{symbol}'",
    )


@app.get("/")
def home():
    return {"message": "Stock Research Assistant API Running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/search", response_model=list[SearchResult])
def search_companies(q: str = Query(..., min_length=1, max_length=60)):
    return stock_service.search_companies(q)


@app.get("/stocks/{ticker}", response_model=Stock)
def get_stock(ticker: str):
    symbol = clean(ticker)
    try:
        return stock_service.get_stock(symbol)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/{ticker}/financials", response_model=Financials)
def get_financials(ticker: str):
    symbol = clean(ticker)
    try:
        return stock_service.get_financials(symbol)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/{ticker}/history", response_model=PriceHistory)
def get_price_history(
    ticker: str,
    period: Literal["1mo", "6mo", "1y", "5y"] = "1y",
):
    symbol = clean(ticker)
    try:
        return stock_service.get_price_history(symbol, period)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/{ticker}/metrics", response_model=Metrics)
def get_metrics(ticker: str):
    symbol = clean(ticker)
    try:
        return stock_service.get_metrics(symbol)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/{ticker}/research", response_model=Research)
def get_research(ticker: str):
    symbol = clean(ticker)
    try:
        return stock_service.get_research(symbol)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/{ticker}/news")
def get_news(ticker: str):
    symbol = clean(ticker)
    try:
        return stock_service.get_news(symbol)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/{ticker}/summary", response_model=Summary)
def get_summary(ticker: str):
    symbol = clean(ticker)
    try:
        return stock_service.get_summary(symbol)
    except ValueError:
        raise not_found(symbol)


@app.get("/stocks/compare/{ticker1}/{ticker2}", response_model=Comparison)
def compare_stocks(ticker1: str, ticker2: str):
    t1, t2 = clean(ticker1), clean(ticker2)
    try:
        return stock_service.compare_stocks(t1, t2)
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for '{t1}' or '{t2}'",
        )
