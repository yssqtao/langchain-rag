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
    <section class="message-row message-row-user">
      <div class="message-bubble message-bubble-user">
        <div class="message-meta">
          <span class="message-role">你</span>
          <span class="message-time">{{ props.data.create_time || "刚刚" }}</span>
        </div>
        <MdPreview :moduleValue="props.data.query" />
      </div>
      <el-avatar :size="42" :src="userStore.photo" class="message-avatar message-avatar-user">
        {{ userStore.username?.[0] || "U" }}
      </el-avatar>
    </section>

    <section class="message-row message-row-assistant">
      <el-avatar :size="42" :src="systemPhoto" class="message-avatar message-avatar-assistant">AI</el-avatar>
      <div class="message-bubble message-bubble-assistant" :class="{ pending: !props.data.response }">
        <div class="message-meta">
          <span class="message-role">Fufan AI</span>
          <span class="message-time">{{ props.data.create_time || "流式输出中" }}</span>
        </div>

        <div v-if="hasSearch" class="source-panel">
          <div class="source-title">检索线索</div>
          <div v-for="(item, index) in props.data.search" :key="`search-${index}`" class="source-item">
            <MdPreview :moduleValue="item" />
          </div>
        </div>

        <div v-if="hasDocs" class="source-panel">
          <div class="source-title">参考片段</div>
          <div v-for="(item, index) in props.data.docs" :key="`doc-${index}`" class="source-item">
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
  gap: 18px;
}

.message-row {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.message-row-user {
  justify-content: flex-end;
}

.message-bubble {
  max-width: min(760px, calc(100vw - 220px));
  border-radius: 24px;
  padding: 18px 20px;
  position: relative;
  overflow: hidden;
  backdrop-filter: blur(18px);
  box-shadow: 0 20px 50px rgb(13 24 27 / 10%);
}

.message-bubble::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0.7;
}

.message-bubble-user {
  color: #f7f0e8;
  background:
    linear-gradient(135deg, rgb(196 84 45 / 96%), rgb(136 38 23 / 92%)),
    #8d321f;
  border: 1px solid rgb(255 214 192 / 30%);
}

.message-bubble-user::before {
  background:
    radial-gradient(circle at top left, rgb(255 244 222 / 18%), transparent 40%),
    linear-gradient(120deg, transparent 0 55%, rgb(255 255 255 / 12%) 100%);
}

.message-bubble-assistant {
  color: #112022;
  background:
    linear-gradient(180deg, rgb(249 246 239 / 92%), rgb(236 230 218 / 92%)),
    #f3eee5;
  border: 1px solid rgb(26 51 49 / 10%);
}

.message-bubble-assistant::before {
  background:
    radial-gradient(circle at top right, rgb(41 89 83 / 10%), transparent 42%),
    linear-gradient(145deg, transparent 0 65%, rgb(255 255 255 / 5%) 100%);
}

.message-bubble.pending {
  color: rgb(17 32 34 / 78%);
}

.message-avatar {
  flex: 0 0 auto;
  border: 1px solid rgb(255 255 255 / 20%);
  box-shadow: 0 10px 24px rgb(12 21 24 / 18%);
}

.message-avatar-user {
  background: linear-gradient(135deg, #efad7f, #bb5b31);
}

.message-avatar-assistant {
  background: linear-gradient(135deg, #163436, #325b59);
}

.message-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.message-role {
  font-weight: 700;
}

.message-time {
  opacity: 0.72;
  white-space: nowrap;
}

.source-panel {
  margin-bottom: 14px;
  padding: 14px;
  border-radius: 18px;
  background: rgb(17 32 34 / 4%);
  border: 1px solid rgb(17 32 34 / 8%);
}

.source-title {
  margin-bottom: 10px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: rgb(17 32 34 / 60%);
}

.source-item + .source-item {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed rgb(17 32 34 / 10%);
}

.message-bubble :deep(.md-editor-preview-wrapper) {
  padding: 0;
  background: transparent;
}

.message-bubble :deep(.md-editor-preview) {
  font-size: 14px;
  line-height: 1.8;
  color: inherit;
}

.message-bubble :deep(pre) {
  white-space: pre-wrap;
}

@media (max-width: 960px) {
  .message-bubble {
    max-width: calc(100vw - 88px);
  }
}

@media (max-width: 640px) {
  .message-row {
    gap: 10px;
  }

  .message-avatar {
    width: 36px;
    height: 36px;
  }

  .message-bubble {
    max-width: calc(100vw - 56px);
    padding: 16px;
    border-radius: 20px;
  }
}
</style>
