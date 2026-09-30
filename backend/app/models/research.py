from pydantic import BaseModel


class Research(BaseModel):
    ticker: str

    company_name: str | None = None
    sector: str | None = None

    current_price: float | None = None
    market_cap: float | None = None

    revenue: float | None = None
    net_income: float | None = None