from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.config import load_yaml

FULLWIDTH = str.maketrans("０１２３４５６７８９％", "0123456789%")
NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|[零一二三四五六七八九十百千万两]+)"
UNIT = r"(?:天|日|个月|月|年|元|万元|%)"
LIMITS = ("不得少于", "不得超过", "不得高于", "不得低于", "不少于", "不超过")


@dataclass(frozen=True)
class NumberCheck:
    ok: bool
    reason: str = ""


def _normalize_detect(text: str) -> str:
    return text.translate(FULLWIDTH)


def _spans(text: str) -> list[str]:
    detected = _normalize_detect(text)
    spans: list[str] = []
    pattern = re.compile(rf"(?:{'|'.join(LIMITS)})?{NUMBER}{UNIT}")
    for match in pattern.finditer(detected):
        spans.append(match.group(0))
    return spans


def check_numbers(
    answer: str,
    citations: list[str],
    bound_citations: list[str] | None = None,
) -> NumberCheck:
    load_yaml("compliance.yaml")
    source = bound_citations if bound_citations is not None else citations
    haystack = _normalize_detect("\n".join(source))
    for span in _spans(answer):
        if span not in haystack:
            return NumberCheck(False, f"数字或上下限用语未出现在本句绑定引用中: {span}")
        unit_match = re.search(rf"{NUMBER}{UNIT}", span)
        if unit_match and unit_match.group(0) not in haystack:
            return NumberCheck(False, f"数字与单位未逐字出现在绑定引用中: {unit_match.group(0)}")
    return NumberCheck(True)
