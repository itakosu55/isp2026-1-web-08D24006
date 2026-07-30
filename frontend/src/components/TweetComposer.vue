<script setup lang="ts">
import { computed } from 'vue'
import UAvatar from '@nuxt/ui/components/Avatar.vue'
import UButton from '@nuxt/ui/components/Button.vue'
import UTextarea from '@nuxt/ui/components/Textarea.vue'

/** 1 ツイートの最大文字数。データベース側は TEXT なので、あくまで UI 上の目安。 */
const MAX_LENGTH = 140

/** カウンタを強調し始める残り文字数。 */
const WARNING_THRESHOLD = 20

const props = defineProps<{
  /** 送信中かどうか。true の間は入力と送信を止める。 */
  pending?: boolean
}>()

const emit = defineEmits<{ submit: [] }>()

const message = defineModel<string>({ required: true })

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
    <div class="flex gap-3">
      <UAvatar alt="あなた" size="md" class="shrink-0 bg-primary/10">
        <span class="text-lg leading-none" aria-hidden="true">🐊</span>
      </UAvatar>

      <div class="min-w-0 flex-1">
        <UTextarea
          v-model="message"
          :rows="2"
          :maxrows="8"
          :disabled="pending"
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
