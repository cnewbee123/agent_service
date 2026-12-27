from __future__ import annotations

from dataclasses import dataclass

import bm25s
import jieba


@dataclass
class LexicalHit:
    chunk_id: str
    text: str
    status: str
    clause_no: str
    score: float
    retrieval_mode: str = "lexical_only"
    doc_id: str = ""
    title: str = ""
    version_label: str = ""
    effective_from: str = ""
    source_url: str = ""


class LexicalIndex:
    def __init__(self) -> None:
        self._rows: list[LexicalHit] = []
        self._retriever: bm25s.BM25 | None = None
        self._corpus_tokens: list[list[str]] = []

    def add(
        self,
        *,
        chunk_id: str,
        text: str,
        status: str,
        clause_no: str,
        doc_id: str = "",
        title: str = "",
        version_label: str = "",
        effective_from: str = "",
        source_url: str = "",
    ) -> None:
        self._rows.append(
            LexicalHit(
                chunk_id=chunk_id,
                text=text,
                status=status,
                clause_no=clause_no,
                score=0.0,
                doc_id=doc_id,
                title=title,
                version_label=version_label,
                effective_from=effective_from,
                source_url=source_url,
            )
        )
        self._retriever = None

    def _ensure_index(self) -> None:
        if self._retriever is not None:
            return
        self._corpus_tokens = [jieba.lcut(row.text) for row in self._rows]
        retriever = bm25s.BM25()
        retriever.index(self._corpus_tokens)
        self._retriever = retriever

    def search(self, query: str, top_k: int = 8) -> list[LexicalHit]:
        if not self._rows:
            return []
        self._ensure_index()
        query_tokens = jieba.lcut(query)
        k = min(len(self._rows), max(top_k * 3, top_k))
        results, scores = self._retriever.retrieve([query_tokens], k=k)
        hits: list[LexicalHit] = []
        for idx, score in zip(results[0], scores[0], strict=False):
            row = self._rows[int(idx)]
            if row.status != "active":
                continue
            hits.append(
                LexicalHit(
                    chunk_id=row.chunk_id,
                    text=row.text,
                    status=row.status,
                    clause_no=row.clause_no,
                    score=float(score),
                    doc_id=row.doc_id,
                    title=row.title,
                    version_label=row.version_label,
                    effective_from=row.effective_from,
                    source_url=row.source_url,
                )
            )
            if len(hits) >= top_k:
                break
        return hits
