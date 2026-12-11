#!/usr/bin/env bash
set -euo pipefail
# 03-01: Deploy triage-api:v1.0
RG="${RG_NAME:-rg-coppergate}" LOC="${ACA_LOCATION:-eastus2}"
ENV="cae-coppergate" APP="ca-triage-api" ID="id-coppergate-aca"
SRV="${ACR_NAME:?Set ACR_NAME}.azurecr.io"
OPT=(-g "$RG" --only-show-errors)
az identity create -g "$RG" -n "$ID" -l "$LOC" -o none
ID_RES=$(az identity show -g "$RG" -n "$ID" --query id -o tsv)
ID_PID=$(az identity show -g "$RG" -n "$ID" --query principalId -o tsv)
ACR_ID=$(az acr show -g "$RG" -n "$ACR_NAME" --query id -o tsv)
az role assignment create --assignee-object-id "$ID_PID" \
  --assignee-principal-type ServicePrincipal --role AcrPull \
  --scope "$ACR_ID" -o none
az containerapp env create "${OPT[@]}" -n "$ENV" -l "$LOC" -o none
az containerapp create "${OPT[@]}" -n "$APP" --environment "$ENV" \
  -i "$SRV/triage-api:v1.0" --registry-server "$SRV" \
  --user-assigned "$ID_RES" --registry-identity "$ID_RES" \
  --ingress external --target-port 8000 --revision-suffix v10 \
  --env-vars APP_VERSION=v1.0 --min-replicas 1 --max-replicas 3 -o none
