#!/usr/bin/env bash
set -euo pipefail
RG="${RG_NAME:-rg-coppergate}"
: "${ACR_NAME:?Set ACR_NAME}" "${APP_NAME:?Set APP_NAME}"
A=(--only-show-errors -g "$RG" -n "$APP_NAME")
Q="{name:name, isMain:isMain, port:targetPort, auth:authType}"
FX=$(az webapp config show "${A[@]}" --query linuxFxVersion -o tsv)
[[ "$FX" == SITECONTAINERS ]] || az webapp sitecontainers convert \
  "${A[@]}" --mode sitecontainers --yes
az webapp sitecontainers update "${A[@]}" --container-name main \
  --image "$ACR_NAME.azurecr.io/triage-api:v2.0" --target-port 8000 \
  --is-main true --system-assigned-identity true --query "$Q" -o yaml
az webapp sitecontainers create "${A[@]}" --container-name tariff-scorer \
  --image "$ACR_NAME.azurecr.io/tariff-scorer:v1.0" --target-port 8001 \
  --is-main false --system-assigned-identity true --query "$Q" -o yaml
az webapp config appsettings set "${A[@]}" -o none \
  --settings APP_VERSION=v2.0-sidecar SCORER_URL=http://127.0.0.1:8001/score
az webapp config appsettings list "${A[@]}" \
  --query "[?name=='APP_VERSION'||name=='SCORER_URL'].{n:name, v:value}" -o yaml
