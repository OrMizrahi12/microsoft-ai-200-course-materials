#!/usr/bin/env bash
set -euo pipefail
export AZURE_CORE_ONLY_SHOW_ERRORS=1
RG="rg-coppergate"; KV="kv-coppergate26"; LOC="swedencentral"

az keyvault create -g "$RG" -n "$KV" -l "$LOC" --sku standard \
  --enable-rbac-authorization true --retention-days 7 -o none

ME=$(az ad signed-in-user show --query id -o tsv)
KV_ID=$(az keyvault show -g "$RG" -n "$KV" --query id -o tsv)
az role assignment create --role "Key Vault Secrets Officer" \
  --assignee-object-id "$ME" --assignee-principal-type User \
  --scope "$KV_ID" -o none

for _ in $(seq 1 18); do
  az keyvault secret set --vault-name "$KV" -n customs-api-token \
    --value "demo-tariff-rule-v1" --content-type "text/plain" \
    -o none 2>/dev/null && break
  sleep 8
done
echo "vault_ready: $KV (rbac=true, secret=customs-api-token)"
