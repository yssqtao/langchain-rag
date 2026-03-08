<script setup lang="ts">
import { nextTick, reactive, ref } from "vue"
import { Edit, Plus, Delete, CloseBold } from "@element-plus/icons-vue"
import { ElMessage, ElMessageBox } from "element-plus"
import type * as Users from "@/api/users/types/users"
import { conversationsApi, deleteConversationById, updateConversationName } from "@/api/conversations"
import { useUserStore } from "@/store/modules/user"
import { useChatHistoryStore } from "@/store/modules/chatHistory"
import { useChatStore } from "@/store/modules/chat"

const userStore = useUserStore()
const chatHistoryStore = useChatHistoryStore()
const chatStore = useChatStore()
const historyListRef = ref<HTMLDivElement | null>(null)
const hoverId = ref<string>()
const dialogVisible = ref(false)
const editChatInfo = reactive<Users.ConversationItem>({
  id: "",
  name: "",
  chat_type: "",
  create_time: ""
})

function onSelectConversation(id?: string) {
  chatStore.onSelectConversation(id)
  chatStore.getChatHistory()
}

function scrollTop() {
  nextTick(() => {
    historyListRef.value?.scrollTo({ top: 0 })
  })
}

async function onCreateNewChat() {
  const res = await conversationsApi({
    user_id: userStore.token,
    name: "新对话",
    chat_type: chatStore.chat_type
  })
  await chatHistoryStore.getConversations()
  chatStore.onSelectConversation(res.id)
  chatStore.getChatHistory()
  scrollTop()
}

async function onDeleteChatHistory(id: string) {
  await deleteConversationById(id)
  await chatHistoryStore.getConversations()
  ElMessage({ type: "success", message: "删除成功" })
  if (chatStore.conversation_id === id) {
    chatStore.onSelectConversation()
  }
}

function onConfirmDeleteChatHistory(id: string) {
  ElMessageBox.confirm("删除后不可恢复，确认删除该对话吗？", "确认删除", { type: "warning" }).then(() => {
    onDeleteChatHistory(id)
  })
}

function onOpenEditChatTitleDialog(chatInfo: Users.ConversationItem) {
  editChatInfo.id = chatInfo.id
  editChatInfo.name = chatInfo.name
  dialogVisible.value = true
}

function onCloseEditChatTitleDialog() {
  editChatInfo.id = ""
  editChatInfo.name = ""
  dialogVisible.value = false
}

async function onSaveChatTitle() {
  await updateConversationName({
    conversationId: editChatInfo.id,
    name: editChatInfo.name
  })
  await chatHistoryStore.getConversations()
  ElMessage({ type: "success", message: "修改成功" })
  onCloseEditChatTitleDialog()
}
</script>

<template>
  <aside class="history-panel">
    <header class="history-header">
      <div>
        <span class="history-kicker">Conversation Stack</span>
        <h2>历史对话</h2>
      </div>
      <button type="button" class="icon-button" @click="chatHistoryStore.setShowHistory(!chatHistoryStore.show_history)">
        <el-icon><CloseBold /></el-icon>
      </button>
    </header>

    <button type="button" class="new-chat-button" @click="onCreateNewChat">
      <el-icon><Plus /></el-icon>
      <span>新建对话</span>
    </button>

    <div ref="historyListRef" class="history-list">
      <button
        v-for="item in chatHistoryStore.conversations"
        :key="item.id"
        type="button"
        class="history-item"
        :class="{ active: chatStore.conversation_id === item.id }"
        @mouseenter="hoverId = item.id"
        @mouseleave="hoverId = undefined"
        @click="onSelectConversation(item.id)"
      >
        <div class="history-copy">
          <strong>{{ item.name }}</strong>
          <span>{{ item.create_time || "刚刚创建" }}</span>
        </div>
        <div class="history-actions" :class="{ visible: hoverId === item.id }" @click.stop>
          <el-button type="primary" link :icon="Edit" @click="onOpenEditChatTitleDialog(item)" />
          <el-button type="danger" link :icon="Delete" @click="onConfirmDeleteChatHistory(item.id)" />
        </div>
      </button>
    </div>

    <el-dialog v-model="dialogVisible" title="编辑会话名称" width="420px" :before-close="onCloseEditChatTitleDialog">
      <el-input v-model="editChatInfo.name" maxlength="60" show-word-limit />
      <template #footer>
        <el-button @click="onCloseEditChatTitleDialog">取消</el-button>
        <el-button type="primary" @click="onSaveChatTitle">确认</el-button>
      </template>
    </el-dialog>
  </aside>
</template>

<style scoped lang="scss">
.history-panel {
  min-width: 0;
  padding: 18px;
  border-radius: 30px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  background: linear-gradient(180deg, rgb(15 29 32 / 96%), rgb(11 23 26 / 96%));
  border: 1px solid rgb(255 255 255 / 8%);
  box-shadow: 0 24px 60px rgb(8 16 18 / 24%);
}

.history-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  color: #f6eee3;
}

.history-kicker {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: #f0c7aa;
}

.history-header h2 {
  margin: 10px 0 0;
  font-family: "Palatino Linotype", "Book Antiqua", "STSong", serif;
  font-size: 28px;
  line-height: 1;
}

.icon-button,
.new-chat-button,
.history-item {
  font: inherit;
}

.icon-button {
  width: 40px;
  height: 40px;
  border: 0;
  border-radius: 14px;
  background: rgb(255 255 255 / 6%);
  color: #f6eee3;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.new-chat-button {
  height: 48px;
  border: 0;
  border-radius: 18px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  cursor: pointer;
  color: #fff;
  background: linear-gradient(135deg, #da7d4f, #a9482f);
}

.history-list {
  min-height: 0;
  overflow: auto;
  display: grid;
  gap: 10px;
}

.history-item {
  width: 100%;
  padding: 14px;
  border: 1px solid transparent;
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  text-align: left;
  cursor: pointer;
  color: #f6eee3;
  background: rgb(255 255 255 / 4%);
}

.history-item:hover,
.history-item.active {
  background: rgb(255 255 255 / 8%);
  border-color: rgb(240 199 170 / 14%);
}

.history-copy {
  min-width: 0;
  display: grid;
  gap: 4px;
}

.history-copy strong,
.history-copy span {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-copy span {
  font-size: 12px;
  color: rgb(246 238 227 / 54%);
}

.history-actions {
  opacity: 0;
  pointer-events: none;
  transition: opacity 150ms ease;
}

.history-actions.visible {
  opacity: 1;
  pointer-events: auto;
}
</style>
