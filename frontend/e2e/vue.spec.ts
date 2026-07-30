import { test, expect, type Page } from '@playwright/test'

/** ダミーデータの総件数。1 ページ分 (10 件) を超えるように多めに用意する。 */
const TOTAL_TWEETS = 25

/** フロントエンドの PAGE_SIZE と揃える。 */
const PAGE_SIZE = 10

/**
 * id が TOTAL_TWEETS〜1 のダミーツイート。バックエンドと同じく新しい順に並ぶ。
 *
 * 投稿者は付けない。ユーザ機能の導入前に投稿されたツイート (user_id が NULL) を
 * 模しており、画面上は「名無しのワニ」として表示されるのが期待どおりの姿。
 */
const allTweets = Array.from({ length: TOTAL_TWEETS }, (_, index) => {
  const id = TOTAL_TWEETS - index

  return {
    id,
    text: `ツイート ${id}`,
    ts: new Date(Date.UTC(2026, 0, 1, 0, 0, id)).toISOString(),
    user_id: null,
    author_name: null,
    author_photo_url: null,
  }
})

/**
 * バックエンドを差し替えて、id によるページングだけを再現する。
 *
 * @returns 過去方向の取得で送られてきた before_id の一覧
 */
async function mockTweetApi(page: Page): Promise<number[]> {
  const requestedBeforeIds: number[] = []

  await page.route('**/api/tweet**', async (route) => {
    const url = new URL(route.request().url())

    if (url.pathname.endsWith('/count')) {
      await route.fulfill({ body: '0', contentType: 'text/html; charset=utf-8' })
      return
    }

    const beforeId = url.searchParams.get('before_id')
    const limit = Number(url.searchParams.get('limit') ?? PAGE_SIZE)

    if (beforeId !== null) {
      requestedBeforeIds.push(Number(beforeId))
    }

    const candidates =
      beforeId === null ? allTweets : allTweets.filter((tweet) => tweet.id < Number(beforeId))

    await route.fulfill({ json: candidates.slice(0, limit) })
  })

  return requestedBeforeIds
}

// See here how to get started:
// https://playwright.dev/docs/intro
test('visits the app root url', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1, name: 'ホーム' })).toBeVisible()
})

// 投稿には Firebase Authentication のログインが要る。テストは未ログインで走るため、
// コンポーザーの代わりにログインへの導線が出るのが期待どおりの姿になる。
// ログイン後の投稿まで通すには Firebase Auth Emulator が必要なので、ここでは扱わない。
test('prompts for login instead of the composer when signed out', async ({ page }) => {
  await page.goto('/')

  await expect(page.getByText('ログインするとツイートできます。')).toBeVisible()
  await expect(page.getByRole('link', { name: 'ログイン / 新規登録' })).toBeVisible()

  // 未ログインでは本文の入力欄そのものが出ない
  await expect(page.getByPlaceholder('いまどうしてる？')).toBeHidden()
})

test('shows the login form', async ({ page }) => {
  await page.goto('/login')

  await expect(page.getByRole('heading', { name: 'Wanitter へようこそ' })).toBeVisible()

  // 既定はログイン。表示名は新規登録のときだけ尋ねる
  await expect(page.getByLabel('メールアドレス')).toBeVisible()
  await expect(page.getByLabel('表示名')).toBeHidden()

  await page.getByRole('tab', { name: '新規登録' }).click()
  await expect(page.getByLabel('表示名')).toBeVisible()

  await expect(page.getByRole('button', { name: 'Google でログイン' })).toBeVisible()
})

test('keeps the timeline readable without logging in', async ({ page }) => {
  await mockTweetApi(page)

  await page.goto('/')

  // 閲覧は認証不要。投稿者が居ないツイートは「名無しのワニ」として並ぶ
  await expect(page.getByText(`ツイート ${TOTAL_TWEETS}`)).toBeVisible()
  await expect(page.getByText('名無しのワニ').first()).toBeVisible()
})

test('loads older tweets while scrolling to the bottom', async ({ page }) => {
  const requestedBeforeIds = await mockTweetApi(page)

  await page.goto('/')

  const articles = page.getByRole('article')

  // 最初は最新の 1 ページ分だけが並んでいる
  await expect(page.getByText(`ツイート ${TOTAL_TWEETS}`)).toBeVisible()
  await expect(articles).not.toHaveCount(TOTAL_TWEETS)

  // 末尾までスクロールするたびに過去のツイートが継ぎ足される
  await expect
    .poll(
      async () => {
        await articles.last().scrollIntoViewIfNeeded()
        return articles.count()
      },
      { timeout: 15000 },
    )
    .toBe(TOTAL_TWEETS)

  await expect(page.getByText('ツイート 1', { exact: true })).toBeVisible()
  await expect(page.getByText('これ以上のツイートはありません。')).toBeVisible()

  // 表示中で最も古い id をカーソルとして送っている
  expect(requestedBeforeIds[0]).toBe(TOTAL_TWEETS - PAGE_SIZE + 1)
})
