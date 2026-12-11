#!/usr/bin/env bash
set -euo pipefail
# Lesson 03-01: Canary 80/20 split and 100% promotion
APP="ca-triage-api" SRV="${ACR_NAME:?Set ACR_NAME}.azurecr.io"
CA=(-g "${RG_NAME:-rg-coppergate}" -n "$APP" --only-show-errors)
TR=(az containerapp ingress traffic set "${CA[@]}")
az containerapp revision set-mode "${CA[@]}" --mode multiple -o none
"${TR[@]}" --revision-weight "$APP--v10=100" -o none
az containerapp secret set "${CA[@]}" \
  -s customs-rule-key=DEMO-ONLY-PLACEHOLDER-4821 -o none
az containerapp update "${CA[@]}" -i "$SRV/triage-api:v1.1" \
  --revision-suffix v11 --set-env-vars APP_VERSION=v1.1 \
  CUSTOMS_RULE_KEY=secretref:customs-rule-key -o none
"${TR[@]}" --revision-weight "$APP--v10=80" "$APP--v11=20" -o none
U="https://$(az containerapp ingress show "${CA[@]}" --query fqdn -o tsv)"
B='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
B+='"cold_chain":true,"value_usd":42000}'; V10=0; V11=0
for _ in $(seq 1 10); do
  curl -fsS --json "$B" "$U/triage" | grep -q v1.1 && ((++V11)) || ((++V10))
done; echo "canary_80_20: v1.0=$V10 v1.1=$V11"
"${TR[@]}" --revision-weight "$APP--v11=100" -o none
