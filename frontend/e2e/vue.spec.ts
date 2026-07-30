import { test, expect } from '@playwright/test'

// See here how to get started:
// https://playwright.dev/docs/intro
test('visits the app root url', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1, name: 'ホーム' })).toBeVisible()
})

test('shows the tweet composer', async ({ page }) => {
  await page.goto('/')

  const textarea = page.getByPlaceholder('いまどうしてる？')
  await expect(textarea).toBeVisible()

  // 本文が空のあいだは送信できない
  const submitButton = page.getByRole('button', { name: 'ツイートする' })
  await expect(submitButton).toBeDisabled()

  await textarea.fill('こんにちは')
  await expect(submitButton).toBeEnabled()
})
