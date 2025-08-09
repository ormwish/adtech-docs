# MkDocs Macros plugin entry point
# Provides helper functions for draft/scan filtering and tag utilities.

def define_env(env):
    import os, yaml, re

    docs_dir = env.conf['docs_dir']

    def collect_status(status=None):
        results = []
        for root, _, files in os.walk(docs_dir):
            for f in files:
                if not f.endswith('.md'): continue
                path = os.path.join(root, f)
                with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                    first = fh.read(4000)
                if first.startswith('---'):
                    parts = first.split('---', 2)
                    if len(parts) >= 3:
                        try:
                            meta = yaml.safe_load(parts[1]) or {}
                        except Exception:
                            meta = {}
                        if status is None or meta.get('status') == status:
                            rel = os.path.relpath(path, docs_dir).replace('\\','/')
                            title = meta.get('title') or rel
                            tags = meta.get('tags') or []
                            results.append({'file': rel, 'title': title, 'tags': tags, 'status': meta.get('status')})
        return sorted(results, key=lambda x: x['title'].lower())

    @env.macro
    def draft_index():
        rows = collect_status('raw') + collect_status('triage')
        if not rows:
            return '\n_No drafts found_\n'
        lines = ['| Title | Status | Tags |', '|-------|--------|------|']
        for r in rows:
            lines.append(f"| [{r['title']}]({r['file']}) | {r.get('status','')} | {', '.join(r['tags'])} |")
        return '\n'.join(lines)

    @env.macro
    def all_status():
        rows = collect_status()
        lines = ['| Title | Status | Tags |', '|-------|--------|------|']
        for r in rows:
            lines.append(f"| [{r['title']}]({r['file']}) | {r.get('status','')} | {', '.join(r['tags'])} |")
        return '\n'.join(lines)
