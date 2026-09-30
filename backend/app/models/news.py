from pydantic import BaseModel


class NewsItem(BaseModel):
    title: str
    publisher: str | None = None
    link: str | None = None