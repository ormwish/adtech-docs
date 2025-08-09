# Dynamic Pod Bidding

Гибкий подбор длительностей и позиций слотов в поде на основе спроса и правил.

```mermaid
flowchart TD
  A[Incoming Demand] --> B{Constraints}
  B -->|CPM/Second| C[Short Slots]
  B -->|Brand Safety| D[Skip Slot]
  B -->|Fill| E[Merge or Extend]
```
