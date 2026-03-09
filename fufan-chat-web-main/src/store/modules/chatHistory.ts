import { ref } from "vue"
import store from "@/store"
import { defineStore } from "pinia"
import { useUserStore } from "@/store/modules/user"
import { usersUserIdConversations } from "@/api/users"
import { useChatStore } from "@/store/modules/chat"
import type * as Users from "@/api/users/types/users"

export const useChatHistoryStore = defineStore("chatHistory", () => {
  const show_history = ref<boolean>(false)
  const conversations = ref<Users.ConversationItem[]>([])

  const userStore = useUserStore()
  const chatStore = useChatStore()

  const getConversations = async () => {
    if (!userStore.token) {
      conversations.value = []
      return
    }
    const res = await usersUserIdConversations({
      user_id: userStore.token,
      chat_type: chatStore.chat_type
    })
    conversations.value = res.data
  }

  const setShowHistory = async (value: boolean) => {
    show_history.value = value
    if (!value) return
    await getConversations()
  }

  return { setShowHistory, getConversations, show_history, conversations }
})

export function useChatHistoryStoreHook() {
  return useChatHistoryStore(store)
}
