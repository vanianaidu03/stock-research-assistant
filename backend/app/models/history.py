from pydantic import BaseModel


class PricePoint(BaseModel):
    date: str
    close: float


class PriceHistory(BaseModel):
    ticker: str
    period: str
    prices: list[PricePoint]
