#!/usr/bin/env python3
import argparse
import re
from pathlib import Path

from bs4 import BeautifulSoup
from common import get_workspace, is_arxiv_input, write_json


def parse_references_from_ar5iv(html: str):
    soup = BeautifulSoup(html, "html.parser")
    refs = []
    for li in soup.find_all(["li", "p"]):
        txt = li.get_text(" ", strip=True)
        if len(txt) > 50 and re.search(r"\b(19|20)\d{2}\b", txt):
            refs.append(txt)

    seen = set()
    out = []
    for x in refs:
        key = re.sub(r"\s+", " ", x)
        if key not in seen:
            seen.add(key)
            out.append({"raw_text": x})
    return out[:150]


def parse_references_from_pdf_text(text: str):
    refs = []
    lowered = text.lower()
    start = -1
    for marker in ("references", "bibliography"):
        idx = lowered.rfind(marker)
        if idx > start:
            start = idx
    if start < 0:
        tail = text[-120000:]
    else:
        tail = text[start:]

    for line in tail.splitlines():
        cleaned = re.sub(r"\s+", " ", line).strip()
        if len(cleaned) < 40:
            continue
        if re.search(r"\b(19|20)\d{2}\b", cleaned) and re.search(r"[A-Za-z]{3,}", cleaned):
            refs.append(cleaned)

    seen = set()
    out = []
    for item in refs:
        key = re.sub(r"\s+", " ", item)
        if key not in seen:
            seen.add(key)
            out.append({"raw_text": item})
    return out[:150]


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        import fitz

        doc = fitz.open(pdf_path)
        parts = [page.get_text("text") for page in doc]
        doc.close()
        return "\n".join(parts)
    except Exception:
        return ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--root", default=".")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    workspace, ids = get_workspace(root, args.input)
    ar5iv_path = workspace / "raw" / "ar5iv.html"
    pdf_path = workspace / "raw" / "paper.pdf"

    refs = []
    source = "none"
    note = "仅为中间提取结果。最终使用到的外部文献，必须写入主报告正文和附录 B。"

    if ar5iv_path.exists() and is_arxiv_input(ids):
        html = ar5iv_path.read_text(encoding="utf-8", errors="ignore")
        refs = parse_references_from_ar5iv(html)
        if refs:
            source = "ar5iv_html"
    elif pdf_path.exists():
        pdf_text = extract_pdf_text(pdf_path)
        refs = parse_references_from_pdf_text(pdf_text)
        if refs:
            source = "pdf_text"
            note += " 本地 PDF 输入，参考文献来自 PDF 文本尾部启发式提取，需人工核对。"

    payload = {
        "source": source,
        "count": len(refs),
        "items": refs,
        "note": note,
    }
    write_json(workspace / "cache" / "references.json", payload)
    print("Extracted references:", len(refs))


if __name__ == "__main__":
    main()
