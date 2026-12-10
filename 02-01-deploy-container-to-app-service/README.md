# Lesson 02-01: Deploy a Containerized AI API to Azure App Service with Managed Identity

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Module 1 inside `~/coppergate/triage-api`
using `rg-coppergate` in `swedencentral` and your locked `triage-api:v1.0`
image in Azure Container Registry.

## Files in this kit
- `deploy-appservice.sh` — full end-to-end deployment script covering Steps 2 through 6.
- `verify-rbac.sh` — verification script for Step 7 confirming disabled ACR admin access, Managed Identity pull, `AcrPull` RBAC scope, and live HTTPS `/health` and `/triage` responses for manifest `CG-4821`.

Set your environment variables before Step 1 (pick a globally unique
`APP_NAME` for `*.azurewebsites.net`):

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/triage-api
export RG_NAME="rg-coppergate"
export LOCATION="swedencentral"
export PLAN_NAME="asp-coppergate-web"
export ACR_NAME="<your-acr-name-from-01-02>"
export APP_NAME="app-coppergate-triage-<unique-suffix>"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\triage-api"
$env:RG_NAME = "rg-coppergate"
$env:LOCATION = "swedencentral"
$env:PLAN_NAME = "asp-coppergate-web"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
$env:APP_NAME = "app-coppergate-triage-<unique-suffix>"
```

---

## Step 1: Confirm locked `triage-api:v1.0` and disabled ACR admin access

Verify that `triage-api:v1.0` stays write-locked (`write: false`) and that
your registry's shared admin account is turned off (`adminUserEnabled: false`):

```bash
az acr repository show \
  --name "$ACR_NAME" \
  --image triage-api:v1.0 \
  --query "{tag:name, digest:digest, write:changeableAttributes.writeEnabled}" \
  -o yaml

az acr show \
  --resource-group "$RG_NAME" \
  --name "$ACR_NAME" \
  --query "{registry:name, adminUserEnabled:adminUserEnabled}" \
  -o yaml
```

---

## Step 2: Create the Linux B1 App Service Plan and Web App

Provision the Linux `B1` App Service Plan (`asp-coppergate-web`) and create
the Web App pointing to your locked `triage-api:v1.0` image:

```bash
az appservice plan create \
  --name "$PLAN_NAME" \
  --resource-group "$RG_NAME" \
  --location "$LOCATION" \
  --is-linux \
  --sku B1 \
  --query "{name:name, sku:sku.name, state:provisioningState}" \
  -o yaml

az webapp create \
  --resource-group "$RG_NAME" \
  --plan "$PLAN_NAME" \
  --name "$APP_NAME" \
  --container-image-name "$ACR_NAME.azurecr.io/triage-api:v1.0" \
  --query "{name:name, host:defaultHostName, state:state}" \
  -o yaml
```

If Azure CLI logs a note that no ACR credential was found during creation,
leave the registry admin account disabled — Step 3 through Step 5 wire up
passwordless Managed Identity pulls instead.

---

## Step 3: Enable system-assigned Managed Identity

Attach a system-assigned Managed Identity to the Web App and store the
identity's object ID and registry resource ID in local variables:

**Linux / macOS (Bash):**
```bash
az webapp identity assign \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --query "{identityType:type}" \
  -o yaml

PRINCIPAL_ID=$(az webapp identity show \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --query principalId \
  -o tsv)

ACR_ID=$(az acr show \
  --resource-group "$RG_NAME" \
  --name "$ACR_NAME" \
  --query id \
  -o tsv)
```

**Windows (PowerShell):**
```powershell
az webapp identity assign `
  --resource-group $env:RG_NAME `
  --name $env:APP_NAME `
  --query "{identityType:type}" `
  -o yaml

$PRINCIPAL_ID = az webapp identity show `
  --resource-group $env:RG_NAME `
  --name $env:APP_NAME `
  --query principalId `
  -o tsv

$ACR_ID = az acr show `
  --resource-group $env:RG_NAME `
  --name $env:ACR_NAME `
  --query id `
  -o tsv
```

---

## Step 4: Grant least-privilege `AcrPull` scoped to your registry

Assign the built-in `AcrPull` RBAC role strictly on `$ACR_ID` (never
subscription-wide `Owner`):

```bash
az role assignment create \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull \
  --scope "$ACR_ID" \
  -o none

az role assignment list \
  --assignee "$PRINCIPAL_ID" \
  --scope "$ACR_ID" \
  --query "[].{role:roleDefinitionName, principalType:principalType}" \
  -o yaml
```

Passing `--assignee-object-id` with `--assignee-principal-type ServicePrincipal`
avoids transient Entra ID lookup delays right after identity creation.

---

## Step 5: Switch App Service to Managed Identity pulls and Always On

Tell App Service to pull container images using its Managed Identity and
keep the B1 web host warm with Always On, then confirm the container image
and registry URL:

```bash
az webapp config set \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --generic-configurations '{"acrUseManagedIdentityCreds": true}' \
  --always-on true \
  --query "{acrManagedIdentity:acrUseManagedIdentityCreds, alwaysOn:alwaysOn}" \
  -o yaml

az webapp config container set \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --container-image-name "$ACR_NAME.azurecr.io/triage-api:v1.0" \
  --container-registry-url "https://$ACR_NAME.azurecr.io" \
  --only-show-errors \
  --query "[?name=='DOCKER_CUSTOM_IMAGE_NAME'].{name:name, value:value}" \
  -o yaml
```

---

## Step 6: Inject runtime application settings

Configure `WEBSITES_PORT=8000` and `PORT=8000` so App Service routes HTTPS
traffic to Uvicorn on port 8000, and set `APP_VERSION=v1.0-web` to override
the container's default version label without rebuilding the locked image:

```bash
SETTINGS_QUERY="[?name=='WEBSITES_PORT'||name=='PORT'||name=='APP_VERSION']"
az webapp config appsettings set \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --settings WEBSITES_PORT=8000 PORT=8000 APP_VERSION=v1.0-web \
  -o none

az webapp config appsettings list \
  --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --query "${SETTINGS_QUERY}.{name:name, value:value}" \
  -o yaml
```

---

## Step 7: Verify RBAC and test live `/health` and `/triage` on `CG-4821`

Run the included verification script (`verify-rbac.sh`) to confirm zero
registry admin passwords, `AcrPull` assignment, and live HTTPS responses for
cold-chain vaccine manifest `CG-4821`:

```bash
bash verify-rbac.sh
```

Expected output (six plain lines):
```text
app_host: <your-app-name>.azurewebsites.net
acr_admin_enabled: false
managed_identity_pull: true
rbac_role_on_acr: AcrPull
health: {"status":"ok","service":"triage-api","version":"v1.0-web"}
triage: {"manifest_id":"CG-4821","lane":"priority","version":"v1.0-web"}
```

You can also run the full deployment end-to-end anytime using
`deploy-appservice.sh` with `ACR_NAME` and `APP_NAME` exported.

---

## Continuity Note

Keep `rg-coppergate`, `$ACR_NAME`, `asp-coppergate-web`, and `$APP_NAME`
running in Azure while continuing through Module 2, as later App Service
container hygiene and sidecar lessons build directly on this live Web App.
