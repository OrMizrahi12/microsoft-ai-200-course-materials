# Lesson 11-02: Correlate Latency Bottlenecks Across Services and Tune Telemetry Sampling

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/observability` against workspace-based Application Insights `appi-coppergate26`, Log Analytics workspace `law-coppergate26`, and Key Vault `kv-coppergate26` in resource group `rg-coppergate` (`swedencentral`).

> **Continuity & security note:** This lab builds directly on Lesson `11-01` (`appi-coppergate26` linked to `law-coppergate26`, `Monitoring Metrics Publisher` Entra RBAC role, `appinsights-connection-string` stored in `kv-coppergate26`, and `~/coppergate/observability/.venv`). Never print or commit raw Application Insights connection strings or instrumentation keys.

## Files Included

- `slow_manifest_repro.py` — Fires a five-manifest concurrent wave (`CG-4819` through `CG-4823`) where `CG-4821` stalls `1.45 s` inside `pgvector.tariff`. Contrasts `logs` mode (10 interleaved flat stdout lines with zero manifest or hop attribution) against `trace` mode (`sampling_ratio=1.0`, correlated `POST /triage` server span + `redis`, `pgvector.tariff`, and `worker` client spans, flushed with `force_flush()`).
- `query-bottleneck.sh` — Runs `az monitor app-insights query` with `-o tsv` formatted into clean columns: `waterfall` unites `requests` and `dependencies` for the latest `CG-4821` `operation_Id` sorted by milliseconds, and `sampled` compares stored row counts against `sum(itemCount)` for `batch=s25`.
- `sampling_config.py` — Contrasts naive independent per-service 25% random sampling (`31` complete traces, `144` shredded orphans) against deterministic coherent `ApplicationInsightsSampler(0.25)` (`99` complete traces, `0` orphans) across 400 two-service traces, and exports a live 40-trace batch at `sampling_ratio=0.25` (`itemCount=4`) in `live` mode.
- `README-kit-commands.md` — Complete Bash (Linux / macOS / WSL) and PowerShell (Windows) step-by-step command reference plus an Exam AI-200 telemetry sampling strategy table and common traps.

## Prerequisites

- Lesson `11-01` resources live in `rg-coppergate` (`swedencentral`):
  - Log Analytics workspace `law-coppergate26` and workspace-based Application Insights `appi-coppergate26`
  - `Monitoring Metrics Publisher` role assigned to your signed-in identity on `appi-coppergate26`
  - `appinsights-connection-string` stored in Key Vault `kv-coppergate26`
  - Azure CLI `application-insights` extension (`az extension add -n application-insights -y`)
  - Python virtual environment `~/coppergate/observability/.venv` with `azure-monitor-opentelemetry` and `azure-identity`
- Copy `slow_manifest_repro.py`, `query-bottleneck.sh`, and `sampling_config.py` into `~/coppergate/observability/`.

## Quick Start (Steps 1–6)

1. **Load the telemetry environment silently from Key Vault and test flat console logs:**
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
2. **Emit correlated OpenTelemetry spans at full capture (`sampling_ratio=1.0`):**
   ```bash
   python slow_manifest_repro.py trace
   ```
3. **Isolate the slow hop for `CG-4821` in Application Insights:**
   ```bash
   bash query-bottleneck.sh waterfall
   ```
4. **Inspect the same trace in the Azure portal:**
   - Open `appi-coppergate26` -> **Investigate -> Application map** to inspect `coppergate-triage` and its dependency edges (`pgvector.tariff`, `redis`, `worker`).
   - Open **Investigate -> Transaction search**, search `CG-4821`, open the slow `POST /triage` trace, and click `pgvector.tariff` to verify the `1.4 s` Gantt bar and `manifest.id = CG-4821`.
5. **Run the 400-trace sampling shootout and export a live 25% sampled batch:**
   ```bash
   python sampling_config.py
   python sampling_config.py live
   ```
6. **Verify live `itemCount` reconstruction in Application Insights:**
   ```bash
   bash query-bottleneck.sh sampled
   ```

See `README-kit-commands.md` for Windows PowerShell equivalents, expected outputs, and the full Exam AI-200 telemetry sampling decision table.

## Cost & Continuity

Both `law-coppergate26` (`PerGB2018`, 5 GB/month free allowance) and `appi-coppergate26` run at **`$0.00/hr` while idle**. Keep `law-coppergate26`, `appi-coppergate26`, `kv-coppergate26`, and `~/coppergate/observability/.venv` live for the remaining Module 11 KQL and alerting labs.
