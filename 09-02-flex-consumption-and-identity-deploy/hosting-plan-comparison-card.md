# Azure Functions Hosting Plans: Exam AI-200 Comparison Card

Choose the hosting plan that fits your scaling, cold-start, networking, timeout, and cost constraints.

| Capability | Classic Consumption (`Y1`) | Flex Consumption (`FC1`) — Recommended Serverless | Elastic Premium (`EP1`–`EP3`) | Dedicated (App Service Plan) |
|---|---|---|---|---|
| **Scale to zero ($0 idle)** | Yes | Yes (unless `alwaysReady` > 0) | No (min 1 pre-warmed instance billed 24/7) | No (billed for fixed VMs 24/7) |
| **Always-ready warm pool** | **No** (CLI rejects `--always-ready-instances`) | **Yes** (`alwaysReady` per `http`, `durable`, or `function:<name>`) | Yes (pre-warmed dedicated VMs) | Yes (enable **Always On** so non-HTTP triggers stay alive) |
| **VNet integration** | **No** (rejects VNet & network-restricted storage) | **Yes** (regional VNet integration, subnet delegated to `Microsoft.App/environments`) | **Yes** (full VNet integration + Private Endpoints) | **Yes** (tier-dependent VNet + Private Endpoints) |
| **Per-function scaling** | No (scales entire app together) | **Yes** (independent scaling per trigger/function group) | No (app-level worker scale) | Manual / App Service autoscale rules |
| **Instance memory sizes** | Fixed 1.5 GB | Selectable `512 MB`, `2048 MB` (default), `4096 MB` | `3.5 GB` (`EP1`), `7 GB` (`EP2`), `14 GB` (`EP3`) | Matches App Service Plan SKU |
| **Max scale-out instances** | 100 (Linux) / 200 (Windows) | Configurable `1` to `1,000` (default `100`) | Up to `100` (plan/region dependent) | Plan SKU ceiling (up to 30+ instances) |
| **Default / Max timeout** | 5 min / 10 min | 30 min / Unbounded (HTTP 230 s) | 30 min / Unbounded (HTTP 230 s) | 30 min / Unbounded (HTTP 230 s) |
| **OS & custom containers** | Linux (**EOL Sep 30, 2028**) & Windows; no custom containers | Linux code (Python 3.12+) & preview registry images | Linux & Windows; custom containers supported | Linux & Windows; custom containers supported |
| **Deployment package auth** | Storage connection string | `OneDeploy` via `SystemAssignedIdentity` or `UserAssignedIdentity` | Storage / ZIP / container pull | App Service deploy / container pull |

---

## Fast Exam AI-200 Decision Rules

1. **Need serverless pay-per-use PLUS VNet integration or optional warm instances?** -> Pick **Flex Consumption (`FC1`)**.
2. **Need guaranteed zero cold starts across the whole app on heavy dedicated VMs, Windows + VNet, or custom containers with elastic burst?** -> Pick **Elastic Premium (`EP1`–`EP3`)**.
3. **Already paying for underutilized App Service Plan VMs or need predictable fixed monthly billing?** -> Pick **Dedicated (App Service Plan)** and enable **Always On** for queue/timer/Change Feed triggers.
4. **Common exam trap:** Classic Consumption (`Y1`) **never** supports VNet integration or always-ready warm instances, caps executions at 10 minutes, and Linux Consumption reaches end-of-life on **September 30, 2028**.

---

## Passwordless Identity-Based Connection Checklist (Zero Secrets)

| Backing Service | Required Managed Identity RBAC Role(s) | App Settings (Double-Underscore Syntax) |
|---|---|---|
| **Host & Deploy Storage** (`stcoppergatefn26`, `allowSharedKeyAccess: false`) | `Storage Blob Data Owner` (host locks/leases), `Storage Queue Data Contributor`, `Storage Table Data Contributor` (+ `Storage Blob Data Contributor` for deploy) | Delete `AzureWebJobsStorage`; set `AzureWebJobsStorage__accountName` + `AzureWebJobsStorage__credential=managedidentity` |
| **Azure Service Bus** (`sb-coppergate26`, `disableLocalAuth: true`) | `Azure Service Bus Data Owner` (send + receive) — or separate `Data Sender` / `Data Receiver` | `ServiceBus__fullyQualifiedNamespace=<ns>.servicebus.windows.net` + `ServiceBus__credential=managedidentity` |
| **Azure Cosmos DB** (`cosmos-coppergate26`) | `Cosmos DB Built-in Data Contributor` (data-plane SQL RBAC, `--scope "/"`) | `Cosmos__accountEndpoint=https://<acct>.documents.azure.com/` + `Cosmos__credential=managedidentity` |
