# Lesson 02-02: Keep Secrets Out of Container Images and Diagnose App Service Startup Failures

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Lesson `02-01` inside `~/coppergate/triage-api`
using `rg-coppergate`, `asp-coppergate-web`, `$ACR_NAME`, and `$APP_NAME` in `swedencentral`.

Copy the lesson lab files (`app_v2.py`, `Dockerfile.bad`, `Dockerfile`, and
`inspect-logs.sh`) into `~/coppergate/triage-api`, then export your variables:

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

> **Note on demo values:** `DEMO-ONLY-PLACEHOLDER-4821` is an intentionally synthetic
> non-secret test string used only to demonstrate how container image layers expose
> baked `ENV` variables. Never put real API keys or `.env` files in any `Dockerfile`.

---

## Step 1: Confirm the running `02-01` baseline and private ACR

Verify that your `02-01` container (`v1.0-web`) answers `/health` and that ACR's
shared admin account stays turned off:

```bash
curl -fsS "https://$APP_HOST/health" && echo

az acr show \
  --resource-group "$RG_NAME" \
  --name "$ACR_NAME" \
  --query "{registry:name, adminUserEnabled:adminUserEnabled}" \
  -o yaml
```

---

## Step 2: Prove baked `ENV` values stay readable inside a private registry

Build the anti-pattern `Dockerfile.bad` (which bakes `CUSTOMS_RULE_KEY` into an
image layer) in Azure Container Registry, then inspect its baked environment
without a local Docker daemon using `az acr run`:

**Linux / macOS (Bash):**
```bash
az acr build \
  --registry "$ACR_NAME" \
  --file Dockerfile.bad \
  --image triage-api:v1.1-bad \
  .

az acr run \
  --registry "$ACR_NAME" \
  --cmd '$Registry/triage-api:v1.1-bad env' \
  /dev/null | grep -E "CUSTOMS_RULE_KEY|successful"
```

**Windows (PowerShell):**
```powershell
az acr build `
  --registry $env:ACR_NAME `
  --file Dockerfile.bad `
  --image triage-api:v1.1-bad `
  .

az acr run `
  --registry $env:ACR_NAME `
  --cmd '$Registry/triage-api:v1.1-bad env' `
  /dev/null | Select-String "CUSTOMS_RULE_KEY|successful"
```

Notice that `CUSTOMS_RULE_KEY=DEMO-ONLY-PLACEHOLDER-4821` prints in plain text straight
from the private registry image. Anyone granted `AcrPull` (including CI runners,
other services, or any host that pulls the image) can also inspect the image config
metadata via `docker inspect` or the registry HTTP API without touching your source repo.

---

## Step 3: Build secret-free `triage-api:v1.1`, confirm zero baked key, and deploy

Build the clean `Dockerfile` (which removes the `ENV` line completely), confirm
`CUSTOMS_RULE_KEY` no longer exists inside the image, and roll out `triage-api:v1.1`
with two realistic deployment faults (missing `CUSTOMS_RULE_KEY` and mistyped
`WEBSITES_PORT=9000` while Uvicorn listens on `8000`):

```bash
az acr build \
  --registry "$ACR_NAME" \
  --file Dockerfile \
  --image triage-api:v1.1 \
  .

az acr run \
  --registry "$ACR_NAME" \
  --cmd '$Registry/triage-api:v1.1 env' \
  /dev/null | grep -E "CUSTOMS_RULE_KEY|successful"

az webapp config container set \
  --only-show-errors \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --container-image-name "$ACR_NAME.azurecr.io/triage-api:v1.1" \
  --container-registry-url "https://$ACR_NAME.azurecr.io" \
  --query "[?name=='DOCKER_CUSTOM_IMAGE_NAME'].{name:name, value:value}" \
  -o yaml

az webapp config appsettings set \
  --only-show-errors \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --settings APP_VERSION=v1.1-web WEBSITES_PORT=9000 \
    WEBSITES_CONTAINER_START_TIME_LIMIT=45 \
  -o none

az webapp config appsettings list \
  --only-show-errors \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --query "[?name=='WEBSITES_PORT'||name=='APP_VERSION'].{name:name, value:value}" \
  -o yaml
```

Check the live health endpoint to observe the HTTP `503` startup outage:
```bash
curl -sS -o /dev/null -w "http_status: %{http_code}\n" "https://$APP_HOST/health"
```

---

## Step 4: Turn on container logs and expose the missing-variable crash

Enable App Service filesystem container logging and inspect the downloaded
`default_docker.log` (application stdout/stderr) and `docker.log` (platform lifecycle):

**Linux / macOS (Bash — using `inspect-logs.sh`):**
```bash
bash inspect-logs.sh enable
bash inspect-logs.sh logs
```

**Equivalent direct Azure CLI commands (Linux / macOS / Windows):**
```bash
az webapp log config \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --docker-container-logging filesystem \
  --query "{containerLogs:httpLogs.fileSystem.enabled}" \
  -o yaml

az webapp log download \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --log-file cg-logs.zip
```

You can also stream live container output in a terminal anytime with:
```bash
az webapp log tail --resource-group "$RG_NAME" --name "$APP_NAME"
```

In the downloaded logs, `default_docker.log` shows the exact startup crash:
```text
app: FATAL: missing required env var CUSTOMS_RULE_KEY
```

---

## Step 5: Inject `CUSTOMS_RULE_KEY` at runtime and isolate the port mismatch

Supply `CUSTOMS_RULE_KEY` through App Service runtime application settings (never
inside the image), restart the web app, wait for warmup (~45 seconds), and re-read
the container logs:

```bash
az webapp config appsettings set \
  --only-show-errors \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --settings CUSTOMS_RULE_KEY=DEMO-ONLY-PLACEHOLDER-4821 \
  -o none

az webapp restart --only-show-errors --resource-group "$RG_NAME" --name "$APP_NAME"
```

After ~45 seconds, verify `/health` still returns `503` and run `bash inspect-logs.sh logs`:
```bash
curl -sS -o /dev/null -w "http_status: %{http_code}\n" "https://$APP_HOST/health"
bash inspect-logs.sh logs
```

Now the two streams pinpoint the port mismatch side by side:
```text
app: INFO:     Uvicorn running on http://0.0.0.0:8000
host: Container did not respond to startup probe on port 9000
host: Site startup probe failed after 45.02 seconds.
```

---

## Step 6: Align `WEBSITES_PORT=8000` and verify live `CG-4821` triage

Run `bash inspect-logs.sh fix` to align `WEBSITES_PORT=8000` with Uvicorn's listening
port `8000` and verify live `/health` and `/triage` on manifest `CG-4821`, then remove
the temporary 45-second startup timeout override:

```bash
bash inspect-logs.sh fix

az webapp config appsettings delete \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --setting-names WEBSITES_CONTAINER_START_TIME_LIMIT \
  --query "[?name=='WEBSITES_PORT'].{name:name, value:value}" \
  -o yaml
```

Expected healthy API output (never echoing `CUSTOMS_RULE_KEY`):
```text
{"status":"ok","version":"v1.1-web","port":8000,"rules_ok":true}
{"manifest_id":"CG-4821","lane":"priority","version":"v1.1-web"}
```

---

## Continuity Note

Keep `rg-coppergate`, `$ACR_NAME` (now holding `triage-api:v1.0` and secret-free
`triage-api:v1.1`), `asp-coppergate-web`, and `$APP_NAME` running cleanly on port
`8000` in `swedencentral`: Lesson `02-03` attaches a local model-serving sidecar
container onto this live App Service instance.
