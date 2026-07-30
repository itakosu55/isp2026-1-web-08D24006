import axios from 'axios'

import { auth, waitForAuthReady } from '@/firebase'

/** バックエンドへのリクエストのタイムアウト (ミリ秒)。 */
export const REQUEST_TIMEOUT_MS = 3000

const api = axios.create({ timeout: REQUEST_TIMEOUT_MS })

/**
 * ログイン中なら ID トークンを Authorization ヘッダに載せる。
 *
 * getIdToken() は期限が切れていれば自動で更新してくれるので、
 * トークンの再取得をこちらで管理する必要はない。
 * 未ログインならヘッダを付けない。閲覧系の API は認証不要のため、これで通る。
 *
 * ログイン状態の復元を待ってから判断するのが要点。待たずに currentUser を見ると、
 * ページを開いた直後のリクエストだけがトークン無しで飛び、ログイン済みでも匿名として
 * 扱われてしまう (タイムラインの liked_by_me が再読み込みのたびに false に戻っていた原因)。
 */
api.interceptors.request.use(async (config) => {
  await waitForAuthReady()

  const currentUser = auth?.currentUser

  if (currentUser != null) {
    config.headers.set('Authorization', `Bearer ${await currentUser.getIdToken()}`)
  }

  return config
})

export default api
