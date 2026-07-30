from typing import TypedDict


class Tweet(TypedDict):
    id: int
    text: str
    ts: str
    """ISO 8601 形式: 2023-03-15T12:34:56.789Z"""
    updated_at: str | None
    """編集された日時 (ISO 8601 形式)。一度も編集されていなければ None。"""
    user_id: str | None
    """投稿者の Firebase UID。ユーザ機能の導入前に投稿されたツイートは None。"""
    author_name: str | None
    """users から JOIN した表示名。投稿者が不明なら None (「名無しのワニ」として表示する)。"""
    author_photo_url: str | None
    """users から JOIN したアバターの URL。未設定なら None。"""
    like_count: int
    """このツイートに付いているいいねの数。"""
    liked_by_me: bool
    """いま見ている人がこのツイートにいいねしているか。未ログインなら常に False。"""


class MessageOwner(TypedDict):
    user_id: str | None
    """投稿者の Firebase UID。ユーザ機能の導入前に投稿されたツイートは None。"""


class User(TypedDict):
    uid: str
    """Firebase Authentication の UID。"""
    display_name: str
    photo_url: str | None
    created_at: str
