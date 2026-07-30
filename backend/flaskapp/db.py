import os
from typing import cast

from cloudflare import Cloudflare

from typedefs import Tweet, User

_cloudflare_api_token = os.environ.get("CLOUDFLARE_API_TOKEN")
_cloudflare_account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
_cloudflare_d1_database_id = os.environ.get("CLOUDFLARE_D1_DATABASE_ID")

if _cloudflare_api_token is None:
    raise ValueError("CLOUDFLARE_API_TOKEN is not set in the environment variables.")

if _cloudflare_account_id is None:
    raise ValueError("CLOUDFLARE_ACCOUNT_ID is not set in the environment variables.")

if _cloudflare_d1_database_id is None:
    raise ValueError(
        "CLOUDFLARE_D1_DATABASE_ID is not set in the environment variables."
    )

CLOUDFLARE_API_TOKEN = _cloudflare_api_token
CLOUDFLARE_ACCOUNT_ID = _cloudflare_account_id
CLOUDFLARE_D1_DATABASE_ID = _cloudflare_d1_database_id

client = Cloudflare(api_token=CLOUDFLARE_API_TOKEN)

# 投稿者は users から LEFT JOIN で引く。ユーザ機能の導入前に投稿されたツイートは
# user_id が NULL なので、JOIN 後も author_name / author_photo_url は NULL のまま残る。
MESSAGE_COLUMNS = (
    "m.id, m.text, strftime('%Y-%m-%dT%H:%M:%fZ', m.ts) AS ts, m.user_id, "
    "u.display_name AS author_name, u.photo_url AS author_photo_url"
)

MESSAGE_FROM = "FROM messages m LEFT JOIN users u ON u.uid = m.user_id"

USER_COLUMNS = "uid, display_name, photo_url, created_at"

DEFAULT_PAGE_SIZE = 10
"""limit が指定されなかった場合に 1 回で返すツイート件数。"""

MAX_PAGE_SIZE = 50
"""1 回のリクエストで返すツイート件数の上限。"""


def _clampLimit(limit: int | None) -> int:
    """limit を 1〜MAX_PAGE_SIZE の範囲に収める。未指定なら DEFAULT_PAGE_SIZE。"""
    if limit is None:
        return DEFAULT_PAGE_SIZE

    return max(1, min(limit, MAX_PAGE_SIZE))


def insertMessage(message: str, user_id: str) -> None:
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql="INSERT INTO messages (text, user_id) VALUES(?, ?)",
        params=[message, user_id],
    )


def getMessages(
    from_id: int | None = None,
    before_id: int | None = None,
    limit: int | None = None,
) -> list[Tweet]:
    """ツイートを新しい順に取得する。

    :param from_id: この id 以降 (新着の取得に使う)
    :param before_id: この id より前 (過去に遡る無限スクロールに使う)
    :param limit: 取得件数
    """
    conditions: list[str] = []
    params: list[str] = []

    # JOIN で users も参照するため、どちらのテーブルの id かを m. で明示する。
    if from_id is not None:
        conditions.append("m.id >= ?")
        params.append(str(from_id))

    if before_id is not None:
        conditions.append("m.id < ?")
        params.append(str(before_id))

    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    # D1 のプレースホルダは文字列として渡るため LIMIT には使えない。
    # _clampLimit で int に正規化済みの値のみを埋め込むので SQL インジェクションの恐れはない。
    sql = (
        f"SELECT {MESSAGE_COLUMNS} {MESSAGE_FROM}{where} "
        f"ORDER BY m.id DESC LIMIT {_clampLimit(limit)}"
    )

    # 絞り込みが無いときは params を渡さない (従来の呼び出しと同じ形にしておく)。
    if params:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql=sql,
            params=params,
        )
    else:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql=sql,
        )

    result = response.result[0].results

    if result is None:
        return []

    return [cast(Tweet, row) for row in result]


def getMessageCount(from_id: int | None = None) -> int:
    if from_id is not None:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql="SELECT COUNT(*) AS count FROM messages WHERE id >= ?",
            params=[str(from_id)],
        )
    else:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql="SELECT COUNT(*) AS count FROM messages",
        )

    result = response.result[0].results

    if result is None:
        return 0

    row = cast(dict[str, int], result[0])

    return row["count"]


def upsertUser(uid: str, display_name: str, photo_url: str | None) -> None:
    """ユーザを登録する。既に居る場合は表示名とアバターを更新する (冪等)。

    パスワードは Firebase 側が持つため、ここでは扱わない。
    """
    # D1 のプレースホルダには文字列しか渡せないので、空文字を NULL の代わりに送り、
    # SQL 側の NULLIF で本来の NULL に戻す。
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=(
            "INSERT INTO users (uid, display_name, photo_url) "
            "VALUES(?, ?, NULLIF(?, '')) "
            "ON CONFLICT(uid) DO UPDATE SET "
            "display_name = excluded.display_name, photo_url = excluded.photo_url"
        ),
        params=[uid, display_name, photo_url or ""],
    )


def getUser(uid: str) -> User | None:
    response = client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=f"SELECT {USER_COLUMNS} FROM users WHERE uid = ?",
        params=[uid],
    )

    result = response.result[0].results

    if not result:
        return None

    return cast(User, result[0])
