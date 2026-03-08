<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue"
import { ElMessage } from "element-plus"
import { chatRoutes } from "@/router/chat"
import { conversationsApi } from "@/api/conversations"
import { getKnowledgeListApi } from "@/api/knowledge"
import GPTModelSelect from "@/components/GPTModelSelect/index.vue"
import QuillEditor from "@/components/RichTextEditor/index.vue"
import MessageCard from "./MessageCard.vue"
import { useChatStore } from "@/store/modules/chat"
import { useChatHistoryStore } from "@/store/modules/chatHistory"
import { useLlmModelStore } from "@/store/modules/llmModel"
import { useUserStore } from "@/store/modules/user"

type Variant = "chat" | "search" | "knowledge"

interface ViewConfig {
  badge: string
  title: string
  description: string
  emptyTitle: string
  emptyDescription: string
  placeholder: string
  prompts: string[]
}

const props = defineProps<{ variant: Variant }>()

const chatStore = useChatStore()
const userStore = useUserStore()
const chatHistoryStore = useChatHistoryStore()
const llmModelStore = useLlmModelStore()
const recordsRef = ref<HTMLDivElement | null>(null)
const inputValue = ref("")
const knowledgeBases = ref<string[]>([])
const selectedKnowledgeBase = ref("")

const configs: Record<Variant, ViewConfig> = {
  chat: {
    badge: "General Intelligence",
    title: "把对话做成一块专注工作台",
    description: "普通聊天页不该只是一个输入框。这里保留连续会话、快速建聊和流式输出，同时把界面压成更聚焦的工作视图。",
    emptyTitle: "从一个问题开始",
    emptyDescription: "适合日常问答、写作草稿、方案推演和技术排错。",
    placeholder: "问点具体的，例如：帮我拆解这个需求的技术方案",
    prompts: ["给我解释这个项目的架构", "把这段需求改写成开发任务列表", "根据上下文继续优化上一个答案"]
  },
  search: {
    badge: "Search-Augmented",
    title: "先检索，再组织，再回答",
    description: "这个视图突出联网检索能力，把搜索线索和回答正文放在一个连续阅读流里，避免信息割裂。",
    emptyTitle: "把问题交给搜索增强",
    emptyDescription: "适合查找最新资料、外部事实、产品对比和网页内容汇总。",
    placeholder: "例如：帮我梳理这个方向最近的主流方案和区别",
    prompts: ["搜索并总结这个主题的最新实践", "给我这个问题的对比分析和来源线索", "找几个可参考的实现案例并归纳要点"]
  },
  knowledge: {
    badge: "Retrieval-Augmented",
    title: "让知识库问答更像研究台",
    description: "知识库模式重点突出资料来源、当前选中的知识库以及回答依据，减少“黑盒式”回答感。",
    emptyTitle: "先选知识库，再开始提问",
    emptyDescription: "适合项目文档问答、培训材料检索、企业私域知识辅助。",
    placeholder: "例如：根据当前知识库，总结一下这个模块的设计要点",
    prompts: ["总结当前知识库里最关键的主题", "根据知识库回答并附上依据片段", "帮我把知识库内容提炼成提纲"]
  }
}

const config = computed(() => configs[props.variant])
const isKnowledge = computed(() => props.variant === "knowledge")
const empty = computed(() => !chatStore.chat_history.length)
const disabled = computed(() => !llmModelStore.available())
const activeRoute = computed(() => {
  const route = chatRoutes[0]?.children?.find((item) => {
    if (props.variant === "chat") return item.path === "/chat"
    if (props.variant === "search") return item.path === "/AISearch"
    return item.path === "/knowledge"
  })
  return route?.name || ""
})
const conversationCount = computed(() => chatHistoryStore.conversations.length)
const knowledgeReady = computed(() => !isKnowledge.value || !!selectedKnowledgeBase.value)

function onScrollBottom() {
  nextTick(() => {
    if (!recordsRef.value) return
    recordsRef.value.scrollTop = recordsRef.value.scrollHeight
  })
}

async function onCreateConversation(query?: string) {
  const res = await conversationsApi({
    user_id: userStore.token,
    name: query || config.value.emptyTitle,
    chat_type: chatStore.chat_type
  })
  chatStore.onSelectConversation(res.id)
  if (!query) await chatStore.getChatHistory()
}

async function ensureConversation(query: string) {
  if (chatStore.conversation_id) return
  await onCreateConversation(query)
}

async function sendPrompt(raw: string) {
  const query = raw.trim()
  if (!query) return
  if (!llmModelStore.model_name) {
    ElMessage.warning("当前没有可用模型，请先检查后端模型配置")
    return
  }
  if (isKnowledge.value && !knowledgeBases.value.length) {
    ElMessage.warning("请先创建知识库")
    return
  }
  if (isKnowledge.value && !selectedKnowledgeBase.value) {
    ElMessage.warning("请先选择知识库")
    return
  }

  await ensureConversation(query)
  await chatHistoryStore.getConversations()

  if (props.variant === "chat") {
    chatStore.chat({ query })
    return
  }
  if (props.variant === "search") {
    chatStore.chatAISearch({ query })
    return
  }
  chatStore.chatKnowledge({ query, knowledge_base_name: selectedKnowledgeBase.value })
}

async function createBlankConversation() {
  await onCreateConversation()
  await chatHistoryStore.getConversations()
}

async function loadKnowledgeBases() {
  if (!isKnowledge.value) return
  const res = await getKnowledgeListApi(userStore.token)
  knowledgeBases.value = res.knowledge_bases
  if (!selectedKnowledgeBase.value && knowledgeBases.value.length) {
    selectedKnowledgeBase.value = knowledgeBases.value[0]
  }
}

onMounted(() => {
  chatStore.setOnScrollBottom(onScrollBottom)
  onScrollBottom()
  loadKnowledgeBases().catch(() => undefined)
})
</script>

<template>
  <section class="workspace-shell">
    <header class="workspace-hero">
      <div class="workspace-copy">
        <span class="workspace-badge">{{ config.badge }}</span>
        <h1>{{ config.title }}</h1>
        <p>{{ config.description }}</p>
      </div>
      <div class="workspace-stats">
        <div class="stat-card">
          <span class="stat-label">当前模式</span>
          <strong>{{ activeRoute }}</strong>
        </div>
        <div class="stat-card">
          <span class="stat-label">会话数量</span>
          <strong>{{ conversationCount }}</strong>
        </div>
        <div class="stat-card">
          <span class="stat-label">模型状态</span>
          <strong>{{ llmModelStore.model_name || "未就绪" }}</strong>
        </div>
      </div>
    </header>

    <main class="workspace-main">
      <div ref="recordsRef" class="records-panel">
        <div v-if="empty" class="empty-state">
          <div class="empty-orbit"></div>
          <span class="empty-kicker">{{ config.badge }}</span>
          <h2>{{ config.emptyTitle }}</h2>
          <p>{{ config.emptyDescription }}</p>
          <div class="prompt-grid">
            <button
              v-for="item in config.prompts"
              :key="item"
              type="button"
              class="prompt-card"
              @click="sendPrompt(item)"
            >
              {{ item }}
            </button>
          </div>
        </div>

        <div v-else class="records-list">
          <MessageCard v-for="item in chatStore.chat_history" :key="item.id || item.query" :data="item" />
        </div>
      </div>

      <footer class="composer-panel" :class="{ disabled }">
        <div class="composer-top">
          <div class="composer-actions">
            <button type="button" class="action-button action-button-primary" @click="createBlankConversation">
              新建对话
            </button>
            <button
              v-for="item in config.prompts.slice(0, 2)"
              :key="item"
              type="button"
              class="action-button"
              @click="sendPrompt(item)"
            >
              {{ item }}
            </button>
          </div>
          <div class="composer-controls">
            <GPTModelSelect />
            <el-select
              v-if="isKnowledge"
              v-model="selectedKnowledgeBase"
              class="kb-select"
              placeholder="选择知识库"
            >
              <el-option v-for="item in knowledgeBases" :key="item" :label="item" :value="item" />
            </el-select>
          </div>
        </div>

        <div class="composer-body">
          <QuillEditor
            class="editor"
            :value="inputValue"
            :placeholder="config.placeholder"
            :onEnter="sendPrompt"
          />
        </div>

        <div class="composer-bottom">
          <span>Enter 发送，Shift+Enter 换行</span>
          <span v-if="isKnowledge && !knowledgeReady">当前知识库未选择</span>
          <span v-else>回答将以流式方式持续写入</span>
        </div>
      </footer>
    </main>
  </section>
</template>

<style scoped lang="scss">
.workspace-shell {
  min-height: 100%;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 18px;
}

.workspace-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(280px, 0.9fr);
  gap: 20px;
}

.workspace-copy {
  padding: 30px 30px 28px;
  border-radius: 30px;
  position: relative;
  overflow: hidden;
  background:
    radial-gradient(circle at top left, rgb(210 125 82 / 20%), transparent 28%),
    linear-gradient(135deg, rgb(15 29 32 / 96%), rgb(26 51 49 / 92%)),
    #102629;
  border: 1px solid rgb(255 255 255 / 8%);
  box-shadow: 0 28px 80px rgb(7 15 17 / 30%);
}

.workspace-copy h1 {
  margin: 0;
  font-family: "Palatino Linotype", "Book Antiqua", "STSong", serif;
  font-size: clamp(32px, 5vw, 52px);
  line-height: 1.02;
  letter-spacing: -0.04em;
  color: #f6f1e8;
}

.workspace-copy p {
  max-width: 720px;
  margin: 16px 0 0;
  font-size: 15px;
  line-height: 1.75;
  color: rgb(237 229 216 / 76%);
}

.workspace-badge {
  display: inline-flex;
  align-items: center;
  margin-bottom: 18px;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgb(255 255 255 / 8%);
  border: 1px solid rgb(255 255 255 / 10%);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: #f8dcc1;
}

.workspace-stats {
  display: grid;
  gap: 14px;
}

.stat-card {
  padding: 20px 22px;
  border-radius: 24px;
  background: rgb(248 243 235 / 80%);
  border: 1px solid rgb(21 36 39 / 8%);
  color: #162528;
  box-shadow: 0 16px 40px rgb(14 25 27 / 8%);
}

.stat-card strong {
  display: block;
  margin-top: 10px;
  font-size: 20px;
  line-height: 1.3;
}

.stat-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: rgb(22 37 40 / 58%);
}

.workspace-main {
  min-height: 0;
  display: grid;
  gap: 18px;
  grid-template-rows: minmax(0, 1fr) auto;
}

.records-panel {
  min-height: 0;
  overflow: auto;
  padding: 24px;
  border-radius: 30px;
  position: relative;
  background:
    linear-gradient(180deg, rgb(255 255 255 / 58%), rgb(248 241 232 / 70%)),
    #f7f0e7;
  border: 1px solid rgb(26 51 49 / 10%);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 80%), 0 20px 55px rgb(14 25 27 / 8%);
}

.records-panel::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    linear-gradient(rgb(13 31 35 / 0.04) 1px, transparent 1px),
    linear-gradient(90deg, rgb(13 31 35 / 0.04) 1px, transparent 1px);
  background-size: 34px 34px;
  mask-image: linear-gradient(180deg, rgb(0 0 0 / 35%), transparent 88%);
}

.records-list {
  position: relative;
  z-index: 1;
  display: grid;
  gap: 28px;
}

.empty-state {
  position: relative;
  z-index: 1;
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  text-align: center;
  padding: 48px 24px;
}

.empty-orbit {
  width: 180px;
  height: 180px;
  margin-bottom: 20px;
  border-radius: 50%;
  background:
    radial-gradient(circle at 35% 35%, rgb(255 244 222 / 85%), rgb(210 129 86 / 42%) 30%, transparent 32%),
    radial-gradient(circle at 60% 60%, rgb(22 52 49 / 86%), rgb(11 27 31 / 98%) 54%, transparent 56%),
    linear-gradient(135deg, rgb(209 134 96 / 40%), rgb(22 52 49 / 18%));
  box-shadow: inset 0 0 0 1px rgb(255 255 255 / 26%), 0 24px 60px rgb(15 25 28 / 18%);
  animation: float 7s ease-in-out infinite;
}

.empty-kicker {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: rgb(20 41 44 / 48%);
}

.empty-state h2 {
  margin: 14px 0 10px;
  font-family: "Palatino Linotype", "Book Antiqua", "STSong", serif;
  font-size: clamp(26px, 4vw, 40px);
  line-height: 1.1;
  color: #142628;
}

.empty-state p {
  max-width: 720px;
  margin: 0;
  color: rgb(20 38 40 / 70%);
  line-height: 1.8;
}

.prompt-grid {
  width: min(760px, 100%);
  margin-top: 24px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.prompt-card {
  padding: 18px;
  border-radius: 22px;
  border: 1px solid rgb(17 32 34 / 8%);
  text-align: left;
  font: inherit;
  line-height: 1.6;
  color: #142628;
  cursor: pointer;
  background:
    linear-gradient(180deg, rgb(255 255 255 / 84%), rgb(244 236 227 / 92%)),
    #f7f1e8;
  box-shadow: 0 16px 30px rgb(15 24 27 / 7%);
  transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}

.prompt-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 22px 38px rgb(15 24 27 / 10%);
  border-color: rgb(196 84 45 / 36%);
}

.composer-panel {
  padding: 18px;
  border-radius: 28px;
  background:
    linear-gradient(180deg, rgb(18 34 37 / 96%), rgb(15 28 31 / 96%)),
    #102327;
  border: 1px solid rgb(255 255 255 / 10%);
  box-shadow: 0 30px 80px rgb(7 15 17 / 28%);
}

.composer-panel.disabled {
  opacity: 0.66;
  pointer-events: none;
}

.composer-top,
.composer-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.composer-actions,
.composer-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.action-button {
  height: 42px;
  padding: 0 16px;
  border-radius: 999px;
  border: 1px solid rgb(255 255 255 / 10%);
  background: rgb(255 255 255 / 4%);
  color: #f5eee4;
  font: inherit;
  cursor: pointer;
}

.action-button-primary {
  background: linear-gradient(135deg, #da7d4f, #a9482f);
  border-color: rgb(255 212 182 / 20%);
}

.composer-body {
  margin: 14px 0 10px;
}

.editor :deep(.ql-container.ql-snow) {
  border-radius: 22px;
  border-color: rgb(255 255 255 / 10%);
  background: rgb(248 244 237 / 94%);
}

.editor :deep(.ql-editor) {
  min-height: 120px;
  font-size: 15px;
  line-height: 1.75;
  color: #182729;
}

.composer-bottom {
  color: rgb(240 232 220 / 58%);
  font-size: 12px;
  letter-spacing: 0.04em;
}

.kb-select {
  width: 200px;
}

.composer-controls :deep(.el-select) {
  --el-fill-color-blank: rgb(255 255 255 / 8%);
  --el-border-color: rgb(255 255 255 / 10%);
  --el-text-color-regular: #f5eee4;
  --el-text-color-placeholder: rgb(245 238 228 / 56%);
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0) rotate(0deg);
  }
  50% {
    transform: translateY(-10px) rotate(6deg);
  }
}

@media (max-width: 1200px) {
  .workspace-hero {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 920px) {
  .prompt-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .records-panel {
    padding: 18px 14px;
    border-radius: 24px;
  }

  .workspace-copy,
  .composer-panel {
    border-radius: 24px;
  }

  .workspace-copy {
    padding: 22px 18px;
  }
}
</style>
