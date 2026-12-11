# Lesson 03-02: Troubleshoot Failing Revisions with Health Probes and Container Logs

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Lesson `03-01` inside `~/coppergate/triage-api`
using `rg-coppergate`, your private Azure Container Registry, and `ca-triage-api`
running in `eastus2` in `multiple` revision mode.

Copy the five lab files (`app_probes.py`, `Dockerfile.probes`, `probe-broken.yaml`,
`probe-config.yaml`, `check-aca-logs.sh`) into `~/coppergate/triage-api` and export
your variables before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/triage-api
export RG_NAME="rg-coppergate"
export ACA_APP="ca-triage-api"
export ACR_NAME="<your-acr-name-from-01-02>"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\triage-api"
$env:RG_NAME = "rg-coppergate"
$env:ACA_APP = "ca-triage-api"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
```

---

## Step 1: Build the slow-booting `triage-api:v1.2-slow` image in Azure Container Registry

Build `app_probes.py` (15-second model warm-up with `/healthz`, `/readyz`, `/freeze`,
and `/triage`) directly in the cloud with zero local Docker engine:

**Linux / macOS (Bash):**
```bash
az acr build \
  --registry "$ACR_NAME" \
  --image triage-api:v1.2-slow \
  --file Dockerfile.probes . \
  --no-logs \
  --only-show-errors \
  --query "{run:name, status:status}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az acr build `
  --registry $env:ACR_NAME `
  --image triage-api:v1.2-slow `
  --file Dockerfile.probes . `
  --no-logs `
  --only-show-errors `
  --query "{run:name, status:status}" `
  -o yaml
```

---

## Step 2: Deploy the naive `v12-broken` probe configuration dark at 0% traffic

`probe-broken.yaml` places a short `Liveness` probe on `/readyz` (`initialDelaySeconds: 2`,
`periodSeconds: 3`, `failureThreshold: 3`) with no `Startup` probe. Because `ca-triage-api`
runs in `multiple` revision mode with `v11` pinned at `100%`, live traffic stays safe while
`v12-broken` boots at `0%`.

`az containerapp update --yaml` sends an HTTP `PATCH` for `properties.template`, leaving
your existing `ingress`, `identity`, `registries`, `secrets`, and revision mode intact:

**Linux / macOS (Bash):**
```bash
sed "s/\${ACR_NAME}/$ACR_NAME/g" probe-broken.yaml > /tmp/probe-broken.yaml

az containerapp update \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --yaml /tmp/probe-broken.yaml \
  --only-show-errors \
  --query "{latest:properties.latestRevisionName}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
(Get-Content probe-broken.yaml) -replace '\$\{ACR_NAME\}', $env:ACR_NAME |
  Set-Content "$env:TEMP\probe-broken.yaml"

az containerapp update `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --yaml "$env:TEMP\probe-broken.yaml" `
  --only-show-errors `
  --query "{latest:properties.latestRevisionName}" `
  -o yaml
```

---

## Step 3: Diagnose the premature restart loop with revision status, console logs, and system logs

Wait ~35 seconds after Step 2, then run all three checks. Notice two key CLI rules:
- `--type system` returns JSON only and does **not** accept `--revision`, `--replica`, or `--format text`.
- `--type console` accepts `--revision <rev>` and `--format text`.

**Linux / macOS (Bash):**
```bash
bash check-aca-logs.sh revs
bash check-aca-logs.sh console "$ACA_APP--v12-broken"
bash check-aca-logs.sh system
```

**Windows (PowerShell):**
```powershell
az containerapp revision list `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "[].{rev:name, weight:properties.trafficWeight, health:properties.healthState, state:properties.runningState}" `
  -o yaml

az containerapp logs show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --type console `
  --revision "$($env:ACA_APP)--v12-broken" `
  --follow false `
  --tail 20 `
  --format text `
  --only-show-errors

az containerapp logs show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --type system `
  --follow false `
  --tail 30 `
  --only-show-errors
```

Look for `Application startup complete.` followed by three `GET /readyz HTTP/1.1" 503 Service Unavailable`,
`Shutting down`, and `Terminated` in console logs (zero Python traceback) paired with
`ProbeFailed: Probe of Liveness failed with status code: 503` and
`failed liveness probe, will be restarted` in system logs.

---

## Step 4: Apply `probe-config.yaml` with Startup, Readiness, and Liveness probes

`probe-config.yaml` separates all three responsibilities:
- **Startup probe** (`/readyz`, up to 53 s grace period): holds back Readiness and Liveness until model load finishes.
- **Readiness probe** (`/readyz`): gates live HTTPS ingress traffic without restarting the container.
- **Liveness probe** (`/healthz`): restarts the container only if the Python process genuinely freezes.

**Linux / macOS (Bash):**
```bash
sed "s/\${ACR_NAME}/$ACR_NAME/g" probe-config.yaml > /tmp/probe-config.yaml

az containerapp update \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --yaml /tmp/probe-config.yaml \
  --only-show-errors \
  --query "{latest:properties.latestRevisionName, state:properties.provisioningState}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
(Get-Content probe-config.yaml) -replace '\$\{ACR_NAME\}', $env:ACR_NAME |
  Set-Content "$env:TEMP\probe-config.yaml"

az containerapp update `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --yaml "$env:TEMP\probe-config.yaml" `
  --only-show-errors `
  --query "{latest:properties.latestRevisionName, state:properties.provisioningState}" `
  -o yaml
```

---

## Step 5: Confirm `ca-triage-api--v12-fixed` completes warm-up and reaches Healthy status

Wait ~25 seconds for the 15-second model load and Startup probe to pass, then confirm
`health: Healthy` (`state: Running`) and steady `200 OK` `/readyz` and `/healthz` checks with zero restarts:

**Linux / macOS (Bash):**
```bash
bash check-aca-logs.sh revs
bash check-aca-logs.sh console "$ACA_APP--v12-fixed"
```

**Windows (PowerShell):**
```powershell
az containerapp revision list `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "[].{rev:name, weight:properties.trafficWeight, health:properties.healthState, state:properties.runningState}" `
  -o yaml

az containerapp logs show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --type console `
  --revision "$($env:ACA_APP)--v12-fixed" `
  --follow false `
  --tail 20 `
  --format text `
  --only-show-errors
```

---

## Step 6: Promote `v12-fixed` to 100% traffic and test `/healthz`, `/readyz`, and `/triage`

Route 100% of live HTTPS traffic to `ca-triage-api--v12-fixed` and confirm all three
endpoints including cold-chain vaccine manifest `CG-4821`:

**Linux / macOS (Bash):**
```bash
az containerapp ingress traffic set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision-weight "$ACA_APP--v12-fixed=100" \
  --only-show-errors \
  --query "[].{rev:revisionName, weight:weight}" \
  -o yaml

FQDN=$(az containerapp ingress show -g "$RG_NAME" -n "$ACA_APP" --query fqdn -o tsv)
curl -fsS "https://$FQDN/healthz"; echo
curl -fsS "https://$FQDN/readyz"; echo
BODY='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true}'
curl -fsS -H "Content-Type: application/json" -d "$BODY" "https://$FQDN/triage"; echo
```

**Windows (PowerShell):**
```powershell
az containerapp ingress traffic set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-weight "$($env:ACA_APP)--v12-fixed=100" `
  --only-show-errors `
  --query "[].{rev:revisionName, weight:weight}" `
  -o yaml

$FQDN = az containerapp ingress show -g $env:RG_NAME -n $env:ACA_APP --query fqdn -o tsv
Invoke-RestMethod -Uri "https://$FQDN/healthz"
Invoke-RestMethod -Uri "https://$FQDN/readyz"
$BODY = '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true}'
Invoke-RestMethod -Uri "https://$FQDN/triage" -Method Post -ContentType "application/json" -Body $BODY
```

---

## Step 7: Deactivate `v12-broken` (and optional liveness freeze test)

Retire the intentionally broken revision so it stops restarting:

**Linux / macOS (Bash):**
```bash
az containerapp revision deactivate \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision "$ACA_APP--v12-broken" \
  --only-show-errors \
  -o none
```

**Windows (PowerShell):**
```powershell
az containerapp revision deactivate `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision "$($env:ACA_APP)--v12-broken" `
  --only-show-errors `
  -o none
```

*Optional self-check*: Send `curl -fsS -X POST "https://$FQDN/freeze"` and wait ~30 seconds,
then run `bash check-aca-logs.sh system` to watch the `/healthz` liveness probe detect the
frozen process and automatically restart a fresh healthy replica.

---

## Continuity Note

Leave `id-coppergate-aca`, `cae-coppergate`, and `ca-triage-api` (running `ca-triage-api--v12-fixed`
healthy at 100% traffic) live in `eastus2`: Lesson `03-03` adds KEDA HTTP concurrency
autoscaling (`minReplicas: 0`) directly on top of this Container App.
