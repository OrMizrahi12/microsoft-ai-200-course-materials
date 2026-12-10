#!/usr/bin/env bash
set -euo pipefail
# Lesson 02-01: Verify ACR pull RBAC and live CG-4821 API
RG="${RG_NAME:-rg-coppergate}"
: "${ACR_NAME:?Set ACR_NAME}" "${APP_NAME:?Set APP_NAME}"
ADMIN=$(az acr show -g "$RG" -n "$ACR_NAME" --query adminUserEnabled -o tsv)
MI=$(az webapp config show -g "$RG" -n "$APP_NAME" \
  --query acrUseManagedIdentityCreds -o tsv)
PID=$(az webapp identity show -g "$RG" -n "$APP_NAME" --query principalId -o tsv)
ACR_ID=$(az acr show -g "$RG" -n "$ACR_NAME" --query id -o tsv)
ROLE=$(az role assignment list --assignee "$PID" --scope "$ACR_ID" \
  --query "[?roleDefinitionName=='AcrPull'].roleDefinitionName|[0]" -o tsv)
HOST=$(az webapp show -g "$RG" -n "$APP_NAME" --query defaultHostName -o tsv)
BODY='{"manifest_id":"CG-4821","port":"Rotterdam",'
BODY+='"hs_code":"3002.41","cold_chain":true,"value_usd":42000}'
HEALTH=$(curl -fsS --retry 6 --retry-delay 5 "https://$HOST/health")
TRIAGE=$(curl -fsS -X POST "https://$HOST/triage" \
  -H "Content-Type: application/json" -d "$BODY")
printf "%s\n" "app_host: $HOST" "acr_admin_enabled: $ADMIN" \
  "managed_identity_pull: $MI" "rbac_role_on_acr: ${ROLE:-MISSING}" \
  "health: $HEALTH" "triage: $TRIAGE"
