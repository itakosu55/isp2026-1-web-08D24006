<script lang="ts">
import axios from 'axios'

export default {
  // el: '#app',
  data() {
    return {
      message: '',
      result_message: '',
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      tweets: [] as any[], // 暫定的に any で型推論を回避
      id_newest: 0,
      num_pending_tweets: 0,
      is_button_disabled: true,
      is_input_disabled: false,
      is_new_tweet_show: false,
    }
  },
  methods: {
    sendTweet: function () {
      this.is_button_disabled = true
      this.is_input_disabled = true
      axios
        .post(
          '/api/tweet',
          {
            message: this.message,
          },
          { timeout: 3000 },
        )
        .then(() => {
          this.updateTweets()
          this.is_input_disabled = false
          this.message = ''
          this.result_message = 'ツイートしました！'
        })
        .catch((error) => {
          console.log('error post:' + error.message)
          this.is_input_disabled = false
          this.is_button_disabled = false
          const str = '問題が発生しました。やりなおしてください。: ' + error.message
          this.result_message = str
        })
    },
    updateTweets: function () {
      this.is_new_tweet_show = false

      axios
        .get('/api/tweet', {
          params: {
            ts: Date.now(),
            from_id: this.id_newest + 1,
          },
          timeout: 3000,
        })
        .then((response) => {
          const items = response.data
          for (let i = 0; i < items.length; i++) {
            if (this.id_newest < items[i].id) {
              this.id_newest = items[i].id
            }
          }
          items.push(...this.tweets)
          this.tweets = items
        })
        .catch(function (error) {
          console.log('error get: ' + error.message)
        })
    },
    checkTweets: function () {
      axios
        .get('/api/tweet/count', {
          params: {
            ts: Date.now(),
            from_id: this.id_newest + 1,
          },
          timeout: 3000,
        })
        .then((response) => {
          this.num_pending_tweets = response.data
          if (this.num_pending_tweets == 0) {
            this.is_new_tweet_show = false
          } else {
            this.is_new_tweet_show = true
          }
        })
        .catch(function (error) {
          console.log('error get: ' + error.message)
        })
    },
    formatTimestamp: function (ts: number) {
      const d = new Date(ts)
      let ret = ''
      const year = d.getFullYear()
      ret = year + '/'
      const month = d.getMonth() + 1

      if (month <= 9) {
        ret = ret + '0' + month + '/'
      } else {
        ret = ret + month + '/'
      }

      const day = d.getDate()
      if (day <= 9) {
        ret = ret + '0' + day + ' '
      } else {
        ret = ret + day + ' '
      }

      const hour = d.getHours()
      if (hour <= 9) {
        ret = ret + '0' + hour + ':'
      } else {
        ret = ret + hour + ':'
      }

      const min = d.getMinutes()
      if (min <= 9) {
        ret = ret + '0' + min + ':'
      } else {
        ret = ret + min + ':'
      }

      const sec = d.getSeconds()
      if (sec <= 9) {
        ret = ret + '0' + sec
      } else {
        ret = ret + sec
      }

      return ret
    },
  },
  watch: {
    message: function (newVal) {
      if (newVal.length > 0) {
        this.is_button_disabled = false
      } else {
        this.is_button_disabled = true
      }
    },
  },
  mounted: function () {
    this.updateTweets()
    setInterval(this.checkTweets, 30000)
  },
}
</script>

<template>
  <div class="row">
    <h3>最新ツイート</h3>
    <span class="error"> {{ result_message }} </span>
    <input
      v-model="message"
      v-bind:disabled="is_input_disabled"
      autocomplete="off"
      placeholder="いまどうしてる？"
    />
    <div class="row-right-none">
      <button v-on:click="sendTweet" v-bind:disabled="is_button_disabled">ツイートする</button>
    </div>
  </div>
  <div class="row" v-show="is_new_tweet_show">
    <div class="new_tweets" v-on:click="updateTweets">
      {{ num_pending_tweets }}件のツイートを表示
    </div>
  </div>
  <div class="row" v-for="item in tweets" v-bind:key="item.id">
    <div class="header">
      {{ formatTimestamp(item.ts) }}
    </div>
    <div class="content">
      {{ item.text }}
    </div>
  </div>
</template>
