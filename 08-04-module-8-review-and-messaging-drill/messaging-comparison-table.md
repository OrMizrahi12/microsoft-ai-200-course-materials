# Exam AI-200 Messaging Comparison Table (Domain 3.1 + Redis Coordination)

Complete reference sheet for **Coppergate Freight Platform v8** (`Event & Message Flow`) and **Exam AI-200** objectives `D3.1.1` (Azure Service Bus) and `D3.1.2` (Azure Event Grid), contrasted with Module 7 (`07-02`) Azure Managed Redis messaging primitives.

---

## 1. Coppergate Freight Platform v8 — Event & Message Flow Map

```text
                      +------------------------------------------------------+
                      |        Coppergate Freight Platform v8 (Entra-Only)   |
                      +------------------------------------------------------+
                                                 |
       +-----------------------------------------+-----------------------------------------+
       |                                         |                                         |
       v                                         v                                         v
[Heavy Buffered Jobs]                 [Multi-Team Filtered Fan-Out]              [Reactive State-Change Alerts]
sb-coppergate26 (Standard)            sb-coppergate26 (Standard)                 egt-coppergate26 ($0.00/hr idle)
Queue: manifests                      Topic: shipment-events                     CloudEvents 1.0 + SystemAssigned MI
- PEEK_LOCK (PT30S)                   - sub-cold-priority (SqlFilter +           Subscription: tariff-rtm
- maxDeliveries: 3 (default 10)         SET tier='urgent', $Default deleted)     - type: Coppergate.Tariff.Updated
- CG-4822 crash -> attempt 2          - sub-rotterdam-ops (CorrelationFilter     - prefix: /tariffs/RTM/
- CG-9904 poison -> DLQ                 label RTM + port_code=RTM,               - adv: data.cold_chain BoolEquals true
  (MaxDeliveryCountExceeded)            $Default deleted)                        - Retries: 30 attempts / 1440 min (24h)
- Safe replay: send BEFORE complete   - sub-compliance-audit ($Default kept)     - Delivery: MI -> queue tariff-alerts
  -> active_count=0, dlq_count=0      - Wave CG-4821/4823/4824 -> 2 / 2 / 3      - 3 events -> 1 arrival (evt-t302-001)
                                                                                   clears tariff:T-302 immediately
                                                 |
                                                 v
                                  [Sub-Millisecond In-Memory Coordination]
                                  Azure Managed Redis (07-02)
                                  - Redis Streams: XADD / XREADGROUP / XACK / XAUTOCLAIM (durable log + crash recovery)
                                  - Redis Pub/Sub: PUBLISH / SUBSCRIBE (ephemeral live broadcast to online listeners)
```

---

## 2. Five-Way Exam AI-200 Messaging Comparison Matrix

| Dimension | Azure Service Bus Queue | Azure Service Bus Topic & Subscriptions | Azure Event Grid | Redis Streams (`07-02`) | Redis Pub/Sub (`07-02`) |
|---|---|---|---|---|---|
| **Primary Job** | Point-to-point reliable work items & commands (competing consumers) | One-to-many filtered brokered fan-out to independent teams | Push-based reactive state-change notifications (discrete facts) | Sub-millisecond durable in-memory log & consumer-group handoffs | Sub-millisecond ephemeral live broadcasts |
| **Delivery Model** | **Pull** (workers pull at their own pace; natural backpressure) | **Pull** (each subscription has its own independent pull queue) | **Push** (Event Grid pushes to webhooks, queues, or serverless handlers) | **Pull** (`XREADGROUP` by consumers inside a consumer group) | **Push** (in-memory broadcast to currently connected sockets) |
| **Delivery Guarantee** | At-least-once via `PEEK_LOCK` (default); at-most-once via `RECEIVE_AND_DELETE` | Independent `PEEK_LOCK` copy per matching subscription | At-least-once push with exponential backoff retries | At-least-once via Pending Entries List (PEL), `XACK`, and `XAUTOCLAIM` | At-most-once fire-and-forget (**offline listeners miss messages permanently**) |
| **Dead-Letter Mechanism** | Built-in replayable `$deadletterqueue` (`ServiceBusSubQueue.DEAD_LETTER`) after `MaxDeliveryCount` | Built-in replayable `$deadletterqueue` **per subscription** | Optional **Azure Storage blob container** (`deadLetterDestination`) after retry TTL/attempts expire | None built-in (application inspects `XPENDING` / `XAUTOCLAIM` delivery count) | None (messages are not stored) |
| **Max Payload Size** | `256 KB` (Basic/Standard) · **`100 MB`** (Premium) | `256 KB` (Standard) · **`100 MB`** (Premium) | `1 MB` max event size (`64 KB` billing increment) | Memory-bound (bounded with `XADD MAXLEN ~ N`) | Memory-bound (ephemeral frames) |
| **Tier & SKU Limits** | `Basic` (queues only, no topics) · `Standard` (`~$0.01/hr`, queues + topics) · `Premium` (dedicated, VNet, `100 MB`) | **Requires `Standard` or `Premium`** (**NOT supported on `Basic`**) | Pay-per-operation (**`$0.00/hr` idle**, first `100,000` ops/month free; up to `10M` events/sec) | Hourly cluster (`Balanced_B0`+, `EnterpriseCluster` proxy) | Hourly cluster (`Balanced_B0`+, `EnterpriseCluster` proxy) |
| **Filter Rules & Gotchas** | Single queue (no subscription filters; optional sessions for FIFO) | `SqlFilter` (flexible + optional SQL `SET` action), `CorrelationFilter` (fast hash match), `TrueFilter` (`$Default`). **Properties only — never inspects JSON body!** Delete `'$Default'` on filtered subs | `includedEventTypes`, `subjectBeginsWith` / `subjectEndsWith`, and `advancedFilters` (e.g., `data.cold_chain BoolEquals true` — **can inspect `data.*` payload fields**) | Filter by stream key or consumer-side routing | Channel name / pattern (`PSUBSCRIBE`) |
| **Retry & Ordering** | Worker-paced `lockDuration` (e.g., `PT30S`), default `MaxDeliveryCount = 10` (lab `3`), optional FIFO via Sessions | Independent per-subscription lock, delivery count, and optional Sessions | Exponential backoff up to **24 hours (`1440` min) or `30` attempts** (whichever comes first); no strict FIFO | Strict append-only ID order per stream; idle recovery via `XAUTOCLAIM` | No retries; connection order while online |
| **Passwordless Entra Auth** | `--disable-local-auth true` + `DefaultAzureCredential` (`Azure Service Bus Data Owner` / `Sender` / `Receiver`) | Same namespace RBAC (`Azure Service Bus Data Owner` / `Sender` / `Receiver`) | `properties.disableLocalAuth=true`, `--identity systemassigned`, `EventGrid Data Sender` (publisher) + destination RBAC (e.g., `Azure Service Bus Data Sender`) | `--access-keys-auth Disabled` + `redis-entraid` access policy assignment | `--access-keys-auth Disabled` + `redis-entraid` access policy assignment |
| **Coppergate v8 Role** | `manifests` (600 Monday jobs, `CG-4822` recovery, `CG-9904` DLQ replay) | `shipment-events` (`sub-cold-priority`, `sub-rotterdam-ops`, `sub-compliance-audit`) | `egt-coppergate26` (`tariff-rtm` -> `tariff-alerts` for `tariff:T-302` cache invalidation) | Fast colocated cache-worker handoffs surviving restarts (`07-02`) | Live ephemeral status pings when misses are acceptable (`07-02`) |

---

## 3. Four-Way Decision Rule (Exam AI-200 Quick Check)

1. **Need crash-safe, worker-paced buffering, ordered sessions, transactions, or a replayable broker dead-letter queue?** -> **Azure Service Bus Queue** (`Standard` or `Premium`).
2. **Need one published message copied to multiple independent downstream teams with per-team property filters or SQL actions?** -> **Azure Service Bus Topic & Subscriptions** (`Standard` or `Premium`, never `Basic`; delete `'$Default'` on filtered subscriptions).
3. **Need lightweight reactive state-change alerts pushed to handlers with zero polling, `CloudEvents 1.0`, and payload-field filtering?** -> **Azure Event Grid** (and pair Event Grid -> Service Bus Queue when downstream consumers also need durable worker-paced buffering).
4. **Need sub-millisecond in-memory worker handoffs inside an already-running Redis cluster that must survive worker restarts?** -> **Redis Streams** with consumer groups (`XREADGROUP`, `XACK`, `XAUTOCLAIM`); use **Redis Pub/Sub** only when offline listeners are allowed to miss messages.

---

## 4. Beliefs Refuted in Module 8 (`B13` & `B14`)

| ID | Common Misconception | What Actually Happens | Correct Design |
|---|---|---|---|
| **B13** (`08-01`) | *"If a worker crashes while processing a Service Bus message, the message is lost or retried forever."* | Only `RECEIVE_AND_DELETE` loses crashed messages. Under default `PEEK_LOCK`, abandoning or timing out a lock returns the message to another worker (e.g., `CG-4822` recovered on attempt 2), and poison payloads stop retrying at `MaxDeliveryCount` (`3` in lab, `10` default) and move to the Dead-Letter Queue with `MaxDeliveryCountExceeded`. | Keep `ServiceBusReceiveMode.PEEK_LOCK`, set a bounded `MaxDeliveryCount`, inspect `ServiceBusSubQueue.DEAD_LETTER`, repair payloads, and **send to the main queue BEFORE calling `complete_message()` on the DLQ copy**. |
| **B14** (`08-03`) | *"Event Grid and Service Bus do the same job, and Event Grid is simply the newer version."* | Event Grid is a push router with exponential retries (up to 24h / 30 attempts) and optional static Storage blob dead-lettering — it has no `PEEK_LOCK` and no worker-paced pull backpressure. Pushing heavy manifest jobs onto Event Grid hammers slow workers until events expire. | Use Event Grid for lightweight state-change notifications (`CloudEvents 1.0`) and Service Bus for durable buffered commands. Pair **Event Grid -> Service Bus Queue** (`tariff-alerts`) via Managed Identity whenever you want instant filtered push plus durable pull buffering. |

---

## 5. High-Frequency Exam AI-200 Look-Alike Traps

- **`Basic` vs `Standard` vs `Premium` Service Bus:**
  - `Basic`: queues only, `256 KB` max — **no Topics or Subscriptions**.
  - `Standard`: queues + topics/subscriptions, `256 KB` max, shared infrastructure (`~$0.01/hr`).
  - `Premium`: queues + topics/subscriptions, dedicated resources, VNet / Private Endpoints, up to **`100 MB`** messages.
- **Forgetting to delete `$Default` on filtered subscriptions:**
  - Every new Service Bus subscription starts with a `$Default` rule (`1=1`, `TrueFilter`). Service Bus evaluates rules with **logical OR**, so leaving `$Default` alongside a `SqlFilter` or `CorrelationFilter` lets **every message bypass your custom filter**. Always single-quote `'$Default'` in Bash and PowerShell so the shell does not expand `$Default` as an empty variable.
- **Filtering Service Bus messages on JSON body:**
  - Service Bus subscription filters (`SqlFilter` and `CorrelationFilter`) evaluate **system properties** (like `subject`/`label`, `correlation_id`, `content_type`) and **user `application_properties`** ONLY — **never the JSON body**. By contrast, Event Grid `--advanced-filter` CAN inspect `data.*` fields inside a CloudEvent JSON payload.
- **`CorrelationFilter` vs `SqlFilter`:**
  - Use **`CorrelationFilter`** for fast hash-table exact matching on properties/labels (highest throughput).
  - Use **`SqlFilter`** when you need comparisons (`>=`, `AND`, `OR`, `LIKE`) or a **SQL action** (`SET tier = 'urgent'`). `CorrelationFilter` does not run SQL actions.
- **`CloudEvents 1.0` vs legacy Event Grid Schema:**
  - Prefer **`CloudEvents 1.0`** (`cloudeventschemav1_0`, CNCF open standard: `specversion`, `id`, `source`, `type`, `subject`, `data`) for cross-platform interoperability and Exam AI-200 recommendations.
- **Verified CLI & Python SDK Gotchas (`08-01`–`08-03`):**
  - Always pass `--filter-type CorrelationFilter` explicitly to `az servicebus topic subscription rule create` when using `--label` or `--correlation-filter`.
  - Use `--identity systemassigned` on `az eventgrid topic create`, and disable local keys via `az resource update --ids "$TOPIC_ID" --set properties.disableLocalAuth=true`.
  - Event Grid boolean advanced filter operator is **`BoolEquals`** (`--advanced-filter data.cold_chain BoolEquals true`).
  - Import `CloudEvent` from **`azure.core.messaging`** (`from azure.core.messaging import CloudEvent`), not `azure.eventgrid`.
  - In `azure-servicebus`, `m.application_properties` returns AMQP keys and string values as **`bytes`** (`b"tier": b"urgent"`), and `m.delivery_count` is `0`-based (`0` on attempt 1, `1` on attempt 2).
