import pytest
from httpx import ASGITransport, AsyncClient

from app.core.db import init_models
from app.ingest.pipeline import ingest_manifest
from app.main import app


@pytest.mark.asyncio
async def test_done_replay_does_not_call_model_again(monkeypatch):
    await init_models()
    await ingest_manifest()
    calls = {"n": 0}

    async def fake_generate(question, hits):
        calls["n"] += 1
        chunk = next(hit for hit in hits if "不得少于15天" in hit.text)
        return {
            "sentences": [
                {"text": "长期健康保险产品的犹豫期不得少于15天。", "chunk_ids": [chunk.chunk_id]}
            ],
            "prompt_tokens": 1,
            "completion_tokens": 1,
        }

    monkeypatch.setattr("app.agent.service.generate_cited", fake_generate)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/threads", headers={"x-user-id": "1"})
        thread_id = created.json()["data"]["id"]
        first = await client.post(
            f"/threads/{thread_id}/messages",
            json={"content": "长期健康保险产品的犹豫期不得少于多少天？"},
        )
        second = await client.post(
            f"/threads/{thread_id}/messages",
            json={"content": "长期健康保险产品的犹豫期不得少于多少天？"},
        )
    assert first.status_code == 200
    assert second.status_code == 200
    assert "不得少于15天" in second.text
    assert calls["n"] == 1
