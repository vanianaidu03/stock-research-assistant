from pydantic import BaseModel


class Metrics(BaseModel):
    ticker: str
    pe_ratio: float | None = None
    eps: float | None = None
    dividend_yield: float | None = None  # percent, e.g. 0.45 means 0.45%
    fifty_two_week_high: float | None = None
    fifty_two_week_low: float | None = None