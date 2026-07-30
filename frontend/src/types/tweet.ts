/** バックエンドの `backend/flaskapp/typedefs.py` の `Tweet` に対応する。 */
export interface Tweet {
  id: number
  text: string
  /** ISO 8601 形式: 2023-03-15T12:34:56.789Z */
  ts: string
}
