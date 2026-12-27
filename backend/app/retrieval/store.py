from sqlalchemy import select

from app.core.db import SessionLocal
from app.modules.models import Chunk, Document
from app.retrieval.lexical import LexicalIndex

INDEX = LexicalIndex()


async def rebuild_index() -> None:
    INDEX._rows.clear()
    INDEX._retriever = None
    async with SessionLocal() as session:
        rows = (
            await session.execute(
                select(Chunk, Document).join(Document, Chunk.doc_id == Document.id)
            )
        ).all()
    for chunk, document in rows:
        INDEX.add(
            chunk_id=str(chunk.id),
            text=chunk.text,
            status=document.status,
            clause_no=chunk.clause_no,
            doc_id=str(document.id),
            title=document.title,
            version_label=document.version_label,
            effective_from=document.effective_from.isoformat(),
            source_url=document.source_url,
        )


def search_active(query: str, top_k: int = 8):
    return INDEX.search(query, top_k=top_k)
