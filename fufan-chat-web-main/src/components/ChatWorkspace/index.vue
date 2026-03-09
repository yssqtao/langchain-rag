<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue"
import { ElMessage } from "element-plus"
import { conversationsApi } from "@/api/conversations"
import { getKnowledgeListApi } from "@/api/knowledge"
import QuillEditor from "@/components/RichTextEditor/index.vue"
import MessageCard from "./MessageCard.vue"
import { useChatStore } from "@/store/modules/chat"
import { useChatHistoryStore } from "@/store/modules/chatHistory"
import { useLlmModelStore } from "@/store/modules/llmModel"
import { useUserStore } from "@/store/modules/user"

type Variant = "chat" | "search" | "knowledge"

interface ViewConfig {
  placeholder: string
  prompts: Array<{ title: string; description: string }>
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
    placeholder: "How can I help you today?",
    prompts: [
      { title: "Show me a code snippet", description: "生成或解释代码实现" },
      { title: "Help me study", description: "整理资料、归纳重点" },
      { title: "Draft a plan", description: "把目标拆成可执行步骤" }
    ]
  },
  search: {
    placeholder: "Search the web and summarize the result",
    prompts: [
      { title: "Find recent practices", description: "查看最新方案与变化" },
      { title: "Compare options", description: "横向比较不同路线" },
      { title: "Trace sources", description: "整理结论与来源线索" }
    ]
  },
  knowledge: {
    placeholder: "Ask with the selected knowledge base",
    prompts: [
      { title: "Summarize this corpus", description: "快速梳理知识库内容" },
      { title: "Answer with evidence", description: "输出答案并附依据" },
      { title: "Extract a brief", description: "把文档压缩成提纲" }
    ]
  }
}

const config = computed(() => configs[props.variant])
const isKnowledge = computed(() => props.variant === "knowledge")
const empty = computed(() => !chatStore.chat_history.length)
const disabled = computed(() => !llmModelStore.available())

function onScrollBottom() {
  nextTick(() => {
    if (!recordsRef.value) return
    recordsRef.value.scrollTop = recordsRef.value.scrollHeight
  })
}

async function onCreateConversation(query?: string) {
  if (!userStore.token) return
  const res = await conversationsApi({
    user_id: userStore.token,
    name: query || "新对话",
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

async function loadKnowledgeBases() {
  if (!isKnowledge.value || !userStore.token) return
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
  <section class="workspace-shell" :class="{ empty }">
    <div v-if="empty" class="empty-stage">
      <div class="hero-panel">
        <h1 class="hero-model">{{ llmModelStore.model_name || 'Assistant' }}</h1>
        <el-select v-if="isKnowledge" v-model="selectedKnowledgeBase" class="kb-empty-select" placeholder="选择知识库">
          <el-option v-for="item in knowledgeBases" :key="item" :label="item" :value="item" />
        </el-select>
      </div>

      <footer class="composer-shell empty-composer" :class="{ disabled }">
        <div class="editor-wrap">
          <QuillEditor
            class="editor"
            editorWrap="chat-composer"
            :value="inputValue"
            :placeholder="config.placeholder"
            :onEnter="sendPrompt"
          />
        </div>

        <div class="suggested-list">
          <button v-for="item in config.prompts" :key="item.title" type="button" class="suggested-item" @click="sendPrompt(item.title)">
            <strong>{{ item.title }}</strong>
            <span>{{ item.description }}</span>
          </button>
        </div>
      </footer>
    </div>

    <template v-else>
      <div ref="recordsRef" class="records-panel">
        <div v-if="isKnowledge" class="records-head">
          <el-select v-model="selectedKnowledgeBase" class="kb-inline-select" placeholder="选择知识库">
            <el-option v-for="item in knowledgeBases" :key="item" :label="item" :value="item" />
          </el-select>
        </div>
        <div class="records-list">
          <MessageCard v-for="item in chatStore.chat_history" :key="item.id || item.query" :data="item" />
        </div>
      </div>

      <footer class="composer-shell" :class="{ disabled }">
        <div class="editor-wrap">
          <QuillEditor
            class="editor"
            editorWrap="chat-composer"
            :value="inputValue"
            :placeholder="config.placeholder"
            :onEnter="sendPrompt"
          />
        </div>
      </footer>
    </template>
  </section>
</template>

<style scoped lang="scss">
.workspace-shell {
  min-width: 0;
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: var(--ws-text);
}

.workspace-shell.empty {
  min-height: calc(100vh - 118px);
}

.empty-stage {
  width: min(820px, 100%);
  flex: 1 1 auto;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 28px;
}

.hero-panel {
  width: 100%;
  display: grid;
  justify-items: center;
  gap: 18px;
  text-align: center;
}

.hero-model {
  margin: 0;
  font-size: 52px;
  font-weight: 700;
  line-height: 1;
  letter-spacing: -0.045em;
  color: var(--ws-text);
  font-family: var(--app-ui-font);
}

.kb-empty-select {
  width: 220px;
}

.records-panel {
  width: min(880px, 100%);
  flex: 1 1 auto;
  overflow: auto;
  margin: 0 auto;
  padding: 4px 0 10px;
}

.records-head {
  margin-bottom: 18px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  color: var(--ws-text);
}

.kb-inline-select {
  width: 200px;
}

.records-list {
  display: grid;
  gap: 24px;
}

.composer-shell {
  width: min(820px, 100%);
  margin: 0 auto;
}

.empty-composer {
  width: 100%;
  display: grid;
  gap: 14px;
}

.composer-shell.disabled {
  opacity: 0.64;
  pointer-events: none;
}

.editor-wrap {
  border: 1px solid var(--ws-border);
  border-radius: 26px;
  background: color-mix(in srgb, var(--ws-card) 96%, transparent);
  box-shadow: 0 10px 26px rgb(0 0 0 / 10%);
  overflow: hidden;
}

.suggested-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.suggested-item {
  padding: 13px 16px;
  border: 1px solid var(--ws-border);
  border-radius: 18px;
  display: grid;
  gap: 4px;
  text-align: left;
  cursor: pointer;
  background: color-mix(in srgb, var(--ws-card) 96%, transparent);
  color: var(--ws-text-soft);
  font-family: var(--app-ui-font);
  transition: border-color 160ms ease, background-color 160ms ease, transform 160ms ease, box-shadow 160ms ease;
}

.suggested-item:hover {
  background: var(--ws-card-soft);
  border-color: var(--ws-border-strong);
  box-shadow: 0 8px 20px rgb(0 0 0 / 8%);
  transform: translateY(-1px);
}

.suggested-item strong {
  font-size: 15px;
  font-weight: 650;
  color: var(--ws-text);
  font-family: var(--app-ui-font);
}

.suggested-item span {
  font-size: 12px;
  color: var(--ws-text-faint);
  line-height: 1.45;
  font-family: var(--app-ui-font);
}

.kb-inline-select :deep(.el-select__wrapper),
.kb-empty-select :deep(.el-select__wrapper) {
  background: var(--ws-card-soft);
  box-shadow: 0 0 0 1px var(--ws-border-strong) inset;
}

.kb-inline-select :deep(.el-select__placeholder),
.kb-inline-select :deep(.el-select__selected-item),
.kb-inline-select :deep(.el-select__caret),
.kb-empty-select :deep(.el-select__placeholder),
.kb-empty-select :deep(.el-select__selected-item),
.kb-empty-select :deep(.el-select__caret) {
  color: var(--ws-text);
}

@media (max-width: 900px) {
  .hero-model {
    font-size: 38px;
  }

  .records-panel,
  .composer-shell,
  .empty-stage,
  .hero-panel {
    width: 100%;
  }

  .suggested-list {
    grid-template-columns: 1fr;
  }
}
</style>
