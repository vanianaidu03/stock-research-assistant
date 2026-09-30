from pydantic import BaseModel


class Financials(BaseModel):
    ticker: str
    revenue: float | None = None
    gross_profit: float | None = None
    net_income: float | None = None