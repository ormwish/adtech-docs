# Pod-level Inventory Splitting

Под-уровень (ad pod) задаёт структуру и последовательность слотов в одном рекламном блоке.

## YAML snippet
```yaml
video:
  podid: pod_1
  slotinpod: 1
  maxseq: 4
  mincpmpersec: 0.50
  rqddurs: [15, 30, 30, 15]
```

## Diagram
```mermaid
flowchart TD
  P[Pod Opportunity] --> D{Split by Duration / Rules}
  D --> S1[Slot #1]
  D --> S2[Slot #2]
  D --> S3[Slot #3]
  D --> S4[Slot #4]
```
