/** 例外から画面に出せるメッセージを取り出す。 */
export function toErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}
