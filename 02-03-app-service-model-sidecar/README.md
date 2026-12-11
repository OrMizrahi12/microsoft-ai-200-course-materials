# Lesson 02-03: Attach a Local Model-Serving Sidecar Container on Azure App Service

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Lesson `02-02` inside `~/coppergate/triage-api`
using `rg-coppergate`, `asp-coppergate-web`, `$ACR_NAME`, and `$APP_NAME` in `swedencentral`.

Copy the lesson lab files (`scorer_app.py`, `Dockerfile.scorer`, `app_v2_sidecar.py`,
`Dockerfile.main`, and `deploy-sidecar.sh`) into `~/coppergate/triage-api`, then export
your variables:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/triage-api
export RG_NAME="rg-coppergate"
export ACR_NAME="<your-acr-name-from-01-02>"
export APP_NAME="<your-app-name-from-02-01>"
export APP_HOST=$(az webapp show -g "$RG_NAME" -n "$APP_NAME" --query defaultHostName -o tsv)
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\triage-api"
$env:RG_NAME = "rg-coppergate"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
$env:APP_NAME = "<your-app-name-from-02-01>"
$env:APP_HOST = az webapp show -g $env:RG_NAME -n $env:APP_NAME --query defaultHostName -o tsv
```

---

## Step 1: Build the companion `tariff-scorer:v1.0` image in Azure Container Registry

Package `scorer_app.py` (listening on port `8001`) as an independent container image in
your private registry using ACR Tasks (no local Docker daemon required):

**Linux / macOS (Bash):**
```bash
az acr build \
  --registry "$ACR_NAME" \
  --file Dockerfile.scorer \
  --image tariff-scorer:v1.0 \
  .

az acr repository show-tags \
  --name "$ACR_NAME" \
  --repository tariff-scorer \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az acr build `
  --registry $env:ACR_NAME `
  --file Dockerfile.scorer `
  --image tariff-scorer:v1.0 `
  .

az acr repository show-tags `
  --name $env:ACR_NAME `
  --repository tariff-scorer `
  -o yaml
```

---

## Step 2: Build the sidecar-aware `triage-api:v2.0` main image in ACR

Package `app_v2_sidecar.py` (listening on port `8000` and calling `SCORER_URL` at
`http://127.0.0.1:8001/score`) as `triage-api:v2.0`, then confirm the repository tags and
passwordless Managed Identity readiness from Lesson `02-01`:

**Linux / macOS (Bash):**
```bash
az acr build \
  --registry "$ACR_NAME" \
  --file Dockerfile.main \
  --image triage-api:v2.0 \
  .

az acr repository show-tags \
  --name "$ACR_NAME" \
  --repository triage-api \
  -o yaml

az acr show -g "$RG_NAME" -n "$ACR_NAME" \
  --query "{registry:name, adminUserEnabled:adminUserEnabled}" -o yaml

az webapp identity show -g "$RG_NAME" -n "$APP_NAME" \
  --query "{identityType:type}" -o yaml
```

**Windows (PowerShell):**
```powershell
az acr build `
  --registry $env:ACR_NAME `
  --file Dockerfile.main `
  --image triage-api:v2.0 `
  .

az acr repository show-tags `
  --name $env:ACR_NAME `
  --repository triage-api `
  -o yaml

az acr show -g $env:RG_NAME -n $env:ACR_NAME `
  --query "{registry:name, adminUserEnabled:adminUserEnabled}" -o yaml

az webapp identity show -g $env:RG_NAME -n $env:APP_NAME `
  --query "{identityType:type}" -o yaml
```

---

## Step 3: Convert App Service to multi-container mode and attach the sidecar

Convert `$APP_NAME` from single-container `DOCKER|` mode to `SITECONTAINERS`, update the
`main` container to `triage-api:v2.0` on port `8000`, create the `tariff-scorer` sidecar
container on port `8001` (`--is-main false`), and inject `APP_VERSION` + `SCORER_URL`.
Both containers pull from your private registry using `--system-assigned-identity true`
(`authType: SystemIdentity`) with zero stored passwords.

**Linux / macOS (Bash — using `deploy-sidecar.sh`):**
```bash
bash deploy-sidecar.sh
```

**Windows (PowerShell — direct Azure CLI commands):**
```powershell
$fx = az webapp config show -g $env:RG_NAME -n $env:APP_NAME --query linuxFxVersion -o tsv
if ($fx -ne "SITECONTAINERS") {
  az webapp sitecontainers convert `
    -g $env:RG_NAME -n $env:APP_NAME --mode sitecontainers --yes
}

$q = "{name:name, isMain:isMain, port:targetPort, auth:authType}"

az webapp sitecontainers update -g $env:RG_NAME -n $env:APP_NAME `
  --container-name main --image "$($env:ACR_NAME).azurecr.io/triage-api:v2.0" `
  --target-port 8000 --is-main true --system-assigned-identity true `
  --query $q -o yaml

az webapp sitecontainers create -g $env:RG_NAME -n $env:APP_NAME `
  --container-name tariff-scorer --image "$($env:ACR_NAME).azurecr.io/tariff-scorer:v1.0" `
  --target-port 8001 --is-main false --system-assigned-identity true `
  --query $q -o yaml

az webapp config appsettings set --only-show-errors -g $env:RG_NAME -n $env:APP_NAME `
  --settings APP_VERSION=v2.0-sidecar SCORER_URL=http://127.0.0.1:8001/score -o none

az webapp config appsettings list --only-show-errors -g $env:RG_NAME -n $env:APP_NAME `
  --query "[?name=='APP_VERSION'||name=='SCORER_URL'].{n:name, v:value}" -o yaml
```

---

## Step 4: Inspect the active multi-container layout

Verify that `linuxFxVersion` is `SITECONTAINERS` and both `main` (`8000`) and
`tariff-scorer` (`8001`) are registered with `SystemIdentity` pulls:

```bash
az webapp config show -g "$RG_NAME" -n "$APP_NAME" \
  --query "{mode:linuxFxVersion}" -o yaml

az webapp sitecontainers list -g "$RG_NAME" -n "$APP_NAME" \
  --query "[].{name:name, isMain:isMain, port:targetPort, auth:authType}" -o yaml
```

To inspect per-container logs anytime during troubleshooting (press `Ctrl+C` to stop
streaming):
```bash
az webapp sitecontainers log -g "$RG_NAME" -n "$APP_NAME" --container-name tariff-scorer
```

---

## Step 5: Verify public routing and sidecar port isolation

Confirm `/health` reports `v2.0-sidecar` pointing at `http://127.0.0.1:8001/score`, and
confirm `/score` is NOT reachable from the public internet (`404`) because only `main`
(`isMain: true`) receives external HTTPS requests:

**Linux / macOS (Bash):**
```bash
curl -fsS --retry 6 --retry-delay 5 "https://$APP_HOST/health" | python3 -m json.tool

curl -sS -o /dev/null -w "public_score_status: %{http_code}\n" "https://$APP_HOST/score"
```

**Windows (PowerShell):**
```powershell
Invoke-RestMethod -Uri "https://$env:APP_HOST/health" | ConvertTo-Json

try {
  (Invoke-WebRequest -Uri "https://$env:APP_HOST/score").StatusCode
} catch {
  "public_score_status: $($_.Exception.Response.StatusCode.value__)"
}
```

---

## Step 6: Score cold-chain vaccine manifest `CG-4821` over localhost (Platform v2)

Send a live HTTPS `/triage` request for cold-chain vaccine manifest `CG-4821` (Port of
Rotterdam, HS `3002.41`, `$42,000`). The main container calls `tariff-scorer` over
`127.0.0.1:8001` and returns the combined triage decision with single-digit `sidecar_ms`:

**Linux / macOS (Bash):**
```bash
BODY='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}'

curl -fsS "https://$APP_HOST/triage" \
  -H "content-type: application/json" \
  -d "$BODY" | python3 -m json.tool
```

**Windows (PowerShell):**
```powershell
$body = @{
  manifest_id = "CG-4821"
  port        = "Rotterdam"
  hs_code     = "3002.41"
  cold_chain  = $true
  value_usd   = 42000
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "https://$env:APP_HOST/triage" `
  -ContentType "application/json" -Body $body | ConvertTo-Json
```

Expected response shape (`sidecar_ms` typically 1 to 8 ms on warm requests):
```json
{
    "manifest_id": "CG-4821",
    "lane": "priority",
    "risk_score": 0.92,
    "model_version": "tariff-risk-v1",
    "latency_ms": 0.01,
    "sidecar_ms": 2.4
}
```

---

## Try This Change (Independent Model Release)

Change `MODEL_VERSION` in `Dockerfile.scorer` to `tariff-risk-v1.1`, rebuild ONLY
`tariff-scorer:v1.1` with `az acr build`, and update ONLY the sidecar container with
`az webapp sitecontainers update --container-name tariff-scorer --image "$ACR_NAME.azurecr.io/tariff-scorer:v1.1" --target-port 8001 --is-main false --system-assigned-identity true`.
Call `/triage` again and confirm `"model_version": "tariff-risk-v1.1"` appears without
ever rebuilding `triage-api:v2.0`.

---

## Module 2 Cost-Control Cleanup (Before Module 3)

Lesson `02-04` is a review and exam drill with no cloud deployment, and Module 3 moves
Coppergate Freight to Azure Container Apps. Delete the App Service web app and `B1`
App Service Plan now to stop hourly compute charges while keeping `rg-coppergate` and
`$ACR_NAME` (your private container images) ready for Module 3:

```bash
az webapp delete -g "$RG_NAME" -n "$APP_NAME"
az appservice plan delete -g "$RG_NAME" -n asp-coppergate-web --yes
```
