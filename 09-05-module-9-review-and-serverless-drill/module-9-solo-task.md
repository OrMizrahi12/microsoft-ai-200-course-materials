# Module 9 Solo Task: End-to-End Serverless Verification & Domain 4 Continuity

Inside your existing `rg-coppergate` resource group (`swedencentral`) with your Module 9 folders (`~/coppergate/functions`, `~/coppergate/workflows`, and `~/coppergate/webpubsub`), verify all four live serverless proofs end to end: first, boot `azurite` and `func start` in `~/coppergate/functions` to confirm malformed manifest `CG-9904` returns `HTTP 400` with zero trigger log lines while valid vaccine manifest `CG-4821` returns `HTTP 202` and chains `[http-trigger]`, `[sb-trigger]`, and `[cosmos-trigger]` through the pre-created `leases` container; second, run `verify-cloud-chain.sh` against Flex Consumption `func-coppergate26` (`alwaysReady: []`, `$0.00/hr` idle) to verify `sku: FlexConsumption`, `shared_key_access: false`, `secret_conn_strings: 0`, cloud `HTTP=202`, and `point_read_ru: 1.00` in Cosmos DB; third, start `func start` in `~/coppergate/workflows` to confirm Streamable HTTP MCP `test_mcp.py` returns `coppergate-tariffs` `lookup_tariff` (`T-302`, `6.2%`) and Durable Functions approves `$42,000` `CG-4821` with four orchestrator replays where `datetime.now()` drifts four times while `context.current_utc_datetime` stays pinned and each parallel activity executes once; fourth, run `webpubsub_server.py` and `push_demo.py` in `~/coppergate/webpubsub` against passwordless `Free_F1` `wps-coppergate26` to prove `port-RTM` isolates `port-HAM` (`Other: 0`), offline `Simulate Disconnect` misses Stage 3 until `Reconnect` reconciles `/api/state/port-RTM` (`RECOVERED`), and live Stage 4 (`DISPATCHED`) resumes. Keep zero-idle `func-coppergate26`, `wps-coppergate26`, `cosmos-coppergate26`, and `egt-coppergate26` alongside Standard `sb-coppergate26` (`~$0.01/hr`) live if continuing directly into Domain 4 security and monitoring labs, or remove `sb-coppergate26` if pausing for several days. You are done when your proofs show all three local trigger log lines, `secret_conn_strings: 0` with `point_read_ru: 1.00`, four replays with one pinned `safe=` timestamp, and `port-RTM: 4 · Recovered: 1 · Other: 0` on the Rotterdam dispatch board.

---

## Prerequisites

- Active Azure CLI login (`az login`) targeting your subscription with `rg-coppergate` (`swedencentral`) containing:
  - `func-coppergate26` (`FlexConsumption` `FC1`), `stcoppergatefn26` (`allowSharedKeyAccess: false`), `wps-coppergate26` (`Free_F1`, `disableLocalAuth: true`), `cosmos-coppergate26` (Serverless, `coppergate` DB with `shipments` & `leases`), `sb-coppergate26` (`Standard`, `disableLocalAuth: true`), and `egt-coppergate26`.
- Local tools installed from Lesson `09-01`: `func` (`4.17.0+`), `azurite` (`3.38.0+`), and Python `3.12`.
- Completed Module 9 project directories: `~/coppergate/functions`, `~/coppergate/workflows`, and `~/coppergate/webpubsub`.

---

## Proof 1 (`09-01`): Local Python v2 3-Trigger Chain & `HTTP 400` Validation Skip

Confirm that malformed manifest `CG-9904` (missing `hsCode`) returns `HTTP 400` and skips the Service Bus output binding completely, while valid vaccine manifest `CG-4821` returns `HTTP 202` and triggers all three functions across local Azurite, Entra-only Service Bus, and serverless Cosmos DB.

### Linux / macOS (Bash)
```bash
cd ~/coppergate/functions
source .venv/bin/activate
azurite --silent --location /tmp/azurite > /dev/null 2>&1 &
AZ_PID=$!
func start --port 7071 > /tmp/func.log 2>&1 &
FUNC_PID=$!
sleep 12

# Contrast: malformed CG-9904 skips Service Bus output
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/triage \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-9904","portCode":"RTM","coldChain":true}'
grep -c 'trigger\]' /tmp/func.log || true

# Valid CG-4821 chains HTTP -> Service Bus -> Cosmos DB Change Feed
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/triage \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4821","portCode":"RTM","hsCode":"3002.41","coldChain":true}'
sleep 5
grep 'trigger\]' /tmp/func.log

kill "$FUNC_PID" "$AZ_PID" 2>/dev/null || true
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\functions"
.\.venv\Scripts\Activate.ps1
$az = Start-Process azurite -ArgumentList "--silent","--location","$env:TEMP\azurite" -PassThru
$fn = Start-Process func -ArgumentList "start","--port","7071" -RedirectStandardOutput "$env:TEMP\func.log" -PassThru
Start-Sleep -Seconds 12

# Contrast: malformed CG-9904 returns HTTP 400
try {
  Invoke-RestMethod -Method Post -Uri "http://localhost:7071/api/triage" `
    -ContentType "application/json" `
    -Body '{"id":"CG-9904","portCode":"RTM","coldChain":true}'
} catch { Write-Output "HTTP=$($_.Exception.Response.StatusCode.value__)" }

# Valid CG-4821 chains all 3 triggers
Invoke-RestMethod -Method Post -Uri "http://localhost:7071/api/triage" `
  -ContentType "application/json" `
  -Body '{"id":"CG-4821","portCode":"RTM","hsCode":"3002.41","coldChain":true}'
Start-Sleep -Seconds 5
Select-String -Path "$env:TEMP\func.log" -Pattern 'trigger\]'

Stop-Process -Id $fn.Id, $az.Id -ErrorAction SilentlyContinue
```

**Expected Proof 1 Outputs:**
- `CG-9904`: `{"error": "missing hsCode"}`, `HTTP=400`, and `0` trigger log lines.
- `CG-4821`: `{"queued": "CG-4821"}`, `HTTP=202`, followed by:
  - `[http-trigger] queued CG-4821 port=RTM`
  - `[sb-trigger] saved CG-4821 priority=HIGH`
  - `[cosmos-trigger] synced CG-4821 port=RTM priority=HIGH`

---

## Proof 2 (`09-02`): Cloud Flex Consumption (`FC1`) Secretless Deploy & Zero Idle Cost (`B15`)

Verify `func-coppergate26` runs on Flex Consumption with `alwaysReady: []` (`$0.00/hr` idle), zero secret connection strings, storage shared keys disabled, and live cloud HTTPS triage writing to Cosmos DB (`1.00 RU` point read).

### Linux / macOS (Bash)
```bash
cd ~/coppergate/functions
export AZURE_CORE_ONLY_SHOW_ERRORS=1 AZURE_DEFAULTS_GROUP=rg-coppergate

az functionapp scale config show -n func-coppergate26 \
  --query "{alwaysReady:alwaysReady,maxInstances:maximumInstanceCount}" -o yaml

bash verify-cloud-chain.sh
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\functions"
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
$env:AZURE_DEFAULTS_GROUP = "rg-coppergate"

az functionapp scale config show -n func-coppergate26 `
  --query "{alwaysReady:alwaysReady,maxInstances:maximumInstanceCount}" -o yaml

# Check secretless settings and storage key state
az storage account show -n stcoppergatefn26 `
  --query "{storage:name,sharedKey:allowSharedKeyAccess}" -o yaml
az functionapp config appsettings list -n func-coppergate26 `
  --query "[?contains(name,'__')].{name:name,value:value}" -o yaml

# Silent function key call (never echo $fk)
$fk = az functionapp function keys list -n func-coppergate26 `
  --function-name triage_http --query default -o tsv
Invoke-RestMethod -Method Post -Uri "https://func-coppergate26.azurewebsites.net/api/triage" `
  -Headers @{ "x-functions-key" = $fk } -ContentType "application/json" `
  -Body '{"id":"CG-4821","portCode":"RTM","hsCode":"3002.41","coldChain":true,"env":"flex"}'
Start-Sleep -Seconds 5
& "$HOME\coppergate\cosmos\.venv\Scripts\python.exe" check_cosmos.py
```

**Expected Proof 2 Outputs:**
- Scale YAML: `alwaysReady: []`, `maxInstances: 40`.
- Verification output:
  - `sku: FlexConsumption`
  - `shared_key_access: false`
  - `secret_conn_strings: 0`
  - `{"queued": "CG-4821"}` / `HTTP=202`
  - `cosmos_doc: CG-4821 priority=HIGH env=flex`
  - `point_read_ru: 1.00`

---

## Proof 3 (`09-03`): Local Streamable HTTP MCP Server & Durable Functions 4-Replay Proof (`B16`)

Verify `lookup_tariff` (`T-302`, `6.2%`) over Streamable HTTP MCP, confirm `$42,000` `CG-4821` pauses on `OfficerApproval`, approve as Maya Lin, and confirm the live 4-replay log refuting Belief `B16`.

### Linux / macOS (Bash)
```bash
cd ~/coppergate/workflows
source .venv/bin/activate
azurite --silent --location /tmp/azurite-wf > /dev/null 2>&1 &
AZ_PID=$!
func start --port 7071 > /tmp/func-wf.log 2>&1 &
FUNC_PID=$!
sleep 12

# 1. MCP Streamable HTTP discovery + T-302 tool call
python3 test_mcp.py

# 2. High-value $42,000 CG-4821 pause -> Maya Lin approval -> 4-replay clock proof
curl -s -X POST http://localhost:7071/api/clearance \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4821","port":"RTM","value":42000,"instanceId":"wf-cg4821-01"}'; echo
sleep 4
curl -s http://localhost:7071/api/status/wf-cg4821-01; echo

curl -s -X POST http://localhost:7071/api/approve/wf-cg4821-01 \
  -H "Content-Type: application/json" \
  -d '{"officer":"Maya Lin","decision":"Approved"}'; echo
sleep 3
curl -s http://localhost:7071/api/status/wf-cg4821-01; echo
grep "CG-4821" /tmp/func-wf.log | sed 's/^\[[^]]*\] //'

kill "$FUNC_PID" "$AZ_PID" 2>/dev/null || true
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\workflows"
.\.venv\Scripts\Activate.ps1
$az = Start-Process azurite -ArgumentList "--silent","--location","$env:TEMP\azurite-wf" -PassThru
$fn = Start-Process func -ArgumentList "start","--port","7071" -RedirectStandardOutput "$env:TEMP\func-wf.log" -PassThru
Start-Sleep -Seconds 12

python test_mcp.py

Invoke-RestMethod -Method Post -Uri "http://localhost:7071/api/clearance" `
  -ContentType "application/json" `
  -Body '{"id":"CG-4821","port":"RTM","value":42000,"instanceId":"wf-cg4821-01"}'
Start-Sleep -Seconds 4
Invoke-RestMethod -Uri "http://localhost:7071/api/status/wf-cg4821-01"

Invoke-RestMethod -Method Post -Uri "http://localhost:7071/api/approve/wf-cg4821-01" `
  -ContentType "application/json" `
  -Body '{"officer":"Maya Lin","decision":"Approved"}'
Start-Sleep -Seconds 3
Invoke-RestMethod -Uri "http://localhost:7071/api/status/wf-cg4821-01"
Select-String -Path "$env:TEMP\func-wf.log" -Pattern "CG-4821"

Stop-Process -Id $fn.Id, $az.Id -ErrorAction SilentlyContinue
```

**Expected Proof 3 Outputs:**
- `test_mcp.py`: `server: coppergate-tariffs tools: ['lookup_tariff']` and `{"tariff_code": "T-302", "port": "RTM", "surcharge": "6.2%", "note": "EU cold-chain"}`.
- Before approval: `{"state": "Running"}`.
- After approval: `{"state": "Completed", "decision": "Approved", "tariff": "6.2%", "safe": "..."}`.
- Replay log: four `[orch] CG-4821` lines (`replay=False`, then three `replay=True`) where `bad=...` drifts four distinct times while `safe=...` stays identically pinned and each `[activity]` (`check_coldchain`, `check_tariff`) runs **exactly once**.

---

## Proof 4 (`09-04`): Live Azure Web PubSub Group Isolation & Reconnect Recovery

Verify passwordless `Free_F1` `wps-coppergate26` isolates `port-HAM` from Maya Lin's `port-RTM` board, misses Stage 3 while disconnected, recovers Stage 3 (`RECOVERED`) from `/api/state/port-RTM` on `Reconnect`, and resumes live Stage 4 (`DISPATCHED`).

### Linux / macOS (Bash)
```bash
cd ~/coppergate/webpubsub
source .venv/bin/activate
export WEBPUBSUB_ENDPOINT="https://wps-coppergate26.webpubsub.azure.com"

az webpubsub show -g rg-coppergate -n wps-coppergate26 --only-show-errors -o yaml \
  --query "{name:name,sku:sku.name,localAuthOff:disableLocalAuth}"

python3 webpubsub_server.py > /tmp/wps.log 2>&1 &
WPS_PID=$!
sleep 2
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\webpubsub"
.\.venv\Scripts\Activate.ps1
$env:WEBPUBSUB_ENDPOINT = "https://wps-coppergate26.webpubsub.azure.com"

az webpubsub show -g rg-coppergate -n wps-coppergate26 --only-show-errors -o yaml `
  --query "{name:name,sku:sku.name,localAuthOff:disableLocalAuth}"

Start-Process python -ArgumentList "webpubsub_server.py"
```

Then execute the interactive browser + CLI verification sequence:
1. Open `http://127.0.0.1:8089` and confirm the green pill reads **`CONNECTED · port-RTM`**.
2. Run `python3 push_demo.py stream` (PowerShell: `python push_demo.py stream`) -> confirm Stages 1 & 2 appear with **`LIVE`** badges (`port-RTM: 2 · Recovered: 0 · Other: 0`) while `/tmp/wps.log` confirms `[push] port-HAM seq=1 CG-4824 RUNNING` was delivered to Azure Web PubSub with zero leakage onto Rotterdam.
3. Click **`Simulate Disconnect`** (`DISCONNECTED · offline`), then run `python3 push_demo.py approve` -> confirm the offline board stays frozen at `2` events.
4. Click **`Reconnect`** -> confirm `Stage 3: Maya Lin approved (CLEARED)` appears with a **`RECOVERED`** badge (`port-RTM: 3 · Recovered: 1 · Other: 0`, zero duplicates).
5. Run `python3 push_demo.py dispatch` -> confirm `Stage 4: Ferry slot RTM-09 (DISPATCHED)` arrives with a **`LIVE`** badge (`port-RTM: 4 · Recovered: 1 · Other: 0`).
6. Stop `webpubsub_server.py` (`kill "$WPS_PID"` or `Ctrl+C`).

---

## Step 5: Cost Continuity vs Pause-Cleanup

| Resource | Tier / Configuration | Idle Cost | Action When Continuing Directly into Domain 4 |
|---|---|---|---|
| `func-coppergate26` | Flex Consumption (`FC1`, `alwaysReady: []`) | **`$0.00/hr`** | Keep live |
| `wps-coppergate26` | Azure Web PubSub (`Free_F1`) | **`$0.00/hr`** | Keep live |
| `cosmos-coppergate26` | Cosmos DB for NoSQL (`EnableServerless`) | **`$0.00/hr`** | Keep live |
| `egt-coppergate26` | Azure Event Grid Topic | **`$0.00/hr`** | Keep live |
| `stcoppergatefn26` | Storage `Standard_LRS` (`allowSharedKeyAccess: false`) | Pennies/month | Keep live |
| `sb-coppergate26` | Service Bus (`Standard`, `disableLocalAuth: true`) | **`~$0.01/hr`** | Keep live for Domain 4 security & distributed tracing — or delete ONLY if pausing the course for several days |

**Optional Pause-Only Cleanup (run ONLY if pausing the course for several days):**

*Linux / macOS (Bash):*
```bash
az servicebus namespace delete -g rg-coppergate -n sb-coppergate26 --only-show-errors
az servicebus namespace list -g rg-coppergate --query "[].name" -o tsv --only-show-errors
```

*Windows (PowerShell):*
```powershell
az servicebus namespace delete -g rg-coppergate -n sb-coppergate26 --only-show-errors
az servicebus namespace list -g rg-coppergate --query "[].name" -o tsv --only-show-errors
```

---

## Self-Check Answers (Recall & Exam AI-200 Drills)

- **Recall (`09-02`, Belief `B15`):** Classic Consumption (`Y1`) cannot run always-ready warm instances (`az functionapp create` rejects `--always-ready-instances` unless `--flexconsumption-location` is used), lacks virtual network integration, caps executions at 10 minutes, and faces Linux Consumption retirement on September 30, 2028. Choosing **Flex Consumption (`FC1`)**, deleting the CLI-injected `AzureWebJobsStorage` key string, applying double-underscore identity-based connection settings with Managed Identity RBAC, and setting `--allow-shared-key-access false` fixes both requirements at `$0.00/hr` idle.
- **Drill 1 (Answer: Option C):** **Flex Consumption (`FC1`)** with Managed Identity RBAC, deleted `AzureWebJobsStorage`, and `--allow-shared-key-access false` satisfies scale-to-zero, VNet support, optional warm instances, and zero secrets. Option A fails (`Y1` Classic Consumption Belief `B15` trap + retains storage key); Option B fails (Dedicated fixed VMs burn the `$350` monthly idle budget and stored queue keys violate Tariq Mansour's zero-secret rule).
- **Drill 2 (Answer: Option A):** Stable ExtensionBundle v4 hosting `@bp.mcp_tool_trigger` (Streamable HTTP `/runtime/webhooks/mcp`) beside a Durable Functions orchestrator using parallel Fan-Out/Fan-In activities, `wait_for_external_event("OfficerApproval")`, and `context.current_utc_datetime` serves AI tools cleanly while keeping human approval pauses deterministic at zero idle compute. Option B fails (`datetime.now()` and direct HTTP inside the orchestrator repeat Belief `B16` clock drift and duplicate external calls on replay); Option C fails (sleeping inside a stateless HTTP function hits HTTP timeouts and wastes compute).
- **Drill 3 (Answer: Option B):** Uniting **Event Grid** (`CloudEvents 1.0` tariff updates), **Service Bus** (`PEEK_LOCK`/DLQ queues + filtered topics), **Flex Consumption** Python v2 Blueprints with **MCP & Durable Functions** (`$25,000` human approval), and **Azure Web PubSub** (`Free_F1`, scoped `port-RTM` group streaming with persist-first `/api/state/port-RTM` reconnect recovery) completes Coppergate Cloud Platform v9 cleanly. Option A fails (Event Grid alone repeats Belief `B14` without `PEEK_LOCK` buffering and raw WebSockets drop when Functions recycle); Option C fails (polling Cosmos DB burns Request Units and global `send_to_all` leaks `port-HAM` Hamburg cargo onto Maya Lin's Rotterdam board).
