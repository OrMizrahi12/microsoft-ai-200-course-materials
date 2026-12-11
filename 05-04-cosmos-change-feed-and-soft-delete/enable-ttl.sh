#!/usr/bin/env bash
set -euo pipefail

RG="${RG:-rg-coppergate}"
ACCT="${COSMOS_ACCOUNT:-cosmos-coppergate26}"
Q="{container:resource.id,defaultTtl:resource.defaultTtl,\
vecIndex:resource.indexingPolicy.vectorIndexes[0].type}"

az cosmosdb sql container update \
  -g "$RG" -a "$ACCT" -d coppergate -n incidents \
  --ttl -1 --only-show-errors -o none

az cosmosdb sql container show \
  -g "$RG" -a "$ACCT" -d coppergate -n incidents \
  --query "$Q" --only-show-errors -o yaml
