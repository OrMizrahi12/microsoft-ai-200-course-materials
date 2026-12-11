# Lesson 11-04: Interactive Workbooks & Scheduled KQL Alerts — Kit Commands

Follow-along commands for **Coppergate Freight** (`rg-coppergate`, `appi-coppergate26`, `swedencentral`).
Prerequisite: `appi-coppergate26` populated with the bimodal `wave="kql"` telemetry from Lesson `11-03`, and Azure CLI extensions installed:

```bash
az extension add --name application-insights --yes
az extension add --name scheduled-query --allow-preview true --yes
```

---

## Step 1 — Deploy the Coppergate Operations Workbook

**Bash (Linux / macOS / WSL / Git Bash)**
```bash
bash deploy-workbook.sh
```

**PowerShell (Windows)**
```powershell
$RG = "rg-coppergate"; $APP = "appi-coppergate26"; $LOC = "swedencentral"
$APP_ID = az monitor app-insights component show -g $RG -a $APP --query id -o tsv --only-show-errors
$WB_ID = [guid]::NewGuid().ToString()
$DATA = Get-Content -Raw workbook-template.json

az monitor app-insights workbook create `
  -g $RG -n $WB_ID -l $LOC `
  --source-id $APP_ID `
  --display-name "Coppergate AI Operations" `
  --category workbook --kind shared --version "Notebook/1.0" `
  --serialized-data $DATA `
  --query "{display:displayName,category:category,kind:kind,version:version}" `
  -o yaml --only-show-errors
```

> **Note on `--serialized-data`:** `az monitor app-insights workbook create` expects the JSON string itself (for example `"$(cat workbook-template.json)"` in Bash or `Get-Content -Raw` in PowerShell), not an `@filename` shorthand. Using a deterministic `uuid5` name in Bash makes re-running `deploy-workbook.sh` idempotent.

---

## Step 2 & Step 3 — Explore the Interactive Workbook in Azure Portal

1. Open [Azure Portal](https://portal.azure.com) and navigate to **appi-coppergate26** -> **Monitoring** -> **Workbooks**.
2. Open **Coppergate AI Operations** under **Shared Workbooks**.
3. Inspect the three live KQL panels:
   - **Average vs Tail Latency (ms)** bar chart (`avg` vs `p50`, `p95`, `p99`)
   - **Slow & Failed Operations (above {SlowMs} ms)** grid (`CG-4821`, `CG-4822` in `pgvector.tariff`; `CG-9904` in `tariff.partner`)
   - **Dependency Latency & Failure Breakdown** grid (`Calls`, `AvgMs`, `P95Ms`, `Failed`)
4. Toggle **Slow threshold (ms)** from **1000 ms (warn)** to **2000 ms (SLA)** and switch **Time range** between **Last 4 hours** and **Last 24 hours** to watch the parameterized KQL panels refresh live without editing query code.

---

## Step 4 — Deploy the Action Group & Scheduled Query Alert

**Bash (Linux / macOS / WSL / Git Bash)**
```bash
bash create-alert.sh
```

**PowerShell (Windows)**
```powershell
$RG = "rg-coppergate"; $APP = "appi-coppergate26"; $LOC = "swedencentral"
$Q = 'requests | summarize p95=percentile(duration,95) by bin(timestamp,5m)'
$APP_ID = az monitor app-insights component show -g $RG -a $APP --query id -o tsv --only-show-errors
$AG_ID = az monitor action-group create -g $RG -n ag-coppergate-oncall `
  --short-name cg-oncall `
  --action webhook oncall https://func-coppergate26.azurewebsites.net/oncall usecommonalertschema `
  --query id -o tsv --only-show-errors

az monitor scheduled-query create -g $RG -n alert-coppergate-p95-sla `
  -l $LOC --scopes $APP_ID --action-groups $AG_ID `
  --condition "max 'p95' from 'Q' > 1000" --condition-query "Q=$Q" `
  --evaluation-frequency 5m --window-size 15m --severity 2 `
  --auto-mitigate true --description "Coppergate p95 SLA guard" `
  --query "{rule:name,on:enabled,sev:severity,freq:evaluationFrequency,win:windowSize,mitigate:autoMitigate,p95_gt:criteria.allOf[0].threshold}" `
  -o yaml --only-show-errors
```

Replace the synthetic webhook URL with your real team webhook, Logic App, Azure Function, or email receiver (`--action email oncall <team-alias>`) in production.

---

## Step 5 — Verify the Alert Rule & Action Group in Azure Portal

1. In **appi-coppergate26**, select **Monitoring** -> **Alerts** -> **Alert rules**.
2. Open **alert-coppergate-p95-sla** and confirm:
   - **Status**: `Enabled`
   - **Severity**: `2 - Warning`
   - **Condition**: `max 'p95' > 1000`, evaluation frequency `5 minutes`, lookback window `15 minutes`, auto-resolve (`autoMitigate`) enabled
   - **Actions**: `ag-coppergate-oncall` linked with Common Alert Schema enabled.

---

## Exam AI-200 Quick Reference

### Azure Workbook vs Azure Dashboard vs Scheduled Query Alert

| Tool | Primary job | Interactivity & automation | When to choose it |
|---|---|---|---|
| **Azure Workbook** | Multi-step interactive investigation and operational runbooks | Live parameters (`TimeRange`, thresholds, dropdowns), dynamic KQL charts & grids | Engineers actively triaging latency spikes, comparing dependencies, or slicing incidents interactively |
| **Azure Dashboard** | Shared at-a-glance health board pinned across Azure resources | Fixed pinned tiles and global time range; minimal drill-down logic | Wallboard or executive summary of key health tiles without interactive query parameters |
| **Scheduled query alert** | Proactive, unattended detection and on-call paging | Runs KQL on a fixed schedule (`evaluation-frequency`), invokes an **Action Group** when threshold breaches | Catching `p95` SLA breaches or HTTP 500 spikes automatically before cargo cutoffs fail |

### Scheduled Query Alert Tuning Cheat Sheet

- **Evaluation frequency vs Window size:** Set `--window-size` larger than or equal to `--evaluation-frequency` (for example, `5m` frequency over a `15m` sliding window) so every run overlaps previous samples, catching sustained breaches without alerting on a single transient outlier.
- **Avoid hardcoded `ago()` inside alert KQL:** Let `--window-size` control the lookback range automatically so alert evaluation stays aligned with the rule schedule.
- **Metric measurement vs row count:**
  - Use `max 'p95' from 'Q' > 1000` (with `summarize p95=percentile(duration,95) by bin(timestamp,5m)`) to alert on computed latency percentiles.
  - Use `count 'Q' > 10` (with `requests | where success == false`) to alert on failed-request spikes.
- **Severity levels:** `0` Critical, `1` Error, `2` Warning (proactive SLA guard), `3` Informational, `4` Verbose.
- **Action Group (`usecommonalertschema`):** Standardizes JSON payloads across email, SMS, webhook, Azure Functions, Logic Apps, and ITSM receivers; `short-name` is capped at 12 characters.
- **Auto-mitigate (`--auto-mitigate true`):** Automatically resolves the fired alert once subsequent evaluations return below threshold, keeping on-call queues clean.
