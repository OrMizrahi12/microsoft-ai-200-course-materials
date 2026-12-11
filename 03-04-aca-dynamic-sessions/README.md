# Lesson 03-04: Isolate AI-Generated Code in Azure Container Apps Dynamic Sessions

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/dynamic-sessions` using your existing
`rg-coppergate` resource group and a standalone `PythonLTS` dynamic session pool
in `swedencentral`.

Create the working folder, copy the five lab files (`unsafe_exec_demo.py`,
`sample-tariffs.csv`, `duty_payload.py`, `dynamic_sessions_client.py`,
`setup-sessionpool.sh`), and export your variables before Step 1:

**Linux / macOS (Bash):**
```bash
mkdir -p ~/coppergate/dynamic-sessions
cd ~/coppergate/dynamic-sessions
export RG_NAME="rg-coppergate"
export SESSION_POOL="sp-coppergate-py"
export POOL_LOCATION="swedencentral"
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\dynamic-sessions" | Out-Null
Set-Location "$HOME\coppergate\dynamic-sessions"
$env:RG_NAME = "rg-coppergate"
$env:SESSION_POOL = "sp-coppergate-py"
$env:POOL_LOCATION = "swedencentral"
```

---

## Step 1: Expose why in-process Python `exec()` fails even without imports

`unsafe_exec_demo.py` sets a synthetic placeholder environment variable
(`DEMO_API_ENV=coppergate-host-secret-demo`), blocks the `import` keyword, and
clears `__builtins__` before calling `exec()`. Run it locally to watch Python's
object graph still reach the host process environment and local directory:

**Linux / macOS (Bash):**
```bash
python3 unsafe_exec_demo.py
```

**Windows (PowerShell):**
```powershell
python unsafe_exec_demo.py
```

---

## Step 2: Provision the `PythonLTS` dynamic session pool and assign RBAC

`setup-sessionpool.sh` creates `sp-coppergate-py` in `swedencentral` with
`PythonLTS`, a 5-session cap, a 300-second idle cooldown, and outbound traffic
disabled (`EgressDisabled`), then assigns your signed-in Azure account the
`Azure ContainerApps Session Executor` role and saves the management endpoint
locally in `.pool-endpoint` (without printing your subscription ID on screen):

**Linux / macOS (Bash):**
```bash
bash setup-sessionpool.sh
```

**Windows (PowerShell):**
```powershell
az containerapp sessionpool create `
  --resource-group $env:RG_NAME `
  --name $env:SESSION_POOL `
  --location $env:POOL_LOCATION `
  --container-type PythonLTS `
  --max-sessions 5 `
  --cooldown-period 300 `
  --network-status EgressDisabled `
  --only-show-errors `
  -o none

$poolId = az containerapp sessionpool show `
  --resource-group $env:RG_NAME `
  --name $env:SESSION_POOL `
  --only-show-errors `
  --query id -o tsv

$userId = az ad signed-in-user show --only-show-errors --query id -o tsv

az role assignment create `
  --role "Azure ContainerApps Session Executor" `
  --assignee-object-id $userId `
  --assignee-principal-type User `
  --scope $poolId `
  --only-show-errors `
  -o none

$env:POOL_EP = az containerapp sessionpool show `
  --resource-group $env:RG_NAME `
  --name $env:SESSION_POOL `
  --only-show-errors `
  --query properties.poolManagementEndpoint -o tsv

Set-Content -Path .pool-endpoint -Value $env:POOL_EP -NoNewline

az containerapp sessionpool show `
  --resource-group $env:RG_NAME `
  --name $env:SESSION_POOL `
  --only-show-errors `
  --query "{pool:name, location:location, type:properties.containerType, network:properties.sessionNetworkConfiguration.status, state:properties.provisioningState}" `
  -o yaml
```

*Note:* If the very first data-plane request returns HTTP `403`, wait 15 to 30
seconds for the RBAC role assignment to propagate and re-run Step 3.

---

## Step 3: Upload `sample-tariffs.csv` and execute isolated duty math

Set the exact same synthetic `DEMO_API_ENV` placeholder in your local terminal
and run `dynamic_sessions_client.py` (install `requests` once via `pip install requests` if needed). It uses `requests.Session()` plus an
Entra ID Bearer token for `https://dynamicsessions.io/.default` (`api-version=2025-10-02-preview`)
to upload `sample-tariffs.csv` to `/mnt/data`, execute `duty_payload.py` inside a
Hyper-V-isolated sandbox, list session files (`sample-tariffs.csv` and
`duty-report.json`), and explicitly destroy the session (`DELETE /session` -> `204`):

**Linux / macOS (Bash):**
```bash
DEMO_API_ENV="coppergate-host-secret-demo" python3 dynamic_sessions_client.py
```

**Windows (PowerShell):**
```powershell
$env:DEMO_API_ENV = "coppergate-host-secret-demo"
python dynamic_sessions_client.py
Remove-Item Env:DEMO_API_ENV
```

Expected result:
- `host_env: NOT_FOUND` (the host variable never enters the micro-container)
- `egress: BLOCKED` (`EgressDisabled` blocks outbound network calls)
- `manifest: CG-4821 (T-302, HS 3002.41)` and `duty_usd: 2604.00` (`$42,000 * 6.2%`)
- `files: duty-report.json, sample-tariffs.csv`
- `deleted: 204`

---

## Step 4: Inspect pool limits and idle cooldown configuration

Verify the concurrency cap, idle cooldown timer, and egress lock directly from
the Azure Container Apps control plane:

**Linux / macOS (Bash):**
```bash
az containerapp sessionpool show \
  --resource-group "$RG_NAME" \
  --name "$SESSION_POOL" \
  --only-show-errors \
  --query "{pool:name, type:properties.containerType, maxSessions:properties.scaleConfiguration.maxConcurrentSessions, cooldownSec:properties.dynamicPoolConfiguration.lifecycleConfiguration.cooldownPeriodInSeconds, network:properties.sessionNetworkConfiguration.status}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az containerapp sessionpool show `
  --resource-group $env:RG_NAME `
  --name $env:SESSION_POOL `
  --only-show-errors `
  --query "{pool:name, type:properties.containerType, maxSessions:properties.scaleConfiguration.maxConcurrentSessions, cooldownSec:properties.dynamicPoolConfiguration.lifecycleConfiguration.cooldownPeriodInSeconds, network:properties.sessionNetworkConfiguration.status}" `
  -o yaml
```

*Try it yourself:* Temporarily add `raise RuntimeError("bad tariff formula")` at
the top of `duty_payload.py` and re-run Step 3. Notice that the REST endpoint
still returns HTTP `200`, while `ex["status"]` reports `Failed` and your client's
`assert` catches the error cleanly without affecting your API process.

---

## End of Module 3 Teardown (Keep `rg-coppergate` and your ACR for Module 4)

Module 3 (Coppergate Freight Platform v3) is complete. To keep your Azure spend
near zero before starting Module 4 (Azure Kubernetes Service), delete the Module 3
Container Apps resources while keeping `rg-coppergate` and your private Azure
Container Registry (`<your-acr-name-from-01-02>`) alive:

**Linux / macOS (Bash):**
```bash
az containerapp sessionpool delete \
  --resource-group "$RG_NAME" \
  --name "$SESSION_POOL" \
  --yes --only-show-errors -o none

az containerapp delete \
  --resource-group "$RG_NAME" \
  --name ca-triage-api \
  --yes --only-show-errors -o none

az containerapp env delete \
  --resource-group "$RG_NAME" \
  --name cae-coppergate \
  --yes --only-show-errors -o none

az identity delete \
  --resource-group "$RG_NAME" \
  --name id-coppergate-aca \
  --only-show-errors -o none
```

**Windows (PowerShell):**
```powershell
az containerapp sessionpool delete `
  --resource-group $env:RG_NAME `
  --name $env:SESSION_POOL `
  --yes --only-show-errors -o none

az containerapp delete `
  --resource-group $env:RG_NAME `
  --name ca-triage-api `
  --yes --only-show-errors -o none

az containerapp env delete `
  --resource-group $env:RG_NAME `
  --name cae-coppergate `
  --yes --only-show-errors -o none

az identity delete `
  --resource-group $env:RG_NAME `
  --name id-coppergate-aca `
  --only-show-errors -o none
```
