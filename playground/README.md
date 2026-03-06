# Playground 测试文件说明

## ⚠️ 重要提示

`playground/` 目录包含的是 **ChatGLM3 本地模型的测试和示例代码**，这些代码仅供参考学习，**不是项目的核心功能**。

## 📂 目录结构

```
playground/
└── test_model/
    └── ChatGLM3/
        ├── basic_demo/          # 基础对话示例
        ├── openai_api_demo/     # OpenAI API 格式示例
        ├── composite_demo/      # 复合功能示例
        ├── langchain_demo/      # LangChain 集成示例
        ├── tools_using_demo/    # 工具调用示例
        └── Intel_device_demo/   # Intel 设备优化示例
```

## 🎯 主项目已迁移至 DashScope API

**当前项目核心**已从本地 ChatGLM3 模型迁移至**阿里云 DashScope 在线 API**，因此：

- ✅ **主项目运行**：无需下载和配置本地模型
- ✅ **向量化功能**：使用 DashScope 在线 Embedding API
- ✅ **对话功能**：使用 Qwen 系列在线模型（qwen-max/plus/turbo）

## 🔧 如何使用 Playground 示例

如果你想运行这些 ChatGLM3 示例代码，需要：

### 1. 下载模型

从 HuggingFace 或 ModelScope 下载 ChatGLM3-6B 模型：

```bash
# 方式1: 从 HuggingFace 自动下载（需要网络）
export MODEL_PATH="THUDM/chatglm3-6b"

# 方式2: 手动下载到本地（推荐国内用户）
# ModelScope: https://modelscope.cn/models/ZhipuAI/chatglm3-6b
# HuggingFace: https://huggingface.co/THUDM/chatglm3-6b
export MODEL_PATH="/path/to/your/chatglm3-6b"
```

### 2. 安装额外依赖

```bash
# 基础依赖（已在 requirements.txt 中）
pip install torch transformers

# 如需使用特定示例，可能需要额外安装：
pip install gradio streamlit  # 用于 web_demo
pip install ipex-llm          # 用于 Intel 优化示例
```

### 3. 配置环境变量

```bash
# Linux/Mac
export MODEL_PATH="/path/to/chatglm3-6b"
export EMBEDDING_PATH="/path/to/bge-large-zh-v1.5"
export API_HOST="127.0.0.1"
export API_PORT="9091"

# Windows PowerShell
$env:MODEL_PATH="D:\Models\ChatGLM3\chatglm3-6b"
$env:API_HOST="127.0.0.1"
```

### 4. 运行示例

```bash
# 基础对话示例
cd playground/test_model/ChatGLM3/basic_demo
python cli_demo.py

# OpenAI API 格式服务
cd playground/test_model/ChatGLM3/openai_api_demo
python api_server.py
```

## 📝 已修改的配置

为了安全和灵活性，我们已将原代码中的硬编码路径改为环境变量：

| 原硬编码值 | 改为环境变量 | 默认值 |
|-----------|-------------|--------|
| `MODEL_PATH = '/home/00_rag/model/...'` | `MODEL_PATH` | `THUDM/chatglm3-6b` |
| `EMBEDDING_PATH = '/home/00_rag/model/...'` | `EMBEDDING_PATH` | - |
| `host='192.168.110.131'` | `API_HOST` | `127.0.0.1` |
| `port=9091` | `API_PORT` | `9091` |
| `model_path = "D:\AI\..."` | `MODEL_PATH` | `THUDM/chatglm3-6b` |

## ⚡ 快速启动（无需本地模型）

如果你只是想使用项目的核心功能（RAG、对话等），**无需理会 playground 目录**：

```bash
# 1. 配置 .env 文件（填入 DashScope API Key）
cp .env.example .env

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动服务（使用在线 API）
python startup.py
```

就这么简单！无需下载任何模型。

## 🗑️ 是否可以删除 Playground？

可以！如果你**不需要本地模型的测试示例**，可以安全删除整个 `playground/` 目录：

```bash
# Windows
rmdir /s /q playground

# Linux/Mac
rm -rf playground
```

删除后不会影响主项目功能。

## 📚 相关文档

- [主项目快速上手](../QUICKSTART.md)
- [DashScope API 迁移指南](../MIGRATION_GUIDE.md)
- [完整改动说明](../CHANGES_SUMMARY.md)

---

**最后更新**: 2026-03-03  
**说明**: 本目录仅供学习参考，主项目已迁移至 DashScope 在线 API
