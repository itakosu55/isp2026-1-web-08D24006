/** バックエンドの `backend/flaskapp/typedefs.py` の `Tweet` に対応する。 */
export interface Tweet {
  id: number
  text: string
  /** ISO 8601 形式: 2023-03-15T12:34:56.789Z */
  ts: string
  /** 編集された日時 (ISO 8601 形式)。一度も編集されていなければ null。 */
  updated_at: string | null
  /** 投稿者の Firebase UID。ユーザ機能の導入前に投稿されたツイートは null。 */
  user_id: string | null
  /** users から JOIN した表示名。投稿者が不明なら null。 */
  author_name: string | null
  /** users から JOIN したアバターの URL。未設定なら null。 */
  author_photo_url: string | null
  /** このツイートに付いているいいねの数。 */
  like_count: number
  /** いま見ている人がこのツイートにいいねしているか。未ログインなら常に false。 */
  liked_by_me: boolean
}
