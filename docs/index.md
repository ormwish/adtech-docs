# AdTech Inventory Splitting Docs

Добро пожаловать! Здесь собраны интерактивные материалы по Inventory Splitting и логике Ad Pod.

- Inventory: разрезы на уровне запроса, пода и сессии
- Pod Bidding: стратегии структурированного, динамического и гибридного подсплита
- Eligibility: правила допуска и fallback-поведение

```mermaid
flowchart TD
  A[User Request] --> B{Inventory Split Decision}
  B -->|Request-Level| C[App Monetization]
  B -->|Pod-Level| D[Media Owner]
```
