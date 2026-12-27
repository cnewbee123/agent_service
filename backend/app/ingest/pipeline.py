from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import jieba
from sqlalchemy import select

from app.core.config import ROOT
from app.core.db import SessionLocal
from app.ingest.split import split_markdown
from app.modules.models import Chunk, Document
from app.retrieval.store import rebuild_index

CORPUS = ROOT / "data" / "corpus"


async def ingest_manifest() -> dict:
    manifest = CORPUS / "manifest.csv"
    created = 0
    skipped = 0
    async with SessionLocal() as session:
        with manifest.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                existing = await session.scalar(
                    select(Document).where(Document.content_hash == row["content_hash"])
                )
                if existing:
                    skipped += 1
                    continue
                text = (CORPUS / row["file"]).read_text(encoding="utf-8")
                document = Document(
                    title=row["title"],
                    doc_type=row["doc_type"],
                    issuer=row["issuer"],
                    version_label=row["version_label"],
                    status=row["status"],
                    effective_from=date.fromisoformat(row["effective_from"]),
                    source_url=row["source_url"],
                    content_hash=row["content_hash"],
                    file_name=row["file"],
                )
                session.add(document)
                await session.flush()
                for piece in split_markdown(text):
                    session.add(
                        Chunk(
                            doc_id=document.id,
                            seq=piece.seq,
                            clause_no=piece.clause_no,
                            clause_path=piece.clause_path,
                            text=piece.text,
                            tokens=" ".join(jieba.lcut(piece.text)),
                            status=document.status,
                            effective_from=document.effective_from,
                        )
                    )
                created += 1
        await session.commit()
    await rebuild_index()
    return {"documents": created + skipped, "created": created, "skipped": skipped}
