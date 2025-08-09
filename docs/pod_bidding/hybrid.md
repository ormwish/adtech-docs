# Hybrid Pod Bidding

Комбинация фиксированной структуры и динамической адаптации.

```mermaid
flowchart TD
  Spec[Base Spec] --> Adjust{Real-time Adjust}
  Adjust --> Keep[Keep Slot]
  Adjust --> Shrink[Shrink Slot]
  Adjust --> Extend[Extend Slot]
```
