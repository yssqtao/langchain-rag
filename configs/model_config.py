import os
from dotenv import load_dotenv

load_dotenv()

MODEL_ROOT_PATH = ""

TEMPERATURE = 1.0
MAX_TOKENS = 4096
# 默认让大模型采用流式输出
STREAM = True

# 默认启动的模型（前后端默认值），使用 DashScope 的真实模型名
LLM_MODELS = [os.getenv("DASHSCOPE_LLM_MODEL", "qwen-plus")]

RERANKER_MODEL = "bge-reranker-large"
RERANKER_MAX_LENGTH = 1024
# 是否启用reranker模型（使用在线API时建议关闭本地reranker）
USE_RERANKER = False

# 知识库匹配向量数量
VECTOR_SEARCH_TOP_K = 5
# 知识库匹配的距离阈值，一般取值范围在0-1之间，SCORE越小，距离越小从而相关度越高。
SCORE_THRESHOLD = 1.0
# 如果使用ReRank模型
RERANKER_TOP_K = 3

# 搜索引擎匹配结题数量
SEARCH_ENGINE_TOP_K = 3

MODEL_PATH = {
    # 本地模型路径（当前已切换为在线API，此处留空）
    "local_model": {},

    # Embedding 模型（当前已切换为在线API，此处留空）
    "embed_model": {},

    "reranker": {}
}

ONLINE_LLM_MODEL = {
    # 阿里云 DashScope 在线API（兼容OpenAI接口）
    "dashscope-api": {
        "api_key": os.getenv("DASHSCOPE_API_KEY", ""),
        "api_base_url": os.getenv("DASHSCOPE_API_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        "model_name": os.getenv("DASHSCOPE_LLM_MODEL", "qwen-max"),
        "provider": "DashScopeWorker",
    },
}

SUPPORT_AGENT_MODEL = [
    "dashscope-api",  # worker 别名
    os.getenv("DASHSCOPE_LLM_MODEL", "qwen-plus"),  # 真实模型名
]

# 选用的 Embedding 名称（使用DashScope在线Embedding）
EMBEDDING_MODEL = os.getenv("DASHSCOPE_EMBEDDING_MODEL", "text-embedding-v3")

# Embedding 模型运行设备。使用在线API时此项无效。
EMBEDDING_DEVICE = "auto"

# 搜索引擎匹配结题数量
SEARCH_ENGINE_TOP_K = 3

# 原始网页搜索结果筛选后保留的有效数量
SEARCH_RERANK_TOP_K = 3

# 历史对话窗口长度
HISTORY_LEN = 5

URL = "https://google.serper.dev/search"
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
