#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-coppergate}"
ACCT="${COSMOS_ACCOUNT:-cosmos-coppergate26}"

az cosmosdb sql container update -g "$RG" -a "$ACCT" \
  -d coppergate -n shipments --idx @indexing-policy.json \
  --only-show-errors -o none

EXCL="resource.indexingPolicy.excludedPaths[*].path"
COMP="resource.indexingPolicy.compositeIndexes[0][*].path"
az cosmosdb sql container show -g "$RG" -a "$ACCT" \
  -d coppergate -n shipments --only-show-errors \
  --query "{excluded:$EXCL,composite:$COMP}" -o yaml
