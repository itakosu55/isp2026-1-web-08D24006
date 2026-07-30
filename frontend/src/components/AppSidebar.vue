<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import UAvatar from '@nuxt/ui/components/Avatar.vue'
import UButton from '@nuxt/ui/components/Button.vue'
import UDashboardSidebar from '@nuxt/ui/components/DashboardSidebar.vue'
import UDropdownMenu from '@nuxt/ui/components/DropdownMenu.vue'
import UNavigationMenu from '@nuxt/ui/components/NavigationMenu.vue'
import UColorModeSwitch from '@nuxt/ui/components/color-mode/ColorModeSwitch.vue'
import type { NavigationMenuItem } from '@nuxt/ui/components/NavigationMenu.vue'
import type { DropdownMenuItem } from '@nuxt/ui/components/DropdownMenu.vue'
import { useToast } from '@nuxt/ui/composables'

import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const toast = useToast()
const authStore = useAuthStore()

// 遷移先が実在する項目だけを置く。画面を増やしたらここに追加する。
const items: NavigationMenuItem[] = [{ label: 'ホーム', icon: 'i-lucide-house', to: '/' }]

const accountItems = computed<DropdownMenuItem[][]>(() => [
  [{ label: authStore.displayName, avatar: { alt: authStore.displayName }, type: 'label' }],
  [{ label: 'ログアウト', icon: 'i-lucide-log-out', onSelect: () => logout() }],
])

async function logout() {
  try {
    await authStore.logout()
    toast.add({ title: 'ログアウトしました。', color: 'success', icon: 'i-lucide-check' })
    await router.push({ name: 'home' })
  } catch (error) {
    toast.add({
      title: 'ログアウトできませんでした。',
      description: error instanceof Error ? error.message : String(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  }
}
</script>

<template>
  <UDashboardSidebar id="app-sidebar" :ui="{ footer: 'border-t border-default' }">
    <template #header>
      <RouterLink to="/" class="flex items-center gap-2 text-lg font-bold">
        <span class="text-2xl leading-none" aria-hidden="true">🐊</span>
        <span class="text-primary">Wanitter</span>
      </RouterLink>
    </template>

    <UNavigationMenu :items="items" orientation="vertical" />

    <template #footer>
      <div class="flex w-full flex-col gap-3">
        <!-- ログイン状態が確定するまでは、どちらの導線も出さずに場所だけ確保しておく。 -->
        <template v-if="authStore.isReady">
          <UDropdownMenu v-if="authStore.isLoggedIn" :items="accountItems" class="w-full">
            <UButton color="neutral" variant="ghost" class="w-full justify-start" block>
              <UAvatar
                :src="authStore.photoUrl"
                :alt="authStore.displayName"
                size="xs"
                class="bg-primary/10"
              >
                <span v-if="!authStore.photoUrl" class="leading-none" aria-hidden="true">🐊</span>
              </UAvatar>
              <span class="truncate">{{ authStore.displayName }}</span>
            </UButton>
          </UDropdownMenu>

          <UButton
            v-else
            icon="i-lucide-log-in"
            label="ログイン"
            color="primary"
            block
            :to="{ name: 'login' }"
          />
        </template>

        <div class="flex w-full items-center justify-between gap-2">
          <span class="text-sm text-muted">ダークモード</span>
          <UColorModeSwitch />
        </div>
      </div>
    </template>
  </UDashboardSidebar>
</template>
