# Lesson 11-01: Instrument Distributed AI Services with the Azure Monitor OpenTelemetry SDK

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/observability` against workspace-based Application Insights `appi-coppergate26`, Log Analytics workspace `law-coppergate26`, Service Bus `sb-coppergate26` (`manifests` queue), and Key Vault `kv-coppergate26` in resource group `rg-coppergate` (`swedencentral`).

> **Continuity & security note:** This lab builds on your Entra-only Service Bus namespace `sb-coppergate26` (`manifests` queue, Lesson `08-01`) and RBAC-authorized Key Vault `kv-coppergate26` (Lesson `10-01`). If you chose custom resource names, export `KEY_VAULT_URL="https://<your-vault>.vault.azure.net"` and `SERVICE_BUS_FQDN="<your-sb>.servicebus.windows.net"`. Never print or commit raw Application Insights connection strings or instrumentation keys.

## Files Included

- `setup-observability.sh` — Provisions pay-as-you-go Log Analytics workspace `law-coppergate26`, creates workspace-based Application Insights `appi-coppergate26` linked to that workspace, assigns the `Monitoring Metrics Publisher` Entra RBAC role to your signed-in identity, and stores `appinsights-connection-string` silently in `kv-coppergate26`.
- `otel_setup.py` — Shared telemetry helper that sets `OTEL_SERVICE_NAME`, creates `DefaultAzureCredential(exclude_managed_identity_credential=True)` locally (avoiding IMDS noise on Application Map), fetches `appinsights-connection-string` from Key Vault, and calls `configure_azure_monitor(connection_string=..., credential=...)`.
- `otel_api.py` — Instrumented FastAPI intake service (`coppergate-api`) calling `init_telemetry(...)` before `fastapi.FastAPI()`, opening custom span `coppergate.triage.intake` with `shipment.*` attributes, injecting W3C `traceparent` into Service Bus `application_properties`, and returning a safe 12-character `trace12` prefix.
- `otel_worker.py` — Instrumented Service Bus worker (`coppergate-worker`) that receives and completes a message from `manifests`, decodes AMQP `b"traceparent"`, contrasts `broken` mode (`context=None`, `linked=False`) against `linked` mode (`prop.extract(...)`, `linked=True`), emits `SpanKind.CONSUMER` (`coppergate.triage.classify`) + nested `coppergate.tariff.check`, and calls `force_flush(15000)` before exit.
- `README-kit-commands.md` — Complete Bash (Linux / macOS / WSL) and PowerShell (Windows) step-by-step command reference plus an Exam AI-200 OpenTelemetry, W3C `traceparent`, Entra RBAC, and telemetry signals quick reference table.

## Prerequisites

- Resource group `rg-coppergate` (`swedencentral`) with:
  - Entra-only Service Bus `sb-coppergate26` and queue `manifests` (`Azure Service Bus Data Sender` + `Azure Service Bus Data Receiver` roles on your signed-in user)
  - RBAC-enabled Key Vault `kv-coppergate26` (`Key Vault Secrets Officer` role for setup, `Key Vault Secrets User` for runtime reads)
- Copy `setup-observability.sh`, `otel_setup.py`, `otel_api.py`, and `otel_worker.py` into `~/coppergate/observability/`.

## Quick Start (Steps 1–5)

1. **Install Python SDKs, CLI extension, and provision workspace-based Application Insights:**
   ```bash
   cd ~/coppergate/observability
   export AZURE_CORE_ONLY_SHOW_ERRORS=1
   python3 -m venv .venv && source .venv/bin/activate
   pip install --disable-pip-version-check \
     azure-monitor-opentelemetry azure-servicebus \
     azure-keyvault-secrets azure-identity fastapi uvicorn
   az extension add -n application-insights -y -o none
   bash setup-observability.sh
   ```
2. **Verify workspace mode, Key Vault metadata, and `Monitoring Metrics Publisher` RBAC:**
   ```bash
   az monitor log-analytics workspace show -g rg-coppergate -n law-coppergate26 \
     --query "{workspace:name,sku:sku.name,days:retentionInDays,state:provisioningState}" -o yaml
   az monitor app-insights component show -g rg-coppergate -a appi-coppergate26 \
     --query "{app:name,mode:ingestionMode,days:retentionInDays,state:provisioningState}" -o yaml
   az keyvault secret show --vault-name kv-coppergate26 -n appinsights-connection-string \
     --query "{secret:name,enabled:attributes.enabled}" -o yaml
   az role definition list --name "Monitoring Metrics Publisher" \
     --query "[0].{role:roleName,dataActions:permissions[0].dataActions}" -o yaml
   ```
3. **Start the instrumented FastAPI intake service and post cold-chain manifest `CG-4821`:**
   ```bash
   uvicorn otel_api:app --port 8000 > /tmp/otel_api.log 2>&1 &
   sleep 4 && grep -m1 "Application startup complete" /tmp/otel_api.log
   curl -s -X POST http://127.0.0.1:8000/triage \
     -H "Content-Type: application/json" \
     -d '{"id":"CG-4821","port":"RTM","cold_chain":true}' && echo
   ```
4. **Contrast broken (`linked=False`) vs linked (`linked=True`) W3C `traceparent` propagation:**
   ```bash
   python otel_worker.py broken
   curl -s -X POST http://127.0.0.1:8000/triage \
     -H "Content-Type: application/json" \
     -d '{"id":"CG-4821","port":"RTM","cold_chain":true}' && echo
   python otel_worker.py linked
   ```
5. **Verify both services share one `operation_Id` live in Application Insights (replace `<12-hex>` with the linked prefix):**
   ```bash
   LINKED="<12-hex>"
   Q="union withsource=tbl requests, dependencies
     | where timestamp > ago(30m)
     | where operation_Id startswith '$LINKED'
     | where duration > 0
     | order by timestamp asc
     | project op12=substring(operation_Id,0,12), role=cloud_RoleName, tbl, span=name, ms=round(duration,1)"
   az monitor app-insights query -g rg-coppergate -a appi-coppergate26 \
     --analytics-query "$Q" --query "tables[0].rows" -o tsv | sed 's/\t/  /g'
   ```

See `README-kit-commands.md` for Windows PowerShell equivalents, expected outputs, and the Exam AI-200 OpenTelemetry quick reference.

## Cost & Continuity

Both `law-coppergate26` (`PerGB2018`, 5 GB/month free allowance) and `appi-coppergate26` run at **`$0.00/hr` while idle**. Keep `law-coppergate26`, `appi-coppergate26`, `kv-coppergate26`, and `sb-coppergate26` live for the remaining Module 11 observability labs.
