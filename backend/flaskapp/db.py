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


def insertMessage(message) -> None:
    client.d1.database.query(
        account_id=CLOUDFLARE_ACCOUNT_ID,
        database_id=CLOUDFLARE_D1_DATABASE_ID,
        sql="INSERT INTO messages (text) VALUES(?)",
        params=[message],
    )


def getMessages(from_id) -> list[Tweet]:
    if from_id is not None:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql=f"SELECT {MESSAGE_COLUMNS} FROM messages WHERE id >= ? ORDER BY ID DESC LIMIT 10",
            params=[from_id],
        )
    else:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql=f"SELECT {MESSAGE_COLUMNS} FROM messages ORDER BY ID DESC LIMIT 10",
        )

    result = response.result[0].results

    if result is None:
        return []

    return [cast(Tweet, row) for row in result]


def getMessageCount(from_id) -> int:
    if from_id is not None:
        response = client.d1.database.query(
            account_id=CLOUDFLARE_ACCOUNT_ID,
            database_id=CLOUDFLARE_D1_DATABASE_ID,
            sql="SELECT COUNT(*) AS count FROM messages WHERE id >= ?",
            params=[from_id],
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
