<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { FirebaseError } from 'firebase/app'
import UAlert from '@nuxt/ui/components/Alert.vue'
import UButton from '@nuxt/ui/components/Button.vue'
import UDashboardNavbar from '@nuxt/ui/components/DashboardNavbar.vue'
import UDashboardPanel from '@nuxt/ui/components/DashboardPanel.vue'
import UFormField from '@nuxt/ui/components/FormField.vue'
import UInput from '@nuxt/ui/components/Input.vue'
import USeparator from '@nuxt/ui/components/Separator.vue'
import UTabs from '@nuxt/ui/components/Tabs.vue'
import { useToast } from '@nuxt/ui/composables'

import { useAuthStore } from '@/stores/auth'

/** Firebase が要求するパスワードの最小長。 */
const MIN_PASSWORD_LENGTH = 6

/** 表示名の最大文字数。バックエンドの MAX_DISPLAY_NAME_LENGTH と揃えている。 */
const MAX_DISPLAY_NAME_LENGTH = 50

const router = useRouter()
const toast = useToast()
const authStore = useAuthStore()

const tabs = [
  { value: 'login', label: 'ログイン', icon: 'i-lucide-log-in' },
  { value: 'signup', label: '新規登録', icon: 'i-lucide-user-plus' },
]

const mode = ref<string>('login')
const email = ref('')
const password = ref('')
const displayName = ref('')
const isPending = ref(false)

const isSignUp = computed(() => mode.value === 'signup')

const canSubmit = computed(() => {
  if (isPending.value || !authStore.isConfigured) {
    return false
  }

  if (email.value.trim().length === 0 || password.value.length < MIN_PASSWORD_LENGTH) {
    return false
  }

  // 新規登録のときだけ表示名を必須にする。
  return !isSignUp.value || displayName.value.trim().length > 0
})

/**
 * Firebase のエラーコードを日本語にする。
 *
 * 未知のコードは素通しする。ログイン失敗の理由はメールアドレスの存在有無を
 * 推測させないよう、Firebase 側でも invalid-credential にまとめられている。
 */
function toMessage(error: unknown): string {
  if (!(error instanceof FirebaseError)) {
    return error instanceof Error ? error.message : String(error)
  }

  switch (error.code) {
    case 'auth/invalid-credential':
    case 'auth/wrong-password':
    case 'auth/user-not-found':
      return 'メールアドレスかパスワードが正しくありません。'
    case 'auth/email-already-in-use':
      return 'このメールアドレスは既に登録されています。'
    case 'auth/invalid-email':
      return 'メールアドレスの形式が正しくありません。'
    case 'auth/weak-password':
      return `パスワードは ${MIN_PASSWORD_LENGTH} 文字以上にしてください。`
    case 'auth/popup-closed-by-user':
    case 'auth/cancelled-popup-request':
      return 'ログインが中断されました。'
    case 'auth/network-request-failed':
      return 'ネットワークに接続できませんでした。'
    default:
      return error.message
  }
}

async function run(action: () => Promise<void>, successTitle: string) {
  isPending.value = true

  try {
    await action()
    toast.add({ title: successTitle, color: 'success', icon: 'i-lucide-check' })
    await router.push({ name: 'home' })
  } catch (error) {
    toast.add({
      title: 'ログインできませんでした。',
      description: toMessage(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isPending.value = false
  }
}

function submit() {
  if (!canSubmit.value) {
    return
  }

  if (isSignUp.value) {
    run(
      () => authStore.signUpWithEmail(email.value.trim(), password.value, displayName.value.trim()),
      'ようこそ Wanitter へ！',
    )
    return
  }

  run(() => authStore.signInWithEmail(email.value.trim(), password.value), 'ログインしました！')
}

function submitWithGoogle() {
  run(() => authStore.signInWithGoogle(), 'ログインしました！')
}
</script>

<template>
  <UDashboardPanel id="login">
    <template #header>
      <UDashboardNavbar title="ログイン" icon="i-lucide-log-in" />
    </template>

    <template #body>
      <div class="mx-auto flex w-full max-w-md flex-col gap-6 py-8">
        <div class="flex flex-col items-center gap-2 text-center">
          <span class="text-4xl" aria-hidden="true">🐊</span>
          <h2 class="text-xl font-bold text-highlighted">Wanitter へようこそ</h2>
          <p class="text-sm text-muted">ログインすると、あなたの名前でツイートできます。</p>
        </div>

        <UAlert
          v-if="!authStore.isConfigured"
          color="warning"
          variant="subtle"
          icon="i-lucide-triangle-alert"
          title="Firebase の設定がありません"
          description="frontend/.env.sample を参考に frontend/.env を用意すると、ログインできるようになります。"
        />

        <UTabs v-model="mode" :items="tabs" :content="false" class="w-full" />

        <form class="flex flex-col gap-4" @submit.prevent="submit">
          <UFormField v-if="isSignUp" label="表示名" name="displayName" required>
            <UInput
              v-model="displayName"
              :maxlength="MAX_DISPLAY_NAME_LENGTH"
              :disabled="isPending"
              autocomplete="nickname"
              placeholder="ワニ太郎"
              class="w-full"
            />
          </UFormField>

          <UFormField label="メールアドレス" name="email" required>
            <UInput
              v-model="email"
              type="email"
              :disabled="isPending"
              autocomplete="email"
              placeholder="wani@example.com"
              class="w-full"
            />
          </UFormField>

          <UFormField
            label="パスワード"
            name="password"
            required
            :hint="`${MIN_PASSWORD_LENGTH} 文字以上`"
          >
            <UInput
              v-model="password"
              type="password"
              :disabled="isPending"
              :autocomplete="isSignUp ? 'new-password' : 'current-password'"
              class="w-full"
            />
          </UFormField>

          <UButton
            type="submit"
            :loading="isPending"
            :disabled="!canSubmit"
            :label="isSignUp ? '登録する' : 'ログインする'"
            color="primary"
            size="lg"
            block
          />
        </form>

        <USeparator label="または" />

        <UButton
          icon="i-lucide-chrome"
          label="Google でログイン"
          color="neutral"
          variant="outline"
          size="lg"
          block
          :disabled="isPending || !authStore.isConfigured"
          @click="submitWithGoogle"
        />
      </div>
    </template>
  </UDashboardPanel>
</template>
