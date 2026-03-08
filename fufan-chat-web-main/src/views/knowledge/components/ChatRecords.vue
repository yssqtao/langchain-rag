<script setup lang="ts">
import { computed, ref, nextTick, onMounted } from "vue";
import QuillEditor from "@/components/RichTextEditor/index.vue";
import { useChatStore } from "@/store/modules/chat";
import { conversationsApi } from "@/api/conversations";
import ChatRecord from "./ChatRecord.vue";
import GPTModelSelect from "@/components/GPTModelSelect/index.vue";
import { useUserStore } from "@/store/modules/user";
import { useChatHistoryStore } from "@/store/modules/chatHistory";
import { getKnowledgeListApi } from "@/api/knowledge";
import { ElMessage } from "element-plus";
import { useLlmModelStore } from "@/store/modules/llmModel";

export interface IChatRecordsRef {
    onChangeChat(id: string, name: string): void;
}

const chatStore = useChatStore();
const userStore = useUserStore();
const chatHistoryStore = useChatHistoryStore();
const llmModelStore = useLlmModelStore();
const chatRecordsRef = ref<HTMLDivElement | null>(null);
const inputValue = ref("");
const knowledge_bases = ref<string[]>([]);
const knowledge_bases_name = ref("");
const empty = computed(() => !chatStore.chat_history.length);
const disabled = computed(() => !llmModelStore.available());

function onScrollBottom() {
    nextTick(() => {
        if (!chatRecordsRef.value) return;
        chatRecordsRef.value.scrollTop = chatRecordsRef.value.scrollHeight;
    });
}

async function onCreateNewChat(query?: string) {
    const name = query || "新对话";
    const chat_type = chatStore.chat_type;
    const res = await conversationsApi({ user_id: userStore.token, name, chat_type });
    chatStore.onSelectConversation(res.id);
    if (!query) await chatStore.getChatHistory();
}

async function onSend(val: string) {
    const query = val.trim();
    if (!query) return;
    if (!llmModelStore.model_name) {
        ElMessage.warning("当前没有可用模型，请先检查后端模型配置");
        return;
    }
    if (!knowledge_bases.value.length) {
        ElMessage.warning("请先创建知识库");
        return;
    }
    if (!knowledge_bases_name.value) {
        ElMessage.warning("请先选择知识库");
        return;
    }
    if (!chatStore.conversation_id) await onCreateNewChat(query);
    await chatHistoryStore.getConversations();
    chatStore.chatKnowledge({ query, knowledge_base_name: knowledge_bases_name.value });
}

async function clickCreateNewChat() {
    await onCreateNewChat();
    await chatHistoryStore.getConversations();
}

async function getKnowledgeList() {
    const res = await getKnowledgeListApi(userStore.token);
    knowledge_bases.value = res.knowledge_bases;
    if (!knowledge_bases_name.value && knowledge_bases.value.length) {
        knowledge_bases_name.value = knowledge_bases.value[0];
    }
}

onMounted(() => {
    getKnowledgeList();
    onScrollBottom();
    chatStore.setOnScrollBottom(onScrollBottom);
});
</script>

<template>
    <div class="main-center">
        <div class="chat-records" ref="chatRecordsRef">
            <template v-if="!empty">
                <ChatRecord v-for="(record, index) in chatStore.chat_history" :key="index" :data="record" />
            </template>
            <div v-else class="chat-empty">
                <el-empty description="选择知识库后开始提问" />
            </div>
        </div>
        <div class="composer">
            <div class="chat-input-top">
                <el-button class="new-chat" plain @click="clickCreateNewChat">新建对话</el-button>
                <div class="chat-tools">
                    <GPTModelSelect />
                    <el-select v-model="knowledge_bases_name" class="kb-select" placeholder="选择知识库">
                        <el-option v-for="item in knowledge_bases" :label="item" :key="item" :value="item" />
                    </el-select>
                </div>
            </div>
            <div class="composer-body" :class="{ disabled }">
                <QuillEditor
                    class="quill-editor"
                    placeholder="输入问题，Enter 发送，Shift+Enter 换行"
                    :value="inputValue"
                    :onEnter="onSend"
                />
            </div>
        </div>
    </div>
</template>

<style lang="scss" scoped>
 .main-center {
    width: min(100%, 1080px);
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 12px;
    height: 100%;

    .chat-records {
        flex: 1;
        overflow: auto;
        padding: 24px 0 8px;
    }

    .chat-empty {
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .composer {
        position: sticky;
        bottom: 0;
        padding: 12px;
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 20px;

    .composer-body.disabled {
        opacity: 0.6;
        pointer-events: none;
    }
        background: color-mix(in srgb, var(--el-bg-color) 92%, white 8%);
        backdrop-filter: blur(8px);
        box-shadow: 0 10px 30px rgb(0 0 0 / 6%);
    }

    .chat-input-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 10px;
        gap: 8px;
        flex-wrap: wrap;
    }

    .chat-tools {
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
    }

    .kb-select {
        width: 180px;
    }

    .quill-editor {
        margin-top: auto;
    }
}
</style>
