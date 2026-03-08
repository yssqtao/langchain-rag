import { ref } from "vue";
import store from "@/store";
import { defineStore } from "pinia";
import { getLlmModelsApi } from "@/api/llm_model";

export const useLlmModelStore = defineStore("llmModel", () => {
    const llm_models = ref<string[]>([]);
    const model_name = ref<string>("");
    const loading = ref(false);
    const error = ref("");

    const getLlmModels = async () => {
        loading.value = true;
        error.value = "";
        try {
            const { data } = await getLlmModelsApi();
            llm_models.value = data.models || [];
            if (!llm_models.value.length) {
                model_name.value = "";
                error.value = "后端未返回可用模型";
                return;
            }
            if (llm_models.value.includes(model_name.value)) return;
            model_name.value = llm_models.value[0];
        } catch (e) {
            llm_models.value = [];
            model_name.value = "";
            error.value = "模型列表加载失败";
            throw e;
        } finally {
            loading.value = false;
        }
    };

    const setModuleName = (name: string) => {
        model_name.value = name;
    };

    const available = () => !!model_name.value && llm_models.value.includes(model_name.value);

    return { getLlmModels, setModuleName, llm_models, model_name, loading, error, available };
});

export function useLlmModelStoreHook() {
    return useLlmModelStore(store);
}
