#!/usr/bin/env bash
set -euo pipefail
RG="rg-coppergate"; WPS="wps-coppergate26"; LOC="swedencentral"
az extension add --name webpubsub --only-show-errors
az webpubsub create -g "$RG" -n "$WPS" -l "$LOC" \
  --sku Free_F1 --unit-count 1 --only-show-errors -o none
az webpubsub update -g "$RG" -n "$WPS" --disable-local-auth true \
  --only-show-errors -o none
ME=$(az ad signed-in-user show --query id -o tsv)
ID=$(az webpubsub show -g "$RG" -n "$WPS" --query id -o tsv)
az role assignment create --assignee-object-id "$ME" --scope "$ID" \
  --assignee-principal-type User --role "Web PubSub Service Owner" \
  --only-show-errors -o none
Q="{name:name,sku:sku.name,host:hostName,localAuthOff:disableLocalAuth}"
az webpubsub show -g "$RG" -n "$WPS" --query "$Q" -o yaml
U="https://$WPS.webpubsub.azure.com/api/hubs/clearance/:generateToken"
P="api-version=2024-12-01&userId=probe&minutesToExpire=1"
for i in $(seq 1 18); do
  az rest -m post -u "$U?$P" --resource https://webpubsub.azure.com \
    2>/dev/null | grep '"token"' >/dev/null && echo "RBAC ready" && exit 0
  sleep 5; done; echo "RBAC pending; retry in 15s" >&2; exit 1
