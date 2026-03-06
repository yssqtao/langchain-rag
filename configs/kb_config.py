import os
from dotenv import load_dotenv
load_dotenv()

# 更新以下字段为你本地数据库的实际用户名、密码和数据库名
username = os.getenv('DB_USERNAME', 'root')
hostname = os.getenv('DB_HOST', '127.0.0.1')
database_name = os.getenv('DB_NAME', 'fufanapi')
password = os.getenv('DB_PASSWORD', '')

SQLALCHEMY_DATABASE_URI = f"mysql+asyncmy://{username}:{password}@{hostname}/{database_name}?charset=utf8mb4"

# 默认使用的知识库
DEFAULT_KNOWLEDGE_BASE = ""

DEFAULT_VS_TYPE = "faiss"

# 知识库匹配向量数量
VECTOR_SEARCH_TOP_K = 3

SCORE_THRESHOLD = 1.0
MAX_TOKENS = 2048
# 缓存向量库数量（针对FAISS）
CACHED_VS_NUM = 1

# 缓存临时向量库数量（针对FAISS），用于文件对话
CACHED_MEMO_VS_NUM = 10

# 知识库中单段文本长度(不适用MarkdownHeaderTextSplitter)
CHUNK_SIZE = 250

# 知识库中相邻文本重合长度(不适用MarkdownHeaderTextSplitter)
OVERLAP_SIZE = 50

# 知识库匹配向量数量
VECTOR_SEARCH_TOP_K = 3

# 知识库匹配的距离阈值，一般取值范围在0-1之间，SCORE越小，距离越小从而相关度越高。
# 但有用户报告遇到过匹配分值超过1的情况，为了兼容性默认设为1，在WEBUI中调整范围为0-2
SCORE_THRESHOLD = 1.0

# 是否开启中文标题加强，以及标题增强的相关配置
# 通过增加标题判断，判断哪些文本为标题，并在metadata中进行标记；
# 然后将文本与往上一级的标题进行拼合，实现文本信息的增强。
ZH_TITLE_ENHANCE = False

# 知识库默认存储路径
KB_ROOT_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "knowledge_base")
if not os.path.exists(KB_ROOT_PATH):
    os.mkdir(KB_ROOT_PATH)

# 可选向量库类型及对应配置
kbs_config = {
    "faiss": {
    },
    "milvus": {
        "host": os.getenv('MILVUS_HOST', '127.0.0.1'),
        "port": os.getenv('MILVUS_PORT', '19530'),
        "user": os.getenv('MILVUS_USER', ''),
        "password": os.getenv('MILVUS_PASSWORD', ''),
        "secure": os.getenv('MILVUS_SECURE', 'False').lower() == 'true',
    },
    "zilliz": {
        "host": os.getenv('ZILLIZ_HOST', ''),
        "port": os.getenv('ZILLIZ_PORT', '19530'),
        "user": os.getenv('ZILLIZ_USER', ''),
        "password": os.getenv('ZILLIZ_PASSWORD', ''),
        "secure": os.getenv('ZILLIZ_SECURE', 'True').lower() == 'true',
    },
    "pg": {
        "connection_uri": os.getenv('PG_CONNECTION_URI', 'postgresql://postgres:postgres@127.0.0.1:5432/langchain_chatchat'),
    },

    "es": {
        "host": os.getenv('ES_HOST', '127.0.0.1'),
        "port": os.getenv('ES_PORT', '9200'),
        "index_name": os.getenv('ES_INDEX_NAME', 'test_index'),
        "user": os.getenv('ES_USER', ''),
        "password": os.getenv('ES_PASSWORD', '')
    },
    "milvus_kwargs": {
        "search_params": {"metric_type": "L2"},  # 在此处增加search_params
        "index_params": {"metric_type": "L2", "index_type": "HNSW"}  # 在此处增加index_params
    },
    "chromadb": {}
}

# TextSplitter配置项，如果你不明白其中的含义，就不要修改。
text_splitter_dict = {
    "ChineseRecursiveTextSplitter": {
        "source": "huggingface",  # 选择tiktoken则使用openai的方法
        "tokenizer_name_or_path": "",
    },
    "SpacyTextSplitter": {
        "source": "huggingface",
        "tokenizer_name_or_path": "gpt2",
    },
    "RecursiveCharacterTextSplitter": {
        "source": "tiktoken",
        "tokenizer_name_or_path": "cl100k_base",
    },
    "MarkdownHeaderTextSplitter": {
        "headers_to_split_on":
            [
                ("#", "head1"),
                ("##", "head2"),
                ("###", "head3"),
                ("####", "head4"),
            ]
    },
}

# TEXT_SPLITTER 名称
TEXT_SPLITTER_NAME = "ChineseRecursiveTextSplitter"

# Embedding模型定制词语的词表文件
EMBEDDING_KEYWORD_FILE = "embedding_keywords.txt"

# 每个知识库的初始化介绍，用于在初始化知识库时显示和Agent调用，没写则没有介绍，不会被Agent调用。
KB_INFO = {
    "知识库名称": "知识库介绍",
    "samples": "关于本项目issue的解答",
}
