from pydantic import BaseModel


class Stock(BaseModel):
    ticker: str
    company_name: str | None = None
    current_price: float | None = None
    sector: str | None = None