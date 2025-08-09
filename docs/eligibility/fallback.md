# Fallback Strategies

Что делать при нехватке спроса, нарушении правил или SLA.

- Waterfall к альтернативным источникам
- House ads / promos
- Подстройка структуры пода

```mermaid
flowchart TD
  A[Decision Fail] --> B{Fallback Policy}
  B --> W[Waterfall]
  B --> H[House Ad]
  B --> R[Reshape Pod]
```
