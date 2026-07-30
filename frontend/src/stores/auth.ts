import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  createUserWithEmailAndPassword,
  GoogleAuthProvider,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  updateProfile,
  type Auth,
  type User,
} from 'firebase/auth'

import api from '@/api/client'
import { auth, isFirebaseConfigured } from '@/firebase'

/** 表示名を決められなかったときの既定値。バックエンドの DEFAULT_DISPLAY_NAME と揃えている。 */
export const DEFAULT_DISPLAY_NAME = '名無しのワニ'

/** Firebase の設定が無いままログインしようとしたときのメッセージ。 */
const NOT_CONFIGURED_MESSAGE =
  'Firebase の設定がありません。frontend/.env.sample を参考に frontend/.env を用意してください。'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)

  /** 最初の onAuthStateChanged が返るまで false。ルータガードはこれが立つのを待つ。 */
  const isReady = ref(false)

  const isLoggedIn = computed(() => user.value !== null)

  /** ログイン中のユーザの Firebase UID。未ログインなら null。ツイートの所有者判定に使う。 */
  const uid = computed(() => user.value?.uid ?? null)

  const displayName = computed(() => user.value?.displayName || DEFAULT_DISPLAY_NAME)
  const photoUrl = computed(() => user.value?.photoURL ?? undefined)

  let readyPromise: Promise<void> | undefined

  /** Auth が使える状態かを確かめてから返す。設定が無ければログイン操作は行えない。 */
  function requireFirebaseAuth(): Auth {
    if (auth === null) {
      throw new Error(NOT_CONFIGURED_MESSAGE)
    }

    return auth
  }

  /**
   * ログイン状態の監視を始める。初回の判定が終わるまで待てる Promise を返す。
   *
   * Firebase はログイン状態を IndexedDB に保存しているため、リロード直後は
   * 「まだ分からない」状態から始まる。それを未ログインと取り違えないよう、
   * 判定が確定するまでを isReady で表す。何度呼んでも監視は 1 本しか張らない。
   */
  function initialize(): Promise<void> {
    readyPromise ??= new Promise<void>((resolve) => {
      // 設定が無いときは Auth 自体が存在しない。永久にログインしていない状態として確定させる。
      if (auth === null) {
        isReady.value = true
        resolve()
        return
      }

      onAuthStateChanged(auth, (nextUser) => {
        user.value = nextUser
        isReady.value = true
        resolve()
      })
    })

    return readyPromise
  }

  /**
   * D1 の users テーブルに自分の行を作る (冪等)。
   *
   * 呼ぶのはサインイン/サインアップの操作時だけにしている。onAuthStateChanged は
   * ページを開くたびに発火するため、そこで呼ぶと画面を開いただけで毎回書き込みが走る。
   */
  async function syncProfile(displayNameOverride?: string): Promise<void> {
    // 登録直後は ID トークンの claims に name がまだ乗らないので、
    // 表示名を body で明示的に送れるようにしておく。
    await api.post('/api/user', displayNameOverride ? { display_name: displayNameOverride } : {})
  }

  async function signUpWithEmail(
    email: string,
    password: string,
    newDisplayName: string,
  ): Promise<void> {
    const credential = await createUserWithEmailAndPassword(requireFirebaseAuth(), email, password)

    await updateProfile(credential.user, { displayName: newDisplayName })

    // updateProfile は Firebase 側のプロフィールを書き換えるだけで、
    // ref が持つ User の中身は自動では更新されないため明示的に入れ直す。
    user.value = credential.user

    await syncProfile(newDisplayName)
  }

  async function signInWithEmail(email: string, password: string): Promise<void> {
    await signInWithEmailAndPassword(requireFirebaseAuth(), email, password)
    await syncProfile()
  }

  async function signInWithGoogle(): Promise<void> {
    await signInWithPopup(requireFirebaseAuth(), new GoogleAuthProvider())
    await syncProfile()
  }

  async function logout(): Promise<void> {
    await signOut(requireFirebaseAuth())
  }

  return {
    user,
    isReady,
    isConfigured: isFirebaseConfigured,
    isLoggedIn,
    uid,
    displayName,
    photoUrl,
    initialize,
    signUpWithEmail,
    signInWithEmail,
    signInWithGoogle,
    logout,
  }
})
