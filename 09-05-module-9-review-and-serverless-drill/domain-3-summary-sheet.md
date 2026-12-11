# Exam AI-200 Domain 3 Summary Sheet (Messaging, Eventing, Serverless & Real-Time Streaming)

Complete consolidated reference sheet for **Coppergate Cloud Platform v9** (`Event & Message Flow` — all six legs complete) and **Exam AI-200 Domain 3** objectives **`D3.1.1`** (Azure Service Bus), **`D3.1.2`** (Azure Event Grid), **`D3.2.1`** (Azure Functions triggers/bindings, MCP servers, Durable Functions, Azure Web PubSub), and **`D3.2.2`** (Azure Functions hosting plans & passwordless Managed Identity deployment).

---

## 1. Coppergate Cloud Platform v9 — Completed Domain 3 Integration Map

```text
                      +-----------------------------------------------------------------+
                      |      Coppergate Cloud Platform v9 — Domain 3 (Entra-Only)       |
                      +-----------------------------------------------------------------+
                                                       |
     +-------------------------------------------------+-------------------------------------------------+
     |                                                 |                                                 |
     v                                                 v                                                 v
[1. Reactive Alerts]                         [2. Durable Messaging]                          [3. Serverless Compute]
Azure Event Grid                             Azure Service Bus (Standard)                    Azure Functions (Flex FC1)
egt-coppergate26 ($0.00/hr)                  sb-coppergate26 (~$0.01/hr)                     func-coppergate26 ($0.00/hr idle)
- CloudEvents 1.0 + MI                       - Queue: manifests (PEEK_LOCK,                  - Python 3.12 v2 Blueprints
- Push tariff T-302 changes                    PT30S, maxDeliveries 3, DLQ)                  - 1 trigger + 0..N bindings
- Retries: 30 attempts / 24h                 - Topic: shipment-events                        - Deleted AzureWebJobsStorage
- Filters on type/subject/data.*               (SqlFilter + SET tier='urgent',               - Identity-based hostnames
- Delivers -> tariff-alerts                     CorrelationFilter, $Default                    + storage shared keys OFF
                                                deleted on filtered subs)                    - HTTP 400 skips SB output
                                                       |                                     - HTTP 202 -> SB -> Cosmos (1 RU)
                                                       v                                                 |
                                    +------------------+------------------+                              |
                                    |                                     |                              |
                                    v                                     v                              v
                     [4. AI Tools & Long Workflows]              [5. Live Client Streaming]
                     ExtensionBundle v4 (DFApp)                  Azure Web PubSub (Free_F1 $0.00/hr)
                     - @bp.mcp_tool_trigger                      wps-coppergate26 (disableLocalAuth=true)
                       /runtime/webhooks/mcp                     - Web PubSub Service Owner RBAC (:generateToken)
                       coppergate-tariffs (lookup_tariff T-302)  - Subprotocol: json.webpubsub.azure.v1
                     - Durable Functions Fan-Out/Fan-In          - Scoped read-only port-RTM token (15 min)
                       + wait_for_external_event(OfficerApproval)- Isolates port-HAM (Other: 0)
                       above $25,000 ($42,000 CG-4821)           - Persist-first /api/state/port-RTM catch-up
                     - Deterministic replay clock                  recovers offline Stage 3 -> live Stage 4
                       (context.current_utc_datetime)
```

---

## 2. Domain 3 Five-Service Decision Matrix

| Service | Delivery / Execution Model | Primary Job in Coppergate v9 | Exam AI-200 Trigger Cue | Passwordless Auth & Cost |
|---|---|---|---|---|
| **Azure Event Grid** (`08-03`) | Push with exponential retries (up to `30` attempts / `24 h`) + optional Storage blob dead-letter | Reactive tariff `T-302` state-change notifications (`CloudEvents 1.0`) filtered on `type`, `subject`, and `data.*` | *"Notify subscribers on discrete state changes without polling"* | `disableLocalAuth=true`, `SystemAssigned` MI, `EventGrid Data Sender`; **`$0.00/hr` idle** |
| **Azure Service Bus** (`08-01`, `08-02`) | Pull with `PEEK_LOCK`, bounded `MaxDeliveryCount`, built-in replayable `$deadletterqueue`, optional FIFO Sessions | Heavy 600-manifest queue buffering (`manifests`) & filtered multi-team fan-out (`shipment-events` topic) | *"Reliable work queues, crash recovery, DLQ replay, or filtered multi-team copies"* | `--disable-local-auth true`, `Azure Service Bus Data Owner`/`Sender`/`Receiver`; `Standard ~$0.01/hr` |
| **Azure Functions** (`09-01`, `09-02`) | Event-driven serverless compute (1 trigger + 0..N declarative bindings) | Stateless triage HTTP edge (`HTTP 400` validation skip), Service Bus worker, Cosmos DB Change Feed sync | *"Run small Python event handlers on demand with declarative bindings"* | `Flex Consumption (FC1)`, delete `AzureWebJobsStorage`, `__credential=managedidentity`, `--allow-shared-key-access false`; **`$0.00/hr` idle** |
| **MCP Server & Durable Functions** (`09-03`) | Streamable HTTP JSON-RPC `/runtime/webhooks/mcp` + checkpointed replay orchestration (`DFApp`) | Expose live `lookup_tariff` (`T-302`) to AI models; Fan-Out/Fan-In + `$25,000` human approval pause with durable timer | *"AI-discoverable serverless tools"* or *"long-running fan-out / human-in-the-loop pause without paying idle compute"* | Stable ExtensionBundle v4; `mcp_extension` system key in cloud; Azurite locally / Storage MI in cloud |
| **Azure Web PubSub** (`09-04`) | Managed persistent WebSockets (`json.webpubsub.azure.v1`) decoupled from serverless handlers | Stream live Rotterdam clearance milestones to browsers with `port-RTM` vs `port-HAM` group isolation + reconnect catch-up | *"Push real-time updates from serverless Functions to browser groups without polling or raw sockets"* | `az webpubsub update --disable-local-auth true`, `Web PubSub Service Owner` RBAC calling `:generateToken`; **`Free_F1 $0.00/hr`** |

---

## 3. Azure Functions Hosting Plans (`D3.2.2`)

| Capability | Classic Consumption (`Y1`) | Flex Consumption (`FC1`) — Recommended | Elastic Premium (`EP1`–`EP3`) | Dedicated (App Service Plan) |
|---|---|---|---|---|
| **Scale to zero (`$0` idle)** | Yes | **Yes** (when `alwaysReady: []`) | No (min 1 pre-warmed VM 24/7) | No (fixed VMs billed 24/7) |
| **Always-ready warm instances** | **No** (CLI rejects `--always-ready-instances`) | **Yes** (`http`, `durable`, `function:<name>`) | Yes (pre-warmed VMs) | Yes (**enable Always On** for non-HTTP triggers) |
| **VNet integration** | **No** (blocks VNet & private storage) | **Yes** (delegated subnet `Microsoft.App/environments`) | **Yes** (VNet + Private Endpoints) | **Yes** (tier-dependent) |
| **Per-function scaling** | No (app-wide scaling) | **Yes** (independent per trigger/group) | No (app-level worker scale) | Manual / App Service autoscale |
| **Instance memory** | Fixed `1.5 GB` | Selectable `512 MB`, `2048 MB` (default), `4096 MB` | `3.5 GB` (`EP1`) to `14 GB` (`EP3`) | Matches App Service Plan SKU |
| **Max scale-out** | `100` (Linux) / `200` (Windows) | Configurable `1` to `1,000` | Up to `100` | Plan SKU ceiling |
| **Default / Max timeout** | `5 min` / **`10 min` hard cap** | `30 min` / Unbounded (`230 s` HTTP) | `30 min` / Unbounded (`230 s` HTTP) | `30 min` / Unbounded (`230 s` HTTP) |
| **Lifecycle & OS notes** | Linux Consumption **EOL Sep 30, 2028**; no custom containers | Linux Python 3.12+ & preview registry images | Linux & Windows; custom containers | Linux & Windows; custom containers |

---

## 4. Python v2 Triggers, Bindings & Identity-Based Connection Rules

### Trigger & Binding Rules (`09-01`)
- **Exactly ONE trigger per function** starts execution (`@app.route`, `@bp.service_bus_queue_trigger`, `@bp.cosmos_db_trigger`, `@bp.mcp_tool_trigger`, `@bp.orchestration_trigger`, `@bp.activity_trigger`).
- **Zero or more input/output bindings** connect external services declaratively (`@app.service_bus_queue_output`, `@bp.cosmos_db_output`) — leaving an `Out` binding unset (e.g., returning `HTTP 400` on malformed `CG-9904`) skips the downstream write cleanly.
- **Blueprints (`func.Blueprint()` / `df.Blueprint()`)** split functions cleanly across files (`function_app.py` + `triggers_bp.py` or `mcp_tariff_server.py` + `durable_clearance.py`) and register via `app.register_functions(bp)`.
- **Cosmos DB Change Feed + Data-Plane RBAC:** `"Cosmos DB Built-in Data Contributor"` does **not** permit control-plane container creation — pre-create `leases` via Azure CLI and set `create_if_not_exists=False` and `create_lease_container_if_not_exists=False`.

### Passwordless Identity-Based Connection Settings (`09-02`)
> **Critical Azure CLI catch:** Even with `--deployment-storage-auth-type SystemAssignedIdentity`, `az functionapp create` still writes a key-based `AzureWebJobsStorage` connection string. Always **delete `AzureWebJobsStorage`**, apply the double-underscore identity settings, and run `az storage account update --allow-shared-key-access false`.

| Backing Service | Managed Identity RBAC Role(s) | App Settings (Double-Underscore Suffixes) |
|---|---|---|
| **Host & Deploy Storage** (`stcoppergatefn26`) | `Storage Blob Data Owner`, `Storage Queue Data Contributor`, `Storage Table Data Contributor` (+ `Storage Blob Data Contributor` for deploy) | Delete `AzureWebJobsStorage`; set `AzureWebJobsStorage__accountName` + `AzureWebJobsStorage__credential=managedidentity` |
| **Azure Service Bus** (`sb-coppergate26`) | `Azure Service Bus Data Owner` (or separate `Data Sender` / `Data Receiver`) | `ServiceBus__fullyQualifiedNamespace=<ns>.servicebus.windows.net` + `ServiceBus__credential=managedidentity` |
| **Azure Cosmos DB** (`cosmos-coppergate26`) | `Cosmos DB Built-in Data Contributor` (`--scope "/"`) | `Cosmos__accountEndpoint=https://<acct>.documents.azure.com/` + `Cosmos__credential=managedidentity` |

---

## 5. MCP Servers, Durable Functions Determinism & Web PubSub Rules

### Serverless MCP Server (`09-03`)
- Stable `Microsoft.Azure.Functions.ExtensionBundle` `[4.*, 5.0.0)` hosts both `@bp.mcp_tool_trigger` and Durable Functions in one `DFApp`.
- Configure `"extensions": {"mcp": {"serverName": "coppergate-tariffs", "serverVersion": "1.0.0"}}` in `host.json`.
- Clients connect via **Streamable HTTP** JSON-RPC 2.0 to `/runtime/webhooks/mcp` (`initialize` -> `notifications/initialized` -> `tools/list` -> `tools/call`). In Azure, protect with the `mcp_extension` system key.

### Durable Functions Orchestrator Determinism (`09-03`)
- **Parameter rule (`azure-functions-durable`):** `@bp.orchestration_trigger(context_name="context")` requires the Python parameter to be literally named `context`.
- **Fan-Out / Fan-In:** launch activities in parallel and wait with `yield context.task_all([t1, t2])`.
- **Human Interaction + Timeout:** race `context.wait_for_external_event("OfficerApproval")` against `context.create_timer(...)` using `yield context.task_any([approval, timer])`, and always call `timer.cancel()` if the human event wins.
- **Strict Replay Rules (Never break these inside an orchestrator):**
  - **NEVER** call `datetime.now()` -> **ALWAYS** use `context.current_utc_datetime`.
  - **NEVER** call `uuid.uuid4()` -> **ALWAYS** use `context.new_uuid()`.
  - **NEVER** call `random`, sleep loops, or direct HTTP/database/file I/O -> **ALWAYS** isolate side effects inside `yield context.call_activity(...)`.
  - **ALWAYS** guard production orchestrator logging with `if not context.is_replaying:` so replays do not emit duplicate logs.

### Azure Web PubSub Streaming & Recovery (`09-04`)
- `--disable-local-auth true` lives on **`az webpubsub update`** (not `create`). Assign **`Web PubSub Service Owner`** RBAC so `DefaultAzureCredential` calls the authenticated REST `:generateToken` endpoint instead of local HMAC key signing.
- Issue **short-lived, read-only, group-scoped tokens** (`groups=["port-RTM"]`, `roles=["webpubsub.joinLeaveGroup.port-RTM"]`, `minutes_to_expire=15`) — omit `webpubsub.sendToGroup` so browsers cannot spoof events and never use `send_to_all` when ports/tenants must stay isolated.
- **Persist-first disconnect recovery:** live WebSockets do not buffer messages for offline browsers. Always save milestones to backend state (`record_event`) **before** calling `wps.send_to_group(...)`, and reconcile `GET /api/state/<group>` with `seq` deduplication inside `ws.onopen` on reconnect.

---

## 6. Domain 3 Beliefs Refuted (`B13`–`B16`)

| ID | Developer Misconception | What Actually Happens | Correct Exam AI-200 Design |
|---|---|---|---|
| **B13** (`08-01`) | *"If a worker crashes on a Service Bus message, it is lost or retried forever."* | `PEEK_LOCK` returns abandoned/expired messages for retry (`CG-4822` attempt 2), and poison payloads stop at `MaxDeliveryCount` (`3`/`10`) and move to `$deadletterqueue`. | Keep `PEEK_LOCK`, bound `MaxDeliveryCount`, repair DLQ payloads, and **send to main queue BEFORE completing the DLQ copy**. |
| **B14** (`08-03`) | *"Event Grid and Service Bus do the same job; Event Grid is just newer."* | Event Grid is a push router with exponential retries (`24 h` / `30` attempts) and static Storage blob dead-letter — no `PEEK_LOCK` or worker pull backpressure. | Use Event Grid for lightweight `CloudEvents 1.0` alerts and Service Bus for durable buffered jobs; pair **Event Grid -> Service Bus Queue** when both are needed. |
| **B15** (`09-02`) | *"Classic Consumption keeps warm instances ready and supports VNet out of the box."* | Classic Consumption (`Y1`) rejects `--always-ready-instances`, blocks VNet integration, caps runs at 10 min, and Linux Consumption reaches EOL Sep 30, 2028. | Choose **Flex Consumption (`FC1`)** for serverless zero-idle scale + optional `alwaysReady` + VNet + identity-based connections with storage shared keys disabled. |
| **B16** (`09-03`) | *"Calling `datetime.now()` or HTTP directly inside a Durable orchestrator is fine."* | Orchestrators replay from top to bottom on every checkpoint wake-up — `datetime.now()` drifts on every replay and direct HTTP repeats side effects. | Use `context.current_utc_datetime`, `context.new_uuid()`, and isolate all I/O inside `yield context.call_activity(...)`. |

---

## 7. High-Frequency Exam AI-200 Domain 3 Look-Alike Traps

1. **Service Bus `$Default` rule trap:** Service Bus evaluates subscription rules with **logical OR**, so forgetting to delete `'$Default'` (`1=1`) lets every message bypass your `SqlFilter` or `CorrelationFilter`. And Service Bus filters inspect **headers/application properties only** (never JSON body), whereas Event Grid `--advanced-filter` CAN inspect `data.*` payload fields.
2. **Classic Consumption (`Y1`) vs Flex Consumption (`FC1`) vs Elastic Premium (`EP1`):** Serverless + VNet + optional warm instances -> **`FC1`**; guaranteed zero cold starts on dedicated VMs or Windows + custom containers -> **`EP1`**; fixed existing App Service VMs -> **Dedicated** (with **Always On** enabled).
3. **Stateless HTTP Function vs Durable Functions:** Never sleep inside an HTTP-triggered function waiting hours for human approval (`230 s` HTTP timeout + wasted compute); use Durable Functions `wait_for_external_event` + durable timer.
4. **Web PubSub vs Polling vs Raw WebSockets in Functions:** Serverless Functions recycle and time out, dropping raw WebSockets; polling Cosmos DB burns RUs and adds lag; Web PubSub offloads persistent sockets at `$0.00/hr` (`Free_F1`) with scoped groups (`send_to_group`, never `send_to_all` for multi-port isolation).
