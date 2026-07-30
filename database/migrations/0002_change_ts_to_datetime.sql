DROP TABLE IF EXISTS messages;

CREATE TABLE messages(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    ts TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
);
