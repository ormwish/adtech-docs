# Structured Pod Bidding

Детерминированная структура пода: фиксированные позиции и длительности.

- Подходит для премиальных инвентарей
- Облегчает прогнозирование eCPM и pacing

```mermaid
flowchart LR
  A[Pod Spec] --> B[Slot 1 (15s)] --> C[Slot 2 (30s)] --> D[Slot 3 (30s)] --> E[Slot 4 (15s)]
```
