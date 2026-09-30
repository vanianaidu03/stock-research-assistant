from pydantic import BaseModel


class Stock(BaseModel):
    ticker: str
    company_name: str | None = None
    current_price: float | None = None
    sector: str | None = None
    industry: str | None = None
    market_cap: float | None = None
    country: str | None = None
    website: str | None = None
    employee_count: int | None = None