# 1. Steady 24/7 portal -> Azure App Service (always-on plan)
az webapp create \
  --resource-group rg-coppergate \
  --plan asp-coppergate-web \
  --name coppergate-portal \
  --container-image-name "$ACR_NAME.azurecr.io/triage-api:v1.0"

# 2. Monday burst worker -> Azure Container Apps (scale to zero)
az containerapp create \
  --resource-group rg-coppergate \
  --environment cae-coppergate \
  --name triage-burst-worker \
  --image "$ACR_NAME.azurecr.io/triage-api:v1.0" \
  --min-replicas 0 \
  --max-replicas 10 \
  --revisions-mode multiple \
  --ingress external --target-port 8000
