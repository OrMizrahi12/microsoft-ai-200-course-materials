#!/usr/bin/env bash
set -euo pipefail
# Lesson 02-01: Deploy locked triage-api:v1.0 to Azure App Service
RG_NAME="${RG_NAME:-rg-coppergate}"
LOCATION="${LOCATION:-swedencentral}"
PLAN_NAME="${PLAN_NAME:-asp-coppergate-web}"
: "${ACR_NAME:?Set ACR_NAME to your Azure Container Registry name}"
: "${APP_NAME:?Set APP_NAME to a globally unique web app name}"
IMAGE="$ACR_NAME.azurecr.io/triage-api:v1.0"

# Step 2a: Create Linux B1 App Service Plan
az appservice plan create \
  --name "$PLAN_NAME" --resource-group "$RG_NAME" \
  --location "$LOCATION" --is-linux --sku B1 \
  --query "{name:name, sku:sku.name, state:provisioningState}" -o yaml

# Step 2b: Create Web App pointing to locked triage-api:v1.0
az webapp create \
  --resource-group "$RG_NAME" --plan "$PLAN_NAME" --name "$APP_NAME" \
  --container-image-name "$IMAGE" \
  --query "{name:name, host:defaultHostName, state:state}" -o yaml

# Step 3: Enable system-assigned Managed Identity (capture IDs silently)
az webapp identity assign --resource-group "$RG_NAME" --name "$APP_NAME" \
  --query "{identityType:type}" -o yaml
PRINCIPAL_ID=$(az webapp identity show --resource-group "$RG_NAME" \
  --name "$APP_NAME" --query principalId -o tsv)
ACR_ID=$(az acr show --resource-group "$RG_NAME" --name "$ACR_NAME" \
  --query id -o tsv)

# Step 4: Grant least-privilege AcrPull scoped strictly to ACR
az role assignment create --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$ACR_ID" -o none
az role assignment list --assignee "$PRINCIPAL_ID" --scope "$ACR_ID" \
  --query "[].{role:roleDefinitionName, principalType:principalType}" -o yaml

# Step 5: Enable Managed Identity pulls + Always On, confirm image URL
az webapp config set --resource-group "$RG_NAME" --name "$APP_NAME" \
  --generic-configurations '{"acrUseManagedIdentityCreds": true}' \
  --always-on true \
  --query "{acrManagedIdentity:acrUseManagedIdentityCreds, alwaysOn:alwaysOn}" \
  -o yaml
az webapp config container set --resource-group "$RG_NAME" --name "$APP_NAME" \
  --container-image-name "$IMAGE" \
  --container-registry-url "https://$ACR_NAME.azurecr.io" \
  --only-show-errors \
  --query "[?name=='DOCKER_CUSTOM_IMAGE_NAME'].{name:name, value:value}" -o yaml

# Step 6: Inject runtime application settings (port + version label)
SETTINGS_QUERY="[?name=='WEBSITES_PORT'||name=='PORT'||name=='APP_VERSION']"
az webapp config appsettings set --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --settings WEBSITES_PORT=8000 PORT=8000 APP_VERSION=v1.0-web \
  -o none
az webapp config appsettings list --resource-group "$RG_NAME" \
  --name "$APP_NAME" \
  --query "${SETTINGS_QUERY}.{name:name, value:value}" -o yaml
