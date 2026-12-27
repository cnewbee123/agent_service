from __future__ import annotations

import re
from dataclasses import dataclass

CLAUSE_RE = re.compile(r"^##\s*(第[零一二三四五六七八九十百千0-9]+条)\s*(.*)$")
MAX_CHARS = 600
WINDOW = 500
OVERLAP = 80


@dataclass(frozen=True)
class ClauseChunk:
    seq: int
    clause_no: str
    clause_path: str
    text: str


def split_markdown(text: str) -> list[ClauseChunk]:
    chunks: list[ClauseChunk] = []
    current_no = ""
    current_lines: list[str] = []

    def flush() -> None:
        if not current_no:
            return
        body = "\n".join(current_lines).strip()
        if not body:
            return
        pieces = _window(body)
        for piece in pieces:
            chunks.append(
                ClauseChunk(
                    seq=len(chunks) + 1,
                    clause_no=current_no,
                    clause_path=current_no,
                    text=piece,
                )
            )

    for raw in text.splitlines():
        line = raw.strip()
        matched = CLAUSE_RE.match(line)
        if matched:
            flush()
            current_no = matched.group(1)
            rest = matched.group(2).strip()
            current_lines = [f"{current_no} {rest}".strip()]
            continue
        if current_no and line and not line.startswith("#"):
            current_lines.append(line)
    flush()
    return chunks


def _window(text: str) -> list[str]:
    if len(text) <= MAX_CHARS:
        return [text]
    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + WINDOW)
        pieces.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - OVERLAP)
    return pieces
