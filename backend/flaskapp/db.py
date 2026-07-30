import os
from typing import cast

from cloudflare import Cloudflare

from typedefs import MessageOwner, Tweet, User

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
#
# いいねは相関サブクエリで数える。JOIN + GROUP BY でも書けるが、liked_by_me の判定と
# 集約が混ざって読みにくくなるうえ、どちらの問い合わせも likes の主キー
# (message_id, user_id) だけで解決できるため速度上の利点も無い。
#
# ★ この定数は SELECT 句にプレースホルダを 1 つ含む。SQL テキスト上では SELECT 句が
#   WHERE より先に来るため、これを使うクエリは params の先頭に viewer_id を積むこと。
#   忘れるとプレースホルダと値の数が合わずクエリごと失敗する。
MESSAGE_COLUMNS = (
    "m.id, m.text, strftime('%Y-%m-%dT%H:%M:%fZ', m.ts) AS ts, "
    "strftime('%Y-%m-%dT%H:%M:%fZ', m.updated_at) AS updated_at, m.user_id, "
    "u.display_name AS author_name, u.photo_url AS author_photo_url, "
    "(SELECT COUNT(*) FROM likes l WHERE l.message_id = m.id) AS like_count, "
    "EXISTS(SELECT 1 FROM likes v WHERE v.message_id = m.id AND v.user_id = ?) AS liked_by_me"
)

MESSAGE_FROM = "FROM messages m LEFT JOIN users u ON u.uid = m.user_id"

NOT_DELETED = "m.deleted_at IS NULL"
"""削除済みのツイートを除く条件。論理削除のため、消したツイートも行としては残っている。"""

NOW = "strftime('%Y-%m-%d %H:%M:%f', 'now')"
"""現在時刻。messages.ts の既定値と同じ書式で書き込む。"""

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


def _viewerParam(viewer_id: str | None) -> str:
    """MESSAGE_COLUMNS の liked_by_me に渡す値を作る。

    D1 のプレースホルダには文字列しか渡せないため、未ログインは NULL ではなく空文字にする。
    空文字の uid を持つユーザは存在しないので、liked_by_me は必ず 0 になる。
    upsertUser が NULLIF(?, '') で使っているのと同じ考え方。
    """
    return viewer_id or ""


def _toTweet(row: object) -> Tweet:
    """D1 の 1 行を Tweet に整える。

    SQLite の EXISTS は真偽値を 0/1 の整数で返すため、JSON に出す前に bool へ直す。
    """
    tweet = cast(Tweet, row)
    tweet["liked_by_me"] = bool(tweet["liked_by_me"])

    return tweet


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
    viewer_id: str | None = None,
) -> list[Tweet]:
    """ツイートを新しい順に取得する。

    :param from_id: この id 以降 (新着の取得に使う)
    :param before_id: この id より前 (過去に遡る無限スクロールに使う)
    :param limit: 取得件数
    :param viewer_id: 見ている人の UID。liked_by_me の判定に使う。未ログインなら None
    """
    conditions: list[str] = [NOT_DELETED]

    # MESSAGE_COLUMNS の liked_by_me が SELECT 句でプレースホルダを 1 つ使う。
    # SELECT は WHERE より先に評価されるため、viewer は必ず params の先頭に積む。
    params: list[str] = [_viewerParam(viewer_id)]

    # JOIN で users も参照するため、どちらのテーブルの id かを m. で明示する。
    if from_id is not None:
        conditions.append("m.id >= ?")
        params.append(str(from_id))

    if before_id is not None:
        conditions.append("m.id < ?")
        params.append(str(before_id))

    where = f" WHERE {' AND '.join(conditions)}"

    # D1 のプレースホルダは文字列として渡るため LIMIT には使えない。
    # _clampLimit で int に正規化済みの値のみを埋め込むので SQL インジェクションの恐れはない。
    sql = (
        f"SELECT {MESSAGE_COLUMNS} {MESSAGE_FROM}{where} "
        f"ORDER BY m.id DESC LIMIT {_clampLimit(limit)}"
    )

    response = client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=sql,
        params=params,
    )

    result = response.result[0].results

    if result is None:
        return []

    return [_toTweet(row) for row in result]


def getMessageCount(from_id: int | None = None) -> int:
    # NOT_DELETED が m. 付きの条件なので、JOIN しないこの問い合わせでも別名を揃える。
    sql = f"SELECT COUNT(*) AS count FROM messages m WHERE {NOT_DELETED}"

    if from_id is not None:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql=f"{sql} AND m.id >= ?",
            params=[str(from_id)],
        )
    else:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql=sql,
        )

    result = response.result[0].results

    if result is None:
        return 0

    row = cast(dict[str, int], result[0])

    return row["count"]


def getMessage(message_id: int, viewer_id: str | None = None) -> Tweet | None:
    """ツイートを 1 件取得する。存在しないか削除済みなら None。

    :param viewer_id: 見ている人の UID。liked_by_me の判定に使う。未ログインなら None
    """
    response = client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=f"SELECT {MESSAGE_COLUMNS} {MESSAGE_FROM} WHERE m.id = ? AND {NOT_DELETED}",
        # MESSAGE_COLUMNS のプレースホルダが先に来るので viewer を先頭に置く。
        params=[_viewerParam(viewer_id), str(message_id)],
    )

    result = response.result[0].results

    if not result:
        return None

    return _toTweet(result[0])


def getMessageOwner(message_id: int) -> MessageOwner | None:
    """ツイートの投稿者を返す。存在しないか削除済みなら None。

    投稿者が NULL のツイート (ユーザ機能の導入前の投稿) も行として返すため、
    呼び出し側は「もう無いツイート」と「自分のものではないツイート」を区別できる。
    """
    response = client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=f"SELECT m.user_id FROM messages m WHERE m.id = ? AND {NOT_DELETED}",
        params=[str(message_id)],
    )

    result = response.result[0].results

    if not result:
        return None

    return cast(MessageOwner, result[0])


def updateMessage(message_id: int, user_id: str, text: str) -> None:
    """自分のツイートの本文を書き換え、編集日時を記録する。

    投稿者と削除状態を WHERE でも確かめている。呼び出し側の確認と重複するが、
    確認から更新までの間に削除された場合や、他人のツイートを指定された場合に、
    ここで確実に空振りさせるための保険になる。
    """
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=(
            f"UPDATE messages SET text = ?, updated_at = {NOW} "
            "WHERE id = ? AND user_id = ? AND deleted_at IS NULL"
        ),
        params=[text, str(message_id), user_id],
    )


def softDeleteMessage(message_id: int, user_id: str) -> None:
    """自分のツイートを論理削除する。行は残したまま deleted_at に削除日時を入れる。"""
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql=(
            f"UPDATE messages SET deleted_at = {NOW} "
            "WHERE id = ? AND user_id = ? AND deleted_at IS NULL"
        ),
        params=[str(message_id), user_id],
    )


def likeMessage(message_id: int, user_id: str) -> None:
    """ツイートにいいねを付ける。既に付いていれば何もしない (冪等)。

    INSERT OR IGNORE でも同じことは書けるが、そちらは主キーの衝突以外の失敗まで
    握り潰してしまう。ここで見逃したいのは「もう押してある」ときだけなので、
    衝突だけを対象にする ON CONFLICT DO NOTHING を使う。
    """
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql="INSERT INTO likes (message_id, user_id) VALUES(?, ?) ON CONFLICT DO NOTHING",
        params=[str(message_id), user_id],
    )


def unlikeMessage(message_id: int, user_id: str) -> None:
    """いいねを外す。押していなければ何もしない (冪等)。"""
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql="DELETE FROM likes WHERE message_id = ? AND user_id = ?",
        params=[str(message_id), user_id],
    )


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
