import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ui from '@nuxt/ui/vue-plugin'

import App from './App.vue'
import router from './router'
import { useAuthStore } from './stores/auth'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(ui)

// ログイン状態の監視を始める。ここで await しないのは、Firebase の応答を待って
// 画面の表示を止めないため。判定が終わるまでは isReady が false のままになる。
useAuthStore().initialize()

app.mount('#app')
