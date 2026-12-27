import asyncio

from httpx import ASGITransport, AsyncClient

from app.core.db import init_models
from app.ingest.pipeline import ingest_manifest
from app.main import app


async def fake_generate(question, hits):
    chunk = next(hit for hit in hits if "不得少于15天" in hit.text)
    return {
        "sentences": [
            {"text": "长期健康保险产品的犹豫期不得少于15天。", "chunk_ids": [chunk.chunk_id]}
        ],
        "prompt_tokens": 1,
        "completion_tokens": 1,
    }


async def main():
    await init_models()
    await ingest_manifest()
    import app.agent.service as svc

    svc.generate_cited = fake_generate
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/threads", headers={"x-user-id": "1"})
        thread_id = created.json()["data"]["id"]
        body = ""
        async with client.stream(
            "POST",
            f"/threads/{thread_id}/messages",
            json={"content": "长期健康保险产品的犹豫期不得少于多少天？"},
        ) as resp:
            async for chunk in resp.aiter_text():
                body += chunk
        print(body)


if __name__ == "__main__":
    asyncio.run(main())
