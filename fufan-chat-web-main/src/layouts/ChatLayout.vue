<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue"
import { useRoute } from "vue-router"
import { ChatLineRound, Coin, Operation, Search } from "@element-plus/icons-vue"
import ChatHistory from "@/components/ChatHistory/index.vue"
import { usePermissionStore } from "@/store/modules/permission"
import { useChatHistoryStore } from "@/store/modules/chatHistory"
import { useLlmModelStore } from "@/store/modules/llmModel"
import { useChatStore } from "@/store/modules/chat"

const route = useRoute()
const permissionStore = usePermissionStore()
const chatHistoryStore = useChatHistoryStore()
const llmModelStore = useLlmModelStore()
const chatStore = useChatStore()
const activeIndex = ref("")

const routeMetaMap: Record<string, { tag: string; desc: string; icon: unknown }> = {
  "/chat": { tag: "Core", desc: "连续对话与写作工作区", icon: ChatLineRound },
  "/AISearch": { tag: "Live", desc: "搜索增强与来源整理", icon: Search },
  "/knowledge": { tag: "RAG", desc: "知识库检索与依据回答", icon: Coin }
}

const routes = computed(() => {
  const chatRoute = permissionStore.routes.find((item) => !item.meta?.hidden && item.redirect === "/chat")
  return chatRoute?.children || []
})

const currentMeta = computed(() => routeMetaMap[route.path] || routeMetaMap["/chat"])

function syncRouteState() {
  activeIndex.value = route.path
  chatStore.setChatType(route.path)
}

onMounted(() => {
  syncRouteState()
  llmModelStore.getLlmModels().catch(() => undefined)
})

watch(
  () => route.path,
  () => {
    syncRouteState()
  }
)
</script>

<template>
  <div class="chat-shell">
    <aside class="nav-panel" :class="{ expanded: chatHistoryStore.show_history }">
      <div class="brand-card">
        <div>
          <span class="brand-tag">Fufan Chat</span>
          <h1>AI Workspace</h1>
        </div>
        <button type="button" class="history-toggle" @click="chatHistoryStore.setShowHistory(!chatHistoryStore.show_history)">
          <el-icon><Operation /></el-icon>
        </button>
      </div>

      <div class="nav-caption">
        <span>{{ currentMeta.tag }}</span>
        <p>{{ currentMeta.desc }}</p>
      </div>

      <el-menu :default-active="activeIndex" router class="nav-menu">
        <el-menu-item v-for="item in routes" :key="item.path" :index="item.path" class="nav-item">
          <el-icon><component :is="routeMetaMap[item.path]?.icon || (item.props as any)?.icon" /></el-icon>
          <div class="nav-copy">
            <strong>{{ item.name }}</strong>
            <span>{{ routeMetaMap[item.path]?.desc }}</span>
          </div>
        </el-menu-item>
      </el-menu>
    </aside>

    <section class="content-shell">
      <div v-if="llmModelStore.error" class="model-alert-wrap">
        <el-alert :title="llmModelStore.error" type="warning" show-icon :closable="false" />
      </div>

      <div class="content-grid" :class="{ 'with-history': chatHistoryStore.show_history }">
        <ChatHistory v-if="chatHistoryStore.show_history" />
        <div class="workspace-panel">
          <router-view />
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped lang="scss">
.chat-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  background:
    radial-gradient(circle at top left, rgb(212 132 88 / 14%), transparent 24%),
    radial-gradient(circle at top right, rgb(26 51 49 / 16%), transparent 20%),
    linear-gradient(180deg, #efe7dc, #e6ddd0);
}

.nav-panel {
  padding: 18px;
  background: linear-gradient(180deg, #102528, #0c1c1e);
  border-right: 1px solid rgb(255 255 255 / 8%);
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.brand-card,
.nav-caption {
  border-radius: 26px;
  padding: 18px;
  color: #f6eee3;
  background: rgb(255 255 255 / 4%);
  border: 1px solid rgb(255 255 255 / 8%);
}

.brand-card {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.brand-tag {
  display: inline-flex;
  margin-bottom: 12px;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgb(255 255 255 / 8%);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: #f0c7aa;
}

.brand-card h1 {
  margin: 0;
  font-family: "Palatino Linotype", "Book Antiqua", "STSong", serif;
  font-size: 34px;
  line-height: 0.95;
}

.history-toggle {
  width: 42px;
  height: 42px;
  border: 0;
  border-radius: 14px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #da7d4f, #a9482f);
  color: #fff;
  cursor: pointer;
}

.nav-caption span {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: #f0c7aa;
}

.nav-caption p {
  margin: 10px 0 0;
  line-height: 1.7;
  color: rgb(246 238 227 / 72%);
}

.nav-menu {
  border: 0;
  background: transparent;
  display: grid;
  gap: 10px;
}

.nav-menu :deep(.el-menu-item) {
  height: auto;
  margin: 0;
  padding: 16px 14px;
  border-radius: 22px;
  color: rgb(246 238 227 / 82%);
  background: rgb(255 255 255 / 2%);
}

.nav-menu :deep(.el-menu-item:hover) {
  color: #fff;
  background: rgb(255 255 255 / 6%);
}

.nav-menu :deep(.el-menu-item.is-active) {
  color: #fff;
  background: linear-gradient(135deg, rgb(219 126 81 / 26%), rgb(169 72 47 / 32%));
  border: 1px solid rgb(240 199 170 / 16%);
}

.nav-copy {
  display: grid;
  gap: 4px;
  margin-left: 12px;
}

.nav-copy strong {
  font-size: 15px;
  font-weight: 700;
}

.nav-copy span {
  font-size: 12px;
  color: rgb(246 238 227 / 56%);
}

.content-shell {
  min-width: 0;
  padding: 18px;
}

.model-alert-wrap {
  margin-bottom: 14px;
}

.content-grid {
  min-height: calc(100vh - 36px);
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}

.content-grid.with-history {
  grid-template-columns: 340px minmax(0, 1fr);
}

.workspace-panel {
  min-width: 0;
  min-height: 0;
}

@media (max-width: 1180px) {
  .chat-shell {
    grid-template-columns: 1fr;
  }

  .nav-panel {
    border-right: 0;
    border-bottom: 1px solid rgb(255 255 255 / 8%);
  }
}

@media (max-width: 960px) {
  .content-grid.with-history {
    grid-template-columns: 1fr;
  }
}
</style>
