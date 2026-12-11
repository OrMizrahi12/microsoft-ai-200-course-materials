#!/usr/bin/env bash
set -euo pipefail; export AZURE_CORE_ONLY_SHOW_ERRORS=1
RG="rg-coppergate"; AC="appcs-coppergate26"; LOC="swedencentral"
SEC="https://kv-coppergate26.vault.azure.net/secrets/customs-api-token"
F=(-n "$AC" --auth-mode login --yes -o none)
KV=(az appconfig kv set "${F[@]}"); K="triage:surcharge_pct"
az appconfig create -g "$RG" -n "$AC" -l "$LOC" --sku Free \
  --disable-local-auth true -o none
ME=$(az ad signed-in-user show --query id -o tsv)
ID=$(az appconfig show -g "$RG" -n "$AC" --query id -o tsv)
az role assignment create --role "App Configuration Data Owner" \
  --assignee-object-id "$ME" --assignee-principal-type User --scope "$ID" -o none
for _ in {1..18}; do
  "${KV[@]}" --key triage:port --value RTM 2>/dev/null && break; sleep 8
done
"${KV[@]}" --key "$K" --value 0.050 --label dev
"${KV[@]}" --key "$K" --value 0.062 --label prod
az appconfig feature set "${F[@]}" --feature SemanticCache --label prod
az appconfig feature enable "${F[@]}" --feature SemanticCache --label prod
az appconfig kv set-keyvault "${F[@]}" --key triage:partner_token --label prod \
  --secret-identifier "$SEC" && echo "appconfig_ready: $AC (localAuth=off)"
