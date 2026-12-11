# Lesson 09-03: Expose AI Tools as a Serverless MCP Server and Orchestrate Durable Functions

Expose Coppergate Freight's tariff rule `T-302` (`6.2%` EU cold-chain surcharge) through a **serverless Model Context Protocol (MCP) server** on Azure Functions and trace a **Durable Functions** clearance workflow with **Fan-Out / Fan-In**, a **$25,000 human customs-officer approval pause**, a **durable timeout timer**, and **live four-replay determinism verification** — 100% locally against **Azurite** with zero Azure cloud spend.

## Files Included

- `host.json` — Configures stable `Microsoft.Azure.Functions.ExtensionBundle` `[4.*, 5.0.0)` hosting both `extensions.durableTask` (`CoppergateHub`) and `extensions.mcp` (`coppergate-tariffs` v`1.0.0`), plus clean user-category log filtering.
- `local.settings.example.json` — Local Azurite emulator storage setting (`UseDevelopmentStorage=true`) and Python worker runtime.
- `requirements.txt` — Minimal Python dependencies (`azure-functions`, `azure-functions-durable`).
- `function_app.py` — `df.DFApp` entry point registering all four Blueprints plus the compact `GET /api/status/{iid}` endpoint.
- `mcp_tariff_server.py` — Serverless MCP tool trigger (`@bp.mcp_tool_trigger`) exposing `lookup_tariff` with structured JSON `tool_properties`.
- `durable_clearance.py` — Deterministic orchestrator function (`@bp.orchestration_trigger`) running parallel Fan-Out/Fan-In checks (`context.task_all`), the `$25,000` auto-approve cutoff, `wait_for_external_event("OfficerApproval")` raced against `create_timer` via `context.task_any`, and side-by-side logging of `datetime.now()` versus `context.current_utc_datetime`.
- `clearance_activities.py` — Isolated `@bp.activity_trigger` workers (`check_tariff` at 1.2 s and `check_coldchain` at 0.6 s).
- `clearance_http.py` — Durable HTTP client routes (`POST /api/clearance` and `POST /api/approve/{iid}`) accepting friendly non-GUID instance IDs.
- `test_mcp.py` — Zero-dependency Python Streamable HTTP JSON-RPC 2.0 MCP client running `initialize` -> `notifications/initialized` -> `tools/list` -> `tools/call`.

## Prerequisites

- **Azure Functions Core Tools v4** (`func 4.17.0+`), **Azurite** (`3.38.0+`), and **Python 3.12** (installed in Lesson `09-01`).
- Copy all 9 code and config files from this folder into `~/coppergate/workflows/`.

---

## Step 1: Create the Virtual Environment and Start Azurite + `func start`

### Linux / macOS (Bash)
```bash
cd ~/coppergate/workflows
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check -r requirements.txt
cp local.settings.example.json local.settings.json

azurite --silent --location /tmp/azurite-wf > /dev/null 2>&1 &
func start --port 7071 > /tmp/func-wf.log 2>&1 &
```

### Windows (PowerShell)
```powershell
cd ~/coppergate/workflows
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -q --disable-pip-version-check -r requirements.txt
Copy-Item local.settings.example.json local.settings.json

Start-Process azurite -ArgumentList "--silent","--location","$env:TEMP\azurite-wf"
func start --port 7071
```

Confirm all seven triggers register cleanly (`grep -v '^$' /tmp/func-wf.log | head -n 12`):
- `approve_clearance: [POST] http://localhost:7071/api/approve/{iid}`
- `get_clearance: [GET] http://localhost:7071/api/status/{iid}`
- `start_clearance: [POST] http://localhost:7071/api/clearance`
- `check_coldchain: activityTrigger`
- `check_tariff: activityTrigger`
- `clearance_orchestrator: orchestrationTrigger`
- `lookup_tariff: mcpToolTrigger`

> **Production note:** Stable `Microsoft.Azure.Functions.ExtensionBundle` `[4.*, 5.0.0)` supports both `mcpToolTrigger` and `durableTask` in the same Python v2 `DFApp`. When deployed to Azure Flex Consumption, remote MCP clients authenticate with the `mcp_extension` system key.

---

## Step 2: Discover and Invoke the Serverless MCP Tool over Streamable HTTP

`test_mcp.py` runs the standard MCP JSON-RPC 2.0 handshake (`initialize` -> `notifications/initialized` -> `tools/list` -> `tools/call`) against `http://localhost:7071/runtime/webhooks/mcp`:

```bash
python3 test_mcp.py
grep 'mcp-tool' /tmp/func-wf.log | sed 's/^\[[^]]*\] //'
```

Expected output:
```text
server: coppergate-tariffs tools: ['lookup_tariff']
out: {"tariff_code": "T-302", "port": "RTM", "surcharge": "6.2%", "note": "EU cold-chain"}
[mcp-tool] lookup_tariff T-302 -> 6.2%
```

*(To connect from VS Code or any MCP-compatible client, point `.vscode/mcp.json` at `"url": "http://localhost:7071/runtime/webhooks/mcp"`.)*

---

## Step 3: Baseline Trace — Auto-Approved Cargo `CG-4823` (`$12,000 <= $25,000`)

Start a clearance workflow below Coppergate Freight's `$25,000` human-review threshold using a friendly non-GUID instance ID (`wf-cg4823-01`):

```bash
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/clearance \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4823","port":"RTM","value":12000,"instanceId":"wf-cg4823-01"}'
sleep 5
curl -s http://localhost:7071/api/status/wf-cg4823-01; echo
```

Expected output:
```text
{"id": "wf-cg4823-01", "state": "Started"}
HTTP=202
{"state": "Completed", "decision": "AutoApproved", "tariff": "6.2%"}
```

---

## Step 4: High-Value Trace — Pause `$42,000` Vaccine Manifest `CG-4821`

Because `$42,000` exceeds `$25,000`, `clearance_orchestrator` runs both parallel checks (`check_tariff` and `check_coldchain`), checkpoints them in Azurite, and unloads from memory at zero idle compute while waiting for `OfficerApproval` (raced against a 5-minute durable timer):

```bash
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/clearance \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4821","port":"RTM","value":42000,"instanceId":"wf-cg4821-01"}'
sleep 4
curl -s http://localhost:7071/api/status/wf-cg4821-01; echo
```

Expected output (paused while waiting for Maya Lin):
```text
{"id": "wf-cg4821-01", "state": "Started"}
HTTP=202
{"state": "Running"}
```

---

## Step 5: Approve `CG-4821` and Inspect the Four-Replay Determinism Proof

Deliver Maya Lin's `OfficerApproval` external event, confirm completion, and inspect the live replay trace:

```bash
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/approve/wf-cg4821-01 \
  -H "Content-Type: application/json" \
  -d '{"officer":"Maya Lin","decision":"Approved"}'
sleep 3
curl -s http://localhost:7071/api/status/wf-cg4821-01; echo
grep "CG-4821" /tmp/func-wf.log | sed 's/^\[[^]]*\] //'
```

Expected output (exact clock values vary; notice `bad=...` drifts on all 4 replays while `safe=...` stays identically pinned and each `[activity]` runs once):
```text
{"id": "wf-cg4821-01", "event": "OfficerApproval"}
HTTP=202
{"state": "Completed", "decision": "Approved", "tariff": "6.2%", "safe": "14:28:45.100"}
[orch] CG-4821 replay=False bad=14:28:45.102 safe=14:28:45.100
[activity] CG-4821 check_coldchain -> +2..+8C OK
[orch] CG-4821 replay=True  bad=14:28:45.746 safe=14:28:45.100
[activity] CG-4821 check_tariff -> T-302 6.2%
[orch] CG-4821 replay=True  bad=14:28:46.337 safe=14:28:45.100
[orch] CG-4821 replay=True  bad=14:29:09.559 safe=14:28:45.100
```

---

## Exam AI-200 Quick Check: Trigger Selection & Determinism Rules

| Pattern | When to Choose | Key Exam Details |
|---|---|---|
| **MCP Tool Trigger** (`@bp.mcp_tool_trigger`) | AI models need to discover tool parameters and invoke live serverless backend functions through a standard protocol | Streamable HTTP JSON-RPC (`/runtime/webhooks/mcp`), structured `tool_properties`, secured in Azure with the `mcp_extension` system key |
| **Durable Functions Orchestrator** (`@bp.orchestration_trigger`) | Multi-step workflows with Fan-Out/Fan-In (`context.task_all`), durable timers (`create_timer` + `tm.cancel()`), retries, or multi-hour human pauses (`wait_for_external_event`) | Checkpointed storage keeps idle compute at `$0`; parameter must be named `context`; activities isolate all side effects |
| **Plain Stateless HTTP Trigger** (`@app.route`) | Fast single-request webhooks or synchronous APIs needing no workflow history or AI tool discovery | Skips storage checkpointing overhead for minimal latency |

### Four Strict Orchestrator Determinism Rules
1. **Time:** Always use `context.current_utc_datetime` — never `datetime.now()`.
2. **Unique IDs:** Always use `context.new_uuid()` — never `uuid.uuid4()` or `random`.
3. **Logging:** Guard non-replay logs with `if not context.is_replaying:` in production (omitted in this lab intentionally to make all four replays visible).
4. **I/O & Side Effects:** Keep all HTTP, database, and file I/O inside `@bp.activity_trigger` functions invoked via `yield context.call_activity(...)`.
