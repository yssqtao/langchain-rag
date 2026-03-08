<template>
    <el-select
        v-model="llmModelStore.model_name"
        class="model-select"
        placeholder="选择模型"
        size="default"
        :loading="llmModelStore.loading"
        :disabled="llmModelStore.loading || !llmModelStore.llm_models.length"
    >
        <el-option v-for="item in llmModelStore.llm_models" :label="item" :key="item" :value="item" />
    </el-select>
</template>

<script setup lang="ts">
import { useLlmModelStore } from "@/store/modules/llmModel";

const llmModelStore = useLlmModelStore();
</script>

<style scoped>
 .model-select {
    width: 180px;
 }
</style>
