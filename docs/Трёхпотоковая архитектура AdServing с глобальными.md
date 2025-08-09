<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Трёхпотоковая архитектура AdServing с глобальными flow

Отличный подход к декомпозиции! Разделение на три независимых, но взаимодействующих потока даёт максимальную гибкость, масштабируемость и возможности для оптимизации каждого направления отдельно.

## Архитектурная схема

```mermaid
graph TB
    Events[Event Bus/Stream]
    AS[AdServing Engine - Global Process]
    
    subgraph "Flow 1: Client → Ad (Request Pipeline)"
        direction TB
        C1[Client Events] --> IA1[Inventory Adapter]
        IA1 --> EP1[Event Processing]
        EP1 --> TR1[Targeting & Rules]
        TR1 --> IE1[Inventory Enrichment]
        IE1 --> AS
    end
    
    subgraph "Flow 2: Ad → Client (Delivery Pipeline)"  
        direction TB
        AS --> AD1[Ad Decision]
        AD1 --> CR1[Creative Resolution]
        CR1 --> DF1[Delivery Formation]
        DF1 --> DP1[Delivery Pipeline]
        DP1 --> C2[Client Response]
    end
    
    subgraph "Flow 3: Decision Making (Contract Execution)"
        direction TB
        AS --> DM1[Decision Engine]
        DM1 --> CE1[Contract Evaluation]
        CE1 --> YO1[Yield Optimization] 
        YO1 --> CF1[Compliance & Fraud]
        CF1 --> MT1[Metrics & Telemetry]
        MT1 --> AS
    end
    
    Events -.-> C1
    Events -.-> AS  
    C2 -.-> Events
    MT1 -.-> Events
    
    AS <--> DM1
    DF1 <--> CF1
    TR1 <--> CE1
```


## Flow 1: Client → Ad (Request Pipeline)

**Цель**: Трансформация клиентских событий в структурированные запросы на рекламу

### Компоненты и логика

**Client Events Ingestion**

```python
@flow
def client_to_ad_flow(raw_event):
    # Нормализация входящих событий
    normalized = normalize_client_event(raw_event)
    
    # Inventory Adapter: enrichment и классификация
    enriched = inventory_enrichment(normalized)
    
    # Event Processing: фильтрация и validation
    processed = event_processing(enriched)
    
    # Targeting & Rules: применение бизнес-правил
    targeted = apply_targeting_rules(processed)
    
    # Формирование запроса в AdServing
    ad_request = format_ad_request(targeted)
    
    return submit_to_adserving(ad_request)
```

**Ключевые этапы:**

- **Event normalization**: switchroll, preroll, midroll → unified event schema
- **Inventory enrichment**: device, geo, content, user signals, privacy compliance
- **Business rules**: frequency caps, brand safety, geo restrictions
- **Request formation**: VAST parameters, deal IDs, pod specifications


## Flow 2: Ad → Client (Delivery Pipeline)

**Цель**: Преобразование рекламных решений в готовые для доставки форматы

### Компоненты и логика

**Ad Response Processing**

```python
@flow  
def ad_to_client_flow(ad_decision):
    # Creative Resolution: подготовка медиафайлов
    creative_pack = resolve_creatives(ad_decision)
    
    # Delivery Formation: выбор стратегии (CSAI/SSAI)
    delivery_plan = form_delivery_strategy(creative_pack)
    
    # Pipeline Execution: реализация доставки
    if delivery_plan.strategy == "CSAI":
        response = csai_delivery_pipeline(delivery_plan)
    elif delivery_plan.strategy == "SSAI":
        response = ssai_delivery_pipeline(delivery_plan)  
    else:
        response = hybrid_delivery_pipeline(delivery_plan)
    
    # Client Response Formation
    return format_client_response(response)
```

**Ключевые этапы:**

- **Creative resolution**: медиафайлы, companions, tracking URLs
- **Delivery strategy**: CSAI vs SSAI на основе context и performance
- **Format adaptation**: VAST XML, HLS manifest, ad pod structuring
- **Client response**: готовый payload для плеера


## Flow 3: Decision Making (Contract Execution)

**Цель**: Бизнес-логика монетизации, yield optimization, compliance

### Компоненты и логика

**Decision Engine Core**

```python
@flow
def decision_making_flow(ad_request, available_inventory):
    # Contract Evaluation: проверка deals, PMP, guaranteed  
    contracts = evaluate_contracts(ad_request)
    
    # Yield Optimization: максимизация дохода
    optimized_selection = yield_optimization(
        contracts, 
        available_inventory,
        historical_performance
    )
    
    # Compliance & Fraud: финальные проверки
    validated = compliance_validation(optimized_selection)
    
    # Decision Formation
    final_decision = {
        'selected_ads': validated.ads,
        'auction_data': validated.auction_info, 
        'billing_data': validated.billing,
        'tracking_config': generate_tracking_config(validated)
    }
    
    # Metrics & Telemetry
    log_decision_metrics(final_decision, ad_request)
    
    return final_decision
```

**Ключевые этапы:**

- **Contract evaluation**: PG deals, PMP, open auction eligibility
- **Yield optimization**: eCPM maximization, waterfall logic, diversification
- **Compliance checks**: brand safety, IVT/fraud, privacy regulations
- **Performance tracking**: decision logging, billing data, attribution


## AdServing как глобальный процесс

**AdServing Engine** выступает как центральный orchestrator и state management:

```python
class AdServingEngine:
    def __init__(self):
        self.inventory_cache = InventoryCache()
        self.decision_state = DecisionStateManager()
        self.delivery_orchestrator = DeliveryOrchestrator()
    
    async def process_ad_opportunity(self, client_request):
        # 1. Получаем enriched request из Flow 1
        request_id = client_request.correlation_id
        
        # 2. Запускаем Decision Making (Flow 3)
        decision = await self.run_decision_flow(client_request)
        
        # 3. Сохраняем состояние для трекинга
        await self.decision_state.store(request_id, decision)
        
        # 4. Запускаем Delivery Pipeline (Flow 2) 
        delivery_result = await self.run_delivery_flow(decision)
        
        # 5. Возвращаем результат и логируем
        await self.log_completion(request_id, delivery_result)
        return delivery_result
    
    async def run_decision_flow(self, request):
        return await decision_making_flow.submit(
            request, 
            self.inventory_cache.get_available(request.targeting)
        )
    
    async def run_delivery_flow(self, decision):
        return await ad_to_client_flow.submit(decision)
```


## Event Bus как связующий слой

**Events координируют все flow и обеспечивают observability:**

```yaml
# Event Schema для inter-flow communication
event_types:
  # Flow 1 → AdServing
  - client.request.formed
  - inventory.enriched
  - targeting.applied
  
  # AdServing → Flow 3  
  - decision.requested
  - contracts.evaluated
  - yield.optimized
  
  # Flow 3 → Flow 2
  - decision.finalized
  - creative.resolved
  - delivery.planned
  
  # Flow 2 → Client + Telemetry
  - ad.delivered 
  - tracking.configured
  - response.sent
  
  # Cross-flow events
  - error.occurred
  - timeout.reached
  - fallback.triggered
```


## Практические преимущества архитектуры

### Независимая масштабируемость

- **Flow 1** масштабируется под event ingestion volume
- **Flow 2** масштабируется под delivery throughput
- **Flow 3** масштабируется под decision complexity


### Fault isolation

- Сбой в delivery не влияет на decision making
- Проблемы с inventory enrichment не блокируют contract evaluation
- Каждый flow имеет собственные retry/fallback стратегии


### A/B testing и optimization

- Тестирование targeting rules в Flow 1 независимо от delivery
- Эксперименты с delivery strategies в Flow 2
- Yield optimization в Flow 3 без влияния на client experience


### Observability и debugging

- Сквозной correlation_id через все flow
- Детальные метрики по каждому этапу
- Простая диагностика bottleneck'ов и проблемных компонентов

Такая архитектура даёт максимальную гибкость для сложных ad serving сценариев при сохранении промышленной надёжности и возможности глубокой оптимизации каждого направления!

