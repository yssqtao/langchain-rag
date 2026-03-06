from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from server.db.base import AsyncSessionLocal
from functools import wraps

# TODO 异步上下文管理器的理解
@asynccontextmanager
async def async_session_scope():
    session = AsyncSessionLocal()   # 1. 创建数据库会话
    try:
        yield session               # 2. 返回会话供使用
        await session.commit()      # 3. 成功时提交事务
    except Exception as e:
        await session.rollback()    # 4. 异常时回滚事务
        raise e                     # 5. 重新抛出异常
    finally:
        await session.close()       # 6. 确保会话关闭

# 等价于以下的传统类实现
# class AsyncSessionScope:
#     def __init__(self):
#         self.session = None
    
#     async def __aenter__(self):
#         """进入异步上下文管理器时调用"""
#         self.session = AsyncSessionLocal()
#         return self.session
    
#     async def __aexit__(self, exc_type, exc_val, exc_tb):
#         """退出异步上下文管理器时调用"""
#         try:
#             if exc_type is None:
#                 # 没有异常发生，提交事务
#                 await self.session.commit()
#             else:
#                 # 有异常发生，回滚事务
#                 await self.session.rollback()
#                 # 返回 False 表示不抑制异常，让异常继续传播
#                 return False
#         finally:
#             # 无论如何都要关闭会话
#             await self.session.close()

def with_async_session(f):
    @wraps(f)                                            # 保持原函数元数据
    async def wrapper(*args, **kwargs):
        async with async_session_scope() as session:     # 获取会话
            # 将session作为第一个参数传入原函数
            return await f(session, *args, **kwargs)
    return wrapper

async def get_async_db():
    async with AsyncSessionLocal() as db:
        yield db



