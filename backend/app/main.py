from fastapi import FastAPI
import yfinance as yf

app = FastAPI()


@app.get("/")
def home():
    return {
        "message": "Stock Research Assistant API Running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/stocks/{ticker}")
def get_stock(ticker: str):

    stock = yf.Ticker(ticker)

    info = stock.info

    return {
        "ticker": ticker.upper(),
        "company_name": info.get("longName"),
        "current_price": info.get("currentPrice"),
        "sector": info.get("sector")
    }