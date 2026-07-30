import os
from collections.abc import Callable
from functools import wraps
from typing import Any

import firebase_admin
import google.auth.credentials
from firebase_admin import auth, credentials
from flask import g, jsonify, request

_firebase_project_id = os.environ.get("FIREBASE_PROJECT_ID")

if _firebase_project_id is None:
    raise ValueError("FIREBASE_PROJECT_ID is not set in the environment variables.")

FIREBASE_PROJECT_ID = _firebase_project_id

BEARER_PREFIX = "Bearer "


class _AnonymousCredential(credentials.Base):
    """資格情報を持たない Firebase Admin SDK 用のクレデンシャル。

    ID トークンの検証は Google の公開鍵を取ってきて署名を確かめるだけの処理で、
    こちら側が何者であるかを証明する必要がない。それにもかかわらず既定の
    ApplicationDefault のままだと、verify_id_token が内部で使う HTTP セッションを
    組み立てる時点で ADC を要求し、ADC の無いローカルの docker-compose では
    DefaultCredentialsError で落ちてしまう。

    匿名の資格情報を明示的に渡すことで ADC への依存をなくし、ローカルと Cloud Run で
    まったく同じ経路でトークンを検証できるようにしている。

    カスタムトークンの発行やユーザ管理 API を使い始めたら本物の資格情報が要るので、
    そのときは credentials.ApplicationDefault() に戻す。
    """

    def get_credential(self) -> google.auth.credentials.Credentials:
        return google.auth.credentials.AnonymousCredentials()


firebase_admin.initialize_app(
    _AnonymousCredential(), {"projectId": FIREBASE_PROJECT_ID}
)


def currentUser() -> dict[str, Any]:
    """requireAuth が検証したトークンの claims を返す。"""
    return g.user


def requireAuth(view: Callable[..., Any]) -> Callable[..., Any]:
    """Authorization ヘッダの ID トークンを検証してからビューを呼ぶデコレータ。

    検証に通った claims は g.user に入れ、ビューからは currentUser() で読む。
    claims には uid のほか、name (表示名) と picture (アバターの URL) が入りうる。
    """

    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        header = request.headers.get("Authorization", "")

        if not header.startswith(BEARER_PREFIX):
            return jsonify({"error": "認証が必要です。"}), 401

        token = header[len(BEARER_PREFIX) :].strip()

        try:
            g.user = auth.verify_id_token(token)
        except Exception:
            # 署名不正・期限切れ・プロジェクト不一致などをまとめて 401 として扱う。
            # 失敗の理由を返すと総当たりの手掛かりになるため、詳細は伝えない。
            return jsonify({"error": "認証情報が正しくありません。"}), 401

        return view(*args, **kwargs)

    return wrapper
