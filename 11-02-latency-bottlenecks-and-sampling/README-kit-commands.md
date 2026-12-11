# Lesson 11-02 Kit Commands: Latency Bottlenecks & Telemetry Sampling

Follow-along commands and decision reference for **Lesson 11-02: Correlate latency bottlenecks across services and tune telemetry sampling**.

## Prerequisites
- Lesson `11-01` completed:
  - Resource group `rg-coppergate` (`swedencentral`) with Log Analytics workspace `law-coppergate26` and workspace-based Application Insights `appi-coppergate26`
  - Role `Monitoring Metrics Publisher` assigned to your signed-in identity on `appi-coppergate26`
  - Secret `appinsights-connection-string` stored inside `kv-coppergate26`
  - Azure CLI extension `application-insights` installed (`az extension add -n application-insights -y`)
  - Python virtual environment `~/coppergate/observability/.venv` with `azure-monitor-opentelemetry` and `azure-identity` installed
- Copy `slow_manifest_repro.py`, `sampling_config.py`, and `query-bottleneck.sh` into `~/coppergate/observability/`.

---

## Step 1 — Load the telemetry environment silently and reproduce noisy stdout logs

Never print raw connection strings or instrumentation keys in terminal output. Load `APPLICATIONINSIGHTS_CONNECTION_STRING` directly from Key Vault into your shell environment, then run `logs` mode to see why flat console prints fail under concurrent requests.

### Bash (Linux / macOS)
```bash
cd ~/coppergate/observability
source .venv/bin/activate
export OTEL_SERVICE_NAME="coppergate-triage"
export APPLICATIONINSIGHTS_CONNECTION_STRING=$(az keyvault secret show \
  --vault-name kv-coppergate26 -n appinsights-connection-string \
  --query value -o tsv)
echo "obs_env: app=appi-coppergate26 svc=$OTEL_SERVICE_NAME kv=ok"
python slow_manifest_repro.py logs
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\observability"
.\.venv\Scripts\Activate.ps1
$env:OTEL_SERVICE_NAME = "coppergate-triage"
$env:APPLICATIONINSIGHTS_CONNECTION_STRING = az keyvault secret show `
  --vault-name kv-coppergate26 -n appinsights-connection-string `
  --query value -o tsv
Write-Output "obs_env: app=appi-coppergate26 svc=$($env:OTEL_SERVICE_NAME) kv=ok"
python slow_manifest_repro.py logs
```

Notice how all five concurrent manifests interleave identical `[api]  recv triage` and `[work] done` lines with zero shipment correlation and zero per-hop latency attribution.

---

## Step 2 — Emit correlated OpenTelemetry spans for the five-manifest wave

`slow_manifest_repro.py trace` explicitly sets `sampling_ratio=1.0` (overriding the distro's default `5.0` traces/sec rate limit) so every span of the diagnostic wave exports cleanly to `appi-coppergate26`.

### Bash (Linux / macOS) & PowerShell (Windows)
```bash
python slow_manifest_repro.py trace
```

Expected output: five `[trace]` lines showing each manifest's 8-character operation prefix (`op8=...`) and total milliseconds, with `CG-4821` near `~1488ms` while the other four finish near `~75ms`. Allow ~2 minutes for Application Insights ingestion.

---

## Step 3 — Query the exact millisecond waterfall for `CG-4821`

### Bash (Linux / macOS)
```bash
bash query-bottleneck.sh waterfall
```

### PowerShell (Windows)
```powershell
$Q = 'let op = toscalar(requests | where timestamp > ago(2h) and tostring(customDimensions["manifest.id"]) == "CG-4821" | top 1 by timestamp desc | project operation_Id); union withsource=tbl requests, dependencies | where operation_Id == op | project op8=substring(operation_Id,0,8), tbl, name, ms=round(duration,0), itemCount | order by ms desc'
az monitor app-insights query -a appi-coppergate26 -g rg-coppergate `
  --analytics-query $Q --query "tables[0].rows" -o tsv --only-show-errors
```

Expected output: four rows sharing one `op8` prefix where `pgvector.tariff` accounts for `~1451ms` (~97% of `POST /triage`'s `~1488ms` total), while `worker` (`~31ms`) and `redis` (`~6ms`) stay fast.

---

## Step 4 — Inspect Application Map and Transaction Search in the Azure portal

1. Open `appi-coppergate26` in the Azure portal.
2. Select **Investigate -> Application map** to inspect `coppergate-triage` and its outbound dependency edges.
3. Select **Investigate -> Transaction search**, filter to recent requests (`POST /triage`), and open the slow `CG-4821` entry.
4. In the **End-to-end transaction details** timeline, click the long `pgvector.tariff` bar to confirm `manifest.id = CG-4821` and compare its duration directly against `redis` and `worker`.

---

## Step 5 — Compare naive random sampling vs coherent `ApplicationInsightsSampler`

### Bash (Linux / macOS) & PowerShell (Windows)
```bash
python sampling_config.py
python sampling_config.py live
```

Expected output:
- `[naive   ] full= 31 orphans=144` — independent per-service 25% coin flips shred 144 of 175 emitted two-service traces into broken partial spans.
- `[coherent] full= 99 orphans=0` — deterministic DJB2 hashing on the 128-bit `trace_id` inside `ApplicationInsightsSampler(0.25)` keeps 100% of sampled traces complete across services while cutting volume by ~75%.
- `[live 25%] kept=<N>/40  itemCount=4` — exports a real 25%-sampled batch to `appi-coppergate26` stamped with `_MS.sampleRate=25.0`. Allow ~2 minutes for ingestion.

---

## Step 6 — Verify live `itemCount` adjustment in Application Insights

### Bash (Linux / macOS)
```bash
bash query-bottleneck.sh sampled
```

### PowerShell (Windows)
```powershell
$Q = 'requests | where timestamp > ago(2h) and tostring(customDimensions["batch"]) == "s25" | summarize rows=count(), est=sum(itemCount), weight=round(avg(todouble(itemCount)),1)'
az monitor app-insights query -a appi-coppergate26 -g rg-coppergate `
  --analytics-query $Q --query "tables[0].rows" -o tsv --only-show-errors
```

Expected output: `[sampled] stored=<N> est=<4*N> itemCount=4.0`, proving Application Insights scales each stored row by `100 / sampleRate` so `sum(itemCount)` preserves accurate total request volume while cutting ingestion cost by ~75%.

---

## Telemetry Sampling Decision Guide (`azure-monitor-opentelemetry`)

| Strategy | Python / Env Configuration | Cross-Service Trace Integrity | `itemCount` Scaling | Best Fit |
|---|---|---|---|---|
| **Rate-Limited (Distro Default)** | `configure_azure_monitor(traces_per_second=5.0)` or `OTEL_TRACES_SAMPLER=microsoft.rate_limited` (`OTEL_TRACES_SAMPLER_ARG=5.0`) | Coherent local parent + DJB2 `trace_id` hashing on root spans | Yes (`_MS.sampleRate` -> automatic `itemCount`) | Default burst protection against runaway ingestion bills |
| **Fixed-Percentage (`ApplicationInsightsSampler`)** | `configure_azure_monitor(sampling_ratio=0.25)` or `OTEL_TRACES_SAMPLER=microsoft.fixed_percentage` (`OTEL_TRACES_SAMPLER_ARG=0.25`) | 100% coherent when all cooperating services use the same ratio (deterministic DJB2 hash on `trace_id`) | Yes (`_MS.sampleRate=25.0` -> `itemCount=4`) | Predictable multi-service cost cut with exact waterfall integrity |
| **Standard OTel `ParentBased(TraceIdRatioBased)`** | `OTEL_TRACES_SAMPLER=parentbased_trace_id_ratio` (`OTEL_TRACES_SAMPLER_ARG=0.25`) | 100% coherent via W3C `traceparent` sampled bit (`01`/`00`) | **No** (`_MS.sampleRate` omitted -> `itemCount=1`, undercounts totals!) | Multi-vendor OTel stacks where Azure metric scaling is not required |
| **Ingestion Sampling (Portal)** | Configured on Application Insights resource (after SDK export) | Evaluates `operation_Id` coherently at Azure ingest | Yes (applied at ingestion) | Emergency cap when you cannot redeploy app code (still pays network egress from apps) |
| **Tail / Error-Preserving Sampling** | OpenTelemetry Collector tail-sampling processor (or custom policy retaining `status == ERROR` and high-latency traces) | Evaluates complete trace after all spans finish | Collector-managed | Keeping 100% of failures and slow >2 s traces while sampling fast healthy traffic |

### Classic Exam AI-200 Traps
1. **Default distro behavior:** `azure-monitor-opentelemetry` defaults to **rate-limited sampling at 5.0 traces/sec** (`traces_per_second=5.0`), not 100%. Explicitly set `sampling_ratio=1.0` when you need 100% capture during low-volume reproduction.
2. **Environment variable precedence:** `OTEL_TRACES_SAMPLER` and `OTEL_TRACES_SAMPLER_ARG` override code-level `sampling_ratio` / `traces_per_second` arguments, letting operations teams tune sampling per environment without rebuilding container images.
3. **Never sample independently per service:** Random coin flips without `trace_id` hashing or `ParentBased` context propagation shred distributed traces into orphaned spans, hiding the exact downstream bottleneck.
4. **Count with `sum(itemCount)`, not `count()`:** When fixed-percentage or rate-limited sampling is active, `count()` returns only stored rows; `sum(itemCount)` reconstructs true traffic volume.
5. **Logs follow traces only if opted in:** Pass `enable_trace_based_sampling_for_logs=True` to align Python log export with trace sampling decisions.
