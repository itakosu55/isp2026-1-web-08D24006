<script setup lang="ts">
import { computed } from 'vue'
import UAvatar from '@nuxt/ui/components/Avatar.vue'
import UButton from '@nuxt/ui/components/Button.vue'
import UTextarea from '@nuxt/ui/components/Textarea.vue'

import { useAuthStore } from '@/stores/auth'

/** 1 ツイートの最大文字数。バックエンドの MAX_MESSAGE_LENGTH と揃えている。 */
const MAX_LENGTH = 140

/** カウンタを強調し始める残り文字数。 */
const WARNING_THRESHOLD = 20

const props = defineProps<{
  /** 送信中かどうか。true の間は入力と送信を止める。 */
  pending?: boolean
}>()

const emit = defineEmits<{ submit: [] }>()

const message = defineModel<string>({ required: true })

const authStore = useAuthStore()

// サロゲートペア (絵文字など) を 1 文字として数える。
const length = computed(() => [...message.value].length)
const remaining = computed(() => MAX_LENGTH - length.value)
const isTooLong = computed(() => remaining.value < 0)

const canSubmit = computed(
  () => message.value.trim().length > 0 && !isTooLong.value && !props.pending,
)

function submit() {
  if (!canSubmit.value) {
    return
  }

  emit('submit')
}
</script>

<template>
  <section class="rounded-xl bg-default p-4 ring ring-default">
    <!-- 未ログインでは投稿できない。閲覧は自由なので、邪魔をせずログインへ誘導するだけにする。 -->
    <div
      v-if="authStore.isReady && !authStore.isLoggedIn"
      class="flex flex-col items-center gap-3 py-4 text-center"
    >
      <span class="text-3xl" aria-hidden="true">🐊</span>
      <p class="text-muted">ログインするとツイートできます。</p>
      <UButton
        icon="i-lucide-log-in"
        label="ログイン / 新規登録"
        color="primary"
        :to="{ name: 'login' }"
      />
    </div>

    <div v-else class="flex gap-3">
      <UAvatar
        :src="authStore.photoUrl"
        :alt="authStore.displayName"
        size="md"
        class="shrink-0 bg-primary/10"
      >
        <span v-if="!authStore.photoUrl" class="text-lg leading-none" aria-hidden="true">🐊</span>
      </UAvatar>

      <div class="min-w-0 flex-1">
        <UTextarea
          v-model="message"
          :rows="2"
          :maxrows="8"
          :disabled="pending || !authStore.isReady"
          :color="isTooLong ? 'error' : 'primary'"
          autoresize
          variant="none"
          size="lg"
          placeholder="いまどうしてる？"
          aria-label="ツイート本文"
          class="w-full"
          :ui="{ base: 'p-0 resize-none' }"
        />

        <div class="mt-2 flex items-center justify-end gap-3 border-t border-default pt-3">
          <span
            class="text-sm tabular-nums"
            :class="
              isTooLong
                ? 'text-error'
                : remaining <= WARNING_THRESHOLD
                  ? 'text-warning'
                  : 'text-muted'
            "
          >
            {{ length }}/{{ MAX_LENGTH }}
          </span>

          <UButton
            :loading="pending"
            :disabled="!canSubmit"
            icon="i-lucide-send"
            label="ツイートする"
            color="primary"
            @click="submit"
          />
        </div>
      </div>
    </div>
  </section>
</template>
