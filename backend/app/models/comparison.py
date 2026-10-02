from pydantic import BaseModel


class Comparison(BaseModel):
    stock_1: dict
    stock_2: dict