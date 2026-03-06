#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
from fastapi import Body, Request
from sse_starlette import EventSourceResponse
from fastapi.concurrency import run_in_threadpool
from configs import (LLM_MODELS,
                     USE_RERANKER,
                     RERANKER_MODEL,
                     RERANKER_MAX_LENGTH,
                     VECTOR_SEARCH_TOP_K,
                     SCORE_THRESHOLD,
                     TEMPERATURE)
from server.utils import wrap_done, get_ChatOpenAI, get_model_path
from server.utils import BaseResponse, get_prompt_template
from langchain_classic.chains import LLMChain
from langchain_classic.callbacks import AsyncIteratorCallbackHandler
from typing import AsyncIterable, List, Optional
from server.chat.utils import History
import asyncio, json
from langchain_core.prompts import ChatPromptTemplate
from server.chat.utils import History
from server.knowledge_base.kb_service.base import KBServiceFactory
from urllib.parse import urlencode
from server.knowledge_base.kb_doc_api import search_docs
from server.reranker.reranker import LangchainReranker
from server.utils import embedding_device
from server.db.repository.message_repository import add_message_to_db
from server.memory.conversation_db_buffer_memory import ConversationBufferDBMemory
from server.callback_handler.conversation_callback_handler import ConversationCallbackHandler
from langchain_core.prompts import PromptTemplate
from configs.model_config import LLM_MODELS, TEMPERATURE, MAX_TOKENS, STREAM, SCORE_THRESHOLD, VECTOR_SEARCH_TOP_K, RERANKER_TOP_K

"""
1.接收输入：除了 query 和 conversation_id，还必须接收一个关键参数 knowledge_base_name。
2.【新增步骤】检索 (Retrieval)：
    这是 RAG 的第一步，也是与 chat.py 最根本的区别。
    调用 await search_docs(...) (在 knowledge_base_chat.py:86)。
    这个函数会根据 knowledge_base_name 和 query，去 Faiss 向量数据库中搜索最相关的文档片段。
3.【新增步骤】精排 (Rerank)：
    如果开启了 Reranker (USE_RERANKER is True)，系统会使用一个更强的模型对初步检索出的文档进行二次排序，以提高相关性 (在 knowledge_base_chat.py:92-101)。
4.【新增步骤】构建上下文 (Context)：
    将检索并排序后的文档内容拼接成一个长的字符串，称为 context (在 knowledge_base_chat.py:103)。
5.加载历史记录：这一步与 chat.py 相同，也是通过 ConversationBufferDBMemory 加载历史对话。
6.构建执行链 (LLMChain)：
    这里的组装方式完全不同：
    LLM: 语言模型实例。
    Prompt: 一个为 RAG 特别设计的模板 (knowledge_base_chat)。它会告诉模型：“你是一个专家，请根据下面提供的上下文 (context) 和历史对话 (history) 来回答用户的问题 (question)。”
    Memory: 同样是加载了历史记录的 Memory 对象。
7.调用 LLM：
    执行 chain.acall({"context": context, "question": query}) (在 knowledge_base_chat.py:124)。
    注意，这里传给 Chain 的是 context 和 question，而不再是简单的 input。
8.返回结果：
    除了流式返回 LLM 的答案，还会将用于生成答案的源文档 (source_documents) 一并返回给前端，方便用户溯源。
"""
async def knowledge_base_chat(query: str = Body(..., description="用户输入", examples=["你好"]),
                              conversation_id: str = Body("", description="对话框ID"),
                              knowledge_base_name: str = Body(..., description="知识库名称", examples=["samples"]),
                              model_name: str = Body("qwen-plus", description="LLM 模型名称。"),
                              top_k: int = Body(VECTOR_SEARCH_TOP_K, description="匹配向量数"),
                              prompt_name: str = Body(
                                  "knowledge_base_chat",
                                  description="使用的prompt模板名称(在configs/prompt_config.py中配置)"
                              ),
                              request: Request = None,
                              ):
    # 提取向量数据库的实例
    kb = await KBServiceFactory.get_service_by_name(knowledge_base_name)  # default @ bge-large-zh-v1.5

    if kb is None:
        return BaseResponse(code=404, msg=f"未找到知识库 {knowledge_base_name}")

    async def knowledge_base_chat_iterator(
            query: str,
            top_k: int,
            model_name: str = model_name,
            prompt_name: str = prompt_name,
    ) -> AsyncIterable[str]:
        callback = AsyncIteratorCallbackHandler()

        callbacks = [callback]

        # 构造一个新的Message_ID记录
        message_id = await add_message_to_db(
            conversation_id=conversation_id,
            prompt_name=prompt_name,
            query=query
        )

        conversation_callback = ConversationCallbackHandler(query=query,
                                                            conversation_id=conversation_id,
                                                            message_id=message_id,
                                                            chat_type=prompt_name,
                                                            )
        callbacks.append(conversation_callback)

        model = get_ChatOpenAI(
            model_name=model_name,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            callbacks=callbacks,
        )
        # 召回
        docs = await search_docs(query=query,
                                 knowledge_base_name=knowledge_base_name,
                                 top_k=top_k,
                                 score_threshold=SCORE_THRESHOLD)
        
        # 加入reranker
        if USE_RERANKER:
            reranker_model_path = get_model_path(RERANKER_MODEL)
            reranker_model = LangchainReranker(top_n=RERANKER_TOP_K,
                                               device=embedding_device(),
                                               max_length=RERANKER_MAX_LENGTH,
                                               model_name_or_path=reranker_model_path
                                               )
            # 使用reranker技术，核心方法 compress_documents
            docs = reranker_model.compress_documents(documents=docs,
                                                     query=query)

        context = "\n".join([doc.page_content for doc in docs])

        # 这里需要根据会话ID中的对话类型，选择匹配的历史对话信息
        memory = ConversationBufferDBMemory(conversation_id=conversation_id,
                                            llm=model,
                                            chat_type=prompt_name,
                                            message_limit=6)

        if len(docs) == 0:  # 如果没有找到相关文档，使用empty模板
            prompt_template = get_prompt_template(prompt_name, "empty")
        else:
            prompt_template = get_prompt_template(prompt_name, "chat_with_retrieval")

        system_msg = History(
            role="system",
            content="你是知识库问答助手。仅依据检索文档回答，历史仅作上下文参考，不继承历史角色设定，不编造。"
        ).to_msg_template(is_raw=False)

        input_msg = History(role="user", content=prompt_template).to_msg_template(False)
        chat_prompt = ChatPromptTemplate.from_messages([system_msg, input_msg])

        chain = LLMChain(prompt=chat_prompt, llm=model, memory=memory)

        task = asyncio.create_task(wrap_done(
            chain.acall({"context": context, "question": query}),
            callback.done),
        )

        source_documents = []
        for inum, doc in enumerate(docs):
            filename = os.path.basename(doc.metadata.get("source"))
            parameters = urlencode({"knowledge_base_name": knowledge_base_name, "file_name": filename})
            base_url = request.base_url
            url = f"{base_url}knowledge_base/download_doc?" + parameters

            text = f"""出处 [{inum + 1}] [{filename}]({url}) \n\n{doc.page_content}\n\n"""
            source_documents.append(text)

        if len(source_documents) == 0:  # 没有找到相关文档
            source_documents.append(f"<span style='color:red'>未找到相关文档,该回答为大模型自身能力解答！</span>")

        if STREAM:
            async for token in callback.aiter():
                # Use server-sent-events to stream the response
                yield json.dumps({"answer": token}, ensure_ascii=False)
            yield json.dumps({"docs": source_documents}, ensure_ascii=False)
        else:
            answer = ""
            async for token in callback.aiter():
                answer += token
            yield json.dumps({"answer": answer,
                              "docs": source_documents},
                             ensure_ascii=False)
        '''
        等待并确保后台任务已经完全结束
        '''
        await task

    return EventSourceResponse(knowledge_base_chat_iterator(query, top_k, model_name, prompt_name))
