# Lesson 03-03: Autoscale AI Workers on Real Load with KEDA in Container Apps

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Lesson `03-02` inside `~/coppergate/triage-api`
using `rg-coppergate`, your private Azure Container Registry, and `ca-triage-api`
running in `eastus2` in `multiple` revision mode.

Copy the four lab files (`app_worker.py`, `Dockerfile.worker`, `burst_load.py`,
`keda-scale.sh`) into `~/coppergate/triage-api` and export your variables before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/triage-api
export RG_NAME="rg-coppergate"
export ACA_APP="ca-triage-api"
export ACR_NAME="<your-acr-name-from-01-02>"
export FQDN=$(az containerapp ingress show -g "$RG_NAME" -n "$ACA_APP" --query fqdn -o tsv)
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\triage-api"
$env:RG_NAME = "rg-coppergate"
$env:ACA_APP = "ca-triage-api"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
$env:FQDN = az containerapp ingress show -g $env:RG_NAME -n $env:ACA_APP --query fqdn -o tsv
```

---

## Step 1: Build the I/O-waiting `triage-api:v1.3-worker` image in Azure Container Registry

`app_worker.py` keeps `/healthz` and `/readyz` ready immediately for your health probes
while `/triage` simulates an asynchronous 1.4-second AI model call across 4 concurrent
worker slots (very low CPU utilization, realistic I/O wait):

**Linux / macOS (Bash):**
```bash
az acr build \
  --registry "$ACR_NAME" \
  --image triage-api:v1.3-worker \
  --file Dockerfile.worker . \
  --no-logs \
  --only-show-errors \
  --query "{run:name, status:status}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az acr build `
  --registry $env:ACR_NAME `
  --image triage-api:v1.3-worker `
  --file Dockerfile.worker . `
  --no-logs `
  --only-show-errors `
  --query "{run:name, status:status}" `
  -o yaml
```

---

## Step 2: Deploy `ca-triage-api--cpu-v13` with a naive 70% CPU scale rule

Notice that CPU scale rules require `--min-replicas 1` (they cannot scale to zero), and
updating scale rules creates a new revision in `multiple` revision mode, so you also shift
100% of live traffic to `ca-triage-api--cpu-v13`:

**Linux / macOS (Bash):**
```bash
bash keda-scale.sh cpu

az containerapp ingress traffic set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision-weight "$ACA_APP--cpu-v13=100" \
  --only-show-errors \
  -o none

bash keda-scale.sh scale
```

**Windows (PowerShell):**
```powershell
az containerapp update `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --image "$($env:ACR_NAME).azurecr.io/triage-api:v1.3-worker" `
  --revision-suffix cpu-v13 `
  --set-env-vars APP_VERSION=v1.3-worker CUSTOMS_RULE_KEY=secretref:customs-rule-key `
  --min-replicas 1 `
  --max-replicas 6 `
  --scale-rule-name cpu-rule `
  --scale-rule-type cpu `
  --scale-rule-metadata type=Utilization value=70 `
  --only-show-errors `
  --query "{rev:properties.latestRevisionName}" `
  -o yaml

az containerapp ingress traffic set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-weight "$($env:ACA_APP)--cpu-v13=100" `
  --only-show-errors `
  -o none

az containerapp show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "properties.template.scale" `
  -o yaml
```

---

## Step 3: Fire a 40-request concurrent burst against `cpu-v13`

`burst_load.py` uses Python's standard library (`ThreadPoolExecutor` + keep-alive `http.client.HTTPSConnection`)
with zero extra packages. Watch how CPU stays too low to scale out, leaving `replicas: 1` while
requests queue behind the 4 worker slots and `p95_ms` climbs past 5,600 ms:

**Linux / macOS (Bash):**
```bash
python3 burst_load.py "https://$FQDN" 40 16 "$ACA_APP--cpu-v13"
bash keda-scale.sh replicas "$ACA_APP--cpu-v13"
```

**Windows (PowerShell):**
```powershell
python burst_load.py "https://$env:FQDN" 40 16 "$($env:ACA_APP)--cpu-v13"

az containerapp replica list `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision "$($env:ACA_APP)--cpu-v13" `
  --only-show-errors `
  --query "[].{replica:name, state:properties.runningState}" `
  -o yaml
```

---

## Step 4: Replace CPU scaling with a KEDA HTTP concurrency scale rule (`min 0 / max 6`)

`az containerapp update --scale-rule-name http-burst` replaces the CPU rule with a KEDA
HTTP concurrency threshold (`concurrentRequests: 5`) and sets `--min-replicas 0` so quiet
overnight hours drop to zero compute cost:

**Linux / macOS (Bash):**
```bash
bash keda-scale.sh keda

az containerapp ingress traffic set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision-weight "$ACA_APP--keda-v13=100" \
  --only-show-errors \
  -o none

bash keda-scale.sh scale
```

**Windows (PowerShell):**
```powershell
az containerapp update `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-suffix keda-v13 `
  --min-replicas 0 `
  --max-replicas 6 `
  --scale-rule-name http-burst `
  --scale-rule-type http `
  --scale-rule-http-concurrency 5 `
  --only-show-errors `
  --query "{rev:properties.latestRevisionName}" `
  -o yaml

az containerapp ingress traffic set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-weight "$($env:ACA_APP)--keda-v13=100" `
  --only-show-errors `
  -o none

az containerapp show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "properties.template.scale" `
  -o yaml
```

*Queue-depth reference (used for async workers in Module 8):* KEDA scales background workers
on Azure Service Bus queue depth with the exact same engine:
```bash
--scale-rule-name sb-queue \
--scale-rule-type azure-servicebus \
--scale-rule-metadata queueName=manifests messageCount=5
```

---

## Step 5: Trigger KEDA scale-out and watch live replicas multiply

Send a 60-request concurrent wave (`24` parallel workers) so KEDA sees concurrent HTTP load
above `5` and spins up `6` active replicas:

**Linux / macOS (Bash):**
```bash
python3 burst_load.py "https://$FQDN" 60 24 "$ACA_APP--keda-v13"
bash keda-scale.sh replicas "$ACA_APP--keda-v13"
```

**Windows (PowerShell):**
```powershell
python burst_load.py "https://$env:FQDN" 60 24 "$($env:ACA_APP)--keda-v13"

az containerapp replica list `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision "$($env:ACA_APP)--keda-v13" `
  --only-show-errors `
  --query "[].{replica:name, state:properties.runningState}" `
  -o yaml
```

---

## Step 6: Measure steady-state burst p95 latency across scaled-out replicas

Immediately fire the same 40-request burst (`16` parallel workers) while all `6` replicas are
active. Confirm `p95_ms` drops cleanly below Coppergate's 2,000 ms target while `minReplicas: 0`
protects overnight budget:

**Linux / macOS (Bash):**
```bash
python3 burst_load.py "https://$FQDN" 40 16 "$ACA_APP--keda-v13"
bash keda-scale.sh scale
```

**Windows (PowerShell):**
```powershell
python burst_load.py "https://$env:FQDN" 40 16 "$($env:ACA_APP)--keda-v13"

az containerapp show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "properties.template.scale" `
  -o yaml
```

---

## Step 7: Deactivate older `minReplicas: 1` revisions for true scale-to-zero

In `multiple` revision mode, any active older revision configured with `minReplicas: 1`
keeps running even after your latest revision sets `minReplicas: 0`. Deactivate older
revisions so `ca-triage-api--keda-v13` is the sole active revision and scales all the way
down to `0` replicas after the default 300-second cooldown period:

**Linux / macOS (Bash):**
```bash
for s in cpu-v13 v12-fixed v11 v10; do
  az containerapp revision deactivate \
    --resource-group "$RG_NAME" \
    --name "$ACA_APP" \
    --revision "$ACA_APP--$s" \
    --only-show-errors \
    -o none 2>/dev/null || true
done

az containerapp revision list \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --only-show-errors \
  --query "[].{rev:name, weight:properties.trafficWeight, active:properties.active}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
foreach ($s in @("cpu-v13", "v12-fixed", "v11", "v10")) {
  az containerapp revision deactivate `
    --resource-group $env:RG_NAME `
    --name $env:ACA_APP `
    --revision "$($env:ACA_APP)--$s" `
    --only-show-errors `
    -o none 2>$null
}

az containerapp revision list `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "[].{rev:name, weight:properties.trafficWeight, active:properties.active}" `
  -o yaml
```

*Try it yourself*: Update `--scale-rule-http-concurrency` from `5` to `10` (or export YAML
and adjust `cooldownPeriod` from `300` to `120`), then re-run `burst_load.py` and compare
how many replicas KEDA launches under the same 24-worker wave.

---

## Continuity Note

With only `ca-triage-api--keda-v13` (`minReplicas: 0`) active, `ca-triage-api` scales down
to `0` replicas (`$0.00/hr` idle) automatically after 5 minutes of quiet time. Leave
`cae-coppergate` cleanly in place until the end of Module 3 (`03-04` creates a standalone
Dynamic Sessions pool in `swedencentral`).
