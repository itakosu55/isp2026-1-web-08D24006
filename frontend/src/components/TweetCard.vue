<script setup lang="ts">
import { computed } from 'vue'
import UAvatar from '@nuxt/ui/components/Avatar.vue'

import { DEFAULT_DISPLAY_NAME } from '@/stores/auth'
import type { Tweet } from '@/types/tweet'
import { formatAbsoluteTime, formatRelativeTime } from '@/utils/datetime'

const props = defineProps<{
  tweet: Tweet
  /** 相対時刻を計算する基準時刻 (ミリ秒)。親から渡すことでタイマーを 1 本に集約する。 */
  now?: number
}>()

// ユーザ機能の導入前に投稿されたツイートは user_id が NULL で、JOIN しても
// 投稿者が引けない。その場合は「名無しのワニ」として扱う。
const authorName = computed(() => props.tweet.author_name ?? DEFAULT_DISPLAY_NAME)
const authorPhotoUrl = computed(() => props.tweet.author_photo_url ?? undefined)

const relativeTime = computed(() => formatRelativeTime(props.tweet.ts, props.now))
const absoluteTime = computed(() => formatAbsoluteTime(props.tweet.ts))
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
        <div class="flex items-baseline gap-2">
          <span class="truncate font-semibold text-highlighted">{{ authorName }}</span>
          <time
            :datetime="tweet.ts"
            :title="absoluteTime"
            class="shrink-0 text-sm text-muted tabular-nums"
          >
            {{ relativeTime }}
          </time>
        </div>

        <p class="mt-1 break-words whitespace-pre-wrap text-default">{{ tweet.text }}</p>
      </div>
    </div>
  </article>
</template>
