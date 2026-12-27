import asyncio

from app.core.db import init_models
from app.ingest.pipeline import ingest_manifest


async def main() -> None:
    await init_models()
    report = await ingest_manifest()
    print(report)


if __name__ == "__main__":
    asyncio.run(main())
