# Session-level Inventory Splitting

Разделение инвентаря в пределах пользовательской сессии для контроля частоты, разнообразия и качества опыта.

## Considerations
- Frequency capping на уровне пользователя/домохозяйства
- Diversity: creative deduplication, category rotation
- Контекст: жанр, устройство, таймслот

## Diagram
```mermaid
flowchart TD
  S[Session Start] --> E{Eligibility & Caps}
  E -->|allow| POD[Create Pod]
  E -->|deny| ALT[Fallback]
```
