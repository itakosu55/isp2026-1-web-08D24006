/// <reference types="vite/client" />

/**
 * Firebase の Web 設定。
 *
 * apiKey を含めて秘密情報ではない。これらはクライアントの JavaScript バンドルに必ず
 * 含まれる公開識別子であり、アクセス制御はバックエンドの ID トークン検証が担う。
 * それでも値の受け渡しは backend/flaskapp/.env.sample と同じ流儀に揃えて環境変数で行う。
 */
interface ImportMetaEnv {
  readonly VITE_FIREBASE_API_KEY: string
  readonly VITE_FIREBASE_AUTH_DOMAIN: string
  readonly VITE_FIREBASE_PROJECT_ID: string
  readonly VITE_FIREBASE_APP_ID: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
