from flask import Flask, Response, jsonify, request

import auth
import db

app = Flask(__name__)

MAX_MESSAGE_LENGTH = 140
"""1 ツイートの最大文字数。フロントエンドの TweetComposer.vue の MAX_LENGTH と揃える。"""

MAX_DISPLAY_NAME_LENGTH = 50
"""表示名の最大文字数。"""

DEFAULT_DISPLAY_NAME = "名無しのワニ"
"""表示名を決められなかったときの既定値。フロントエンドのフォールバックと揃える。"""


def _getIntArg(name: str) -> int | None:
    """クエリパラメータを整数として取り出す。未指定なら None、整数でなければ ValueError。"""
    value = request.args.get(name)

    if value is None:
        return None

    return int(value)


def _readMessage() -> str:
    """リクエストの body からツイート本文を取り出して検証する。

    :raises ValueError: body が JSON でない、本文が空、または長すぎる場合
    """
    post_data = request.get_json(silent=True)

    if not isinstance(post_data, dict):
        raise ValueError("JSON 形式の body が必要です。")

    message = post_data.get("message")

    if not isinstance(message, str) or not message.strip():
        raise ValueError("message には空でない文字列を指定してください。")

    # Python の str は Unicode のコードポイント列なので、フロントエンドが
    # [...message].length で数えた長さ (サロゲートペアを 1 文字と数える) と一致する。
    if len(message) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"message は {MAX_MESSAGE_LENGTH} 文字以内にしてください。")

    return message


def _rejectUnlessOwn(tweet_id: int) -> tuple[Response, int] | None:
    """自分のツイートでなければエラー応答を返す。問題が無ければ None を返す。"""
    owner = db.getMessageOwner(tweet_id)

    if owner is None:
        return jsonify({"error": "ツイートが見つかりません。"}), 404

    # ユーザ機能の導入前に投稿されたツイートは user_id が None で、誰のものでもない。
    # uid は必ず文字列なので、この比較で誰にも編集・削除させないことになる。
    if owner["user_id"] != auth.currentUser()["uid"]:
        return jsonify({"error": "自分のツイートしか編集・削除できません。"}), 403

    return None


def _respondWithLike(tweet_id: int, liked: bool) -> tuple[Response, int] | Response:
    """いいねを付け外しして、更新後のツイートを返す。

    投稿者の確認はしない。いいねは他人のツイートに対してこそ行う操作なので、編集・削除と違って
    _rejectUnlessOwn は使わない (自分のツイートにいいねすることも許す)。

    更新後のツイート全体を返すのは PATCH /api/tweet/<id> と同じ形。いいね数の権威をサーバ側に
    置けるので、フロントエンドは応答をそのまま差し替えるだけで済む。
    """
    # 存在の確認と論理削除の確認を兼ねる。消えたツイートにはいいねを付けられない。
    if db.getMessageOwner(tweet_id) is None:
        return jsonify({"error": "ツイートが見つかりません。"}), 404

    uid = auth.currentUser()["uid"]

    if liked:
        db.likeMessage(tweet_id, uid)
    else:
        db.unlikeMessage(tweet_id, uid)

    updated = db.getMessage(tweet_id, uid)

    if updated is None:
        # 存在を確かめてから読み直すまでの間に、別の経路で削除された場合。
        return jsonify({"error": "ツイートが見つかりません。"}), 404

    return jsonify(updated)


@app.route("/")
def index():
    return "Flask is working!!!"


@app.route("/api", methods=["GET"])
def api():
    return "API is working!!!"


@app.route("/api/tweet", methods=["POST"])
@auth.requireAuth
def post_tweet():
    try:
        message = _readMessage()
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    db.insertMessage(message, auth.currentUser()["uid"])
    return jsonify({"success": True})


@app.route("/api/tweet", methods=["GET"])
@auth.optionalAuth
def get_tweet():
    """タイムラインを返す。閲覧は認証不要。

    ログイン中ならトークンから利用者を割り出し、各ツイートの liked_by_me に反映する。
    """
    try:
        from_id = _getIntArg("from_id")
        before_id = _getIntArg("before_id")
        limit = _getIntArg("limit")
    except ValueError:
        return jsonify(
            {"error": "from_id, before_id, limit には整数を指定してください。"}
        ), 400

    messages = db.getMessages(
        from_id=from_id,
        before_id=before_id,
        limit=limit,
        viewer_id=auth.viewerUid(),
    )
    return jsonify(messages)


@app.route("/api/tweet/<int:tweet_id>", methods=["PATCH"])
@auth.requireAuth
def patch_tweet(tweet_id: int):
    """自分のツイートの本文を書き換える。更新後のツイートを返す。"""
    try:
        message = _readMessage()
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    denied = _rejectUnlessOwn(tweet_id)

    if denied is not None:
        return denied

    db.updateMessage(tweet_id, auth.currentUser()["uid"], message)

    updated = db.getMessage(tweet_id, auth.currentUser()["uid"])

    if updated is None:
        # 所有者を確かめてから更新するまでの間に、別の経路で削除された場合。
        return jsonify({"error": "ツイートが見つかりません。"}), 404

    return jsonify(updated)


@app.route("/api/tweet/<int:tweet_id>", methods=["DELETE"])
@auth.requireAuth
def delete_tweet(tweet_id: int):
    """自分のツイートを削除する。行は残したまま削除済みの印を付ける (論理削除)。"""
    denied = _rejectUnlessOwn(tweet_id)

    if denied is not None:
        return denied

    db.softDeleteMessage(tweet_id, auth.currentUser()["uid"])

    return jsonify({"success": True})


@app.route("/api/tweet/<int:tweet_id>/like", methods=["POST"])
@auth.requireAuth
def post_like(tweet_id: int):
    """ツイートにいいねを付ける。既に押していれば何もしない (冪等)。"""
    return _respondWithLike(tweet_id, liked=True)


@app.route("/api/tweet/<int:tweet_id>/like", methods=["DELETE"])
@auth.requireAuth
def delete_like(tweet_id: int):
    """いいねを外す。押していなければ何もしない (冪等)。"""
    return _respondWithLike(tweet_id, liked=False)


@app.route("/api/tweet/count", methods=["GET"])
def get_tweet_count():
    try:
        from_id = _getIntArg("from_id")
    except ValueError:
        return jsonify({"error": "from_id には整数を指定してください。"}), 400

    count = db.getMessageCount(from_id)
    return f"{count}"


@app.route("/api/user", methods=["POST"])
@auth.requireAuth
def post_user():
    """ログインしたユーザを D1 に登録する。何度呼んでも安全 (upsert)。

    表示名とアバターは ID トークンの claims にも入っているが、メール+パスワードで
    登録した直後は claims に name がまだ乗らないことがあるため、body の display_name を
    優先して受け取る。
    """
    post_data = request.get_json(silent=True)
    claims = auth.currentUser()

    if post_data is not None and not isinstance(post_data, dict):
        return jsonify({"error": "JSON 形式の body が必要です。"}), 400

    requested_name = (post_data or {}).get("display_name")

    if requested_name is not None and not isinstance(requested_name, str):
        return jsonify({"error": "display_name には文字列を指定してください。"}), 400

    display_name = (requested_name or claims.get("name") or "").strip()

    if not display_name:
        display_name = DEFAULT_DISPLAY_NAME

    if len(display_name) > MAX_DISPLAY_NAME_LENGTH:
        return jsonify(
            {
                "error": f"display_name は {MAX_DISPLAY_NAME_LENGTH} 文字以内にしてください。"
            }
        ), 400

    uid = claims["uid"]
    db.upsertUser(uid, display_name, claims.get("picture"))

    return jsonify(db.getUser(uid))


@app.route("/api/user/me", methods=["GET"])
@auth.requireAuth
def get_user_me():
    user = db.getUser(auth.currentUser()["uid"])

    if user is None:
        return jsonify({"error": "ユーザが登録されていません。"}), 404

    return jsonify(user)


if __name__ == "__main__":
    app.run(host="0.0.0.0")
