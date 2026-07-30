import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueJsx from '@vitejs/plugin-vue-jsx'
import vueDevTools from 'vite-plugin-vue-devtools'
import ui from '@nuxt/ui/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueJsx(),
    vueDevTools(),
    ui({
      // ワニ (Wanitter) に因んだエメラルドを基調にする
      ui: { colors: { primary: 'emerald', neutral: 'slate' } },
      // アイコンをビルド時にバンドルする (無効だと実行時に api.iconify.design を参照してしまう)
      icon: { clientBundle: { scan: true } },
      // 自動 import は使わず明示 import に統一する。
      // CI は `pnpm build` とは独立に `pnpm type-check` を実行するため、
      // vite が生成する components.d.ts / auto-imports.d.ts に型解決を依存させられない。
      autoImport: false,
      components: false,
    }),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    host: true, // Dockerコンテナ外部からのアクセスを許可
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://backend:3031', // バックエンドのコンテナ名とポートを指定
        changeOrigin: true,
      },
    },
  },
})
