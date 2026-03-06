from server.db.session import with_async_session, async_session_scope
from typing import Dict, List
import uuid
from fastapi import HTTPException
from server.db.models.message_model import MessageModel
from server.db.models.conversation_model import ConversationModel
from server.db.models.user_model import UserModel

from sqlalchemy.future import select


@with_async_session
async def add_message_to_db(session,
                            query: str,
                            conversation_id: str,
                            prompt_name: str,
                            response="",
                            metadata: Dict = None,
                            message_id=None,
                            ):
    """
    新增聊天记录
    """

    normalized_conversation_id = (conversation_id or "").strip() or None

    # 获取会话ID（conversation_id 为空时不查询）
    conversation = await session.get(ConversationModel, normalized_conversation_id) if normalized_conversation_id else None

    # conversation_id 传了但数据库不存在，明确报错
    if normalized_conversation_id and conversation is None:
        raise HTTPException(status_code=400, detail="Conversation not found, please create a conversation first")

    # 更新会话名称（仅会话存在时）
    if conversation and conversation.name in ["新对话", "new_chat"]:
        conversation.name = query
        # 仅在发生更新时提交
        await session.commit()

    # 要判断是否存在会话的ID
    if not message_id:
        message_id = str(uuid.uuid4())

    # 无会话ID时，不落库（message 表有外键约束）
    if not normalized_conversation_id:
        return message_id

    # 创建MessageModel实例
    m = MessageModel(id=message_id,
                     conversation_id=normalized_conversation_id,
                     chat_type=prompt_name,
                     query=query,
                     response=response,
                     meta_data=metadata
                     )

    # 添加到session，注意这里不用await
    session.add(m)

    # 异步提交
    await session.commit()
    return m.id


@with_async_session
async def filter_message(session, conversation_id: str, chat_type: str, limit: int = 10):
    """
    Asynchronously filter messages by conversation_id with a limit on the number of records
    """
    result = await session.execute(
        select(MessageModel)
        .filter_by(conversation_id=conversation_id, chat_type=chat_type)
        .filter(MessageModel.response != '')
        .order_by(MessageModel.create_time.desc())
        .limit(limit)
    )

    return result.scalars().all()


@with_async_session
async def get_message_by_id(session, message_id) -> MessageModel:
    """
    Asynchronously query a chat record by ID
    """
    result = await session.execute(select(MessageModel).filter_by(id=message_id))
    return result.scalars().first()


@with_async_session
async def update_message(session, message_id, response: str = None, metadata: Dict = None):
    result = await session.execute(select(MessageModel).filter_by(id=message_id))
    m = result.scalars().first()

    if m is not None:
        if response is not None:
            m.response = response
        if isinstance(metadata, dict):
            m.meta_data = metadata
        session.add(m)
        # 确保 commit 是异步的
        await session.commit()
        return m.id
    else:
        # 使用适当的异常处理
        raise HTTPException(status_code=404, detail="Message not no found")


# 主测试函数
async def main():
    # 测试是否可以查询
    test_conversation_id = 'edcrfv33'
    # 调用 filter_message 函数并打印结果
    messages = await filter_message(test_conversation_id, limit=4)
    messages = list(reversed(messages))

    message = await get_message_by_id(message_id="041c8958055a4a62827cb39a789e3603")
    print(messages)

    updated_id = await update_message(message_id="041c8958055a4a62827cb39a789e3603", response="这是最新曾德")
    print(updated_id)


# 这里检查是否是直接运行这个脚本
if __name__ == '__main__':
    import asyncio

    # 运行主测试函数
    asyncio.run(main())
