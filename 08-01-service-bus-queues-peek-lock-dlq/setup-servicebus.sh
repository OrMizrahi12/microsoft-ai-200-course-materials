#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-coppergate}"
LOC="${LOC:-swedencentral}"
SB="${SB_NAMESPACE:-sb-coppergate26}"
az servicebus namespace create -g "$RG" -n "$SB" -l "$LOC" \
  --sku Standard --disable-local-auth true --only-show-errors -o none
az servicebus queue create -g "$RG" --namespace-name "$SB" -n manifests \
  --max-delivery-count 3 --lock-duration PT30S --only-show-errors -o none
SB_ID=$(az servicebus namespace show -g "$RG" -n "$SB" \
  --query id -o tsv --only-show-errors)
USER_ID=$(az ad signed-in-user show --query id -o tsv --only-show-errors)
az role assignment create --role "Azure Service Bus Data Owner" \
  --scope "$SB_ID" --assignee-object-id "$USER_ID" \
  --assignee-principal-type User --only-show-errors -o none
az servicebus namespace show -g "$RG" -n "$SB" --only-show-errors -o yaml \
  --query "{sku:sku.name,noLocalAuth:disableLocalAuth,state:provisioningState}"
az servicebus queue show -g "$RG" --namespace-name "$SB" -n manifests \
  --only-show-errors -o yaml \
  --query "{queue:name,lock:lockDuration,maxDeliveries:maxDeliveryCount}"
