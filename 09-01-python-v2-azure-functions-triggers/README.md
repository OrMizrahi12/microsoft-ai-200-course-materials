# Lesson 09-01: Build Python v2 Azure Functions with HTTP, Service Bus, and Cosmos DB Triggers

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/functions` against the live Entra-only `Standard` Service Bus
namespace `sb-coppergate26` and serverless Cosmos DB for NoSQL account `cosmos-coppergate26`
(`rg-coppergate`, `swedencentral`).

> **Zero-secret & idle-cost note:** Local host storage runs on **Azurite** (`$0.00/hr`), and
> connections to live Service Bus and Cosmos DB use **passwordless Microsoft Entra ID** hostnames
> (`ServiceBus__fullyQualifiedNamespace` and `Cosmos__accountEndpoint`) authenticated through your
> active `az login` session — zero connection strings or access keys.

## Files Included

- `host.json` — Azure Functions v2 runtime config (`Microsoft.Azure.Functions.ExtensionBundle` `[4.*, 5.0.0)` and scoped `.User` log levels).
- `local.settings.example.json` — Passwordless local settings template (`UseDevelopmentStorage=true` + Entra-only hostnames). Copy to `local.settings.json` locally and never commit `local.settings.json`.
- `requirements.txt` — Single dependency (`azure-functions`); declarative bindings eliminate manual Service Bus and Cosmos DB SDK client packages.
- `function_app.py` — Main Python v2 app (`func.FunctionApp`) registering the Blueprint and defining `triage_http` (`@app.route` + `@app.service_bus_queue_output` with HTTP 400 validation).
- `triggers_bp.py` — Modular Blueprint (`func.Blueprint()`) defining `process_manifest` (`@bp.service_bus_queue_trigger` + `@bp.cosmos_db_output`) and `on_shipment_change` (`@bp.cosmos_db_trigger` on the Change Feed).

## Prerequisites

- Python `3.12` and an active `az login` session.
- Live resource group `rg-coppergate` (`swedencentral`) containing:
  - Entra-only Service Bus namespace `sb-coppergate26`, queue `manifests`, and your user assigned **Azure Service Bus Data Owner**.
  - Serverless Cosmos DB account `cosmos-coppergate26`, database `coppergate`, container `shipments` (`/portCode`), and your user assigned **Cosmos DB Built-in Data Contributor**.

---

## Step 1: Install Azure Functions Core Tools v4 and Azurite

### Linux (Ubuntu / Debian)
```bash
npm install -g azure-functions-core-tools@4 azurite
func --version
azurite --version
```
*(Alternative Linux package install: configure Microsoft's APT repository, run `sudo apt-get install -y azure-functions-core-tools-4`, and install Azurite with `npm install -g azurite`.)*

### macOS (Homebrew + npm)
```bash
brew tap azure/functions
brew install azure-functions-core-tools@4
npm install -g azurite
func --version
azurite --version
```

### Windows (PowerShell with Winget + npm)
```powershell
winget install -e --id Microsoft.Azure.FunctionsCoreTools --source winget --accept-source-agreements --accept-package-agreements
npm install -g azurite
func --version
azurite --version
```
*(You can also install the **Azurite** extension in Visual Studio Code if you prefer starting the emulator from the Command Palette.)*

---

## Step 2: Create the Python Virtual Environment and Cosmos DB `leases` Container

Create `~/coppergate/functions`, copy `host.json`, `local.settings.example.json`,
`requirements.txt`, `function_app.py`, and `triggers_bp.py` into it, then prepare `.venv` and
pre-create the Change Feed `leases` container:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/functions
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check -r requirements.txt

az cosmosdb sql container create -g rg-coppergate -a cosmos-coppergate26 \
  -d coppergate -n leases -p /id --only-show-errors -o none

func --version && azurite --version
az cosmosdb sql container show -g rg-coppergate -a cosmos-coppergate26 \
  -d coppergate -n leases --only-show-errors -o yaml \
  --query "{container:resource.id,pk:resource.partitionKey.paths[0]}"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\functions"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -q --disable-pip-version-check -r requirements.txt

az cosmosdb sql container create -g rg-coppergate -a cosmos-coppergate26 `
  -d coppergate -n leases -p /id --only-show-errors -o none

func --version; azurite --version
az cosmosdb sql container show -g rg-coppergate -a cosmos-coppergate26 `
  -d coppergate -n leases --only-show-errors -o yaml `
  --query "{container:resource.id,pk:resource.partitionKey.paths[0]}"
```

> **Why pre-create `leases`?** Data-plane RBAC (`Cosmos DB Built-in Data Contributor`) authorizes
> reading and writing items, not control-plane container creation. Pre-creating `leases` with
> Azure CLI and setting `create_lease_container_if_not_exists=False` keeps both local testing and
> Managed Identity cloud deployments passwordless.

Expected output:
```text
4.17.0
3.38.0
container: leases
pk: /id
```

---

## Step 3: Configure Local Settings, Start Azurite, and Boot `func start`

Copy `local.settings.example.json` to `local.settings.json` (update the Service Bus or Cosmos DB
hostnames if yours differ), launch Azurite silently, and start the local Functions host:

**Linux / macOS (Bash):**
```bash
cp local.settings.example.json local.settings.json
azurite --silent --location /tmp/azurite >/dev/null 2>&1 &
func start --port 7071 >/tmp/func.log 2>&1 &
```

Wait for Extension Bundle v4 and the Python worker to initialize on first boot (~7–30 seconds),
then inspect the startup banner and registered functions:

```bash
head -n 16 /tmp/func.log
```

**Windows (PowerShell — run Azurite and `func start` in separate terminals or background jobs):**
```powershell
Copy-Item local.settings.example.json local.settings.json
Start-Process azurite -ArgumentList "--silent", "--location", "$env:TEMP\azurite" -NoNewWindow
func start --port 7071
```

Expected functions registered:
- `triage_http: [POST] http://localhost:7071/api/triage`
- `on_shipment_change: cosmosDBTrigger`
- `process_manifest: serviceBusTrigger`

---

## Step 4: Test HTTP 400 Edge Validation (`CG-9904` Missing `hsCode`)

Send malformed manifest `CG-9904` without `hsCode` and confirm the HTTP trigger returns `HTTP=400`
before calling `msg.set(...)`, leaving zero trigger log lines:

**Linux / macOS (Bash):**
```bash
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/triage \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-9904","portCode":"RTM","coldChain":true}'
grep -c 'trigger\]' /tmp/func.log || true
```

**Windows (PowerShell):**
```powershell
curl.exe -s -w "`nHTTP=%{http_code}`n" -X POST http://localhost:7071/api/triage `
  -H "Content-Type: application/json" `
  -d '{\"id\":\"CG-9904\",\"portCode\":\"RTM\",\"coldChain\":true}'
```

Expected output:
```text
{"error": "missing hsCode"}
HTTP=400
0
```

---

## Step 5: Run the Full 3-Trigger Chain (`CG-4821` Cold-Chain Vaccine Manifest)

Send valid manifest `CG-4821` (`portCode="RTM"`, `hsCode="3002.41"`, `coldChain=true`) and watch
HTTP, Service Bus, and Cosmos DB Change Feed fire end to end:

**Linux / macOS (Bash):**
```bash
curl -s -w "\nHTTP=%{http_code}\n" -X POST http://localhost:7071/api/triage \
  -H "Content-Type: application/json" \
  -d '{"id":"CG-4821","portCode":"RTM","hsCode":"3002.41","coldChain":true}'
sleep 6
grep 'trigger\]' /tmp/func.log
```

**Windows (PowerShell):**
```powershell
curl.exe -s -w "`nHTTP=%{http_code}`n" -X POST http://localhost:7071/api/triage `
  -H "Content-Type: application/json" `
  -d '{\"id\":\"CG-4821\",\"portCode\":\"RTM\",\"hsCode\":\"3002.41\",\"coldChain\":true}'
```

Expected output:
```text
{"queued": "CG-4821"}
HTTP=202
[...] [http-trigger] queued CG-4821 port=RTM
[...] [sb-trigger] saved CG-4821 priority=HIGH
[...] [cosmos-trigger] synced CG-4821 port=RTM priority=HIGH
```

---

## Key Exam AI-200 Rules to Remember

- **Iron structural rule:** Every Azure Function has **exactly ONE trigger** (starts execution) plus **zero or more input/output bindings** (declarative connections). Split multi-stage pipelines into small focused functions so each event source scales independently.
- **Trigger & binding pairs:**
  - **HTTP trigger + Service Bus output binding:** Fast edge validation returning `202 Accepted` without blocking on downstream writes.
  - **Service Bus queue trigger + Cosmos DB output binding:** Crash-safe `PEEK_LOCK` worker processing with declarative document upserts (`create_if_not_exists=False`).
  - **Cosmos DB Change Feed trigger:** Reactive downstream fan-out using a pre-created `leases` container (`create_lease_container_if_not_exists=False`) under data-plane RBAC.
- **When to use native Python SDK clients:** Drop down from declarative bindings to native SDK clients only for complex queries, multi-item transactions, or custom pagination.

---

## Continuity Note

Keep `~/coppergate/functions` (`function_app.py`, `triggers_bp.py`, `host.json`, `requirements.txt`,
`.venv`), `sb-coppergate26`, and `cosmos-coppergate26` (`shipments` and `leases`) in place so you
can deploy this exact Python v2 Function App to Azure Functions Flex Consumption with Managed
Identity.
