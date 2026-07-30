<script setup lang="ts">
import { RouterView } from 'vue-router'
import UApp from '@nuxt/ui/components/App.vue'
import UDashboardGroup from '@nuxt/ui/components/DashboardGroup.vue'
import { ja } from '@nuxt/ui/locale'

import AppSidebar from '@/components/AppSidebar.vue'
</script>

<template>
  <UApp :locale="ja" :toaster="{ position: 'top-center' }">
    <UDashboardGroup storage="local" unit="rem">
      <AppSidebar />
      <RouterView />
    </UDashboardGroup>
  </UApp>
</template>
