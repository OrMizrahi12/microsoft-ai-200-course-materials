# Lesson 11-03: Write KQL Queries to Investigate Failures, Latency Percentiles, and Dependencies

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/observability` against workspace-based Application Insights `appi-coppergate26`, Log Analytics workspace `law-coppergate26`, and Key Vault `kv-coppergate26` in resource group `rg-coppergate` (`swedencentral`).

> **Continuity & security note:** This lab builds on your workspace-based Application Insights resource `appi-coppergate26` and `otel_setup.py` from Lessons `11-01` and `11-02`. If you chose custom resource names, export `APPINSIGHTS_NAME="<your-app>"`, `RESOURCE_GROUP="<your-rg>"`, and `KEY_VAULT_URL="https://<your-vault>.vault.azure.net"`. Never print or commit raw Application Insights connection strings or instrumentation keys.

## Files Included

- `kql_wave_gen.py` — Reuses `otel_setup.py` with `OTEL_TRACES_SAMPLER="microsoft.fixed_percentage"` (`1.0` default) to emit a 25-request bimodal shipment wave (`22` fast standard manifests near `35 ms`, `2` slow cold-chain manifests `CG-4821` and `CG-4822` stalling `2,350 ms` inside `pgvector.tariff`, and `1` failing poison manifest `CG-9904` returning HTTP `500` with `TimeoutError("tariff_partner_timeout")` and a warning trace) into `appi-coppergate26`.
- `coppergate-queries.kql` — Three standalone Kusto Query Language (KQL) queries:
  - `Q1: percentiles` — Filters `timestamp > ago(2h)` first and calculates `sum(itemCount)`, `avg(duration)`, `(p50, p95, p99)=percentiles(duration, 50, 95, 99)`, and `countif(not(success))`.
  - `Q2: dependencies` — Correlates slow and failed `requests` with downstream `dependencies` via explicit `join kind=inner ... on operation_Id`, renaming right-side columns (`dep=name`, `dms=toint(duration)`, `ok=success`) to prevent collisions.
  - `Q3: failures` — Joins failed `requests` with `exceptions` (`join kind=inner`) and optional warning `traces` (`join kind=leftouter`, `severityLevel >= 2`, projecting `log=message`) on `operation_Id`.
- `run-kql.sh` — Executes any named query block (`percentiles`, `dependencies`, or `failures`) via `az monitor app-insights query --query "tables[0].rows" -o tsv` and formats compact terminal output with 8-character trace prefixes.
- `kql-quick-reference-card.md` — Exam AI-200 (`D4.2.2`) quick-reference card covering KQL pipe order, Application Insights (`requests`/`exceptions`) vs Log Analytics workspace (`AppRequests`/`AppExceptions`) schemas, latency percentiles vs averages, `sum(itemCount)` under sampling, and explicit `join` kinds (`inner`, `leftouter`, `innerunique`, `leftanti`).
- `README-kit-commands.md` — Step-by-step Bash (Linux / macOS / WSL) and PowerShell (Windows) commands matching Steps 1–5 in the lesson.

## Prerequisites

- Resource group `rg-coppergate` (`swedencentral`) with:
  - Log Analytics workspace `law-coppergate26` and workspace-based Application Insights `appi-coppergate26`
  - `Monitoring Metrics Publisher` Entra RBAC role assigned on `appi-coppergate26`
  - Secret `appinsights-connection-string` stored in `kv-coppergate26`
  - Azure CLI extension `application-insights` installed (`az extension add -n application-insights -y`)
- Copy `kql_wave_gen.py`, `coppergate-queries.kql`, and `run-kql.sh` into `~/coppergate/observability/`.

## Quick Start (Steps 1–5)

1. **Emit the 25-request bimodal telemetry wave into `appi-coppergate26`:**
   ```bash
   cd ~/coppergate/observability
   source .venv/bin/activate
   echo "appi-coppergate26 ready"
   python kql_wave_gen.py
   ```
   Wait **~1–2 minutes** for Application Insights ingestion before running KQL queries.

2. **Expose tail latency (`avg` vs `p50`, `p95`, `p99`) from the terminal:**
   ```bash
   bash run-kql.sh percentiles
   ```

3. **Verify the average vs `p95` gap visually in the Azure portal Logs blade:**
   - Open `appi-coppergate26` -> **Monitoring -> Logs**, switch the query bar from **Simple mode** to **KQL mode**, run Q1 with `| evaluate narrow() | project Metric=Column, LatencyMs=todouble(Value)`, and inspect both the **Results** table and the **Chart** bar view.

4. **Join slow and failed `requests` with downstream `dependencies` on `operation_Id`:**
   ```bash
   bash run-kql.sh dependencies
   ```

5. **Join failed `requests` with `exceptions` and warning `traces` on `operation_Id`:**
   ```bash
   bash run-kql.sh failures
   ```

See `README-kit-commands.md` for Windows PowerShell equivalents and expected outputs, and `kql-quick-reference-card.md` for the full Exam AI-200 KQL operator and dual-schema mapping.

## Cost & Continuity

Both `law-coppergate26` (`PerGB2018`, 5 GB/month free allowance) and `appi-coppergate26` run at **`$0.00/hr` while idle**. Keep `law-coppergate26`, `appi-coppergate26`, `kv-coppergate26`, and `~/coppergate/observability/` live to reuse these KQL queries in Azure Workbooks and scheduled query alerts.
