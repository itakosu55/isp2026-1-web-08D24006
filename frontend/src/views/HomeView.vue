<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import axios from 'axios'
import UButton from '@nuxt/ui/components/Button.vue'
import UDashboardNavbar from '@nuxt/ui/components/DashboardNavbar.vue'
import UDashboardPanel from '@nuxt/ui/components/DashboardPanel.vue'
import USkeleton from '@nuxt/ui/components/Skeleton.vue'
import { useToast } from '@nuxt/ui/composables'

import TweetCard from '@/components/TweetCard.vue'
import TweetComposer from '@/components/TweetComposer.vue'
import type { Tweet } from '@/types/tweet'

/** 新着ツイートの有無を確認する間隔 (ミリ秒)。 */
const POLLING_INTERVAL_MS = 30000

/** バックエンドへのリクエストのタイムアウト (ミリ秒)。 */
const REQUEST_TIMEOUT_MS = 3000

const toast = useToast()

const message = ref('')
const tweets = ref<Tweet[]>([])
const idNewest = ref(0)
const numPendingTweets = ref(0)
const isSending = ref(false)
const isLoading = ref(true)

/** 相対時刻の基準。ポーリングのたびに更新して「3分前」の表示を追従させる。 */
const now = ref(Date.now())

const hasPendingTweets = computed(() => numPendingTweets.value > 0)

let timerId: ReturnType<typeof setInterval> | undefined

function toMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

/** 未取得のツイートをまとめて取得し、タイムラインの先頭に足す。 */
async function updateTweets() {
  numPendingTweets.value = 0

  try {
    const response = await axios.get<Tweet[]>('/api/tweet', {
      params: { ts: Date.now(), from_id: idNewest.value + 1 },
      timeout: REQUEST_TIMEOUT_MS,
    })

    const items = response.data

    for (const item of items) {
      if (idNewest.value < item.id) {
        idNewest.value = item.id
      }
    }

    tweets.value = [...items, ...tweets.value]
    now.value = Date.now()
  } catch (error) {
    toast.add({
      title: 'ツイートを取得できませんでした。',
      description: toMessage(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isLoading.value = false
  }
}

/** 未取得のツイート件数だけを確認する。失敗しても通知は出さない (30 秒ごとに走るため)。 */
async function checkTweets() {
  try {
    const response = await axios.get<number>('/api/tweet/count', {
      params: { ts: Date.now(), from_id: idNewest.value + 1 },
      timeout: REQUEST_TIMEOUT_MS,
    })

    numPendingTweets.value = Number(response.data)
  } catch (error) {
    console.warn('error get: ' + toMessage(error))
  }

  now.value = Date.now()
}

async function sendTweet() {
  isSending.value = true

  try {
    await axios.post('/api/tweet', { message: message.value }, { timeout: REQUEST_TIMEOUT_MS })

    message.value = ''
    toast.add({ title: 'ツイートしました！', color: 'success', icon: 'i-lucide-check' })

    await updateTweets()
  } catch (error) {
    toast.add({
      title: '問題が発生しました。やりなおしてください。',
      description: toMessage(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isSending.value = false
  }
}

onMounted(() => {
  updateTweets()
  timerId = setInterval(checkTweets, POLLING_INTERVAL_MS)
})

onUnmounted(() => {
  clearInterval(timerId)
})
</script>

<template>
  <UDashboardPanel id="home">
    <template #header>
      <UDashboardNavbar title="ホーム" icon="i-lucide-house" />
    </template>

    <template #body>
      <div class="mx-auto flex w-full max-w-2xl flex-col gap-3 pb-12">
        <TweetComposer v-model="message" :pending="isSending" @submit="sendTweet" />

        <div v-if="hasPendingTweets" class="sticky top-0 z-10 flex justify-center">
          <UButton
            icon="i-lucide-arrow-up"
            color="primary"
            class="rounded-full shadow-lg"
            :label="`${numPendingTweets}件のツイートを表示`"
            @click="updateTweets"
          />
        </div>

        <template v-if="isLoading">
          <USkeleton v-for="index in 3" :key="index" class="h-24 w-full rounded-xl" />
        </template>

        <div
          v-else-if="tweets.length === 0"
          class="flex flex-col items-center gap-2 rounded-xl border border-dashed border-default px-4 py-12 text-center"
        >
          <span class="text-3xl" aria-hidden="true">🐊</span>
          <p class="text-muted">まだツイートがありません。</p>
          <p class="text-sm text-dimmed">最初のひとことを投稿してみましょう。</p>
        </div>

        <TransitionGroup v-else name="tweet" tag="div" class="flex flex-col gap-3">
          <TweetCard v-for="tweet in tweets" :key="tweet.id" :tweet="tweet" :now="now" />
        </TransitionGroup>
      </div>
    </template>
  </UDashboardPanel>
</template>

<style scoped>
.tweet-move,
.tweet-enter-active {
  transition: all 0.3s ease;
}

.tweet-enter-from {
  opacity: 0;
  transform: translateY(-0.5rem);
}
</style>
