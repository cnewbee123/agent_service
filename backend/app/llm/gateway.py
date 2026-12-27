from __future__ import annotations

import json

from openai import AsyncOpenAI

from app.core.config import ROOT, get_settings
from app.retrieval.lexical import LexicalHit


def _prompt(question: str, hits: list[LexicalHit]) -> str:
    template = (ROOT / "config" / "prompts" / "generate_cited.v1.txt").read_text(encoding="utf-8")
    context = "\n\n".join(
        f"chunk_id={hit.chunk_id}\n产品或文件={hit.title}\n条款号={hit.clause_no}\n原文={hit.text}"
        for hit in hits
    )
    return template.replace("{{question}}", question).replace("{{context}}", context)


async def generate_cited(question: str, hits: list[LexicalHit]) -> dict:
    settings = get_settings()
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY missing")
    client = AsyncOpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)
    response = await client.chat.completions.create(
        model=settings.llm_model,
        temperature=0,
        messages=[{"role": "user", "content": _prompt(question, hits)}],
        extra_body={
            "enable_thinking": settings.llm_enable_thinking,
            "enable_search": settings.llm_enable_search,
        },
    )
    content = response.choices[0].message.content or "{}"
    start = content.find("{")
    end = content.rfind("}")
    payload = json.loads(content[start : end + 1])
    usage = response.usage
    payload["prompt_tokens"] = getattr(usage, "prompt_tokens", 0) or 0
    payload["completion_tokens"] = getattr(usage, "completion_tokens", 0) or 0
    return payload
