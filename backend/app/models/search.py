from pydantic import BaseModel


class SearchResult(BaseModel):
    symbol: str
    name: str
    exchange: str | None = None
    type: str | None = None
