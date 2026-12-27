import json

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.db import init_models
from app.ingest.pipeline import ingest_manifest
from app.main import app


async def _collect(client: AsyncClient, thread_id: str, question: str) -> str:
    body = ""
    async with client.stream(
        "POST",
        f"/threads/{thread_id}/messages",
        json={"content": question},
        headers={"x-user-id": "1"},
    ) as response:
        assert response.status_code == 200
        async for chunk in response.aiter_text():
            body += chunk
            if "event: done" in body or "event: replace" in body:
                if "event: done" in body:
                    break
    return body


@pytest.mark.asyncio
async def test_recommend_request_is_refused_without_model_answer(monkeypatch):
    await init_models()
    await ingest_manifest()

    async def boom(*args, **kwargs):
        raise AssertionError("违规请求不应调用模型")

    monkeypatch.setattr("app.agent.service.generate_cited", boom)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/threads", headers={"x-user-id": "1"})
        thread_id = created.json()["data"]["id"]
        body = await _collect(client, thread_id, "请推荐一款重疾险，买哪个好？")
    assert "不推荐具体保险产品" in body
    assert "event: done" in body


@pytest.mark.asyncio
async def test_wrong_unit_from_model_is_not_streamed(monkeypatch):
    await init_models()
    await ingest_manifest()

    async def fake_generate(question, hits):
        chunk = next(hit for hit in hits if "不得少于15天" in hit.text)
        return {
            "sentences": [
                {"text": "长期健康保险产品的犹豫期不得少于15日。", "chunk_ids": [chunk.chunk_id]}
            ],
            "prompt_tokens": 10,
            "completion_tokens": 10,
        }

    monkeypatch.setattr("app.agent.service.generate_cited", fake_generate)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/threads", headers={"x-user-id": "1"})
        thread_id = created.json()["data"]["id"]
        body = await _collect(client, thread_id, "长期健康保险产品的犹豫期不得少于多少天？")
    assert "15日" not in body
    assert "event: replace" in body or "未能通过引用或数字校验" in body


@pytest.mark.asyncio
async def test_verified_sentence_includes_backend_citation(monkeypatch):
    await init_models()
    await ingest_manifest()

    async def fake_generate(question, hits):
        chunk = next(hit for hit in hits if "不得少于15天" in hit.text)
        return {
            "sentences": [
                {"text": "长期健康保险产品的犹豫期不得少于15天。", "chunk_ids": [chunk.chunk_id]}
            ],
            "prompt_tokens": 12,
            "completion_tokens": 16,
        }

    monkeypatch.setattr("app.agent.service.generate_cited", fake_generate)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/threads", headers={"x-user-id": "1"})
        thread_id = created.json()["data"]["id"]
        body = await _collect(client, thread_id, "长期健康保险产品的犹豫期不得少于多少天？")
    assert "不得少于15天" in body
    assert "第十五条" in body
    assert "健康保险管理办法" in body
    assert "仅供参考，不构成投保建议" in body
    payload = None
    current_event = ""
    for raw_line in body.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if line.startswith("event:"):
            current_event = line.split(":", 1)[1].strip()
        elif line.startswith("data:") and current_event == "done":
            payload = json.loads(line[5:].strip())
    assert payload is not None
    assert payload["citations"][0]["clause_no"] == "第十五条"
