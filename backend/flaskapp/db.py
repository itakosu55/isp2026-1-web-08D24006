#!/usr/bin/env python3

import os
from typing import cast

from cloudflare import Cloudflare
from dotenv import load_dotenv

# .envファイルから環境変数を読み込む
load_dotenv()


def createClient() -> Cloudflare:
    CLOUDFLARE_API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN")

    if CLOUDFLARE_API_TOKEN is None:
        raise ValueError(
            "CLOUDFLARE_API_TOKEN is not set in the environment variables."
        )

    return Cloudflare(api_token=CLOUDFLARE_API_TOKEN)


def getAccountId() -> str:
    CLOUDFLARE_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID")

    if CLOUDFLARE_ACCOUNT_ID is None:
        raise ValueError(
            "CLOUDFLARE_ACCOUNT_ID is not set in the environment variables."
        )

    return CLOUDFLARE_ACCOUNT_ID


def getDatabaseId() -> str:
    CLOUDFLARE_D1_DATABASE_ID = os.environ.get("CLOUDFLARE_D1_DATABASE_ID")

    if CLOUDFLARE_D1_DATABASE_ID is None:
        raise ValueError(
            "CLOUDFLARE_D1_DATABASE_ID is not set in the environment variables."
        )

    return CLOUDFLARE_D1_DATABASE_ID


def insertMessage(message) -> None:
    client = createClient()
    accountId = getAccountId()
    databaseId = getDatabaseId()

    client.d1.database.query(
        account_id=accountId,
        database_id=databaseId,
        sql="INSERT INTO messages (text) VALUES(?)",
        params=[message],
    )


def getMessages(from_id) -> list[str]:
    client = createClient()
    accountId = getAccountId()
    databaseId = getDatabaseId()

    if from_id is not None:
        response = client.d1.database.query(
            account_id=accountId,
            database_id=databaseId,
            sql="SELECT * FROM messages WHERE id >= ? ORDER BY ID DESC LIMIT 10",
            params=[from_id],
        )
    else:
        response = client.d1.database.query(
            account_id=accountId,
            database_id=databaseId,
            sql="SELECT * FROM messages ORDER BY ID DESC LIMIT 10",
        )

    result = response.result[0].results

    if result is None:
        return []

    return [str(item) for item in result]


def getMessageCount(from_id) -> int:
    client = createClient()
    accountId = getAccountId()
    databaseId = getDatabaseId()

    if from_id is not None:
        response = client.d1.database.query(
            account_id=accountId,
            database_id=databaseId,
            sql="SELECT COUNT(*) AS count FROM messages WHERE id >= ?",
            params=[from_id],
        )
    else:
        response = client.d1.database.query(
            account_id=accountId,
            database_id=databaseId,
            sql="SELECT COUNT(*) AS count FROM messages",
        )

    result = response.result[0].results

    if result is None:
        return 0

    row = cast(dict[str, int], result[0])

    return row["count"]
