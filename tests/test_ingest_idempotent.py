import os

import pytest
from sqlalchemy import text

from app.core.db import SessionLocal, init_models
from app.ingest.pipeline import ingest_manifest


@pytest.mark.asyncio
async def test_reingest_same_hash_does_not_duplicate_documents():
    if "postgres" not in os.environ.get("DATABASE_URL", ""):
        pytest.skip("needs compose postgres")
    await init_models()
    first = await ingest_manifest()
    second = await ingest_manifest()
    async with SessionLocal() as session:
        count = await session.scalar(text("SELECT count(*) FROM documents"))
    assert first["documents"] == 3
    assert second["skipped"] == 3
    assert count == 3
