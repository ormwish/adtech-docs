"""Markdown Chunking Utility

Splits large Markdown files (e.g. exports from perplexity.ai) into smaller
chunk pages suitable for MkDocs navigation & search.

Features:
 - Respects top-level / nested headings as natural boundaries
 - Further splits overly large sections by paragraph keeping size targets
 - Adds YAML frontmatter (title, source, chunk index, total, tags, status)
 - Generates stable slugs (ascii) for filenames
 - Optional: uses LangChain RecursiveCharacterTextSplitter if --langchain flag
   is provided AND langchain_text_splitters is installed; otherwise pure Python.

Usage (PowerShell):
  pwsh -Command "python scripts/chunk_markdown.py docs/BigFile.md --out docs/scan/chunks --max-chars 4000 --tags perplexity raw-import"

You can run without specifying --out to create a sibling folder <name>_chunks.

Recommended workflow:
  1. Dump raw long markdown into docs/scan
  2. Run chunker -> produces docs/scan/chunks/<slug>_part-001.md ...
  3. Review & promote meaningful chunks into structured sections.
"""
from __future__ import annotations
import argparse, os, re, unicodedata
from pathlib import Path
from typing import List, Optional

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9\-\s]", "", value).strip().lower()
    value = re.sub(r"[\s\-]+", "-", value)
    return value or "chunk"

def read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")

def split_by_headings(text: str):
    lines = text.splitlines()
    sections = []
    current = {"level": 1, "title": "Preamble", "buf": []}
    for line in lines:
        m = HEADING_RE.match(line)
        if m:
            if current["buf"]:
                sections.append({"level": current["level"], "title": current["title"], "content": "\n".join(current["buf"]).strip()})
            current = {"level": len(m.group(1)), "title": m.group(2).strip(), "buf": []}
        else:
            current["buf"].append(line)
    if current["buf"]:
        sections.append({"level": current["level"], "title": current["title"], "content": "\n".join(current["buf"]).strip()})
    return sections

def paragraph_split(content: str) -> List[str]:
    parts = [p.strip() for p in re.split(r"\n{2,}", content) if p.strip()]
    return parts or [content]

def naive_chunk_sections(sections, max_chars: int):
    chunks = []
    for sec in sections:
        body = sec["content"].strip()
        if not body:
            continue
        if len(body) <= max_chars:
            chunks.append({"title": sec["title"], "content": body})
            continue
        paras = paragraph_split(body)
        buf: List[str] = []
        for p in paras:
            candidate = ("\n\n".join(buf + [p])).strip()
            if candidate and len(candidate) > max_chars and buf:
                chunks.append({"title": sec["title"], "content": "\n\n".join(buf).strip()})
                buf = [p]
            else:
                buf.append(p)
        if buf:
            chunks.append({"title": sec["title"], "content": "\n\n".join(buf).strip()})
    return chunks

def langchain_chunk(text: str, max_chars: int):
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter  # type: ignore
    except Exception as e:
        raise RuntimeError("LangChain text splitters not installed. Install 'langchain-text-splitters' or omit --langchain.") from e
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chars,
        chunk_overlap=max(0, max_chars // 10),
        separators=["\n## ", "\n### ", "\n", " "]
    )
    return splitter.split_text(text)

def write_chunks(chunks, out_dir: Path, source: Path, tags, status: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    total = len(chunks)
    base_slug = slugify(source.stem)
    for i, ch in enumerate(chunks, 1):
        part_slug = f"{base_slug}_part-{i:03d}"
        fn = out_dir / f"{part_slug}.md"
        title = ch["title"] if ch["title"] else source.stem
        frontmatter = {
            "title": f"{title} (Part {i}/{total})",
            "source": source.name,
            "chunk": i,
            "chunks": total,
            "status": status,
            "tags": tags,
        }
        fm_lines = ["---"]
        for k, v in frontmatter.items():
            if isinstance(v, list):
                fm_lines.append(f"{k}: [{', '.join(v)}]")
            else:
                fm_lines.append(f"{k}: {v}")
        fm_lines.append("---\n")
        fn.write_text("\n".join(fm_lines) + ch["content"].rstrip() + "\n", encoding="utf-8")
    return total

def process_file(path: Path, out: Optional[Path], max_chars: int, tags, status: str, use_langchain: bool):
    raw = read_markdown(path)
    if use_langchain:
        lc_chunks = langchain_chunk(raw, max_chars)
        sections = [{"title": "", "content": c} for c in lc_chunks]
    else:
        sections = naive_chunk_sections(split_by_headings(raw), max_chars)
    out_dir = out or path.parent / f"{slugify(path.stem)}_chunks"
    total = write_chunks(sections, out_dir, path, tags, status)
    return out_dir, total

def main():
    ap = argparse.ArgumentParser(description="Split large Markdown into chunked pages")
    ap.add_argument("input", help="Markdown file or directory")
    ap.add_argument("--out", help="Output directory (for a single file)")
    ap.add_argument("--max-chars", type=int, default=4000)
    ap.add_argument("--tags", nargs="*", default=["chunk", "import"], help="Tags to apply to each chunk")
    ap.add_argument("--status", default="raw", help="Frontmatter status field")
    ap.add_argument("--langchain", action="store_true", help="Use LangChain Recursive splitter if available")
    args = ap.parse_args()
    input_path = Path(args.input)
    if not input_path.exists():
        raise SystemExit(f"Input not found: {input_path}")
    files: List[Path] = []
    if input_path.is_dir():
        files.extend(input_path.rglob("*.md"))
    else:
        files.append(input_path)
    for f in files:
        out_dir = Path(args.out) if args.out and not input_path.is_dir() else None
        target, total = process_file(f, out_dir, args.max_chars, args.tags, args.status, args.langchain)
        print(f"Chunked {f} -> {total} parts in {target}")

if __name__ == "__main__":
    main()
