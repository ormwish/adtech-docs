Круто. Тогда делаем нормальную либу — независимую от оркестратора, с адаптерами (Prefect — первый), рендерерами (Mermaid на старте), темами и Jupyter-хелперами.

---

## Цели и принципы

- EDA-first: логика в событиях/графе, оркестратор — адаптер.
- Портируемость: Prefect/Dagster/Temporal как плагины.
- Визуальный язык: node-kind, темы, легенда.
- Jupyter-first: интерактивный рендер без внешнего UI.

---

## Архитектура пакета

- core: графовая модель, типы узлов, темы.
- adapters: преобразование конкретных рантаймов в граф.
- renderers: Mermaid (v1), позже Graphviz/SVG/JSON.
- jupyter: отображение, инъекция mermaid.js.
- cli: batch-рендер, экспорт в md/svg.

Структура:
```
flowviz/
  __init__.py
  core/
    model.py
    theme.py
  adapters/
    base.py
    prefect.py
  renderers/
    mermaid.py
  jupyter/
    display.py
  cli.py
pyproject.toml
README.md
examples/
  prefect_notebook.ipynb
tests/
```

---

## Минимальная модель графа

```python
# flowviz/core/model.py
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional

class NodeKind(str, Enum):
    input = "input"
    processing = "processing"
    decision = "decision"
    output = "output"
    subflow = "subflow"
    external = "external"
    error = "error"

@dataclass
class Node:
    id: str
    label: str
    kind: NodeKind = NodeKind.processing
    meta: Dict = field(default_factory=dict)

@dataclass
class Edge:
    source: str
    target: str
    label: Optional[str] = None
    dashed: bool = False

@dataclass
class Graph:
    id: str
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    meta: Dict = field(default_factory=dict)

    def add_node(self, node: Node):
        if not any(n.id == node.id for n in self.nodes):
            self.nodes.append(node)

    def add_edge(self, edge: Edge):
        self.edges.append(edge)
```

---

## Темы и стили

```python
# flowviz/core/theme.py
THEMES = {
    "light": {
        "classdefs": {
            "input": "fill:#B2D7EF,stroke:#333,stroke-width:1px",
            "processing": "fill:#AED581,stroke:#333,stroke-width:1px",
            "decision": "fill:#FFD54F,stroke:#333,stroke-width:1px",
            "output": "fill:#F48FB1,stroke:#333,stroke-width:1px",
            "subflow": "fill:#CE93D8,stroke:#333,stroke-width:1px",
            "external": "fill:#B0BEC5,stroke:#333,stroke-width:1px",
            "error": "fill:#EF9A9A,stroke:#333,stroke-width:1px",
        }
    }
}
```

---

## Рендерер Mermaid

```python
# flowviz/renderers/mermaid.py
from typing import Optional
from flowviz.core.model import Graph, NodeKind
from flowviz.core.theme import THEMES

def to_mermaid(graph: Graph, direction: str = "TD", theme: str = "light") -> str:
    theme_cfg = THEMES.get(theme, THEMES["light"])["classdefs"]
    lines = [f"flowchart {direction}"]
    # classDefs
    for kind, style in theme_cfg.items():
        lines.append(f"classDef {kind} {style}")
    # nodes
    for n in graph.nodes:
        label = n.label.replace('[', '(').replace(']', ')')
        shape = "{" if n.kind == NodeKind.decision else "["
        end = "}" if n.kind == NodeKind.decision else "]"
        lines.append(f'{n.id}{shape}{label}{end}:::{n.kind.value}')
    # edges
    for e in graph.edges:
        style = "---" if e.dashed else "-->"
        lbl = f'|{e.label}|' if e.label else ""
        lines.append(f"{e.source} {lbl} {style} {e.target}")
    return "\n".join(lines)
```

---

## Jupyter-хелпер (без расширений)

```python
# flowviz/jupyter/display.py
from IPython.display import HTML, display

MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs"

JS_BOOT = """
<script type="module">
  import mermaid from '%s';
  if (!window.__mermaid_inited__) {
    mermaid.initialize({ startOnLoad: false, securityLevel: 'loose' });
    window.__mermaid_inited__ = true;
  }
  const code = `%s`;
  const container = document.createElement('div');
  container.className = 'mermaid';
  container.innerHTML = code;
  document.currentScript.parentElement.appendChild(container);
  mermaid.run({ nodes: [container] });
</script>
"""

def display_mermaid(mermaid_code: str):
    escaped = mermaid_code.replace("\\", "\\\\").replace("`", "\\`")
    html = JS_BOOT % (MERMAID_CDN, escaped)
    display(HTML(html))
```

---

## Адаптер Prefect (минимо-рабочий)

Подход: декоратор для node-kind и «трейсер» рантайма, который при тестовом запуске flow фиксирует вызовы задач и зависимости.

```python
# flowviz/adapters/base.py
from typing import Protocol
from flowviz.core.model import Graph

class GraphAdapter(Protocol):
    def build(self, obj) -> Graph: ...
```

```python
# flowviz/adapters/prefect.py
import contextvars
import functools
from typing import Callable, Dict, List, Optional
from prefect import flow as prefect_flow, task as prefect_task
from flowviz.core.model import Graph, Node, Edge, NodeKind

_current_stack = contextvars.ContextVar("flowviz_stack", default=[])

def visualize(kind: str):
    def deco(fn):
        setattr(fn, "_flowviz_kind", kind)
        return fn
    return deco

def _push(node_id): 
    s = list(_current_stack.get()); s.append(node_id); _current_stack.set(s)
def _pop():
    s = list(_current_stack.get()); 
    if s: s.pop(); 
    _current_stack.set(s)

def instrument_task(fn: Callable) -> Callable:
    kind = getattr(fn, "_flowviz_kind", "processing")
    nid = fn.__name__

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        stack = list(_current_stack.get())
        wrapper._graph.add_node(Node(id=nid, label=fn.__name__.replace("_"," ").title(), kind=NodeKind(kind)))
        if stack:
            wrapper._graph.add_edge(Edge(source=stack[-1], target=nid))
        _push(nid)
        try:
            return fn(*args, **kwargs)
        finally:
            _pop()
    wrapper._graph = Graph(id="runtime")
    return wrapper

def instrument_flow(fn: Callable) -> Callable:
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        # reset graph and stack
        g = Graph(id=fn.__name__)
        _current_stack.set([])
        wrapper._graph = g
        result = fn(*args, **kwargs)
        # attach graph collected by tasks
        # merge graphs from tasks if present
        task_graphs = [getattr(obj, "_graph", None) for obj in fn.__globals__.values() if callable(obj)]
        for tg in task_graphs:
            if tg:
                for n in tg.nodes: g.add_node(n)
                for e in tg.edges: g.add_edge(e)
        return result
    wrapper._graph = Graph(id=fn.__name__)
    return wrapper

# Helpers to wrap Prefect decorators seamlessly
def task(kind: Optional[str] = None, **kwargs):
    def deco(fn):
        if kind:
            fn = visualize(kind)(fn)
        fn = instrument_task(fn)
        return prefect_task(**kwargs)(fn)
    return deco

def flow(**kwargs):
    def deco(fn):
        fn = instrument_flow(fn)
        return prefect_flow(**kwargs)(fn)
    return deco

def build_graph(flow_fn) -> Graph:
    # run flow in a dry mode if possible; as PoC we just call it
    flow_fn()
    return getattr(flow_fn, "_graph", Graph(id=flow_fn.__name__))
```

Примечание: это PoC-инструментация. Для ветвлений/подфлоу можно расширить через явные `edge()` вызовы или анализ аргументов и возвратов.

---

## Пример использования (в ноутбуке)

```python
from flowviz.adapters.prefect import flow, task, build_graph
from flowviz.core.model import NodeKind
from flowviz.renderers.mermaid import to_mermaid
from flowviz.jupyter.display import display_mermaid

@task(kind="input")
def fetch(): return {"ok": True, "value": 2}

@task(kind="decision")
def gate(d): return d["ok"]

@task(kind="processing")
def transform(d): return d["value"] * 2

@task(kind="output")
def sink(x): print("x =", x)

@flow
def my_flow():
    d = fetch()
    if gate(d):
        x = transform(d)
        sink(x)

g = build_graph(my_flow)
code = to_mermaid(g, direction="TD", theme="light")
display_mermaid(code)
```

---

## CLI (черновик)

```python
# flowviz/cli.py
import argparse, importlib
from flowviz.renderers.mermaid import to_mermaid
from flowviz.adapters.prefect import build_graph

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flow", required=True, help="module:function")
    ap.add_argument("--out", required=True, help="output .mmd")
    ap.add_argument("--dir", default="TD")
    args = ap.parse_args()

    mod_name, fn_name = args.flow.split(":")
    mod = importlib.import_module(mod_name)
    fn = getattr(mod, fn_name)
    g = build_graph(fn)
    code = to_mermaid(g, direction=args.dir)
    with open(args.out, "w") as f:
        f.write(code)

if __name__ == "__main__":
    main()
```

---

## pyproject.toml (минимум)

```toml
[project]
name = "flowviz"
version = "0.1.0"
description = "Adapter-based flow visualizer with Mermaid + Jupyter"
authors = [{name="...", email="..."}]
dependencies = ["prefect>=2.14", "ipython"]

[project.scripts]
flowviz = "flowviz.cli:main"

[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"
```

---

## Дорожная карта

- v0.1 PoC: Mermaid + Jupyter, `prefect` адаптер, ручные node-kind.
- v0.2: Ветвления/labels, subflow support, легенда, темы.
- v0.3: Экспорт в SVG/PNG, Graphviz, JSON schema графа.
- v0.4: Dagster/Temporal адаптеры.
- v0.5: Интеграция с mkdocs (плагин), snapshot-компонент в DevPortal.