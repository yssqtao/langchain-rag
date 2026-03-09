<script setup lang="ts">
import { nextTick, reactive, ref } from "vue"
import { Edit, Delete } from "@element-plus/icons-vue"
import { ElMessage, ElMessageBox } from "element-plus"
import type * as Users from "@/api/users/types/users"
import { deleteConversationById, updateConversationName } from "@/api/conversations"
import { useChatHistoryStore } from "@/store/modules/chatHistory"
import { useChatStore } from "@/store/modules/chat"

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

async function onDeleteChatHistory(id: string) {
  await deleteConversationById(id)
  await chatHistoryStore.getConversations()
  ElMessage({ type: "success", message: "删除成功" })
  if (chatStore.conversation_id === id) {
    chatStore.onSelectConversation()
  }
  scrollTop()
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
  <section class="history-panel">
    <div class="history-head">
      <span>Chats</span>
      <small>{{ chatHistoryStore.conversations.length }}</small>
    </div>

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
          <span>{{ item.create_time || '刚刚创建' }}</span>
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
  </section>
</template>

<style scoped lang="scss">
.history-panel {
  min-height: 0;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 10px;
  padding-top: 8px;
}

.history-head {
  padding: 0 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--chat-text-soft);
  font-size: 12px;
}

.history-list {
  min-height: 0;
  overflow: auto;
  display: grid;
  gap: 6px;
}

.history-item {
  width: 100%;
  padding: 10px;
  border: 0;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  text-align: left;
  cursor: pointer;
  color: var(--chat-text);
  background: transparent;
}

.history-item:hover,
.history-item.active {
  background: var(--chat-panel-soft);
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

.history-copy strong {
  font-size: 13px;
  font-weight: 500;
}

.history-copy span {
  font-size: 11px;
  color: var(--chat-text-faint);
}

.history-actions {
  opacity: 0;
  pointer-events: none;
  transition: opacity 160ms ease;
}

.history-actions.visible {
  opacity: 1;
  pointer-events: auto;
}
</style>
