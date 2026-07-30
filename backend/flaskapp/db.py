import os
from typing import cast

from cloudflare import Cloudflare

from typedefs import Tweet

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

MESSAGE_COLUMNS = "id, text, strftime('%Y-%m-%dT%H:%M:%fZ', ts) AS ts"

DEFAULT_PAGE_SIZE = 10
"""limit が指定されなかった場合に 1 回で返すツイート件数。"""

MAX_PAGE_SIZE = 50
"""1 回のリクエストで返すツイート件数の上限。"""


def _clampLimit(limit: int | None) -> int:
    """limit を 1〜MAX_PAGE_SIZE の範囲に収める。未指定なら DEFAULT_PAGE_SIZE。"""
    if limit is None:
        return DEFAULT_PAGE_SIZE

    return max(1, min(limit, MAX_PAGE_SIZE))


def insertMessage(message) -> None:
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql="INSERT INTO messages (text) VALUES(?)",
        params=[message],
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

    if from_id is not None:
        conditions.append("id >= ?")
        params.append(str(from_id))

    if before_id is not None:
        conditions.append("id < ?")
        params.append(str(before_id))

    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    # D1 のプレースホルダは文字列として渡るため LIMIT には使えない。
    # _clampLimit で int に正規化済みの値のみを埋め込むので SQL インジェクションの恐れはない。
    sql = f"SELECT {MESSAGE_COLUMNS} FROM messages{where} ORDER BY id DESC LIMIT {_clampLimit(limit)}"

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
