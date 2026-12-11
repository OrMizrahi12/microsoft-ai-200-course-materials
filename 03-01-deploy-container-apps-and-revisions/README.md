# Lesson 03-01: Deploy the Triage API to Azure Container Apps and Manage Revisions

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Modules 1 and 2 inside `~/coppergate/triage-api`
using `rg-coppergate` and your private Azure Container Registry holding locked
`triage-api:v1.0` and `triage-api:v1.1`.

Ensure the `containerapp` Azure CLI extension is installed once before Step 1:
```bash
az extension add --name containerapp --upgrade
```

Set your environment variables before Step 1 (Container Apps resources run in `eastus2`
inside `rg-coppergate`):

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/triage-api
export RG_NAME="rg-coppergate"
export ACA_LOCATION="eastus2"
export ACA_ENV="cae-coppergate"
export ACA_APP="ca-triage-api"
export ACA_ID_NAME="id-coppergate-aca"
export ACR_NAME="<your-acr-name-from-01-02>"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\triage-api"
$env:RG_NAME = "rg-coppergate"
$env:ACA_LOCATION = "eastus2"
$env:ACA_ENV = "cae-coppergate"
$env:ACA_APP = "ca-triage-api"
$env:ACA_ID_NAME = "id-coppergate-aca"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
```

---

## Step 1: Confirm ACR tags and pre-authorize a user-assigned Managed Identity

Verify both `v1.0` and `v1.1` exist in your registry, create user-assigned Managed
Identity `id-coppergate-aca`, and grant least-privilege `AcrPull` scoped strictly to
your registry before creating the Container App (this avoids any first-pull race):

**Linux / macOS (Bash):**
```bash
az acr repository show-tags \
  --name "$ACR_NAME" \
  --repository triage-api \
  --query "[?@=='v1.0'||@=='v1.1']" \
  -o yaml

az identity create \
  --resource-group "$RG_NAME" \
  --name "$ACA_ID_NAME" \
  --location "$ACA_LOCATION" \
  --query "{identity:name, location:location}" \
  -o yaml

ID_RES=$(az identity show -g "$RG_NAME" -n "$ACA_ID_NAME" --query id -o tsv)
ID_PID=$(az identity show -g "$RG_NAME" -n "$ACA_ID_NAME" --query principalId -o tsv)
ACR_ID=$(az acr show -g "$RG_NAME" -n "$ACR_NAME" --query id -o tsv)

az role assignment create \
  --assignee-object-id "$ID_PID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull \
  --scope "$ACR_ID" \
  -o none

az role assignment list \
  --assignee "$ID_PID" \
  --scope "$ACR_ID" \
  --query "[].{role:roleDefinitionName, type:principalType}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az acr repository show-tags `
  --name $env:ACR_NAME `
  --repository triage-api `
  --query "[?@=='v1.0'||@=='v1.1']" `
  -o yaml

az identity create `
  --resource-group $env:RG_NAME `
  --name $env:ACA_ID_NAME `
  --location $env:ACA_LOCATION `
  --query "{identity:name, location:location}" `
  -o yaml

$ID_RES = az identity show -g $env:RG_NAME -n $env:ACA_ID_NAME --query id -o tsv
$ID_PID = az identity show -g $env:RG_NAME -n $env:ACA_ID_NAME --query principalId -o tsv
$ACR_ID = az acr show -g $env:RG_NAME -n $env:ACR_NAME --query id -o tsv

az role assignment create `
  --assignee-object-id $ID_PID `
  --assignee-principal-type ServicePrincipal `
  --role AcrPull `
  --scope $ACR_ID `
  -o none

az role assignment list `
  --assignee $ID_PID `
  --scope $ACR_ID `
  --query "[].{role:roleDefinitionName, type:principalType}" `
  -o yaml
```

---

## Step 2: Create the Container Apps environment in `eastus2`

Create the shared network and logging boundary `cae-coppergate` in `eastus2` (typically
takes two to three minutes):

**Linux / macOS (Bash):**
```bash
az containerapp env create \
  --resource-group "$RG_NAME" \
  --name "$ACA_ENV" \
  --location "$ACA_LOCATION" \
  --only-show-errors \
  --query "{env:name, loc:location, state:properties.provisioningState}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az containerapp env create `
  --resource-group $env:RG_NAME `
  --name $env:ACA_ENV `
  --location $env:ACA_LOCATION `
  --only-show-errors `
  --query "{env:name, loc:location, state:properties.provisioningState}" `
  -o yaml
```

---

## Step 3: Deploy `ca-triage-api` on `v1.0` with external HTTPS ingress

Launch `ca-triage-api` pulling locked `triage-api:v1.0` with your pre-authorized
Managed Identity, external HTTPS ingress on port `8000`, and revision suffix `v10`:

**Linux / macOS (Bash):**
```bash
Q="{app:name,rev:properties.latestRevisionName,"
Q+="fqdn:properties.configuration.ingress.fqdn}"
az containerapp create \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --environment "$ACA_ENV" \
  --image "$ACR_NAME.azurecr.io/triage-api:v1.0" \
  --registry-server "$ACR_NAME.azurecr.io" \
  --user-assigned "$ID_RES" \
  --registry-identity "$ID_RES" \
  --ingress external \
  --target-port 8000 \
  --revision-suffix v10 \
  --env-vars APP_VERSION=v1.0 \
  --min-replicas 1 \
  --max-replicas 3 \
  --only-show-errors \
  --query "$Q" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
$Q = "{app:name,rev:properties.latestRevisionName,fqdn:properties.configuration.ingress.fqdn}"
az containerapp create `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --environment $env:ACA_ENV `
  --image "$($env:ACR_NAME).azurecr.io/triage-api:v1.0" `
  --registry-server "$($env:ACR_NAME).azurecr.io" `
  --user-assigned $ID_RES `
  --registry-identity $ID_RES `
  --ingress external `
  --target-port 8000 `
  --revision-suffix v10 `
  --env-vars APP_VERSION=v1.0 `
  --min-replicas 1 `
  --max-replicas 3 `
  --only-show-errors `
  --query $Q `
  -o yaml
```

---

## Step 4: Verify external ingress and live `CG-4821` triage on `v1.0`

Inspect the ingress configuration and send cold-chain vaccine manifest `CG-4821` over
HTTPS to confirm `v1.0` answers live traffic:

**Linux / macOS (Bash):**
```bash
az containerapp ingress show \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --only-show-errors \
  --query "{external:external, targetPort:targetPort, fqdn:fqdn}" \
  -o yaml

FQDN=$(az containerapp ingress show -g "$RG_NAME" -n "$ACA_APP" --query fqdn -o tsv)
BODY='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
BODY+='"cold_chain":true,"value_usd":42000}'
curl -fsS -H "Content-Type: application/json" -d "$BODY" "https://$FQDN/triage"
echo
```

**Windows (PowerShell):**
```powershell
az containerapp ingress show `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "{external:external, targetPort:targetPort, fqdn:fqdn}" `
  -o yaml

$FQDN = az containerapp ingress show -g $env:RG_NAME -n $env:ACA_APP --query fqdn -o tsv
$BODY = '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}'
Invoke-RestMethod -Uri "https://$FQDN/triage" -Method Post -ContentType "application/json" -Body $BODY
```

---

## Step 5: Switch to multiple revisions and deploy `v1.1` dark at 0%

Enable `multiple` revision mode, pin `100%` of traffic to `ca-triage-api--v10` so `v11`
starts at `0%`, store `customs-rule-key` as a Container Apps secret, and deploy
`triage-api:v1.1` with `--revision-suffix v11`:

**Linux / macOS (Bash):**
```bash
az containerapp revision set-mode \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --mode multiple \
  --only-show-errors \
  --query "{revisionsMode:@}" \
  -o yaml

az containerapp ingress traffic set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision-weight "$ACA_APP--v10=100" \
  --only-show-errors \
  -o none

az containerapp secret set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --secrets customs-rule-key=DEMO-ONLY-PLACEHOLDER-4821 \
  --only-show-errors \
  -o none

az containerapp update \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --image "$ACR_NAME.azurecr.io/triage-api:v1.1" \
  --revision-suffix v11 \
  --set-env-vars APP_VERSION=v1.1 CUSTOMS_RULE_KEY=secretref:customs-rule-key \
  --only-show-errors \
  --query "{latest:properties.latestRevisionName}" \
  -o yaml

az containerapp revision list \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --only-show-errors \
  --query "[].{rev:name, weight:properties.trafficWeight, state:properties.runningState}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az containerapp revision set-mode `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --mode multiple `
  --only-show-errors `
  --query "{revisionsMode:@}" `
  -o yaml

az containerapp ingress traffic set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-weight "$($env:ACA_APP)--v10=100" `
  --only-show-errors `
  -o none

az containerapp secret set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --secrets customs-rule-key=DEMO-ONLY-PLACEHOLDER-4821 `
  --only-show-errors `
  -o none

az containerapp update `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --image "$($env:ACR_NAME).azurecr.io/triage-api:v1.1" `
  --revision-suffix v11 `
  --set-env-vars APP_VERSION=v1.1 CUSTOMS_RULE_KEY=secretref:customs-rule-key `
  --only-show-errors `
  --query "{latest:properties.latestRevisionName}" `
  -o yaml

az containerapp revision list `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --only-show-errors `
  --query "[].{rev:name, weight:properties.trafficWeight, state:properties.runningState}" `
  -o yaml
```

---

## Step 6: Split live HTTPS traffic 80/20 across `v10` and `v11`

Route 80% of live requests to `ca-triage-api--v10` and 20% to `ca-triage-api--v11`
under the same HTTPS address:

**Linux / macOS (Bash):**
```bash
az containerapp ingress traffic set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision-weight "$ACA_APP--v10=80" "$ACA_APP--v11=20" \
  --only-show-errors \
  --query "[].{rev:revisionName, weight:weight}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
az containerapp ingress traffic set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-weight "$($env:ACA_APP)--v10=80" "$($env:ACA_APP)--v11=20" `
  --only-show-errors `
  --query "[].{rev:revisionName, weight:weight}" `
  -o yaml
```

---

## Step 7: Verify 10 weighted canary calls and promote `v11` to 100%

Send 10 live requests for `CG-4821` to confirm weighted canary responses from both
versions, then promote `ca-triage-api--v11` to 100% (instant rollback to `v10` stays
one command away using `--revision-weight "$ACA_APP--v10=100"`):

**Linux / macOS (Bash):**
```bash
V10=0; V11=0
for _ in $(seq 1 10); do
  R=$(curl -fsS -H "Content-Type: application/json" -d "$BODY" "https://$FQDN/triage")
  [[ "$R" == *'"v1.1"'* ]] && V11=$((V11+1)) || V10=$((V10+1))
done
printf "canary_80_20: v1.0=%d v1.1=%d\n" "$V10" "$V11"

az containerapp ingress traffic set \
  --resource-group "$RG_NAME" \
  --name "$ACA_APP" \
  --revision-weight "$ACA_APP--v11=100" \
  --only-show-errors \
  --query "[].{rev:revisionName, weight:weight}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
$V10 = 0; $V11 = 0
1..10 | ForEach-Object {
  $R = Invoke-RestMethod -Uri "https://$FQDN/triage" -Method Post -ContentType "application/json" -Body $BODY
  if ($R.version -eq "v1.1") { $V11++ } else { $V10++ }
}
Write-Output "canary_80_20: v1.0=$V10 v1.1=$V11"

az containerapp ingress traffic set `
  --resource-group $env:RG_NAME `
  --name $env:ACA_APP `
  --revision-weight "$($env:ACA_APP)--v11=100" `
  --only-show-errors `
  --query "[].{rev:revisionName, weight:weight}" `
  -o yaml
```

You can also run the full deployment and canary split end-to-end anytime using
`./deploy-aca.sh` and `./canary-split.sh` with `ACR_NAME` exported.

---

## Continuity Note

Leave `id-coppergate-aca`, `cae-coppergate`, and `ca-triage-api` running live in
`eastus2`: Lessons `03-02` (health probes and container logs) and `03-03` (KEDA
event-driven autoscaling) build directly on top of this Container App.
