const relativeFormatter = new Intl.RelativeTimeFormat('ja', { numeric: 'auto' })

const absoluteFormatter = new Intl.DateTimeFormat('ja-JP', {
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})

/** 1 つ上の単位に切り上がるまでの量。秒 → 分 → 時 → 日 → 週 → 月 → 年 の順。 */
const divisions: { amount: number; unit: Intl.RelativeTimeFormatUnit }[] = [
  { amount: 60, unit: 'second' },
  { amount: 60, unit: 'minute' },
  { amount: 24, unit: 'hour' },
  { amount: 7, unit: 'day' },
  { amount: 4.34524, unit: 'week' },
  { amount: 12, unit: 'month' },
  { amount: Number.POSITIVE_INFINITY, unit: 'year' },
]

/**
 * ISO 8601 形式のタイムスタンプを「3分前」のような相対表記にする。
 *
 * @param ts ISO 8601 形式のタイムスタンプ
 * @param now 比較の基準となる時刻 (ミリ秒)
 */
export function formatRelativeTime(ts: string, now: number = Date.now()): string {
  const date = new Date(ts)

  if (Number.isNaN(date.getTime())) {
    return ''
  }

  let duration = (date.getTime() - now) / 1000

  for (const division of divisions) {
    if (Math.abs(duration) < division.amount) {
      return relativeFormatter.format(Math.round(duration), division.unit)
    }

    duration /= division.amount
  }

  return absoluteFormatter.format(date)
}

/** ISO 8601 形式のタイムスタンプを「2026/07/30 12:34:56」のような絶対表記にする。 */
export function formatAbsoluteTime(ts: string): string {
  const date = new Date(ts)

  if (Number.isNaN(date.getTime())) {
    return ''
  }

  return absoluteFormatter.format(date)
}
