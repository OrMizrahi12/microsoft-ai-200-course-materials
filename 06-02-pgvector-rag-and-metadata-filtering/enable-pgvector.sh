#!/usr/bin/env bash
set -euo pipefail
RG=rg-coppergate; SRV=pg-coppergate26
az postgres flexible-server parameter set \
  -g "$RG" -s "$SRV" --name azure.extensions --value vector \
  --only-show-errors -o none
while [ "$(az postgres flexible-server show -g "$RG" -n "$SRV" \
  --query state -o tsv --only-show-errors)" != "Ready" ]; do
  sleep 5
done
Q="{param:name,value:value,pendingRestart:isConfigPendingRestart}"
az postgres flexible-server parameter show \
  -g "$RG" -s "$SRV" --name azure.extensions \
  --only-show-errors --query "$Q" -o yaml
az postgres flexible-server show -g "$RG" -n "$SRV" \
  --only-show-errors --query "{server:name,state:state}" -o yaml
