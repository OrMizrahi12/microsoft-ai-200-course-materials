# Lesson 09-02: Configure Hosting Plans, Managed Identity, and Deploy Function Apps

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/functions` against the live resource group `rg-coppergate`
(`swedencentral`) containing Entra-only Standard Service Bus `sb-coppergate26` (`manifests` queue)
and serverless Cosmos DB `cosmos-coppergate26` (`coppergate` database, `shipments` and `leases` containers).

> **Zero-secret & idle-cost note:** With `alwaysReady: []`, `func-coppergate26` on **Flex Consumption (`FC1`)**
> and serverless `cosmos-coppergate26` scale down to **`$0.00/hr` idle**. All host storage, Service Bus, and
> Cosmos DB bindings authenticate through **System-Assigned Managed Identity** and double-underscore
> hostnames — zero stored connection strings or account keys.

## Files Included

- `deploy-functions.sh` — Provisions host storage (`stcoppergatefn26`) and Flex Consumption (`FC1`) Function App (`func-coppergate26`, Python `3.12`, `2048 MB`, max `40` instances, `SystemAssignedIdentity` deployment storage auth, App Insights disabled until Module 11).
- `grant-identity-rbac.sh` — Assigns the 5 least-privilege RBAC roles to the Function App's Managed Identity across Storage, Service Bus, and Cosmos DB, deletes the CLI-injected legacy `AzureWebJobsStorage` key setting, applies `identity-settings.json`, and disables storage shared keys (`--allow-shared-key-access false`).
- `identity-settings.json` — Six passwordless double-underscore app settings (`AzureWebJobsStorage__accountName`, `ServiceBus__fullyQualifiedNamespace`, `Cosmos__accountEndpoint`, plus `__credential: managedidentity` for all three).
- `verify-cloud-chain.sh` — Verifies `FlexConsumption` SKU, `allowSharedKeyAccess: false`, `0` secret connection strings, fetches the `triage_http` function key silently into `$FK`, sends vaccine manifest `CG-4821` (`env: "flex"`) via `-H "x-functions-key: $FK"`, and runs `check_cosmos.py`.
- `check_cosmos.py` — Performs a `1.00 RU` Cosmos DB point read (`read_item("CG-4821", partition_key="RTM")`) using `DefaultAzureCredential` to confirm `priority=HIGH` and `env=flex`.
- `hosting-plan-comparison-card.md` — Exam AI-200 four-tier Azure Functions hosting plan comparison matrix (`Classic Consumption Y1` vs `Flex Consumption FC1` vs `Elastic Premium EP1–EP3` vs `Dedicated App Service Plan`) plus the passwordless identity-based connection checklist.

## Prerequisites

- Completed Lesson `09-01` folder `~/coppergate/functions` containing `function_app.py`, `triggers_bp.py`, `host.json`, `requirements.txt`, and `func 4.17.0` on `PATH`.
- Live resources in `rg-coppergate` (`swedencentral`):
  - Entra-only Standard Service Bus `sb-coppergate26` (`manifests` queue)
  - Serverless Cosmos DB `cosmos-coppergate26` (`coppergate` database, `shipments` + `leases` containers)
- Copy all five code/config files from this kit (`deploy-functions.sh`, `grant-identity-rbac.sh`, `identity-settings.json`, `verify-cloud-chain.sh`, `check_cosmos.py`) into `~/coppergate/functions/`.
- Ensure `~/coppergate/cosmos/.venv` (with `azure-cosmos` and `azure-identity`) is present for `check_cosmos.py`.

---

## Step 1: Confirm Flex Consumption Region and Create Host Storage

### Linux / macOS (Bash)
```bash
export AZURE_CORE_ONLY_SHOW_ERRORS=1 AZURE_DEFAULTS_GROUP=rg-coppergate
az functionapp list-flexconsumption-locations \
  --query "[?name=='swedencentral'].name" -o tsv
az storage account create -n stcoppergatefn26 -l swedencentral \
  --sku Standard_LRS --allow-blob-public-access false -o none
echo "storage_ready: stcoppergatefn26"
```

### Windows (PowerShell)
```powershell
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
$env:AZURE_DEFAULTS_GROUP = "rg-coppergate"
az functionapp list-flexconsumption-locations --query "[?name=='swedencentral'].name" -o tsv
az storage account create -n stcoppergatefn26 -l swedencentral --sku Standard_LRS --allow-blob-public-access false -o none
Write-Output "storage_ready: stcoppergatefn26"
```

Expected output:
```text
swedencentral
storage_ready: stcoppergatefn26
```

---

## Step 2: Contrast Classic vs Flex Consumption and Provision `FC1`

Verify that Classic Consumption immediately rejects `--always-ready-instances`:

```bash
az functionapp create -n func-cg-y1 -s stcoppergatefn26 \
  --consumption-plan-location swedencentral --os-type Linux \
  --runtime python --runtime-version 3.12 --always-ready-instances http=1
```

Azure CLI blocks the command locally before calling ARM, reporting that `--always-ready-instances`
must be used with `--flexconsumption-location`. Classic Consumption also lacks out-of-the-box VNet
integration, caps execution at 10 minutes, and Linux Consumption reaches end-of-life on September 30, 2028.

Now provision Coppergate's **Flex Consumption (`FC1`)** app (`Python 3.12`, `2048 MB`, max `40` instances,
`SystemAssignedIdentity` deployment storage):

```bash
bash deploy-functions.sh
```

Expected output:
```yaml
auth: SystemAssignedIdentity
identity: SystemAssigned
py: '3.12'
sku: FlexConsumption
```

Confirm Flex Consumption accepts `alwaysReady` warm capacity and immediately delete it to keep
overnight idle spend at **`$0.00/hr`**:

```bash
az functionapp scale config always-ready set -n func-coppergate26 \
  --settings http=1 -o yaml
az functionapp scale config always-ready delete -n func-coppergate26 \
  --setting-names http -o yaml
```

---

## Step 3 & Step 4: Grant Least-Privilege RBAC and Switch to Passwordless Settings

> **Important Azure CLI nuance:** Even when `--deployment-storage-auth-type SystemAssignedIdentity` is passed,
> `az functionapp create` still writes a legacy key-based `AzureWebJobsStorage` connection string.
> `grant-identity-rbac.sh` grants all 5 least-privilege RBAC roles, deletes `AzureWebJobsStorage`, applies
> `@identity-settings.json`, and disables storage shared keys (`--allow-shared-key-access false`).

```bash
bash grant-identity-rbac.sh
```

Wait ~20 seconds for Azure RBAC propagation, then verify zero secret settings remain:

```bash
az storage account show -n stcoppergatefn26 \
  --query "{storage:name,sharedKey:allowSharedKeyAccess}" -o yaml
az functionapp config appsettings list -n func-coppergate26 \
  --query "[?contains(name,'__')].[name,value]" -o tsv | sort | sed 's/\t/: /'
Q="length([?name=='AzureWebJobsStorage'])"
echo "legacy_storage_key: $(az functionapp config appsettings list -n func-coppergate26 --query "$Q" -o tsv)"
```

Expected output:
```text
sharedKey: false
storage: stcoppergatefn26
AzureWebJobsStorage__accountName: stcoppergatefn26
AzureWebJobsStorage__credential: managedidentity
Cosmos__accountEndpoint: https://cosmos-coppergate26.documents.azure.com/
Cosmos__credential: managedidentity
ServiceBus__credential: managedidentity
ServiceBus__fullyQualifiedNamespace: sb-coppergate26.servicebus.windows.net
legacy_storage_key: 0
```

---

## Step 5: Publish Python v2 Functions to Flex Consumption (Remote Build)

```bash
cd ~/coppergate/functions
func azure functionapp publish func-coppergate26 --python > /tmp/publish.log 2>&1
grep -E 'Performing remote build|was successful!' /tmp/publish.log \
  | grep -Ev '[0-9a-f]{8}-[0-9a-f]{4}-'
Q="[].{fn:name,trigger:config.bindings[?ends_with(type,'Trigger')].type|[0]}"
az functionapp function list -n func-coppergate26 --query "$Q" -o yaml
```

> **Key hygiene:** `func azure functionapp publish` keeps `--show-keys` off by default. Never echo function
> keys or pass `?code=...` in URLs or logs — always pass `x-functions-key` via a shell variable header.

Expected functions registered:
- `func-coppergate26/on_shipment_change` (`cosmosDBTrigger`)
- `func-coppergate26/process_manifest` (`serviceBusTrigger`)
- `func-coppergate26/triage_http` (`httpTrigger`)

---

## Step 6: Verify Passwordless Settings and Live Cloud End-to-End Chain

```bash
bash verify-cloud-chain.sh
```

Expected output:
```text
sku: FlexConsumption
shared_key_access: false
secret_conn_strings: 0
{"queued": "CG-4821"}
HTTP=202
cosmos_doc: CG-4821 priority=HIGH env=flex
point_read_ru: 1.00
```

---

## Hosting Plan Quick Reference

See `hosting-plan-comparison-card.md` in this folder for the full four-tier comparison table
(`Classic Consumption Y1`, `Flex Consumption FC1`, `Elastic Premium EP1–EP3`, and `Dedicated App Service Plan`)
and the Exam AI-200 passwordless identity-based connection checklist.

## Continuity Note

Keep `func-coppergate26` (`FC1`, `alwaysReady: []`, `$0.00/hr` idle), `stcoppergatefn26`
(`allowSharedKeyAccess: false`), `sb-coppergate26`, and serverless `cosmos-coppergate26` live while
continuing Module 9.
