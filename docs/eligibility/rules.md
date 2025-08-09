# Eligibility Rules

Правила допуска в торги/под.

- Content and category allow/deny lists
- Privacy compliance (GDPR/CPRA/COPPA)
- Device capabilities / ad format support
- Geo and brand-safety constraints

```mermaid
flowchart TD
  A[Opportunity] --> B{Checks}
  B -->|OK| C[Eligible]
  B -->|Fail| D[Reject]
```
