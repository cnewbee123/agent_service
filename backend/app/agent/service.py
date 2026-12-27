from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select

from app.compliance.guard import append_disclaimer, check_banned_phrases, guard_in, refusal_text
from app.compliance.numbers import check_numbers
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.llm.gateway import generate_cited
from app.modules.models import ChatThread, EventLog, Message, SseEvent
from app.retrieval.store import rebuild_index, search_active


def citation_from_hit(hit) -> dict:
    return {
        "chunk_id": hit.chunk_id,
        "title": hit.title,
        "clause_no": hit.clause_no,
        "quote": hit.text,
        "version_label": hit.version_label,
        "effective_from": hit.effective_from,
        "source_url": hit.source_url,
    }


async def create_thread(user_id: str) -> ChatThread:
    async with SessionLocal() as session:
        thread = ChatThread(user_id=user_id, title="新会话")
        session.add(thread)
        await session.commit()
        await session.refresh(thread)
        return thread


async def _next_seq(session, thread_id) -> int:
    current = await session.scalar(
        select(func.coalesce(func.max(SseEvent.seq), 0)).where(SseEvent.thread_id == thread_id)
    )
    return int(current) + 1


async def _emit(session, thread_id, event_type: str, payload: dict) -> dict:
    seq = await _next_seq(session, thread_id)
    session.add(SseEvent(thread_id=thread_id, seq=seq, event_type=event_type, payload=payload))
    await session.commit()
    return {"event": event_type, "data": payload, "id": str(seq)}


async def replay_if_done(thread_id: uuid.UUID) -> list[dict] | None:
    async with SessionLocal() as session:
        done = await session.scalar(
            select(SseEvent)
            .where(SseEvent.thread_id == thread_id, SseEvent.event_type == "done")
            .order_by(SseEvent.seq.desc())
        )
        if not done:
            return None
        rows = (
            await session.scalars(
                select(SseEvent).where(SseEvent.thread_id == thread_id).order_by(SseEvent.seq)
            )
        ).all()
        return [{"event": row.event_type, "data": row.payload, "id": str(row.seq)} for row in rows]


async def answer_question(thread_id: uuid.UUID, question: str):
    replayed = await replay_if_done(thread_id)
    if replayed:
        for event in replayed:
            yield event
        return

    await rebuild_index()
    trace_id = str(uuid.uuid4())
    async with SessionLocal() as session:
        session.add(Message(thread_id=thread_id, role="user", content=question, citations=[], trace_id=trace_id))
        await session.commit()
        yield await _emit(session, thread_id, "progress", {"stage": "guard_in"})

    decision = guard_in(question)
    if not decision.allowed:
        text = refusal_text(decision.template_key)
        async with SessionLocal() as session:
            session.add(
                EventLog(
                    thread_id=thread_id,
                    event_type="refusal",
                    payload={"reason": decision.reason, "question": question},
                )
            )
            session.add(
                Message(thread_id=thread_id, role="assistant", content=text, citations=[], trace_id=trace_id)
            )
            await session.commit()
            yield await _emit(session, thread_id, "sentence", {"text": text, "citations": []})
            yield await _emit(
                session,
                thread_id,
                "done",
                {"answer": text, "citations": [], "retrieval_mode": "lexical_only"},
            )
        return

    hits = search_active(question, top_k=get_settings().top_k)
    async with SessionLocal() as session:
        yield await _emit(
            session,
            thread_id,
            "progress",
            {"stage": "retrieve", "retrieval_mode": "lexical_only", "hit_count": len(hits)},
        )
    if not hits:
        text = refusal_text("out_of_scope")
        async with SessionLocal() as session:
            session.add(EventLog(thread_id=thread_id, event_type="fallback", payload={"reason": "low_context"}))
            session.add(Message(thread_id=thread_id, role="assistant", content=text, citations=[], trace_id=trace_id))
            await session.commit()
            yield await _emit(session, thread_id, "sentence", {"text": text, "citations": []})
            yield await _emit(session, thread_id, "done", {"answer": text, "citations": [], "retrieval_mode": "lexical_only"})
        return

    try:
        generated = await generate_cited(question, hits)
    except Exception:
        text = refusal_text("llm_unavailable")
        async with SessionLocal() as session:
            session.add(EventLog(thread_id=thread_id, event_type="fallback", payload={"reason": "llm_unavailable"}))
            session.add(Message(thread_id=thread_id, role="assistant", content=text, citations=[], trace_id=trace_id))
            await session.commit()
            yield await _emit(session, thread_id, "sentence", {"text": text, "citations": []})
            yield await _emit(session, thread_id, "done", {"answer": text, "citations": [], "retrieval_mode": "lexical_only"})
        return

    hit_map = {hit.chunk_id: hit for hit in hits}
    accepted: list[str] = []
    citations: list[dict] = []
    failed = False
    for sentence in generated.get("sentences") or []:
        text = sentence.get("text", "").strip()
        chunk_ids = sentence.get("chunk_ids") or []
        bound_hits = [hit_map[cid] for cid in chunk_ids if cid in hit_map]
        bound_texts = [hit.text for hit in bound_hits]
        number_result = check_numbers(text, [hit.text for hit in hits], bound_citations=bound_texts)
        if not text or not bound_hits or not number_result.ok or not check_banned_phrases(text):
            failed = True
            break
        sentence_citations = [citation_from_hit(hit) for hit in bound_hits]
        accepted.append(text)
        for item in sentence_citations:
            if item not in citations:
                citations.append(item)
        async with SessionLocal() as session:
            yield await _emit(
                session,
                thread_id,
                "sentence",
                {"text": text, "citations": sentence_citations},
            )

    if failed or not accepted:
        fallback = refusal_text("citation_failed")
        async with SessionLocal() as session:
            session.add(
                EventLog(
                    thread_id=thread_id,
                    event_type="fabricated_number" if failed else "fallback",
                    payload={"reason": "citation_failed"},
                )
            )
            session.add(
                Message(thread_id=thread_id, role="assistant", content=fallback, citations=[], trace_id=trace_id)
            )
            await session.commit()
            yield await _emit(session, thread_id, "replace", {"text": fallback, "citations": []})
            yield await _emit(
                session,
                thread_id,
                "done",
                {"answer": fallback, "citations": [], "retrieval_mode": "lexical_only"},
            )
        return

    final_answer = append_disclaimer("".join(accepted))
    async with SessionLocal() as session:
        thread = await session.get(ChatThread, thread_id)
        if thread:
            thread.updated_at = datetime.utcnow()
        session.add(
            Message(
                thread_id=thread_id,
                role="assistant",
                content=final_answer,
                citations=citations,
                trace_id=trace_id,
                prompt_tokens=int(generated.get("prompt_tokens") or 0),
                completion_tokens=int(generated.get("completion_tokens") or 0),
            )
        )
        await session.commit()
        yield await _emit(
            session,
            thread_id,
            "done",
            {
                "answer": final_answer,
                "citations": citations,
                "retrieval_mode": "lexical_only",
            },
        )
