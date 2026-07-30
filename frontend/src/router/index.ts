import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    /** ログイン済みのユーザには見せない画面 (ログイン画面) であることを表す。 */
    requiresGuest?: boolean
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
    {
      path: '/login',
      name: 'login',
      // ログイン画面は初回表示に必要ないので遅延読み込みにする。
      component: () => import('../views/LoginView.vue'),
      meta: { requiresGuest: true },
    },
  ],
})

// タイムラインの閲覧は誰にでも許すため、'/' にガードは掛けない。
// ログイン済みのユーザがログイン画面に留まらないようにするためだけのガード。
router.beforeEach(async (to) => {
  if (to.meta.requiresGuest !== true) {
    return true
  }

  const authStore = useAuthStore()

  // リロード直後はログイン状態がまだ確定していないので、判定を待ってから振り分ける。
  await authStore.initialize()

  return authStore.isLoggedIn ? { name: 'home' } : true
})

export default router
