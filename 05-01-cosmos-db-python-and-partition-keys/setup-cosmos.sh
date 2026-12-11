#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-coppergate}"
LOC="${LOC:-swedencentral}"
ACCT="${COSMOS_ACCOUNT:-cosmos-coppergate26}"

az cosmosdb create -g "$RG" -n "$ACCT" --only-show-errors \
  --locations regionName="$LOC" --default-consistency-level Session \
  --capabilities EnableServerless EnableNoSQLVectorSearch -o none

az cosmosdb sql database create -g "$RG" -a "$ACCT" -n coppergate \
  --only-show-errors -o none
az cosmosdb sql container create -g "$RG" -a "$ACCT" -d coppergate \
  -n shipments -p /portCode --only-show-errors -o none

USER_ID=$(az ad signed-in-user show --query id -o tsv --only-show-errors)
az cosmosdb sql role assignment create -g "$RG" -a "$ACCT" --scope "/" \
  --role-definition-name "Cosmos DB Built-in Data Contributor" \
  --principal-id "$USER_ID" --only-show-errors -o none
az cosmosdb show -g "$RG" -n "$ACCT" --only-show-errors \
  --query "{name:name,state:provisioningState,endpoint:documentEndpoint}" -o yaml
