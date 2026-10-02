# backend/app/main.py

from fastapi import FastAPI
from app.services.stock_service import StockService
from app.models.financials import Financials
from app.models.research import Research
from app.models.summary import Summary
from app.models.comparison import Comparison

app = FastAPI()

stock_service = StockService()


@app.get("/stocks/{ticker}")
def get_stock(ticker: str):
    return stock_service.get_stock(ticker)

@app.get(
    "/stocks/{ticker}/financials",
    response_model=Financials
)
def get_financials(ticker: str):
    return stock_service.get_financials(ticker)

@app.get(
    "/stocks/{ticker}/research",
    response_model=Research
)
def get_research(ticker: str):
    return stock_service.get_research(ticker)
@app.get("/stocks/{ticker}/news")
def get_news(ticker: str):
    return stock_service.get_news(ticker)

@app.get(
    "/stocks/{ticker}/summary",
    response_model=Summary
)
def get_summary(ticker: str):
    return stock_service.get_summary(ticker)
@app.get(
    "/stocks/compare/{ticker1}/{ticker2}",
    response_model=Comparison
)
def compare_stocks(
    ticker1: str,
    ticker2: str
):
    return stock_service.compare_stocks(
        ticker1,
        ticker2
    )

