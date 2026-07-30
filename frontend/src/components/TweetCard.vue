<script setup lang="ts">
import { computed } from 'vue'
import UAvatar from '@nuxt/ui/components/Avatar.vue'

import type { Tweet } from '@/types/tweet'
import { formatAbsoluteTime, formatRelativeTime } from '@/utils/datetime'

// 投稿者はまだデータベースに存在しないため、表示名とアバターは props で差し替えられるようにしておく。
// ユーザ登録機能を追加したらここに実データを流し込む。
const props = withDefaults(
  defineProps<{
    tweet: Tweet
    /** 相対時刻を計算する基準時刻 (ミリ秒)。親から渡すことでタイマーを 1 本に集約する。 */
    now?: number
    authorName?: string
    authorAvatar?: string
  }>(),
  {
    now: undefined,
    authorName: '名無しのワニ',
    authorAvatar: '🐊',
  },
)

const relativeTime = computed(() => formatRelativeTime(props.tweet.ts, props.now))
const absoluteTime = computed(() => formatAbsoluteTime(props.tweet.ts))
</script>

<template>
  <article
    class="rounded-xl bg-default p-4 ring ring-default transition-colors hover:bg-elevated/50"
  >
    <div class="flex gap-3">
      <UAvatar :alt="authorName" size="md" class="shrink-0 bg-primary/10">
        <span class="text-lg leading-none" aria-hidden="true">{{ authorAvatar }}</span>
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
