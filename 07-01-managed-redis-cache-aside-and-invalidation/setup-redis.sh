#!/usr/bin/env bash
set -euo pipefail
RG=rg-coppergate; LOC=swedencentral; AMR=amr-coppergate26
az extension add -n redisenterprise --only-show-errors

az redisenterprise create -g "$RG" -n "$AMR" -l "$LOC" \
  --sku Balanced_B0 --public-network-access Enabled \
  --clustering-policy EnterpriseCluster --eviction-policy NoEviction \
  --modules name=RediSearch --high-availability Disabled \
  --access-keys-auth Disabled --only-show-errors -o none

USER_ID=$(az ad signed-in-user show --query id -o tsv)
az redisenterprise database access-policy-assignment create -g "$RG" \
  --cluster-name "$AMR" --database-name default -n coppergate-dev \
  --access-policy-name default --object-id "$USER_ID" \
  --only-show-errors -o none

az redisenterprise show -g "$RG" -n "$AMR" \
  --query "{name:name,sku:sku.name,state:provisioningState,host:hostName}" \
  -o yaml --only-show-errors
