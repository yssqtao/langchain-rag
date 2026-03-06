import json
import requests
from fastchat.conversation import Conversation

from server.model_workers.base import (ApiModelWorker,
                                       ApiChatParams,
                                       ApiEmbeddingsParams)
from server.utils import get_httpx_client
from configs import logger, log_verbose
from fastchat import conversation as conv
import sys
from typing import List, Dict, Iterator, Literal, Any


class DashScopeWorker(ApiModelWorker):
    """
    阿里云 DashScope 在线API Worker
    使用兼容 OpenAI 的接口：https://dashscope.aliyuncs.com/compatible-mode/v1
    支持 Qwen 系列模型的流式对话和文本向量化
    """
    DEFAULT_EMBED_MODEL = "text-embedding-v3"

    def __init__(
            self,
            *,
            model_names: List[str] = ("dashscope-api",),
            controller_addr: str = None,
            worker_addr: str = None,
            version: str = None,
            **kwargs,
    ):
        kwargs.update(model_names=model_names, controller_addr=controller_addr, worker_addr=worker_addr)
        kwargs.setdefault("context_len", 8192)
        super().__init__(**kwargs)
        self.version = version

    def do_chat(self, params: ApiChatParams) -> Iterator[Dict]:
        params.load_config(self.model_names[0])
        if log_verbose:
            logger.info(f'{self.__class__.__name__}:params: {params}')

        api_key = params.api_key or ""
        api_base_url = params.api_base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        # 优先使用 params 中配置的 model_name，其次是 version，最后是默认值
        model_name = getattr(params, 'model_name', None) or self.version or "qwen-max"

        url = api_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        data = {
            "model": model_name,
            "messages": params.messages,
            "max_tokens": params.max_tokens or 4096,
            "temperature": params.temperature,
            "stream": True
        }

        text = ""
        with get_httpx_client() as client:
            with client.stream("POST", url, headers=headers, json=data) as response:
                for line in response.iter_lines():
                    if not line.strip() or "[DONE]" in line:
                        continue
                    if line.startswith("data: "):
                        line = line[6:]
                    try:
                        resp = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if choices := resp.get("choices"):
                        if chunk := choices[0].get("delta", {}).get("content"):
                            text += chunk
                            yield {"error_code": 0, "text": text}
                    elif "error" in resp:
                        logger.error(f"请求 DashScope API 时发生错误：{resp}")
                        yield {"error_code": 500, "text": f"API错误：{resp.get('error', {}).get('message', '未知错误')}"}

    def do_embeddings(self, params: ApiEmbeddingsParams) -> Dict:
        params.load_config(self.model_names[0])
        embed_model = params.embed_model or self.DEFAULT_EMBED_MODEL

        api_key = params.api_key or ""
        api_base_url = getattr(params, 'api_base_url', None) or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        url = api_base_url.rstrip("/") + "/embeddings"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        result = []
        # DashScope 文本向量化接口：每次批量处理
        batch_size = 25  # DashScope 单次最多支持 25 条
        texts = params.texts
        i = 0
        while i < len(texts):
            batch = texts[i: i + batch_size]
            data = {
                "model": embed_model,
                "input": batch,
                "encoding_format": "float"
            }
            try:
                resp = requests.post(url, headers=headers, json=data)
                ans = resp.json()
                if "data" in ans:
                    # 按 index 排序保证顺序
                    sorted_data = sorted(ans["data"], key=lambda x: x["index"])
                    for item in sorted_data:
                        result.append(item["embedding"])
                else:
                    logger.error(f"DashScope Embedding API 返回错误：{ans}")
            except Exception as e:
                logger.error(f"请求 DashScope Embedding API 出错：{e}")
            i += batch_size

        return {"code": 200, "data": result}

    def get_embeddings(self, params):
        print("embedding")
        print(params)

    def make_conv_template(self, conv_template: str = None, model_path: str = None) -> Conversation:
        return conv.Conversation(
            name=self.model_names[0],
            system_message="你是一个有帮助的AI助手，请根据用户的提示来完成任务。",
            messages=[],
            roles=["user", "assistant", "system"],
            sep="\n###",
            stop_str="###",
        )


if __name__ == "__main__":
    import uvicorn
    from server.utils import MakeFastAPIOffline
    from fastchat.serve.model_worker import app

    worker = DashScopeWorker(
        controller_addr="http://127.0.0.1:20001",
        worker_addr="http://127.0.0.1:21001",
    )
    sys.modules["fastchat.serve.model_worker"].worker = worker
    MakeFastAPIOffline(app)
    uvicorn.run(app, port=21001)
