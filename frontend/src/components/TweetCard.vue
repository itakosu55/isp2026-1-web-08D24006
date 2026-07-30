<script setup lang="ts">
import { computed, ref } from 'vue'
import { isAxiosError } from 'axios'
import UAvatar from '@nuxt/ui/components/Avatar.vue'
import UButton from '@nuxt/ui/components/Button.vue'
import UDropdownMenu from '@nuxt/ui/components/DropdownMenu.vue'
import UModal from '@nuxt/ui/components/Modal.vue'
import UTextarea from '@nuxt/ui/components/Textarea.vue'
import type { DropdownMenuItem } from '@nuxt/ui/components/DropdownMenu.vue'
import { useToast } from '@nuxt/ui/composables'

import api from '@/api/client'
import { MAX_TWEET_LENGTH } from '@/constants/tweet'
import { DEFAULT_DISPLAY_NAME, useAuthStore } from '@/stores/auth'
import type { Tweet } from '@/types/tweet'
import { formatAbsoluteTime, formatRelativeTime } from '@/utils/datetime'
import { toErrorMessage } from '@/utils/error'

/** カウンタを強調し始める残り文字数。TweetComposer と揃えている。 */
const WARNING_THRESHOLD = 20

const props = defineProps<{
  tweet: Tweet
  /** 相対時刻を計算する基準時刻 (ミリ秒)。親から渡すことでタイマーを 1 本に集約する。 */
  now?: number
}>()

// 編集・削除の通信はカード内で完結させ、結果だけを親に伝える。編集中かどうかという
// UI の状態がカード内にある以上、その完了と失敗もここで扱うほうが素直になる。
const emit = defineEmits<{
  /** 編集が成功した。ペイロードは更新後のツイート。 */
  updated: [tweet: Tweet]
  /** 削除された、または既に存在しなかった。ペイロードは対象の id。 */
  deleted: [id: number]
}>()

const toast = useToast()
const authStore = useAuthStore()

const isEditing = ref(false)
const draft = ref('')
const isSaving = ref(false)
const isDeleting = ref(false)
const isConfirmOpen = ref(false)

// ユーザ機能の導入前に投稿されたツイートは user_id が NULL で、JOIN しても
// 投稿者が引けない。その場合は「名無しのワニ」として扱う。
const authorName = computed(() => props.tweet.author_name ?? DEFAULT_DISPLAY_NAME)
const authorPhotoUrl = computed(() => props.tweet.author_photo_url ?? undefined)

const relativeTime = computed(() => formatRelativeTime(props.tweet.ts, props.now))
const absoluteTime = computed(() => formatAbsoluteTime(props.tweet.ts))

const isEdited = computed(() => props.tweet.updated_at !== null)
const editedTime = computed(() =>
  props.tweet.updated_at === null ? '' : formatAbsoluteTime(props.tweet.updated_at),
)

// 投稿者が NULL のツイートは誰のものでもないため、操作の対象にしない。
const isOwn = computed(() => props.tweet.user_id !== null && props.tweet.user_id === authStore.uid)

// サロゲートペア (絵文字など) を 1 文字として数える。
const draftLength = computed(() => [...draft.value].length)
const remaining = computed(() => MAX_TWEET_LENGTH - draftLength.value)
const isTooLong = computed(() => remaining.value < 0)

const canSave = computed(
  () =>
    draft.value.trim().length > 0 &&
    !isTooLong.value &&
    draft.value !== props.tweet.text &&
    !isSaving.value,
)

const menuItems = computed<DropdownMenuItem[][]>(() => [
  [{ label: '編集', icon: 'i-lucide-pencil', onSelect: () => startEdit() }],
  [
    {
      label: '削除',
      icon: 'i-lucide-trash-2',
      color: 'error',
      onSelect: () => {
        isConfirmOpen.value = true
      },
    },
  ],
])

/** 対象のツイートが既に無いことを示すエラーか。 */
function isGone(error: unknown): boolean {
  return isAxiosError(error) && error.response?.status === 404
}

/** API のエラーから利用者に伝える文言を決める。 */
function describeError(error: unknown, fallback: string): { title: string; description?: string } {
  if (isAxiosError(error)) {
    const status = error.response?.status

    if (status === 401) {
      return { title: 'ログインの有効期限が切れました。ログインし直してください。' }
    }

    if (status === 403) {
      return { title: '自分のツイートしか編集・削除できません。' }
    }

    if (status === 404) {
      return { title: 'このツイートは既に削除されています。' }
    }
  }

  return { title: fallback, description: toErrorMessage(error) }
}

function startEdit() {
  draft.value = props.tweet.text
  isEditing.value = true
}

function cancelEdit() {
  isEditing.value = false
}

async function saveEdit() {
  if (!canSave.value) {
    return
  }

  isSaving.value = true

  try {
    const response = await api.patch<Tweet>(`/api/tweet/${props.tweet.id}`, {
      message: draft.value,
    })

    isEditing.value = false
    emit('updated', response.data)
    toast.add({ title: 'ツイートを編集しました。', color: 'success', icon: 'i-lucide-check' })
  } catch (error) {
    // 編集しようとしたツイートが既に無いなら、タイムラインからも取り除く。
    if (isGone(error)) {
      isEditing.value = false
      emit('deleted', props.tweet.id)
    }

    toast.add({
      ...describeError(error, 'ツイートを編集できませんでした。'),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isSaving.value = false
  }
}

async function deleteTweet() {
  isDeleting.value = true

  try {
    await api.delete(`/api/tweet/${props.tweet.id}`)

    isConfirmOpen.value = false
    emit('deleted', props.tweet.id)
    toast.add({ title: 'ツイートを削除しました。', color: 'success', icon: 'i-lucide-check' })
  } catch (error) {
    // 既に消えていたなら目的は果たされている。表示だけ現実に合わせる。
    if (isGone(error)) {
      isConfirmOpen.value = false
      emit('deleted', props.tweet.id)
    }

    toast.add({
      ...describeError(error, 'ツイートを削除できませんでした。'),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isDeleting.value = false
  }
}
</script>

<template>
  <article
    class="rounded-xl bg-default p-4 ring ring-default transition-colors hover:bg-elevated/50"
  >
    <div class="flex gap-3">
      <UAvatar :src="authorPhotoUrl" :alt="authorName" size="md" class="shrink-0 bg-primary/10">
        <span v-if="!authorPhotoUrl" class="text-lg leading-none" aria-hidden="true">🐊</span>
      </UAvatar>

      <div class="min-w-0 flex-1">
        <div class="flex items-start justify-between gap-2">
          <div class="flex min-w-0 flex-wrap items-baseline gap-x-2">
            <span class="truncate font-semibold text-highlighted">{{ authorName }}</span>
            <time
              :datetime="tweet.ts"
              :title="absoluteTime"
              class="shrink-0 text-sm text-muted tabular-nums"
            >
              {{ relativeTime }}
            </time>
            <span v-if="isEdited" :title="editedTime" class="shrink-0 text-sm text-dimmed">
              編集済み
            </span>
          </div>

          <!-- 操作できるのは自分のツイートだけ。他人のカードにはメニューを出さない。 -->
          <UDropdownMenu v-if="isOwn" :items="menuItems" class="shrink-0">
            <UButton
              icon="i-lucide-ellipsis"
              color="neutral"
              variant="ghost"
              size="xs"
              aria-label="ツイートの操作"
            />
          </UDropdownMenu>
        </div>

        <div v-if="isEditing" class="mt-1">
          <UTextarea
            v-model="draft"
            :rows="2"
            :maxrows="8"
            :disabled="isSaving"
            :color="isTooLong ? 'error' : 'primary'"
            autofocus
            autoresize
            variant="none"
            placeholder="いまどうしてる？"
            aria-label="ツイート本文の編集"
            class="w-full"
            :ui="{ base: 'p-0 resize-none' }"
            @keydown.esc="cancelEdit"
            @keydown.ctrl.enter="saveEdit"
            @keydown.meta.enter="saveEdit"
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
              {{ draftLength }}/{{ MAX_TWEET_LENGTH }}
            </span>

            <UButton
              label="キャンセル"
              color="neutral"
              variant="ghost"
              :disabled="isSaving"
              @click="cancelEdit"
            />

            <UButton
              label="保存する"
              icon="i-lucide-check"
              color="primary"
              :loading="isSaving"
              :disabled="!canSave"
              @click="saveEdit"
            />
          </div>
        </div>

        <p v-else class="mt-1 break-words whitespace-pre-wrap text-default">{{ tweet.text }}</p>
      </div>
    </div>

    <UModal
      v-model:open="isConfirmOpen"
      title="ツイートを削除しますか？"
      description="削除したツイートはタイムラインから消え、元に戻せません。"
    >
      <template #footer>
        <div class="flex w-full justify-end gap-2">
          <UButton
            label="キャンセル"
            color="neutral"
            variant="ghost"
            :disabled="isDeleting"
            @click="isConfirmOpen = false"
          />

          <UButton
            label="削除する"
            icon="i-lucide-trash-2"
            color="error"
            :loading="isDeleting"
            @click="deleteTweet"
          />
        </div>
      </template>
    </UModal>
  </article>
</template>
