# Lesson 11-04: Build Interactive Workbooks and Scheduled KQL Alerts for AI Operations

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/observability` against workspace-based Application Insights `appi-coppergate26` and Log Analytics workspace `law-coppergate26` in resource group `rg-coppergate` (`swedencentral`).

> **Continuity & security note:** This lab builds directly on your workspace-based Application Insights resource `appi-coppergate26` and the bimodal `wave="kql"` telemetry from Lesson `11-03`. If you chose custom resource names, update `RG`, `APP`, and `LOC` at the top of `deploy-workbook.sh` and `create-alert.sh`. Never print or commit raw resource IDs, connection strings, or webhook secrets.

## Files Included

- `deploy-workbook.sh` — Resolves `appi-coppergate26` silently, computes a deterministic `uuid5` Workbook resource name for idempotent updates, loads `workbook-template.json` into `--serialized-data "$DATA"`, and publishes the shared **Coppergate AI Operations** Workbook with 4 clean YAML confirmation fields.
- `workbook-template.json` — `Notebook/1.0` Azure Monitor Workbook template with shared `TimeRange` (`Last 4 hours` default, custom allowed) and `SlowMs` (`500` / `1000` / `2000 ms (SLA)`) pill parameters driving three live KQL panels:
  - **Average vs Tail Latency (ms)** bar chart (`avg`, `p50`, `p95`, `p99`)
  - **Slow & Failed Operations (above {SlowMs} ms)** joined `requests` + `dependencies` grid with 8-character operation prefixes
  - **Dependency Latency & Failure Breakdown** table (`Calls`, `AvgMs`, `P95Ms`, `Failed`)
- `create-alert.sh` — Creates Action Group `ag-coppergate-oncall` (short name `cg-oncall`, Common Alert Schema enabled) and scheduled query alert rule `alert-coppergate-p95-sla` (`max 'p95' from 'Q' > 1000`, `5m` evaluation frequency, `15m` sliding window, Severity `2`, `--auto-mitigate true`) against `appi-coppergate26`.
- `README-kit-commands.md` — Step-by-step Bash (Linux / macOS / WSL) and PowerShell (Windows) commands matching Steps 1–5 in the lesson, plus the Workbooks vs Dashboards vs Scheduled Query Alerts decision table and alert tuning cheat sheet.

## Prerequisites

- Resource group `rg-coppergate` (`swedencentral`) with `law-coppergate26` and `appi-coppergate26` populated with the bimodal shipment wave from Lesson `11-03`.
- Azure CLI extensions installed:
  ```bash
  az extension add --name application-insights --yes
  az extension add --name scheduled-query --allow-preview true --yes
  ```
- Copy `deploy-workbook.sh`, `workbook-template.json`, and `create-alert.sh` into `~/coppergate/observability/`.

## Quick Start (Steps 1–5)

1. **Deploy the shared Coppergate AI Operations Workbook:**
   ```bash
   cd ~/coppergate/observability
   echo "ops_env: appi-coppergate26 ready"
   bash deploy-workbook.sh
   ```

2. **Open the live Workbook in the Azure portal:**
   - Open `appi-coppergate26` -> **Monitoring -> Workbooks** -> **Coppergate AI Operations**.
   - Inspect **Average vs Tail Latency (ms)** (`avg` vs `p50`, `p95`, `p99`), **Slow & Failed Operations**, and **Dependency Latency & Failure Breakdown**.

3. **Toggle interactive Workbook parameters live:**
   - Switch **Slow threshold (ms)** from `1000 ms (warn)` to `2000 ms (SLA)` and watch **Slow & Failed Operations (above 2000 ms)** refresh live without editing KQL code.
   - Switch **Time range** from `Last 4 hours` to `Last 24 hours` to re-query all three KQL panels in sync.

4. **Deploy the Action Group and scheduled query alert rule:**
   ```bash
   bash create-alert.sh
   ```

5. **Verify the live alert rule in the Azure portal:**
   - Open `appi-coppergate26` -> **Monitoring -> Alerts -> Alert rules** -> **alert-coppergate-p95-sla**.
   - Confirm **Scope** (`appi-coppergate26`), **Actions** (`ag-coppergate-oncall`), **Conditions** (`p95 > 1000`), and expand **Query** to inspect the live percentile KQL.

See `README-kit-commands.md` for Windows PowerShell equivalents, the Workbooks vs Dashboards vs Alerts decision matrix, and scheduled query alert tuning guidelines.

## Cost & Continuity

The shared Azure Monitor Workbook and Action Group add **`$0.00/hr`** idle cost, and the 5-minute scheduled query alert rule estimates **`$1.50/month`** while active. Keep your `rg-coppergate` resources running if you are continuing through Module 11, and delete or disable the alert rule when finished practicing.
