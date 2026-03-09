<template>
    <div id="editor" :class="['quill-editor-ref', props.editorWrap]" ref="quillEditorRef" />
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import "quill/dist/quill.snow.css";

import Quill from "quill/core";
import Toolbar from "quill/modules/toolbar";
import Snow from "quill/themes/snow";
import Bold from "quill/formats/bold";
import Italic from "quill/formats/italic";
import Header from "quill/formats/header";
import Keyboard from "quill/modules/keyboard";

interface Props {
    value?: string;
    onEnter?(value: string): void;
    editorWrap?: string;
    readOnly?: boolean;
    placeholder?: string;
}

const props = defineProps<Props>();
const quillEditorRef = ref<HTMLDivElement | null>(null);
let quillInstance: Quill | null = null;

Quill.register({
    "modules/toolbar": Toolbar,
    "themes/snow": Snow,
    "formats/bold": Bold,
    "formats/italic": Italic,
    "formats/header": Header,
    "modules/keyboard": Keyboard
});

function handler() {
    if (!quillInstance) return;
    const value = quillInstance.getText().trim();
    if (!value) return false;
    quillInstance.setText("");
    props.onEnter?.(value);
    return false;
}

const bindings = {
    enter: {
        key: "Enter",
        shiftKey: false,
        handler
    }
};

onMounted(() => {
    if (!quillEditorRef.value) return;
    quillInstance = new Quill(quillEditorRef.value, {
        theme: "snow",
        modules: {
            toolbar: false,
            keyboard: {
                bindings
            }
        },
        placeholder: props.placeholder || "请输入...",
        readOnly: props.readOnly
    });

    quillInstance.setText(props.value || "");
});
</script>

<style scoped>
 .quill-editor-ref {
    height: fit-content;
    border-radius: var(--el-border-radius-base);
    overflow: hidden;
    background-color: transparent;

    :deep(.ql-container.ql-snow) {
        border: 1px solid var(--el-border-color-light);
        border-radius: 18px;
        background: transparent;
    }

    :deep(.ql-editor) {
        min-height: 104px;
        padding: 16px 18px;
        line-height: 1.7;
    }

    :deep(.ql-editor.ql-blank::before) {
        color: var(--el-text-color-placeholder);
        font-style: normal;
    }
}

.chat-composer {
    background-color: transparent;

    :deep(.ql-container.ql-snow) {
        border: none;
        border-radius: 0;
        background: transparent;
    }

    :deep(.ql-editor) {
        min-height: 72px;
        padding: 14px 20px;
        line-height: 1.6;
        color: var(--composer-text, inherit);
        font-family: var(--app-ui-font);
        font-weight: 500;
    }

    :deep(.ql-editor.ql-blank::before) {
        left: 20px;
        right: 20px;
        color: var(--composer-placeholder, rgb(255 255 255 / 62%)) !important;
        opacity: 1;
        font-style: normal;
        font-family: var(--app-ui-font);
        font-weight: 500;
    }
}

.quill-editor-view {
    border: none;
    :deep(.ql-editor) {
        padding: 12px 16px;
    }
}
</style>
