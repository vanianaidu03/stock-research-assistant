from fastapi import FastAPI
from app.models.stock import Stock
from app.services.stock_service import StockService

app = FastAPI()

stock_service = StockService()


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


@app.get("/stocks/{ticker}", response_model=Stock)
def get_stock(ticker: str):
    return stock_service.get_stock(ticker)