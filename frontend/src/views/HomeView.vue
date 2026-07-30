<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { isAxiosError } from 'axios'
import UButton from '@nuxt/ui/components/Button.vue'
import UDashboardNavbar from '@nuxt/ui/components/DashboardNavbar.vue'
import UDashboardPanel from '@nuxt/ui/components/DashboardPanel.vue'
import USkeleton from '@nuxt/ui/components/Skeleton.vue'
import { useToast } from '@nuxt/ui/composables'

import api from '@/api/client'
import TweetCard from '@/components/TweetCard.vue'
import TweetComposer from '@/components/TweetComposer.vue'
import type { Tweet } from '@/types/tweet'
import { toErrorMessage } from '@/utils/error'

/** 新着ツイートの有無を確認する間隔 (ミリ秒)。 */
const POLLING_INTERVAL_MS = 30000

/** 1 回の取得で読み込むツイート件数。バックエンドの DEFAULT_PAGE_SIZE と揃えている。 */
const PAGE_SIZE = 10

/** 番兵がこの距離まで近付いたら次の読み込みを始める。 */
const SENTINEL_ROOT_MARGIN = '200px'

const toast = useToast()

const message = ref('')
const tweets = ref<Tweet[]>([])
const idNewest = ref(0)
const numPendingTweets = ref(0)
const isSending = ref(false)
const isLoading = ref(true)
const isLoadingMore = ref(false)

/** さらに過去のツイートが残っている可能性があるか。 */
const hasMoreTweets = ref(false)

/** タイムライン末尾に置く番兵。画面に入ったら過去のツイートを読み込む。 */
const sentinel = ref<HTMLElement | null>(null)

/** 相対時刻の基準。ポーリングのたびに更新して「3分前」の表示を追従させる。 */
const now = ref(Date.now())

const hasPendingTweets = computed(() => numPendingTweets.value > 0)

/** タイムラインは id の降順に並ぶため、末尾が最も古いツイートになる。 */
const idOldest = computed(() => tweets.value.at(-1)?.id ?? 0)

let timerId: ReturnType<typeof setInterval> | undefined
let observer: IntersectionObserver | undefined

/** 編集されたツイートを差し替える。 */
function onTweetUpdated(updated: Tweet) {
  tweets.value = tweets.value.map((tweet) => (tweet.id === updated.id ? updated : tweet))
}

/**
 * 削除されたツイートをタイムラインから取り除く。
 *
 * 過去方向のカーソル (idOldest) は残ったツイートから計算し直されるため、
 * 末尾が消えても次の読み込み位置がずれることはない。
 */
function onTweetDeleted(id: number) {
  tweets.value = tweets.value.filter((tweet) => tweet.id !== id)
}

/** 未取得のツイートをまとめて取得し、タイムラインの先頭に足す。 */
async function updateTweets() {
  numPendingTweets.value = 0

  try {
    const response = await api.get<Tweet[]>('/api/tweet', {
      params: { ts: Date.now(), from_id: idNewest.value + 1 },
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
      description: toErrorMessage(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isLoading.value = false
  }
}

/**
 * 番兵の監視をかけ直して、交差判定を今の状態で再評価させる。
 *
 * IntersectionObserver は交差状態が変化したときにしか発火しない。
 * 読み込み後も番兵が画面内に留まったままだと次の読み込みが始まらないため、
 * 監視を付け直すことで改めてコールバックを呼ばせ、画面が埋まるまで読み込みを続ける。
 */
function refreshSentinelObservation() {
  if (observer === undefined || sentinel.value === null) {
    return
  }

  observer.unobserve(sentinel.value)
  observer.observe(sentinel.value)
}

/** 表示中で最も古いツイートより前を取得し、タイムラインの末尾に足す。 */
async function loadOlderTweets() {
  if (isLoading.value || isLoadingMore.value || !hasMoreTweets.value) {
    return
  }

  isLoadingMore.value = true

  try {
    const response = await api.get<Tweet[]>('/api/tweet', {
      params: { ts: Date.now(), before_id: idOldest.value, limit: PAGE_SIZE },
    })

    const items = response.data

    tweets.value = [...tweets.value, ...items]
    hasMoreTweets.value = items.length >= PAGE_SIZE
    now.value = Date.now()
  } catch (error) {
    // hasMoreTweets は倒さない。次にスクロールしたときに同じ位置から再挑戦できる。
    toast.add({
      title: '過去のツイートを取得できませんでした。',
      description: toErrorMessage(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isLoadingMore.value = false
    await nextTick()
    refreshSentinelObservation()
  }
}

/** 未取得のツイート件数だけを確認する。失敗しても通知は出さない (30 秒ごとに走るため)。 */
async function checkTweets() {
  try {
    const response = await api.get<number>('/api/tweet/count', {
      params: { ts: Date.now(), from_id: idNewest.value + 1 },
    })

    numPendingTweets.value = Number(response.data)
  } catch (error) {
    console.warn('error get: ' + toErrorMessage(error))
  }

  now.value = Date.now()
}

async function sendTweet() {
  isSending.value = true

  try {
    await api.post('/api/tweet', { message: message.value })

    message.value = ''
    toast.add({ title: 'ツイートしました！', color: 'success', icon: 'i-lucide-check' })

    await updateTweets()
  } catch (error) {
    // 401 はトークンが失効したか、アカウントが無効になった場合。
    // 原因が分かる案内を出さないと、ユーザは何度も投稿を試すことになる。
    const isUnauthorized = isAxiosError(error) && error.response?.status === 401

    toast.add({
      title: isUnauthorized
        ? 'ログインの有効期限が切れました。ログインし直してください。'
        : '問題が発生しました。やりなおしてください。',
      description: isUnauthorized ? undefined : toErrorMessage(error),
      color: 'error',
      icon: 'i-lucide-triangle-alert',
    })
  } finally {
    isSending.value = false
  }
}

onMounted(async () => {
  observer = new IntersectionObserver(
    (entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        loadOlderTweets()
      }
    },
    { rootMargin: SENTINEL_ROOT_MARGIN },
  )

  if (sentinel.value !== null) {
    observer.observe(sentinel.value)
  }

  await updateTweets()

  // 初回に PAGE_SIZE 件そろったなら、さらに過去のツイートが残っている可能性がある。
  hasMoreTweets.value = tweets.value.length >= PAGE_SIZE
  refreshSentinelObservation()

  timerId = setInterval(checkTweets, POLLING_INTERVAL_MS)
})

onUnmounted(() => {
  clearInterval(timerId)
  observer?.disconnect()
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

        <!-- 削除中のカードを絶対配置で抜き取るため、基準となる relative を置く。 -->
        <TransitionGroup v-else name="tweet" tag="div" class="relative flex flex-col gap-3">
          <TweetCard
            v-for="tweet in tweets"
            :key="tweet.id"
            :tweet="tweet"
            :now="now"
            @updated="onTweetUpdated"
            @deleted="onTweetDeleted"
          />
        </TransitionGroup>

        <template v-if="isLoadingMore">
          <USkeleton v-for="index in 2" :key="`more-${index}`" class="h-24 w-full rounded-xl" />
        </template>

        <p
          v-else-if="!isLoading && !hasMoreTweets && tweets.length > 0"
          class="py-6 text-center text-sm text-dimmed"
        >
          これ以上のツイートはありません。
        </p>

        <!-- 過去のツイートを読み込むための番兵。監視対象を保つため常に描画する。 -->
        <div ref="sentinel" aria-hidden="true" class="h-px shrink-0" />
      </div>
    </template>
  </UDashboardPanel>
</template>

<style scoped>
.tweet-move,
.tweet-enter-active,
.tweet-leave-active {
  transition: all 0.3s ease;
}

.tweet-enter-from {
  opacity: 0;
  transform: translateY(-0.5rem);
}

.tweet-leave-to {
  opacity: 0;
  transform: translateY(-0.5rem);
}

/* 消えていくカードを流れから外し、残りのカードが詰まる動きと重ならないようにする。 */
.tweet-leave-active {
  position: absolute;
  width: 100%;
}
</style>
