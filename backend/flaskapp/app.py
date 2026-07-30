from flask import Flask, jsonify, request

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


@app.route("/")
def index():
    return "Flask is working!!!"


@app.route("/api", methods=["GET"])
def api():
    return "API is working!!!"


@app.route("/api/tweet", methods=["POST"])
@auth.requireAuth
def post_tweet():
    post_data = request.get_json(silent=True)

    if not isinstance(post_data, dict):
        return jsonify({"error": "JSON 形式の body が必要です。"}), 400

    message = post_data.get("message")

    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "message には空でない文字列を指定してください。"}), 400

    # Python の str は Unicode のコードポイント列なので、フロントエンドが
    # [...message].length で数えた長さ (サロゲートペアを 1 文字と数える) と一致する。
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify(
            {"error": f"message は {MAX_MESSAGE_LENGTH} 文字以内にしてください。"}
        ), 400

    db.insertMessage(message, auth.currentUser()["uid"])
    return jsonify({"success": True})


@app.route("/api/tweet", methods=["GET"])
def get_tweet():
    try:
        from_id = _getIntArg("from_id")
        before_id = _getIntArg("before_id")
        limit = _getIntArg("limit")
    except ValueError:
        return jsonify(
            {"error": "from_id, before_id, limit には整数を指定してください。"}
        ), 400

    messages = db.getMessages(from_id=from_id, before_id=before_id, limit=limit)
    return jsonify(messages)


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
