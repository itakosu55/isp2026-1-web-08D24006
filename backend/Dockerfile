FROM python:3.14.6

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1 \
  PORT=8080

WORKDIR /app
ENV FLASK_APP=app

COPY ./flaskapp/requirements.txt ./

RUN pip install --upgrade pip \
  && pip install -r requirements.txt

COPY ./flaskapp ./

CMD ["uwsgi", "--ini", "uwsgi.ini"]
