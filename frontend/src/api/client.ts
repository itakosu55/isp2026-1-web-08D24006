import axios from 'axios'

import { auth } from '@/firebase'

/** バックエンドへのリクエストのタイムアウト (ミリ秒)。 */
export const REQUEST_TIMEOUT_MS = 3000

const api = axios.create({ timeout: REQUEST_TIMEOUT_MS })

/**
 * ログイン中なら ID トークンを Authorization ヘッダに載せる。
 *
 * getIdToken() は期限が切れていれば自動で更新してくれるので、
 * トークンの再取得をこちらで管理する必要はない。
 * 未ログインならヘッダを付けない。閲覧系の API は認証不要のため、これで通る。
 */
api.interceptors.request.use(async (config) => {
  const currentUser = auth?.currentUser

  if (currentUser != null) {
    config.headers.set('Authorization', `Bearer ${await currentUser.getIdToken()}`)
  }

  return config
})

export default api
