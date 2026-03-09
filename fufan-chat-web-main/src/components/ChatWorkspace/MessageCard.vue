<script setup lang="ts">
import { computed } from "vue"
import type * as Conversations from "@/api/conversations/types/conversations"
import { useUserStore } from "@/store/modules/user"
import systemPhoto from "@/assets/layouts/icons8-chatgpt-96.png"
import MdPreview from "@/components/Markdown/MdPreview/index.vue"

interface Props {
  data: Conversations.MessageItem
}

const props = defineProps<Props>()
const userStore = useUserStore()

const hasSearch = computed(() => Boolean(props.data.search?.length))
const hasDocs = computed(() => Boolean(props.data.docs?.length))
const responseText = computed(() => props.data.response || "正在生成回答...")
</script>

<template>
  <article class="message-pair">
    <section class="message-row message-user">
      <div class="avatar-shell user-shell">
        <el-avatar :size="32" :src="userStore.photo">{{ userStore.username?.[0] || 'U' }}</el-avatar>
      </div>
      <div class="message-card user-card">
        <div class="message-meta">
          <strong>You</strong>
          <span>{{ props.data.create_time || '刚刚' }}</span>
        </div>
        <MdPreview :moduleValue="props.data.query" />
      </div>
    </section>

    <section class="message-row message-assistant">
      <div class="avatar-shell assistant-shell">
        <el-avatar :size="32" :src="systemPhoto">AI</el-avatar>
      </div>
      <div class="message-card assistant-card" :class="{ pending: !props.data.response }">
        <div class="message-meta">
          <strong>Assistant</strong>
          <span>{{ props.data.create_time || '输出中' }}</span>
        </div>

        <div v-if="hasSearch" class="context-group">
          <div class="context-title">Search Results</div>
          <div v-for="(item, index) in props.data.search" :key="`search-${index}`" class="context-item">
            <MdPreview :moduleValue="item" />
          </div>
        </div>

        <div v-if="hasDocs" class="context-group">
          <div class="context-title">Knowledge Context</div>
          <div v-for="(item, index) in props.data.docs" :key="`doc-${index}`" class="context-item">
            <MdPreview :moduleValue="item" />
          </div>
        </div>

        <MdPreview :moduleValue="responseText" />
      </div>
    </section>
  </article>
</template>

<style scoped lang="scss">
.message-pair {
  display: grid;
  gap: 22px;
}

.message-row {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: 14px;
  align-items: flex-start;
}

.avatar-shell {
  padding-top: 4px;
}

.user-shell :deep(.el-avatar) {
  background: var(--msg-avatar-user);
  color: #fff;
}

.assistant-shell :deep(.el-avatar) {
  background: var(--msg-avatar-assistant);
  color: var(--msg-text);
}

.message-card {
  max-width: min(860px, 100%);
  padding: 16px 18px;
  border-radius: 22px;
  color: var(--msg-text);
}

.user-card {
  background: var(--msg-card-user);
  border: 1px solid var(--msg-border);
}

.assistant-card {
  background: var(--msg-card-assistant);
}

.assistant-card.pending {
  color: var(--msg-text-soft);
}

.message-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  font-size: 12px;
}

.message-meta span {
  color: var(--msg-text-soft);
}

.context-group {
  margin-bottom: 12px;
  padding: 12px;
  border-radius: 16px;
  background: var(--msg-card-context);
  border: 1px solid var(--msg-border);
}

.context-title {
  margin-bottom: 8px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--msg-text-soft);
}

.context-item + .context-item {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--msg-border);
}

.message-card :deep(.md-editor-preview-wrapper) {
  padding: 0;
  background: transparent;
}

.message-card :deep(.md-editor-preview) {
  color: inherit;
  font-size: 14px;
  line-height: 1.75;
}

.message-card :deep(pre) {
  white-space: pre-wrap;
}
</style>
