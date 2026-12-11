# Lesson 11-03 Kit Commands: KQL Failures, Latency Percentiles & Cross-Table Joins

Follow-along commands for **Lesson 11-03: Write KQL queries to investigate failures, latency percentiles, and dependencies**.

## Prerequisites
- Lessons `11-01` and `11-02` completed:
  - Resource group `rg-coppergate` (`swedencentral`) with Log Analytics workspace `law-coppergate26` and workspace-based Application Insights `appi-coppergate26`
  - Role `Monitoring Metrics Publisher` assigned to your signed-in identity on `appi-coppergate26`
  - Secret `appinsights-connection-string` stored inside `kv-coppergate26`
  - Azure CLI extension `application-insights` installed (`az extension add -n application-insights -y`)
  - Folder `~/coppergate/observability` with `.venv` active and `otel_setup.py` from Lesson `11-01`
- Copy `kql_wave_gen.py`, `coppergate-queries.kql`, and `run-kql.sh` into `~/coppergate/observability/`.
- Keep `kql-quick-reference-card.md` handy while writing KQL queries and reviewing for Exam AI-200.

---

## Step 1 — Emit the 25-request bimodal telemetry wave

`kql_wave_gen.py` reuses Lesson `11-01`'s `otel_setup.py` (`coppergate-api`, loading `appinsights-connection-string` silently from `kv-coppergate26`) and sets `OTEL_TRACES_SAMPLER=microsoft.fixed_percentage` (`1.0` default) so all 25 requests export cleanly:
- `22` fast standard manifests (`CG-5100`..`CG-5121`, `~35 ms`, HTTP `200`)
- `2` slow cold-chain manifests (`CG-4821`, `CG-4822`, `~2,350 ms` `pgvector.tariff` stall, HTTP `200`)
- `1` failing poison manifest (`CG-9904`, `~2,150 ms` failed `tariff.partner` dependency, HTTP `500`, `TimeoutError("tariff_partner_timeout")` exception, and a warning trace log)

### Bash (Linux / macOS)
```bash
cd ~/coppergate/observability
source .venv/bin/activate
echo "appi-coppergate26 ready"
python kql_wave_gen.py
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\observability"
.\.venv\Scripts\Activate.ps1
Write-Output "appi-coppergate26 ready"
python kql_wave_gen.py
```

Expected output: `[kql] sent=25 fast=22 slow=2 fail=1`. Wait **~1–2 minutes** for Application Insights ingestion before running KQL queries.

---

## Step 2 — Run Query 1: Compare `avg(duration)` against `p50`, `p95`, and `p99`

### Bash (Linux / macOS)
```bash
bash run-kql.sh percentiles
```

### PowerShell (Windows)
```powershell
$Q1 = 'requests | where timestamp>ago(2h) and customDimensions.wave=="kql3" | summarize n=sum(itemCount), avg=avg(duration), (p50,p95,p99)=percentiles(duration,50,95,99), fail=countif(not(success))'
az monitor app-insights query -a appi-coppergate26 -g rg-coppergate `
  --analytics-query $Q1 --query "tables[0].rows" -o tsv --only-show-errors
```

Expected output: `[p95] total=25 avg=305ms p50=35ms p95=2350ms p99=2350ms fail=1` (minor millisecond variance is normal on live runs). Notice how `avg` sits calmly around `305 ms` while `p95` and `p99` jump past Coppergate's `2,000 ms` cold-chain target.

---

## Step 3 — Inspect the percentile gap visually in the Azure portal Logs blade

1. Open `appi-coppergate26` in the Azure portal and select **Monitoring -> Logs** in the left menu.
2. Close any starter query modal and switch the query toolbar selector from **Simple mode** to **KQL mode**.
3. Paste the portal bar-chart query below and click **Run**, then switch from **Results** to the **Chart** tab:
   ```kusto
   requests
   | where timestamp > ago(2h) and customDimensions.wave == "kql3"
   | summarize avg_ms=round(avg(duration),0), p50=round(percentile(duration,50),0),
     p95=round(percentile(duration,95),0), p99=round(percentile(duration,99),0)
   | evaluate narrow() | project Metric=Column, LatencyMs=todouble(Value)
   ```

---

## Step 4 — Run Query 2: Join slow and failed `requests` with `dependencies` on `operation_Id`

### Bash (Linux / macOS)
```bash
bash run-kql.sh dependencies
```

### PowerShell (Windows)
```powershell
$Q2 = 'requests | where timestamp>ago(2h) and customDimensions.wave=="kql3" | where duration>1000 or not(success) | join kind=inner (dependencies | where timestamp>ago(2h) | project operation_Id, dep=name, dms=toint(duration), ok=success) on operation_Id | project op=substring(operation_Id,0,8), mid=customDimensions["manifest.id"], req=toint(duration), dep, dms, ok | top 5 by req desc'
az monitor app-insights query -a appi-coppergate26 -g rg-coppergate `
  --analytics-query $Q2 --query "tables[0].rows" -o tsv --only-show-errors
```

Expected output: three joined rows isolating `CG-4821` and `CG-4822` stalled `~2,350 ms` inside `pgvector.tariff` (`ok=True`) alongside `CG-9904` stalled `~2,151 ms` inside `tariff.partner` (`ok=False`).

---

## Step 5 — Run Query 3: Join failed `requests` with `exceptions` and warning `traces`

### Bash (Linux / macOS)
```bash
bash run-kql.sh failures
```

### PowerShell (Windows)
```powershell
$Q3 = 'requests | where timestamp>ago(2h) and customDimensions.wave=="kql3" | where not(success) | join kind=inner (exceptions | where timestamp>ago(2h)) on operation_Id | join kind=leftouter (traces | where severityLevel>=2 | project operation_Id, log=message) on operation_Id | project op=substring(operation_Id,0,8), mid=customDimensions["manifest.id"], resultCode, type, outerMessage, log | take 3'
az monitor app-insights query -a appi-coppergate26 -g rg-coppergate `
  --analytics-query $Q3 --query "tables[0].rows" -o tsv --only-show-errors
```

Expected output:
```text
<op8>   CG-9904 HTTP 500 TimeoutError: tariff_partner_timeout
  trace: CG-9904 timeout
```

Keep `law-coppergate26`, `appi-coppergate26`, `kv-coppergate26`, and `~/coppergate/observability/` active to reuse these queries in Workbooks and scheduled query alerts.
