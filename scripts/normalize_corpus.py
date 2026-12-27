"""Normalize fetched official texts into clause-structured Markdown."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "corpus" / "raw"
OUT = ROOT / "data" / "corpus"

CLAUSE_RE = re.compile(r"^(第[零一二三四五六七八九十百千0-9]+条)")
CHAPTER_RE = re.compile(r"^(第[零一二三四五六七八九十百千0-9]+[章节]|[一二三四五六七八九十]+、)")


def _clean_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.replace("\u3000", " ").strip()
        if not line:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        lines.append(line)
    return lines


def _slice_body(lines: list[str], start_prefix: str, end_prefix: str) -> list[str]:
    start = next(i for i, line in enumerate(lines) if line.startswith(start_prefix))
    end = next(i for i, line in enumerate(lines) if line.startswith(end_prefix))
    return lines[start : end + 1]


def _to_markdown(title: str, meta: list[str], body: list[str]) -> str:
    parts = [f"# {title}", ""]
    parts.extend(meta)
    parts.append("")
    for line in body:
        if not line:
            parts.append("")
            continue
        if CLAUSE_RE.match(line):
            parts.append(f"## {line}")
        elif CHAPTER_RE.match(line) or line.startswith("第") and line.endswith(("章", "节")):
            parts.append(f"### {line}")
        else:
            parts.append(line)
    text = "\n".join(parts).strip() + "\n"
    return text


def _write(name: str, content: str) -> str:
    path = OUT / name
    path.write_text(content, encoding="utf-8")
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return digest


def main() -> None:
    law_lines = _clean_lines((RAW / "insurance_law_samr.txt").read_text(encoding="utf-8"))
    law_body = _slice_body(law_lines, "第一条", "第一百八十五条")
    law_md = _to_markdown(
        "中华人民共和国保险法",
        [
            "版本：2015年4月24日第三次修正",
            "施行日期：2009年10月1日；2015年4月24日修正文本自公布之日起施行",
            "来源：https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_4c715a53f3d4402c89f62ae77809f638.html",
            "效力：现行有效。2026年9月公布的修订草案征求意见稿尚未生效，不入库。",
        ],
        law_body,
    )

    health_lines = _clean_lines(
        (RAW / "health_insurance_measures_gazette.txt").read_text(encoding="utf-8")
    )
    health_body = _slice_body(health_lines, "第一条", "第七十二条")
    health_md = _to_markdown(
        "健康保险管理办法",
        [
            "版本：银保监会令2019年第3号",
            "公布日期：2019年10月30日",
            "施行日期：2019年12月1日",
            "来源：https://www.gov.cn/gongbao/content/2020/content_5477318.htm",
            "效力：现行有效。第七十二条废止2006版《健康保险管理办法》。",
        ],
        health_body,
    )

    sales_lines = _clean_lines((RAW / "sales_conduct_gazette.txt").read_text(encoding="utf-8"))
    sales_body = _slice_body(sales_lines, "第一条", "第五十条")
    sales_md = _to_markdown(
        "保险销售行为管理办法",
        [
            "版本：国家金融监督管理总局令2023年第2号",
            "公布日期：2023年9月20日",
            "施行日期：2024年3月1日",
            "来源：https://www.gov.cn/gongbao/2023/issue_10826/202311/content_6915815.html",
            "效力：现行有效",
        ],
        sales_body,
    )

    hashes = {
        "insurance_law_2015.md": _write("insurance_law_2015.md", law_md),
        "health_insurance_measures_2019.md": _write(
            "health_insurance_measures_2019.md", health_md
        ),
        "insurance_sales_conduct_2023.md": _write(
            "insurance_sales_conduct_2023.md", sales_md
        ),
    }
    for name, digest in hashes.items():
        print(f"{name} {digest}")


if __name__ == "__main__":
    main()
