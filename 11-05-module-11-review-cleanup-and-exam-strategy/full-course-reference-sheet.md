# Exam AI-200: Full-Course Quick Reference Sheet

Exam profile: 40-60 questions | 100 min (120 w/ labs) | Pass: 700
Open-book: Microsoft Learn split-screen enabled (timer keeps running)

## Four Official Exam Domains (Study Guide 2026-10-30)
- D1 (20-25%): Containers  - ACR, App Service, Container Apps, AKS
- D2 (25-30%): AI Data     - Cosmos DB, PostgreSQL pgvector, Redis
- D3 (20-25%): Integration - Service Bus, Event Grid, Functions, Web PubSub
- D4 (20-25%): Sec & Ops   - Key Vault, App Config, OpenTelemetry, KQL

## Six Coppergate Freight Architectural Models
1. Coppergate Cloud Platform    : 8 parts (Client -> Telemetry)
2. Container Hosting Ladder     : ACR -> App Service -> ACA -> AKS
3. Three-Tier AI Data           : Redis -> PostgreSQL -> Cosmos DB
4. Event & Message Flow         : Service Bus / DLQ / Event Grid / Functions
5. Zero-Secret Config Flow      : Managed Identity -> App Config -> Key Vault
6. Distributed Trace Pipeline   : traceparent -> Spans -> App Insights -> KQL

---


## 1. Domain 1: Develop Containerized Solutions on Azure (20–25%)

### Azure Container Registry (ACR) & ACR Tasks (`01-02`, `01-03`)
- **Cloud build (no local Docker daemon):** `az acr build -r <acr> -t triage-api:v1.0 .`
- **Multi-step task:** `az acr run -r <acr> -f acr-task.yaml .`
- **Immutable image versioning:** Always tag releases (`v1.0`, commit SHA) — never rely on mutable `latest` (**B1**).
- **Lock a released image:** `az acr repository update -n <acr> --image triage-api:v1.0 --write-enabled false --delete-enabled false`
- **ACR Tiers:**
  - `Basic`: low-cost entry tier for dev/learning (10 GiB included).
  - `Standard`: higher storage & throughput.
  - `Premium`: geo-replication, Private Link, content trust, customer-managed keys.

### Container Host Decision Rule (`01-04`, `02-01..04-04`)
| Host | Choose when | Key settings & commands |
|---|---|---|
| **Azure App Service** | Web API + local companion **sidecar container** over `localhost`, built-in TLS, minimal ops | `WEBSITES_PORT=8000`; `acrUseManagedIdentityCreds=true` + `AcrPull` RBAC; `az webapp sitecontainers` |
| **Azure Container Apps** | Serverless microservices, **scale-to-zero (`min-replicas 0`)**, **KEDA** HTTP/queue scaling, immutable **revisions** & canary traffic splitting, **Dynamic Sessions** for untrusted AI code | Revision modes: `Single` vs `Multiple`; probes: `startup` (slow boot), `readiness` (gates traffic), `liveness` (restarts frozen process); `az containerapp logs show --type console\|system` |
| **Azure Kubernetes Service (AKS)** | Full Kubernetes YAML control, custom `PersistentVolumeClaim` storage, custom networking/GPU nodes | `az aks create --attach-acr <acr>`; `ConfigMap` (plain), `Secret` (base64 != encrypted, **B6**), `PVC` (`managed-csi`, `ReadWriteOnce` needs `strategy: Recreate`) |

### AKS Four-Step Diagnostic Ladder (`04-03`, `04-04`)
1. `kubectl get pods` — spot `ImagePullBackOff` (registry/tag/RBAC) vs `CrashLoopBackOff` (runtime crash) vs `0/1 Running` (readiness probe).
2. `kubectl describe pod <pod>` — inspect **Events** for pull errors, missing ConfigMap/Secret, or failed probes.
3. `kubectl logs <pod> --previous` — read the crashed container's stdout/stderr before restart.
4. `kubectl get endpoints <svc>` — catch `1/1 Running` pods returning zero traffic due to a mismatched **pod selector**.

---

## 2. Domain 2: Develop AI Solutions Using Azure Data Services (25–30%)

### Three-Tier AI Data Decision Rule (`07-04`)
| Data Store | Best for | Key numbers, operators & commands |
|---|---|---|
| **Azure Cosmos DB for NoSQL** | Flexible JSON documents, global scale, session **agent memory** (`/sessionId`), **Change Feed** reactive updates, serverless `$0.00/hr` idle | Point read (`read_item(id, partition_key)`) ≈ **1 RU** (1 KB) vs SQL `WHERE c.id=` (**B7**); selective indexing policy excludes large text/embedding paths; composite indexes for multi-field `ORDER BY`; vector indexes: `flat`, `quantizedFlat`, `diskANN` (`VectorDistance()`); Change Feed tracks inserts/updates via continuation tokens — use **soft delete + TTL** for removals (**B9**). |
| **Azure Database for PostgreSQL (`pgvector`)** | Strict relational integrity (foreign keys, transactions), `JSONB`, SQL `WHERE` **metadata-filtered RAG** | Entra ID auth via `DefaultAzureCredential` + `psycopg`; distance operators: `<->` L2, `<=>` cosine distance, `<#>` inner product; **HNSW** (`m`, `ef_construction`, `hnsw.ef_search`) = faster + higher recall + more RAM; **IVFFlat** (`lists`, `probes`) = faster build + less RAM; verify plans with **`EXPLAIN ANALYZE`** (**B10**); size `shared_buffers` to hold HNSW in RAM and enable **PgBouncer** transaction pooling (**B11**). |
| **Azure Managed Redis** | Sub-5 ms **cache-aside**, **semantic cache** (`RediSearch` HNSW cosine + `@port` tag pre-filter), live notifications & durable worker streams | Entra ID via `redis-entraid` on TLS port `10000` (`EnterpriseCluster` proxy); pair TTL with **active cache invalidation** (`r.delete()`) on updates (**B12**); **Pub/Sub** = ephemeral fire-and-forget vs **Streams** = durable log + consumer groups (`XREADGROUP`, `XACK`, `XPENDING`, `XAUTOCLAIM`). |

### Cosmos DB Five Consistency Levels (`05-02`, Strongest -> Weakest)
1. **Strong** — linearizable reads; ~2x read RU & highest write latency (**B8**).
2. **Bounded Staleness** — lags by at most *K* versions or *T* time; ~2x read RU.
3. **Session** *(default)* — read-your-own-writes per session token; 1x read RU.
4. **Consistent Prefix** — never sees out-of-order writes; 1x read RU.
5. **Eventual** — lowest latency/cost; out-of-order reads possible.

---

## 3. Domain 3: Connect to and Consume Azure Services (20–25%)

### Messaging & Eventing Decision Rule (`08-01..08-04`)
| Service | Pattern & Guarantees | Key Limits & Exam Traps |
|---|---|---|
| **Service Bus Queue** | Pull-based point-to-point reliable work items; **peek-lock** + **Dead-Letter Queue (DLQ)** (**B13**) | `Basic` (queues only), `Standard` (queues + topics, 256 KB max msg), `Premium` (100 MB, VNet, dedicated); default `MaxDeliveryCount = 10` (Coppergate uses 3). |
| **Service Bus Topic** | Pull-based 1-to-many fan-out with independent subscriptions | **SQL filters** (flexible expressions) & **Correlation filters** (faster exact property match). |
| **Event Grid** | Push-based reactive state-change notifications (**not** a job queue — **B14**) | **CloudEvents 1.0** schema recommended; exponential retry up to **24 hours / 30 attempts**; dead-letter destination is an **Azure Storage blob container**. |
| **Redis Streams** | In-memory append-only log with consumer groups (`XAUTOCLAIM`) | Ultra-low-latency worker coordination; bounded by `MAXLEN ~ N`, not a compliance broker. |

### Azure Functions, MCP, Durable Functions & Web PubSub (`09-01..09-05`)
- **Python v2 programming model:** decorators (`@app.route`, `@app.service_bus_queue_trigger`, `@app.cosmos_db_trigger`, `@bp.mcp_tool_trigger`); **1 trigger** + **0..N bindings**; Blueprints split modules cleanly.
- **Hosting plans (refuting B15):**
  - `Classic Consumption (Y1)`: cold starts, **no** always-ready, **no** VNet, 10-min max timeout (Linux EOL Sep 30, 2028).
  - **`Flex Consumption (FC1)`** *(recommended serverless)*: scale-to-zero, per-function scaling, optional **always-ready instances**, **VNet integration**, 512/2048/4096 MB instances.
  - `Elastic Premium (EP)`: pre-warmed dedicated instances, VNet, unlimited duration, higher idle cost.
  - `Dedicated (App Service Plan)`: reuse existing always-on VMs.
- **Passwordless identity-based connections:** delete CLI-created `AzureWebJobsStorage` key string; set `AzureWebJobsStorage__accountName`, `ServiceBus__fullyQualifiedNamespace`, `Cosmos__accountEndpoint` + `__credential=managedidentity`; disable storage shared keys (`--allow-shared-key-access false`).
- **Serverless MCP & Durable Functions:** ExtensionBundle v4 hosts `@bp.mcp_tool_trigger` Streamable HTTP MCP tools alongside `azure-functions-durable` Fan-Out/Fan-In and `wait_for_external_event(...)` human approvals. **Orchestrators MUST be deterministic** (**B16**): use `context.current_utc_datetime`, `context.new_uuid()`, `context.is_replaying`, and put all I/O inside Activity functions!
- **Azure Web PubSub:** offloads persistent WebSockets from serverless Functions (`Free_F1` / `Standard`); isolate clients in scoped groups (`port-RTM` vs `port-HAM`), never `send_to_all`; persist state first so reconnecting clients catch up cleanly.

---

## 4. Domain 4: Secure, Monitor, and Troubleshoot Azure Solutions (20–25%)

### Azure Key Vault & Azure App Configuration (`10-01..10-04`)
- **Strict separation (refuting B18):**
  - **Key Vault:** secrets, keys, certificates behind **RBAC** (`--enable-rbac-authorization true`). Runtime role: **`Key Vault Secrets User`** (read); admin/rotation role: **`Key Vault Secrets Officer`**.
  - **App Configuration:** non-secret settings, **configuration labels** (`dev` / `prod`), live **feature flags** (`SemanticCache`), and **Key Vault references** (`application/vnd.microsoft.appconfig.keyvaultref+json;charset=utf-8` — stores a URI pointer only, **never** copies secret bytes!). Runtime requires **dual RBAC**: `App Configuration Data Reader` + `Key Vault Secrets User`.
- **Caching & Zero-Downtime Rotation (refuting B17):**
  - Cache retrieved secrets in memory with bounded TTL (e.g., 5 min) to avoid Key Vault throttling (`HTTP 429` at 4,000 GET/10 s) and latency spikes.
  - Always query **versionless secret URIs** (`get_secret("customs-api-token")` with no version ID), overlap `v1` + `v2` during rollout, and evict/refresh cache on `HTTP 401`.
  - **Soft-delete protection** (7–90 days, default 90, cannot be disabled) reserves deleted vault names globally until `az keyvault purge`; enable **purge protection** in production (irreversible!), keep it **OFF** in temporary labs.

### OpenTelemetry, KQL, Workbooks & Scheduled Alerts (`11-01..11-04`)
- **OpenTelemetry SDK (`azure-monitor-opentelemetry`):**
  - Call `configure_azure_monitor(credential=DefaultAzureCredential(...))` **before** instantiating `fastapi.FastAPI()`.
  - Grant **`Monitoring Metrics Publisher`** RBAC for passwordless Entra ID ingestion; store `appinsights-connection-string` in Key Vault.
  - Pass W3C **`traceparent`** across HTTP and Service Bus (`application_properties` returns `bytes` over AMQP — decode before `extract()`).
  - SpanKind mapping: `SERVER`/`CONSUMER` -> `requests`; `CLIENT`/`PRODUCER`/`INTERNAL` -> `dependencies`; `record_exception()` -> `exceptions`; root `logging` -> `traces`.
- **Coherent Sampling (refuting B19):**
  - Default distro sampler is `RateLimitedSampler(5.0)` traces/sec; `ApplicationInsightsSampler(0.25)` uses deterministic trace-ID hashing (0 orphans) and sets `_MS.sampleRate = 25.0` -> Application Insights stores `itemCount = 4` so `sum(itemCount)` stays accurate. Standard `ParentBased(TraceIdRatioBased(0.25))` omits `_MS.sampleRate` and undercounts by 4x.
  - Environment overrides: `OTEL_TRACES_SAMPLER` + `OTEL_TRACES_SAMPLER_ARG`.
- **KQL Queries & Dual Schema (refuting B20):**
  - Filter `timestamp > ago(...)` **first**. Use `(p50, p95, p99)=percentiles(duration, 50, 95, 99)` + `sum(itemCount)` — never trust `avg(duration)` alone!
  - Cross-table joins on `operation_Id`: specify **`join kind=inner`** or **`join kind=leftouter`** (avoid default `innerunique`, which drops duplicate left rows!).
  - **Application Insights vs Log Analytics Workspace schema:**
    - App Insights: `requests`, `dependencies`, `exceptions`, `traces` (`timestamp`, `duration`, `operation_Id`, `customDimensions`).
    - Log Analytics: `AppRequests`, `AppDependencies`, `AppExceptions`, `AppTraces` (`TimeGenerated`, `DurationMs`, `OperationId`, `Properties`).
- **Workbooks vs Dashboards vs Scheduled Query Alerts:**
  - **Azure Workbook:** interactive parameterized (`TimeRange`, `SlowMs`) KQL report for human triage (`Notebook/1.0`, deterministic UUID).
  - **Azure Dashboard:** static fixed wallboard tiles.
  - **Scheduled Query Alert:** unattended KQL rule (`requests | summarize p95=percentile(duration,95) by bin(timestamp,5m)` — omit hardcoded `ago()` so `--window-size 15m` controls lookback!), `--evaluation-frequency 5m`, `--severity 2`, `--auto-mitigate true`, wired to an **Action Group** with Common Alert Schema.

---

## 5. All 20 Broken Beliefs (`B1`–`B20`) Cheat Table

| ID | Developer Myth (WRONG) | Verified Azure Reality (RIGHT) | Lesson |
|---|---|---|---|
| **B1** | Tagging every build `latest` is fine | Use immutable version tags + ACR image locks | `01-03` |
| **B2** | `.env` in a private ACR image is safe | Inject runtime settings / Managed Identity; never bake secrets | `02-02` |
| **B3** | Running process means container is ready | Pair `startup`, `readiness`, and `liveness` probes | `03-02` |
| **B4** | CPU % is best for autoscaling AI workers | Use KEDA HTTP concurrency or Service Bus queue depth | `03-03` |
| **B5** | `exec()` with stripped imports is safe | Isolate untrusted AI code in ACA Dynamic Sessions | `03-04` |
| **B6** | K8s Secrets encrypt YAML keys automatically | K8s Secrets are base64; pair RBAC + Azure Key Vault | `04-02` |
| **B7** | `WHERE c.id=` costs the same RU as point read | Point read (`read_item`) ≈ 1 RU; SQL query costs ~2.8+ RU | `05-01` |
| **B8** | Strong consistency is always worth turning on | Strong doubles read RUs & adds write latency; Session is default | `05-02` |
| **B9** | Cosmos Change Feed emits hard delete events | Default Change Feed tracks inserts/updates; use soft delete + TTL | `05-04` |
| **B10** | HNSW always makes filtered vector SQL fast/exact | Selective `WHERE` filters cause post-filter drops; check `EXPLAIN ANALYZE` | `06-03` |
| **B11** | New PostgreSQL connection per request scales fine | TLS + fork overhead stalls bursts; use PgBouncer transaction pooling | `06-04` |
| **B12** | Redis TTL stops stale tariff rules | TTL expires lazily; actively `r.delete()` keys on rule updates | `07-01` |
| **B13** | Worker crash drops or loops Service Bus jobs | `PEEK_LOCK` unlocks on crash; DLQ isolates poison after `MaxDeliveryCount` | `08-01` |
| **B14** | Event Grid replaces Service Bus | Event Grid pushes lightweight events; Service Bus buffers reliable jobs | `08-03` |
| **B15** | Classic Consumption supports warm instances & VNet | Use Flex Consumption (`FC1`) for always-ready + VNet + scale-to-zero | `09-02` |
| **B16** | `datetime.now()` / HTTP in Durable orchestrator is fine | Orchestrators replay; use `context.current_utc_datetime` + Activities | `09-03` |
| **B17** | Fetching Key Vault on every request is safer | Cache secrets in memory (bounded TTL) to avoid HTTP 429 & latency | `10-01` |
| **B18** | App Configuration replaces Key Vault | Keep secrets in Key Vault; link via `keyvaultref+json` + dual RBAC | `10-03` |
| **B19** | `stdout` logs diagnose multi-service stalls | Use OpenTelemetry `traceparent` + coherent `ApplicationInsightsSampler` | `11-02` |
| **B20** | Average latency shows user responsiveness | Averages hide tail stalls; measure KQL `p95`/`p99` + `operation_Id` joins | `11-03` |
