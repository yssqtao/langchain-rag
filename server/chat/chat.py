#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
from fastapi import Body, HTTPException
from typing import List, Union, Optional
from sse_starlette import EventSourceResponse  # 实现流式响应的关键
from configs.model_config import LLM_MODELS, TEMPERATURE, MAX_TOKENS, STREAM
from server.utils import wrap_done, get_ChatOpenAI
from server.chat.utils import History
from typing import AsyncIterable
import json
from langchain_classic.callbacks import AsyncIteratorCallbackHandler # 实现流式输出
from server.utils import get_prompt_template
from langchain_core.prompts import ChatPromptTemplate # 构建调用链路
from langchain_classic.chains import LLMChain
import uuid
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from server.db.session import get_async_db
from server.db.repository.message_repository import add_message_to_db
from server.memory.conversation_db_buffer_memory import ConversationBufferDBMemory
from server.callback_handler.conversation_callback_handler import ConversationCallbackHandler
from langchain_core.prompts import PromptTemplate

"""
1.接收用户输入 (query) 和会话信息 (conversation_id)。
2.将用户的提问存入数据库。
3.如果这是一个已有的会话，就从数据库中加载历史记录。
4.构建一个 LangChain 的 LLMChain，将大语言模型 (LLM)、提示词 (Prompt) 和历史记录 (Memory) 链接在一起。
5.异步地调用这个 Chain 来获取模型的回答。
6.使用服务器发送事件 (Server-Sent Events, SSE) 技术，将模型的回答以流式 (Streaming) 的方式逐字或逐词地发送回前端。
7.在模型回答完毕后，将完整的回答也存入数据库。
"""

async def chat(query: str = Body(..., description="用户输入", examples=["你好"]), 
               conversation_id: str = Body("", description="对话框ID"),
               model_name: str = Body("qwen-plus", description="LLM 模型名称。"),
               prompt_name: str = Body("general_chat",
                                       description="使用的prompt模板名称(在configs/prompt_config.py中配置)")
               ):
    """
    :param query: 在对话框输入的问题，... 表示必须传入的参数
    :param user_id: 用户的id（经过登录校验的）
    :param conversation_id: 对话框的id
    :param model_name: 使用的大模型的名称
    :return:
    """

    #  官方Docs：https://github.com/sysid/sse-starlette
    #  Server-Sent Events (SSE) 相关联。SSE 是一种服务器推技术，允许服务器通过HTTP连接向浏览器或其他客户端推送信息。
    #  与WebSocket相比，SSE专门设计用于一对多的通信，其中服务器向多个客户端发送更新。

    """
    chat函数本身不会执行耗时的LLM调用,而是返回这个异步生成器函数，生成器对象
    EventSourceResponse 负责调用生成器，并把每一次 yield 出来的数据发送给客户端。
    """
    async def chat_iterator() -> AsyncIterable[str]:  # 返回一个异步生成器或迭代器，使用async for
        
        """
        AsyncIteratorCallbackHandler: 目的是流式响应
        LangChain 组件, 把它传给 LLM 后，LLM 在生成每一个 token (词或字) 时，
        都会通知 callback，在后面通过 callback.aiter() 异步地迭代获取这些 token。
        其中的核心方法on_llm_new_token，在LLM逐字回答时，会被触发 
        """
        callback = AsyncIteratorCallbackHandler()
        callbacks = [callback]
        memory = None
        
        """
        构造一个新的Message_ID记录
        在调用LLM前，先将本次的提问写入数据库，并与conversation_id关联
        """
        message_id = await add_message_to_db(query=query,
                                             conversation_id=conversation_id,
                                             prompt_name=prompt_name
                                             )

        normalized_conversation_id = (conversation_id or "").strip() or None
        
        """
        自定义的回调处理器，在 LLM 完全生成完所有 token 后
        调用内部的on_llm_end方法，将AI的回答保存到数据库
        用于AI回答时参考历史上下文
        """
        if normalized_conversation_id:
            conversation_callback = ConversationCallbackHandler(query=query,
                                                                conversation_id=normalized_conversation_id,
                                                                message_id=message_id,
                                                                chat_type=prompt_name,
                                                                )
            callbacks.append(conversation_callback)

        """
        将包含流式输出能力和上下文能力的 callbacks 传给大模型
        """
        model = get_ChatOpenAI(
            model_name=model_name,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            callbacks=callbacks,
        )

        if normalized_conversation_id:
            # 使用memory 时必须 prompt 必须含有memory.memory_key 对应的变量
            prompt = get_prompt_template(prompt_name, "chat_with_history")
            chat_prompt = PromptTemplate.from_template(prompt)
            # 根据conversation_id 获取message 列表进而拼凑 memory
            memory = ConversationBufferDBMemory(conversation_id=normalized_conversation_id,
                                                llm=model,
                                                chat_type=prompt_name,
                                                message_limit=6)
        else:
            # 新会话（未创建conversation_id）时使用无历史模板
            chat_prompt = PromptTemplate.from_template("{input}")

        chain = LLMChain(prompt=chat_prompt, llm=model, memory=memory)

        # Begin a task that runs in the background.
        """
        创建task对象（协程任务），代码继续往下执行，实现模型生成和流式输出同时进行
        如果 response = await chain.acall({"context": context, "question": query}) 
        程序会阻塞在这里，直到模型输出完毕
        """
        task = asyncio.create_task(wrap_done(
            chain.acall({"input": query}),
            callback.done),
        )

        if STREAM:
            async for token in callback.aiter():
                # Use server-sent-events to stream the response
                yield json.dumps(
                    {"text": token, "message_id": message_id},
                    ensure_ascii=False)
        else:
            # 聚合所有 token 再 yield 一次
            answer = ""
            async for token in callback.aiter():
                answer += token
            yield json.dumps(
                {"text": answer, "message_id": message_id},
                ensure_ascii=False)

        await task

    """
    最外层的 chat 函数返回响应对象，该对象是一个能持续产生数据的异步生成器
    FastAPI 接管后，会开始执行 chat_iterator() 生成器，负责底层的流式通信
    """
    return EventSourceResponse(chat_iterator())
