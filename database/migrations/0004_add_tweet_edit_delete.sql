-- ツイートの編集と削除に対応する。
--
-- 削除は行を消さずに deleted_at を立てる論理削除にする。物理削除でも id は
-- AUTOINCREMENT なので採番が巻き戻ることはないが、いいねや返信のように messages を
-- 参照するテーブルを後から足したときに参照先が消えて壊れる。いつ何が消えたのかを
-- 追えるようにしておく意味もある。
--
-- どちらも既定値が NULL の列なので ALTER TABLE ... ADD COLUMN で足せる。既存の
-- ツイートは updated_at = NULL (未編集)、deleted_at = NULL (未削除) のまま残る。
ALTER TABLE messages ADD COLUMN updated_at TEXT;

ALTER TABLE messages ADD COLUMN deleted_at TEXT;

-- タイムラインは「削除されていないツイートを id の降順に N 件」で引く。
-- 条件付きインデックスにしておくと、走査の対象そのものから削除済みの行が外れる。
CREATE INDEX idx_messages_visible ON messages(id DESC) WHERE deleted_at IS NULL;
