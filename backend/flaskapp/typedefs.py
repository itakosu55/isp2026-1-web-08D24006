from typing import TypedDict


class Tweet(TypedDict):
    id: int
    text: str
    ts: str
    """ISO 8601 形式: 2023-03-15T12:34:56.789Z"""
