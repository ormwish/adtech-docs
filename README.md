# AdTech Inventory Splitting Docs

This repo hosts interactive docs (MkDocs + Material) for Inventory Splitting and Ad Pod Logic.

## Status Badges

Pending first successful run:

![CodeQL](https://github.com/REPO_OWNER/REPO_NAME/actions/workflows/codeql.yml/badge.svg)


## Quick start

1) Create venv and install deps

```pwsh
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

2) Serve docs locally

```pwsh
mkdocs serve -a 127.0.0.1:8000
```

3) Build static site

```pwsh
mkdocs build
```

## Structure
- docs/index.md and topic pages under inventory/, pod_bidding/, eligibility/
- mkdocs.yml config with Mermaid and pymdownx

## Dev Tooling (Linters & Hooks)

Setup once:

```pwsh
pip install -r requirements-dev.txt
git config core.hooksPath .githooks
git config commit.template .commit-template.txt
pre-commit install --hook-type pre-commit
```

Run all hooks manually:

```pwsh
pre-commit run --all-files
```

Tools: black, isort, ruff, flake8, mdformat. Post-commit hook prints changed files and rebuilds docs if they changed.

## Markdown Chunking Utility

Split large exported Markdown into smaller pages:

```pwsh
python scripts/chunk_markdown.py docs/scan/BigExport.md --out docs/scan/chunks --max-chars 4000 --tags perplexity raw-import
```

Optional LangChain splitter (install first):

```pwsh
pip install langchain-text-splitters
python scripts/chunk_markdown.py docs/scan/BigExport.md --langchain
```
