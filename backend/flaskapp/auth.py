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


def _hasBearer() -> bool:
    return request.headers.get("Authorization", "").startswith(BEARER_PREFIX)


def _verifiedClaims() -> dict[str, Any] | None:
    """Authorization ヘッダの ID トークンを検証して claims を返す。

    ヘッダが無い・形式が違う・署名が不正・期限切れ・プロジェクト不一致のいずれでも None を返す。
    その None を拒否として扱うか匿名として扱うかは、呼び出し側のデコレータが決める。
    """
    if not _hasBearer():
        return None

    header = request.headers.get("Authorization", "")
    token = header[len(BEARER_PREFIX) :].strip()

    try:
        return auth.verify_id_token(token)
    except Exception:
        # 署名不正・期限切れ・プロジェクト不一致などをまとめて「検証できなかった」として扱う。
        # 失敗の理由を返すと総当たりの手掛かりになるため、詳細は伝えない。
        return None


def currentUser() -> dict[str, Any]:
    """requireAuth が検証したトークンの claims を返す。

    requireAuth を通ったビューからのみ呼ぶこと。optionalAuth では claims が無いことがあり、
    その場合は viewerUid() を使う。
    """
    return g.user


def viewerUid() -> str | None:
    """いま見ている人の Firebase UID。未ログイン、または認証を通していないなら None。

    optionalAuth の下でも安全に呼べる。誰が見ているかで応答が変わる公開エンドポイント
    (タイムラインの liked_by_me など) はこちらを使う。
    """
    claims = g.get("user")

    return None if claims is None else claims["uid"]


def requireAuth(view: Callable[..., Any]) -> Callable[..., Any]:
    """Authorization ヘッダの ID トークンを検証してからビューを呼ぶデコレータ。

    検証に通った claims は g.user に入れ、ビューからは currentUser() で読む。
    claims には uid のほか、name (表示名) と picture (アバターの URL) が入りうる。
    """

    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not _hasBearer():
            return jsonify({"error": "認証が必要です。"}), 401

        claims = _verifiedClaims()

        if claims is None:
            return jsonify({"error": "認証情報が正しくありません。"}), 401

        g.user = claims

        return view(*args, **kwargs)

    return wrapper


def optionalAuth(view: Callable[..., Any]) -> Callable[..., Any]:
    """トークンがあれば使い、無ければ匿名のままビューを呼ぶデコレータ。

    トークンが不正・期限切れでも 401 にはせず匿名として扱う。閲覧は誰にでも許す仕様なので、
    トークンが古いだけでタイムラインが読めなくなるのは筋が通らない。ログイン中の利用者に
    追加の情報を載せるだけの用途に使い、書き込みには必ず requireAuth を使うこと。
    """

    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        g.user = _verifiedClaims()

        return view(*args, **kwargs)

    return wrapper
