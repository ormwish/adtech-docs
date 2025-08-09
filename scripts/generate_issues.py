#!/usr/bin/env python
"""Generate issue specs (JSON lines) from TASKS.md checklist items and docs/scan frontmatter.

TASKS.md format supported:
- [ ] Title text
- [x] Completed task (skipped)
Optional suffix priority: (high)|(med)|(low)

Scan frontmatter format (YAML at top of file):
---
status: draft|ready|blocked
priority: high|medium|low
labels: a, b, c
---

Output written to .issues/generated.jsonl with fields:
  title, body, labels(list), priority(optional), source(file), kind(task|scan)

Use with a separate GitHub creation step or MCP.
"""
from __future__ import annotations
import re, json, sys, pathlib
from typing import List, Dict

ROOT = pathlib.Path(__file__).resolve().parent.parent
TASKS = ROOT / "TASKS.md"
SCAN_DIR = ROOT / "docs" / "scan"
OUT_DIR = ROOT / ".issues"
OUT_FILE = OUT_DIR / "generated.jsonl"

CHECKBOX_RE = re.compile(r"^- \[( |x)\] +(.*)$")
PRIORITY_TAG_RE = re.compile(r"\b(high|med|low)\b", re.IGNORECASE)

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def parse_tasks_md() -> List[Dict]:
    if not TASKS.exists():
        return []
    issues = []
    for line in TASKS.read_text(encoding="utf-8").splitlines():
        m = CHECKBOX_RE.match(line.strip())
        if not m:
            continue
        done = (m.group(1).lower() == 'x')
        if done:
            continue
        title_raw = m.group(2).strip()
        prio_match = PRIORITY_TAG_RE.search(title_raw)
        priority = prio_match.group(1).lower() if prio_match else None
        title = PRIORITY_TAG_RE.sub('', title_raw).strip(' -:')
        labels = ["task"]
        if priority:
            labels.append(f"prio:{priority}")
        issues.append({
            "title": title,
            "body": f"Imported from TASKS.md\n\nOriginal line: {line.strip()}",
            "labels": labels,
            "priority": priority,
            "source": str(TASKS.relative_to(ROOT)),
            "kind": "task",
        })
    return issues


def parse_scan_frontmatter() -> List[Dict]:
    if not SCAN_DIR.exists():
        return []
    issues = []
    for md in SCAN_DIR.glob('**/*.md'):
        text = md.read_text(encoding='utf-8')
        fm = FRONTMATTER_RE.match(text)
        if not fm:
            continue
        yaml_block = fm.group(1)
        meta = {}
        for line in yaml_block.splitlines():
            if ':' not in line:
                continue
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
        status = meta.get('status')
        if status in {"ready", "blocked", "todo", "draft"}:  # statuses to convert
            title = f"Scan: {md.stem} ({status})"
            labels = ["scan", f"status:{status}"]
            if 'priority' in meta:
                labels.append(f"prio:{meta['priority']}")
            if 'labels' in meta:
                extra = [x.strip() for x in meta['labels'].split(',') if x.strip()]
                labels.extend(extra)
            issues.append({
                "title": title,
                "body": f"Generated from scan file `{md}`\n\n```yaml\n{yaml_block}\n```",
                "labels": sorted(set(labels)),
                "priority": meta.get('priority'),
                "source": str(md.relative_to(ROOT)),
                "kind": "scan",
            })
    return issues


def main():
    OUT_DIR.mkdir(exist_ok=True)
    all_issues = parse_tasks_md() + parse_scan_frontmatter()
    if not all_issues:
        print("No issues parsed.")
        return 0
    with OUT_FILE.open('w', encoding='utf-8') as f:
        for issue in all_issues:
            f.write(json.dumps(issue, ensure_ascii=False) + "\n")
    print(f"Wrote {len(all_issues)} issue specs to {OUT_FILE}")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
