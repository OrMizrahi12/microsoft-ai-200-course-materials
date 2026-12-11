#!/usr/bin/env bash
set -euo pipefail
export AZURE_CORE_ONLY_SHOW_ERRORS=1
RG="rg-coppergate"; LOC="swedencentral"; KV="kv-coppergate26"
LAW="law-coppergate26"; AI="appi-coppergate26"

az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$LOC" -o none
LAW_ID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" \
  --query id -o tsv)
az monitor app-insights component create -g "$RG" -a "$AI" -l "$LOC" \
  --workspace "$LAW_ID" -o none
ME=$(az ad signed-in-user show --query id -o tsv)
AI_ID=$(az monitor app-insights component show -g "$RG" -a "$AI" \
  --query id -o tsv)
az role assignment create --role "Monitoring Metrics Publisher" \
  --assignee "$ME" --scope "$AI_ID" -o none
CONN=$(az monitor app-insights component show -g "$RG" -a "$AI" \
  --query connectionString -o tsv)
az keyvault secret set --vault-name "$KV" -n appinsights-connection-string \
  --value "$CONN" -o none
echo "obs_ready: $AI -> $LAW (rbac=true, kv=ok)"
