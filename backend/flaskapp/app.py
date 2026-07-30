from flask import Flask, jsonify, request

import db

app = Flask(__name__)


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
def post_tweet():
    post_data = request.get_json()
    message = post_data["message"]
    db.insertMessage(message)
    return "success: " + message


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


if __name__ == "__main__":
    app.run(host="0.0.0.0")
