-- 「誰がどのツイートにいいねしたか」を 1 行 1 件で持つ。
--
-- 複合主キーが二重いいねを防ぐ。アプリ側で「既に押したか」を確かめてから INSERT する形だと、
-- 確認と INSERT の間に同じ操作が挟まれれば通ってしまう。DB の制約にしておけば必ず弾かれる。
--
-- 主キーの先頭列が message_id なので、「このツイートのいいね数」も「この人がこのツイートを
-- いいねしたか」も主キーのインデックスだけで引ける。そのため追加のインデックスは張らない
-- (user_id 単独の索引が要るのは「自分がいいねしたツイート一覧」を作るときで、そのときに足す)。
--
-- messages(id) への外部キーは論理削除のおかげで壊れない。削除されたツイートも行としては
-- 残るため、参照先が消えることがない (0004 が論理削除を選んだ理由そのもの)。
CREATE TABLE likes(
    message_id INTEGER NOT NULL REFERENCES messages(id),
    user_id TEXT NOT NULL REFERENCES users(uid),
    created_at TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now')),
    PRIMARY KEY (message_id, user_id)
);
