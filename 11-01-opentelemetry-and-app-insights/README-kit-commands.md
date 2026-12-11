# Lesson 11-01 Kit Commands: OpenTelemetry and Application Insights

All commands below follow the exact step order shown in Lesson `11-01` for both **Bash** (Linux / macOS / WSL) and **PowerShell** (Windows).

> **Prerequisites:** This lab builds on `rg-coppergate` (`swedencentral`), your live Entra-only Service Bus namespace `sb-coppergate26` with queue `manifests` (Lesson `08-01`), and your live RBAC-authorized Key Vault `kv-coppergate26` (Lesson `10-01`). If you chose custom names, export `KEY_VAULT_URL="https://<your-vault>.vault.azure.net"` and `SERVICE_BUS_FQDN="<your-sb>.servicebus.windows.net"`.

---

## Step 1 — Install Python SDKs, CLI extension, and provision workspace-based Application Insights

### Bash (Linux / macOS / WSL)
```bash
mkdir -p ~/coppergate/observability && cd ~/coppergate/observability
export AZURE_CORE_ONLY_SHOW_ERRORS=1
python3 -m venv .venv && source .venv/bin/activate
pip install --disable-pip-version-check \
  azure-monitor-opentelemetry azure-servicebus \
  azure-keyvault-secrets azure-identity fastapi uvicorn

az extension add -n application-insights -y -o none
bash setup-observability.sh
```

### PowerShell (Windows)
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\observability" | Out-Null
Set-Location "$HOME\coppergate\observability"
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --disable-pip-version-check `
  azure-monitor-opentelemetry azure-servicebus `
  azure-keyvault-secrets azure-identity fastapi uvicorn

az extension add -n application-insights -y -o none

$RG = "rg-coppergate"; $LOC = "swedencentral"; $KV = "kv-coppergate26"
$LAW = "law-coppergate26"; $AI = "appi-coppergate26"

az monitor log-analytics workspace create -g $RG -n $LAW -l $LOC -o none
$LAW_ID = az monitor log-analytics workspace show -g $RG -n $LAW --query id -o tsv
az monitor app-insights component create -g $RG -a $AI -l $LOC --workspace $LAW_ID -o none

$ME = az ad signed-in-user show --query id -o tsv
$AI_ID = az monitor app-insights component show -g $RG -a $AI --query id -o tsv
az role assignment create --role "Monitoring Metrics Publisher" --assignee $ME --scope $AI_ID -o none

$CONN = az monitor app-insights component show -g $RG -a $AI --query connectionString -o tsv
az keyvault secret set --vault-name $KV -n appinsights-connection-string --value $CONN -o none
Write-Output "obs_ready: $AI -> $LAW (rbac=true, kv=ok)"
```

> **Production note:** Locally we pass `exclude_managed_identity_credential=True` to `DefaultAzureCredential` so the credential chain skips probing Azure Instance Metadata Service (`169.254.169.254`) and avoids failed HTTP calls on Application Map. When deploying to Azure App Service, Container Apps, AKS, or Azure Functions, remove `exclude_managed_identity_credential=True` so Managed Identity authenticates automatically.

---

## Step 2 — Verify workspace, Application Insights, Key Vault secret metadata, and Entra RBAC

### Bash
```bash
az monitor log-analytics workspace show -g rg-coppergate -n law-coppergate26 \
  --query "{workspace:name,sku:sku.name,retentionDays:retentionInDays,state:provisioningState}" -o yaml

az monitor app-insights component show -g rg-coppergate -a appi-coppergate26 \
  --query "{app:name,mode:ingestionMode,retentionDays:retentionInDays,state:provisioningState}" -o yaml

az keyvault secret show --vault-name kv-coppergate26 -n appinsights-connection-string \
  --query "{secret:name,enabled:attributes.enabled}" -o yaml

az role definition list --name "Monitoring Metrics Publisher" \
  --query "[0].{role:roleName,dataActions:permissions[0].dataActions}" -o yaml
```

### PowerShell
```powershell
az monitor log-analytics workspace show -g rg-coppergate -n law-coppergate26 `
  --query "{workspace:name,sku:sku.name,retentionDays:retentionInDays,state:provisioningState}" -o yaml

az monitor app-insights component show -g rg-coppergate -a appi-coppergate26 `
  --query "{app:name,mode:ingestionMode,retentionDays:retentionInDays,state:provisioningState}" -o yaml

az keyvault secret show --vault-name kv-coppergate26 -n appinsights-connection-string `
  --query "{secret:name,enabled:attributes.enabled}" -o yaml

az role definition list --name "Monitoring Metrics Publisher" `
  --query "[0].{role:roleName,dataActions:permissions[0].dataActions}" -o yaml
```

---

## Step 3 — Start the instrumented FastAPI intake service and send cold-chain manifest `CG-4821`

### Bash (with `.venv` active)
```bash
uvicorn otel_api:app --port 8000 > /tmp/otel_api.log 2>&1 &
sleep 4
grep -m1 "Application startup complete" /tmp/otel_api.log

curl -s -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4821","port":"RTM","cold_chain":true}'
echo
```

### PowerShell (run `uvicorn` in a second terminal with `.venv` active)
```powershell
uvicorn otel_api:app --port 8000

# In your main terminal:
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/triage `
  -ContentType "application/json" `
  -Body '{"id":"CG-4821","port":"RTM","cold_chain":true}'
```

> **Auto-instrumentation rule:** Always call `configure_azure_monitor(...)` (via `init_telemetry(...)`) **before** instantiating `fastapi.FastAPI()`, and import the module (`import fastapi`) rather than binding `from fastapi import FastAPI` early, so OpenTelemetry's FastAPI instrumentor wraps your app automatically.

---

## Step 4 — Contrast broken context vs W3C `traceparent` propagation across Service Bus

### Bash / PowerShell (with `.venv` active)
```bash
# 1. Broken worker (ignores incoming traceparent -> unrelated trace_id, linked=False)
python otel_worker.py broken

# 2. Send CG-4821 again, then run linked worker (extracts W3C traceparent -> linked=True)
curl -s -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4821","port":"RTM","cold_chain":true}'
echo
python otel_worker.py linked
```

Expected output:
```text
worker [broken] CG-4821  api=<12-hex-A>  worker=<12-hex-B>  linked=False
worker [linked] CG-4821  api=<12-hex-C>  worker=<12-hex-C>  linked=True
```

---

## Step 5 — Verify the unified `operation_Id` live in Application Insights

Wait ~90–150 seconds for Azure Monitor telemetry ingestion, replace `<12-hex-C>` with the `linked=True` trace prefix from Step 4, and query both `requests` and `dependencies`:

### Bash
```bash
LINKED="<12-hex-C>"
Q="union withsource=tbl requests, dependencies | where timestamp > ago(30m)"
Q+=" | where operation_Id startswith '$LINKED' | where duration > 0 | order by timestamp asc"
Q+=" | project op12=substring(operation_Id,0,12), role=cloud_RoleName, tbl, span=name, ms=round(duration,1)"
az monitor app-insights query -g rg-coppergate -a appi-coppergate26 \
  --analytics-query "$Q" --query "tables[0].rows" -o tsv
```

### PowerShell
```powershell
$LINKED = "<12-hex-C>"
$Q = "union withsource=tbl requests, dependencies | where timestamp > ago(30m) | where operation_Id startswith '$LINKED' | where duration > 0 | order by timestamp asc | project op12=substring(operation_Id,0,12), role=cloud_RoleName, tbl, span=name, ms=round(duration,1)"
az monitor app-insights query -g rg-coppergate -a appi-coppergate26 `
  --analytics-query $Q --query "tables[0].rows" -o tsv
```

---

## OpenTelemetry & W3C `traceparent` Quick Reference

| Concept | Key Detail (Exam AI-200) |
|---|---|
| **W3C `traceparent` format** | `00-<32-hex-trace-id>-<16-hex-parent-span-id>-<2-hex-flags>` (`01` = sampled) |
| **Async queue propagation** | Producer calls `TraceContextTextMapPropagator().inject(carrier)` into Service Bus `application_properties`; consumer decodes AMQP `bytes` keys/values and calls `extract(carrier)` before `start_as_current_span(..., context=ctx)` |
| **SpanKind -> App Insights table** | `SERVER` and `CONSUMER` -> `requests`; `CLIENT`, `PRODUCER`, and `INTERNAL` -> `dependencies` |
| **Entra ID ingestion auth** | Assign **Monitoring Metrics Publisher** (`Microsoft.Insights/Telemetry/Write`) and pass `credential=DefaultAzureCredential()` to `configure_azure_monitor(...)` |
| **Three telemetry signals** | **Traces** = connected cross-service spans (`operation_Id`); **Metrics** = aggregated numeric health over time; **Logs** = discrete timestamped diagnostic events |

---

## Cleanup Note
Keep `law-coppergate26`, `appi-coppergate26`, `kv-coppergate26`, and `sb-coppergate26` live while continuing Module 11 (bottleneck correlation, telemetry sampling, KQL percentiles, Workbooks, and alerts). Everything in `rg-coppergate` is torn down cleanly in the Module 11 final cleanup.
