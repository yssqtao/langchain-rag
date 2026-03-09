<script setup lang="ts">
import { computed, onMounted, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { ChatLineRound, Coin, Search, Moon, Sunny, ArrowDown } from "@element-plus/icons-vue"
import ChatHistory from "@/components/ChatHistory/index.vue"
import { usePermissionStore } from "@/store/modules/permission"
import { useLlmModelStore } from "@/store/modules/llmModel"
import { useChatStore } from "@/store/modules/chat"
import { useChatHistoryStore } from "@/store/modules/chatHistory"
import { useTheme } from "@/hooks/useTheme"

const route = useRoute()
const router = useRouter()
const permissionStore = usePermissionStore()
const llmModelStore = useLlmModelStore()
const chatStore = useChatStore()
const chatHistoryStore = useChatHistoryStore()
const { activeThemeName, setTheme } = useTheme()

const routeMetaMap: Record<string, { title: string; description: string; icon: unknown }> = {
  "/chat": { title: "New Chat", description: "普通对话", icon: ChatLineRound },
  "/AISearch": { title: "Search", description: "联网搜索", icon: Search },
  "/knowledge": { title: "Workspace", description: "知识库问答", icon: Coin }
}

const routes = computed(() => {
  const chatRoute = permissionStore.routes.find((item) => !item.meta?.hidden && item.redirect === "/chat")
  return chatRoute?.children || []
})

const isDarkMode = computed(() => activeThemeName.value !== "normal")

function syncRouteState() {
  chatStore.setChatType(route.path)
  chatHistoryStore.getConversations().catch(() => undefined)
}

function toggleTheme() {
  setTheme(isDarkMode.value ? "normal" : "dark")
}

function selectModel(name: string) {
  llmModelStore.setModuleName(name)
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
  <div class="chat-shell" :class="isDarkMode ? 'theme-dark' : 'theme-light'">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <div class="brand-mark">◎</div>
        <div class="brand-copy">
          <strong>Web UI</strong>
        </div>
      </div>

      <button type="button" class="sidebar-primary" @click="router.push('/chat')">
        <el-icon><ChatLineRound /></el-icon>
        <span>New Chat</span>
      </button>

      <nav class="sidebar-nav">
        <span class="sidebar-label">Workspace</span>
        <router-link v-for="item in routes" :key="item.path" :to="item.path" class="nav-link" :class="{ active: route.path === item.path }">
          <el-icon><component :is="routeMetaMap[item.path]?.icon || (item.props as any)?.icon" /></el-icon>
          <div>
            <strong>{{ routeMetaMap[item.path]?.title || item.name }}</strong>
            <span>{{ routeMetaMap[item.path]?.description }}</span>
          </div>
        </router-link>
      </nav>

      <ChatHistory />

      <div class="sidebar-footer">
        <button type="button" class="theme-button" @click="toggleTheme">
          <el-icon v-if="isDarkMode"><Sunny /></el-icon>
          <el-icon v-else><Moon /></el-icon>
          <span>{{ isDarkMode ? "切到白天" : "切到夜晚" }}</span>
        </button>
      </div>
    </aside>

    <section class="main-shell">
      <header class="main-topbar">
        <el-dropdown trigger="click" :disabled="!llmModelStore.llm_models.length">
          <button type="button" class="model-switcher">
            <span>{{ llmModelStore.model_name || "Not Ready" }}</span>
            <el-icon><ArrowDown /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item
                v-for="item in llmModelStore.llm_models"
                :key="item"
                :disabled="item === llmModelStore.model_name"
                @click="selectModel(item)"
              >
                {{ item }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </header>

      <div v-if="llmModelStore.error" class="topbar-alert">
        <el-alert :title="llmModelStore.error" type="warning" show-icon :closable="false" />
      </div>

      <div class="workspace-frame">
        <router-view />
      </div>
    </section>
  </div>
</template>

<style scoped lang="scss">
.chat-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 272px minmax(0, 1fr);
  background: var(--chat-bg);
  color: var(--chat-text);
}

.chat-shell.theme-light {
  --chat-bg: #f7f7f8;
  --chat-panel: #ececef;
  --chat-panel-soft: #ffffff;
  --chat-panel-muted: #f3f3f4;
  --chat-border: rgb(17 24 39 / 8%);
  --chat-border-strong: rgb(17 24 39 / 12%);
  --chat-text: #202123;
  --chat-text-soft: rgb(32 33 35 / 64%);
  --chat-text-faint: rgb(32 33 35 / 42%);
  --chat-shadow: 0 10px 30px rgb(15 23 42 / 6%);
  --ws-text: #202123;
  --ws-text-soft: rgb(32 33 35 / 62%);
  --ws-text-faint: rgb(32 33 35 / 42%);
  --ws-card: #ffffff;
  --ws-card-soft: #f3f4f6;
  --ws-border: rgb(17 24 39 / 10%);
  --ws-border-strong: rgb(17 24 39 / 12%);
  --ws-shadow: 0 10px 28px rgb(15 23 42 / 6%);
  --composer-text: #202123;
  --composer-placeholder: #8d9095;
  --msg-text: #202123;
  --msg-text-soft: rgb(32 33 35 / 58%);
  --msg-card-user: #ffffff;
  --msg-card-assistant: transparent;
  --msg-card-context: #ffffff;
  --msg-border: rgb(17 24 39 / 10%);
  --msg-avatar-user: #111827;
  --msg-avatar-assistant: #e5e7eb;
}

.chat-shell.theme-dark {
  --chat-bg: #131416;
  --chat-panel: #17181c;
  --chat-panel-soft: #202126;
  --chat-panel-muted: #1c1e22;
  --chat-border: rgb(255 255 255 / 6%);
  --chat-border-strong: rgb(255 255 255 / 10%);
  --chat-text: #f5f5f5;
  --chat-text-soft: rgb(255 255 255 / 60%);
  --chat-text-faint: rgb(255 255 255 / 36%);
  --chat-shadow: 0 14px 34px rgb(0 0 0 / 22%);
  --ws-text: #f5f5f5;
  --ws-text-soft: rgb(255 255 255 / 58%);
  --ws-text-faint: rgb(255 255 255 / 34%);
  --ws-card: #1d1f24;
  --ws-card-soft: #23252b;
  --ws-border: rgb(255 255 255 / 8%);
  --ws-border-strong: rgb(255 255 255 / 12%);
  --ws-shadow: 0 16px 32px rgb(0 0 0 / 20%);
  --composer-text: #f5f5f5;
  --composer-placeholder: rgb(255 255 255 / 62%);
  --msg-text: #f5f5f5;
  --msg-text-soft: rgb(255 255 255 / 38%);
  --msg-card-user: rgb(255 255 255 / 6%);
  --msg-card-assistant: transparent;
  --msg-card-context: rgb(255 255 255 / 4%);
  --msg-border: rgb(255 255 255 / 10%);
  --msg-avatar-user: #eab676;
  --msg-avatar-assistant: rgb(255 255 255 / 10%);
}

.sidebar {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 14px 12px 12px;
  border-right: 1px solid var(--chat-border);
  background: var(--chat-panel);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 8px;
}

.brand-mark {
  width: 36px;
  height: 36px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  background: var(--chat-panel-soft);
  color: var(--chat-text);
  border: 1px solid var(--chat-border);
  font-size: 18px;
}

.brand-copy {
  display: grid;
}

.brand-copy strong {
  font-size: 14px;
  letter-spacing: 0.01em;
}

.sidebar-primary {
  height: 44px;
  border: 1px solid var(--chat-border-strong);
  border-radius: 14px;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  justify-content: center;
  background: var(--chat-panel-soft);
  color: var(--chat-text);
  cursor: pointer;
}

.sidebar-nav {
  display: grid;
  gap: 8px;
}

.sidebar-label {
  padding: 0 10px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--chat-text-faint);
}

.nav-link {
  padding: 12px 10px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--chat-text-soft);
  text-decoration: none;
}

.nav-link:hover,
.nav-link.active {
  background: var(--chat-panel-soft);
  color: var(--chat-text);
}

.nav-link div {
  display: grid;
}

.nav-link strong {
  font-size: 13px;
}

.nav-link span {
  font-size: 11px;
  color: var(--chat-text-faint);
}

.sidebar-footer {
  margin-top: auto;
  padding-top: 6px;
}

.main-shell {
  min-width: 0;
  padding: 10px 18px 18px;
  display: grid;
  grid-template-rows: auto auto minmax(0, 1fr);
  gap: 10px;
}

.main-topbar {
  min-height: 42px;
  display: flex;
  align-items: center;
}

.model-switcher {
  padding: 0;
  border: 0;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: transparent;
  color: var(--chat-text);
  cursor: pointer;
  font-size: 30px;
  font-weight: 600;
  line-height: 1;
  letter-spacing: -0.03em;
}

.model-switcher :deep(svg) {
  font-size: 14px;
  color: var(--chat-text-faint);
}

.theme-button {
  width: 100%;
  height: 42px;
  padding: 0 14px;
  border: 1px solid var(--chat-border-strong);
  border-radius: 14px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--chat-panel-soft);
  color: var(--chat-text);
  cursor: pointer;
}

.topbar-alert {
  width: min(560px, 100%);
}

.workspace-frame {
  min-width: 0;
  min-height: 0;
  display: flex;
}

.workspace-frame :deep(.workspace-shell) {
  flex: 1 1 auto;
}

.theme-button,
.sidebar-primary {
  box-shadow: none;
}

@media (max-width: 960px) {
  .chat-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    border-right: 0;
    border-bottom: 1px solid var(--chat-border);
  }

  .model-switcher {
    font-size: 22px;
  }

  .main-shell {
    padding: 10px 14px 14px;
  }
}
</style>

