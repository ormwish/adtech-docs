# Copilot Instructions for AdTech Inventory Splitting Docs

## Project Architecture Overview

This is a **specialized AdTech documentation workspace** using MkDocs + Material theme to document inventory splitting patterns, ad pod logic, and demand-side platform architectures. The project follows a **structured documentation-first approach** with automated tooling for content management and GitHub integration.

### Core Components
- **MkDocs site** (`mkdocs.yml`): Material theme with Mermaid diagrams, tags plugin, macros for dynamic content
- **Structured docs** (`docs/`): 4 main sections - Inventory, Pod Bidding, Eligibility, Scan (drafts)
- **Custom macros** (`main.py`): Python functions for scan/draft indexing with YAML frontmatter parsing
- **Automation scripts** (`scripts/`): Issue generation, markdown chunking for large imports
- **GitHub workflows** (`.github/workflows/`): Docs building, CodeQL scanning, auto PR sync

## Key Patterns & Conventions

### Documentation Structure
```
docs/
├── inventory/           # Request/Pod/Session level splitting
├── pod_bidding/        # Structured/Dynamic/Hybrid strategies  
├── eligibility/        # Rules and fallback logic
└── scan/              # Draft materials with frontmatter status tracking
```

### Frontmatter Convention (Critical for Scan System)
```yaml
---
title: "Descriptive Title"
status: raw|triage|accepted|rejected  # Used by macros for indexing
tags: [draft, inventory, edge]        # Category classification
origin: chat|export|research          # Source tracking
---
```

### Mermaid Diagram Standards
- **Flowcharts preferred** for decision trees and process flows
- **Consistent node styling**: decisions use `{}`, processes use `[]`
- **AdTech-specific patterns**: Event bus flows, inventory adapters, delivery pipelines
- **Example**: `docs/inventory/pod_split.md` shows pod structure visualization

### Development Workflow (Windows PowerShell)
```powershell
# Environment setup (once)
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt

# Local development
mkdocs serve -a 127.0.0.1:8000     # Live preview
mkdocs build --strict               # Validate build

# Content management  
python scripts/chunk_markdown.py docs/scan/BigExport.md --out docs/scan/chunks --max-chars 4000
python scripts/generate_issues.py  # Parse TASKS.md + scan frontmatter -> .issues/generated.jsonl
```

## Essential Integration Points

### Tags & Macros System
- **Tags plugin** generates `docs/tags.md` automatically from content
- **Custom macros** in `main.py`: `{{ draft_index() }}`, `{{ all_status() }}` scan frontmatter for status tracking
- **Macro usage**: `docs/scan/_index.md` demonstrates dynamic content generation

### GitHub Automation
- **Auto-sync workflow**: Pushes to `master` → creates/updates `docs/auto-sync` branch PR
- **Issue generation**: `scripts/generate_issues.py` parses `TASKS.md` checkboxes + scan frontmatter
- **CodeQL scanning**: Enabled for Python security analysis

### Content Import Pipeline
1. **Raw content** → `docs/scan/` with appropriate frontmatter
2. **Chunking** → `scripts/chunk_markdown.py` for large files
3. **Status tracking** → macros render tables by status
4. **Promotion** → move accepted content to structured sections

## AdTech-Specific Knowledge

### Domain Concepts
- **Inventory Splitting**: Request-level (app monetization), Pod-level (slot structure), Session-level (frequency caps)
- **Pod Bidding**: Structured (fixed positions), Dynamic (flexible slots), Hybrid (adaptive)
- **Flow Architecture**: 3-stream pattern (Client→Ad, Ad→Client, Decision Making)

### Code Conventions
- **File naming**: `snake_case.md` for consistency with URL generation
- **Russian content**: Mixed Russian/English documentation reflects domain expertise
- **Diagram placement**: Mermaid blocks directly in content, not separate files
- **YAML blocks**: Used for technical specifications (see `docs/inventory/pod_split.md`)

## When Working on This Project

1. **For new content**: Start in `docs/scan/` with proper frontmatter, promote when ready
2. **For diagrams**: Use Mermaid flowcharts with AdTech flow patterns
3. **For automation**: Extend `scripts/` rather than inline solutions
4. **For structure changes**: Update `mkdocs.yml` nav and consider macro implications

The project prioritizes **documentation quality over feature complexity** - focus on clear explanations with visual aids for complex AdTech concepts.
