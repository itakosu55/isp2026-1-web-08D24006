import { initializeApp } from 'firebase/app'
import { getAuth, type Auth } from 'firebase/auth'

// 設定値の意味と、秘密情報ではない理由は env.d.ts のコメントを参照。
const config = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
}

/**
 * Firebase の設定が揃っているか。
 *
 * frontend/.env を用意していない環境 (CI や、クローンしただけの開発環境) では未設定になる。
 * その状態で getAuth() を呼ぶと auth/invalid-api-key が投げられ、アプリ全体が
 * 起動しなくなってしまう。ツイートの閲覧はもともと認証を必要としないので、
 * 設定が無いときは Auth を初期化せず「ログインだけができない」状態で動かす。
 */
export const isFirebaseConfigured = Object.values(config).every(
  (value) => typeof value === 'string' && value.length > 0,
)

export const auth: Auth | null = isFirebaseConfigured ? getAuth(initializeApp(config)) : null
