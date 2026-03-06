from typing import List, Dict

from sqlalchemy import delete, func
from sqlalchemy.future import select

from server.db.models.knowledge_base_model import KnowledgeBaseModel
from server.db.models.knowledge_file_model import KnowledgeFileModel, FileDocModel
from server.db.session import with_async_session
from server.knowledge_base.utils import KnowledgeFile


async def _list_docs_from_db(session,
                             kb_name: str,
                             file_name: str = None,
                             metadata: Dict = None) -> List[Dict]:
    metadata = metadata or {}
    stmt = select(FileDocModel).where(FileDocModel.kb_name.ilike(kb_name))
    if file_name:
        stmt = stmt.where(FileDocModel.file_name.ilike(file_name))
    for k, v in metadata.items():
        stmt = stmt.where(FileDocModel.meta_data[k].as_string() == str(v))

    result = await session.execute(stmt)
    docs = result.scalars().all()
    return [{"id": x.doc_id, "metadata": x.meta_data or {}} for x in docs]


async def _delete_docs_from_db(session,
                               kb_name: str,
                               file_name: str = None) -> List[Dict]:
    docs = await _list_docs_from_db(session, kb_name=kb_name, file_name=file_name)
    stmt = delete(FileDocModel).where(FileDocModel.kb_name.ilike(kb_name))
    if file_name:
        stmt = stmt.where(FileDocModel.file_name.ilike(file_name))
    await session.execute(stmt)
    return docs


async def _add_docs_to_db(session,
                          kb_name: str,
                          file_name: str,
                          doc_infos: List[Dict]) -> bool:
    if not doc_infos:
        return True

    for doc_info in doc_infos:
        if not doc_info or "id" not in doc_info:
            continue
        obj = FileDocModel(
            kb_name=kb_name,
            file_name=file_name,
            doc_id=doc_info["id"],
            meta_data=doc_info.get("metadata", {}),
        )
        session.add(obj)
    return True


@with_async_session
async def list_file_num_docs_id_by_kb_name_and_file_name(session,
                                                          kb_name: str,
                                                          file_name: str) -> List[str]:
    '''
    列出某知识库某文件对应的所有Document的id。
    返回形式：[str, ...]
    '''
    stmt = select(FileDocModel.doc_id).where(
        FileDocModel.kb_name == kb_name,
        FileDocModel.file_name == file_name,
    )
    result = await session.execute(stmt)
    doc_ids = result.scalars().all()

    data = []
    for _id in doc_ids:
        if _id is None:
            continue
        data.append(str(_id))
    return data


@with_async_session
async def list_docs_from_db(session,
                            kb_name: str,
                            file_name: str = None,
                            metadata: Dict = None) -> List[Dict]:
    '''
    列出某知识库某文件对应的所有Document。
    返回形式：[{"id": str, "metadata": dict}, ...]
    '''
    return await _list_docs_from_db(session, kb_name=kb_name, file_name=file_name, metadata=metadata)


@with_async_session
async def delete_docs_from_db(session,
                              kb_name: str,
                              file_name: str = None) -> List[Dict]:
    '''
    删除某知识库某文件对应的所有Document，并返回被删除的Document。
    返回形式：[{"id": str, "metadata": dict}, ...]
    '''
    return await _delete_docs_from_db(session, kb_name=kb_name, file_name=file_name)


@with_async_session
async def add_docs_to_db(session,
                         kb_name: str,
                         file_name: str,
                         doc_infos: List[Dict]):
    '''
    将某知识库某文件对应的所有Document信息添加到数据库。
    doc_infos形式：[{"id": str, "metadata": dict}, ...]
    '''
    return await _add_docs_to_db(session, kb_name=kb_name, file_name=file_name, doc_infos=doc_infos)


@with_async_session
async def count_files_from_db(session, kb_name: str) -> int:
    stmt = select(func.count()).select_from(KnowledgeFileModel).where(
        KnowledgeFileModel.kb_name.ilike(kb_name)
    )
    result = await session.execute(stmt)
    return result.scalar_one() or 0


@with_async_session
async def list_files_from_db(session, kb_name: str):
    stmt = select(KnowledgeFileModel.file_name).where(
        KnowledgeFileModel.kb_name.ilike(kb_name)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


@with_async_session
async def add_file_to_db(session,
                         kb_file: KnowledgeFile,
                         docs_count: int = 0,
                         custom_docs: bool = False,
                         doc_infos: List[Dict] = None):
    '''
    将文件添加到数据库中。如果文件已经存在，则更新文件信息和版本号。
    '''
    doc_infos = doc_infos or []

    kb_stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.kb_name == kb_file.kb_name)
    kb_result = await session.execute(kb_stmt)
    kb = kb_result.scalars().first()
    if not kb:
        return False

    file_stmt = select(KnowledgeFileModel).where(
        KnowledgeFileModel.kb_name.ilike(kb_file.kb_name),
        KnowledgeFileModel.file_name.ilike(kb_file.filename),
    )
    file_result = await session.execute(file_stmt)
    existing_file = file_result.scalars().first()

    mtime = kb_file.get_mtime()
    size = kb_file.get_size()

    if existing_file:
        existing_file.file_mtime = mtime
        existing_file.file_size = size
        existing_file.docs_count = docs_count
        existing_file.custom_docs = custom_docs
        existing_file.file_version += 1
    else:
        new_file = KnowledgeFileModel(
            file_name=kb_file.filename,
            file_ext=kb_file.ext,
            kb_name=kb_file.kb_name,
            document_loader_name=kb_file.document_loader_name,
            text_splitter_name=kb_file.text_splitter_name or "SpacyTextSplitter",
            file_mtime=mtime,
            file_size=size,
            docs_count=docs_count,
            custom_docs=custom_docs,
        )
        session.add(new_file)
        kb.file_count = (kb.file_count or 0) + 1

    await _delete_docs_from_db(session, kb_name=kb_file.kb_name, file_name=kb_file.filename)
    await _add_docs_to_db(session, kb_name=kb_file.kb_name, file_name=kb_file.filename, doc_infos=doc_infos)
    return True


@with_async_session
async def delete_file_from_db(session, kb_file: KnowledgeFile):
    stmt = select(KnowledgeFileModel).where(
        KnowledgeFileModel.file_name.ilike(kb_file.filename),
        KnowledgeFileModel.kb_name.ilike(kb_file.kb_name),
    )
    result = await session.execute(stmt)
    existing_file = result.scalars().first()

    if not existing_file:
        return True

    await session.delete(existing_file)
    await _delete_docs_from_db(session, kb_name=kb_file.kb_name, file_name=kb_file.filename)

    kb_stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.kb_name.ilike(kb_file.kb_name))
    kb_result = await session.execute(kb_stmt)
    kb = kb_result.scalars().first()
    if kb and (kb.file_count or 0) > 0:
        kb.file_count -= 1

    return True


@with_async_session
async def delete_files_from_db(session, knowledge_base_name: str):
    await session.execute(
        delete(KnowledgeFileModel).where(KnowledgeFileModel.kb_name.ilike(knowledge_base_name))
    )
    await session.execute(
        delete(FileDocModel).where(FileDocModel.kb_name.ilike(knowledge_base_name))
    )

    kb_stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.kb_name.ilike(knowledge_base_name))
    kb_result = await session.execute(kb_stmt)
    kb = kb_result.scalars().first()
    if kb:
        kb.file_count = 0

    return True


@with_async_session
async def file_exists_in_db(session, kb_file: KnowledgeFile):
    stmt = select(KnowledgeFileModel.id).where(
        KnowledgeFileModel.file_name.ilike(kb_file.filename),
        KnowledgeFileModel.kb_name.ilike(kb_file.kb_name),
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none() is not None


@with_async_session
async def get_file_detail(session, kb_name: str, filename: str) -> dict:
    stmt = select(KnowledgeFileModel).where(
        KnowledgeFileModel.file_name.ilike(filename),
        KnowledgeFileModel.kb_name.ilike(kb_name),
    )
    result = await session.execute(stmt)
    file = result.scalars().first()

    if not file:
        return {}

    return {
        "kb_name": file.kb_name,
        "file_name": file.file_name,
        "file_ext": file.file_ext,
        "file_version": file.file_version,
        "document_loader": file.document_loader_name,
        "text_splitter": file.text_splitter_name,
        "create_time": file.create_time,
        "file_mtime": file.file_mtime,
        "file_size": file.file_size,
        "custom_docs": file.custom_docs,
        "docs_count": file.docs_count,
    }
