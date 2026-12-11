#!/usr/bin/env bash
set -euo pipefail
RG="rg-coppergate"
PG="pg-coppergate26"
az postgres flexible-server update -g "$RG" -n "$PG" \
  --tier GeneralPurpose --sku-name Standard_D2ds_v5 \
  --yes --only-show-errors -o none
while [ "$(az postgres flexible-server show -g "$RG" -n "$PG" \
  --query state -o tsv --only-show-errors)" != "Ready" ]; do
  sleep 10
done
az postgres flexible-server parameter set -g "$RG" -s "$PG" \
  --name pgbouncer.enabled --value true --only-show-errors -o none
az postgres flexible-server show -g "$RG" -n "$PG" --only-show-errors \
  --query "{tier:sku.tier,sku:sku.name,gb:storage.storageSizeGb,state:state}" \
  -o yaml
for p in pgbouncer.enabled pgbouncer.pool_mode pgbouncer.default_pool_size; do
  v=$(az postgres flexible-server parameter show -g "$RG" -s "$PG" \
    --name "$p" --query value -o tsv --only-show-errors)
  printf "%s: %s\n" "$p" "$v"
done
