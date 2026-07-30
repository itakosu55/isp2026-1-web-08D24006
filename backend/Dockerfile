# syntax=docker/dockerfile:1

# Artifact Registry の無料枠が 0.5 GB しかないため、実行イメージは slim を使う。
# uWSGI は wheel が配布されておらずコンパイルが必要なので、
# ビルド用のツールチェーンはビルドステージに閉じ込め、実行イメージには持ち込まない。

FROM python:3.14.6-slim AS builder

# build-essential: uWSGI のコンパイル用
# libpcre2-dev: uWSGI の内部ルーティング（未導入だと機能が縮退する）
RUN apt-get update \
  && apt-get install -y --no-install-recommends build-essential libpcre2-dev \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY ./flaskapp/requirements.txt ./
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt


FROM python:3.14.6-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1 \
  PORT=8080

WORKDIR /app
ENV FLASK_APP=app

# コンパイル済み uWSGI が実行時に必要とする共有ライブラリだけを入れる。
RUN apt-get update \
  && apt-get install -y --no-install-recommends libpcre2-8-0 \
  && rm -rf /var/lib/apt/lists/*

# ビルドステージで作った wheel だけを使い、ネットワークへ取りに行かせない。
# COPY ではなく bind mount にしているのは、COPY するとその wheel 群が
# レイヤーとして残り、後段で rm しても約 10 MiB を消費し続けるため。
# --no-cache-dir を付けないと pip のホイールキャッシュがレイヤーに残る。
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
  pip install --no-cache-dir --no-index --find-links=/wheels /wheels/*.whl

COPY ./flaskapp ./

CMD ["uwsgi", "--ini", "uwsgi.ini"]
