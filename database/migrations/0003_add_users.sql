-- Firebase Authentication で認証したユーザを保持する。
-- パスワードは Firebase 側が持つため、ここには一切保存しない。
-- uid は Firebase の UID をそのまま主キーにする。
CREATE TABLE users(
    uid TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    photo_url TEXT,
    created_at TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
);

-- 投稿者を messages に紐付ける。
-- 既定値が NULL の列追加なので ALTER TABLE で足せる (SQLite は既定値が NULL のときに限り
-- REFERENCES 付きの ADD COLUMN を許す)。0001/0002 のように DROP TABLE をしないため、
-- ユーザ機能の導入前に投稿された既存のツイートは user_id = NULL のまま残り、
-- フロントエンドでは「名無しのワニ」として表示される。
ALTER TABLE messages ADD COLUMN user_id TEXT REFERENCES users(uid);

-- タイムラインは messages と users を user_id で LEFT JOIN して引く。
CREATE INDEX idx_messages_user_id ON messages(user_id);
