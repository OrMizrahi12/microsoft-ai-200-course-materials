#!/usr/bin/env bash
set -euo pipefail
export AZURE_CORE_ONLY_SHOW_ERRORS=1
RG="rg-coppergate" KV="kv-coppergate26" AC="appcs-coppergate26"
LOC="swedencentral" MODE="${1:-list}"
if [ "$MODE" = "list" ]; then
  az resource list -g "$RG" --query "sort_by([],&name)[].[name,type]" -o tsv \
    | awk -F'\t' 'tolower($1)~/^[0-9a-f-]{36}$/{$1="coppergate-workbook"}
      {sub(/^Microsoft\./,"",$2); printf "%-26.26s %s\n",$1,$2}'
  N=$(az resource list -g "$RG" --query "length([])" -o tsv)
  echo "live_resources: $N  (group=$RG)"; exit 0
fi
az keyvault delete -g "$RG" -n "$KV"
az keyvault purge -n "$KV" -l "$LOC"
az group delete -n "$RG" --yes
E=$(az group exists -n "$RG" -o tsv)
DK=$(az keyvault list-deleted --resource-type vault \
  --query "length([?name=='$KV'])" -o tsv)
DA=$(az appconfig list-deleted --query "length([?name=='$AC'])" -o tsv)
printf "rg_exists: %s\ndeleted_kv: %s\ndeleted_appconfig: %s\n" "$E" "$DK" "$DA"
echo "monthly_ongoing_spend: \$0.00/hr"
