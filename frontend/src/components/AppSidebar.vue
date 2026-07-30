<script setup lang="ts">
import { RouterLink } from 'vue-router'
import UDashboardSidebar from '@nuxt/ui/components/DashboardSidebar.vue'
import UNavigationMenu from '@nuxt/ui/components/NavigationMenu.vue'
import UColorModeSwitch from '@nuxt/ui/components/color-mode/ColorModeSwitch.vue'
import type { NavigationMenuItem } from '@nuxt/ui/components/NavigationMenu.vue'

// 遷移先が実在する項目だけを置く。画面を増やしたらここに追加する。
const items: NavigationMenuItem[] = [{ label: 'ホーム', icon: 'i-lucide-house', to: '/' }]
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
      <div class="flex w-full items-center justify-between gap-2">
        <span class="text-sm text-muted">ダークモード</span>
        <UColorModeSwitch />
      </div>
    </template>
  </UDashboardSidebar>
</template>
