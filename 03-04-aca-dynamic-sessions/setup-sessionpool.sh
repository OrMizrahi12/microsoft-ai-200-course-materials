#!/usr/bin/env bash
set -euo pipefail
RG=rg-coppergate; P=sp-coppergate-py
R="Azure ContainerApps Session Executor"; F="--only-show-errors"
SP="az containerapp sessionpool"
$SP create -g "$RG" -n "$P" -l swedencentral --container-type PythonLTS \
  --max-sessions 5 --cooldown-period 300 --network-status EgressDisabled \
  $F -o none
read -r PID EP < <($SP show -g "$RG" -n "$P" \
  --query "{a:id,b:properties.poolManagementEndpoint}" -o tsv $F)
ME=$(az ad signed-in-user show --query id -o tsv $F)
az role assignment create --role "$R" --assignee-object-id "$ME" \
  --assignee-principal-type User --scope "$PID" $F -o none
echo "$EP" > .pool-endpoint && chmod 600 .pool-endpoint
HOST="${EP#https://}"; HOST="${HOST%%/*}"
Q="{pool:name,location:location,type:properties.containerType,"
Q+="network:properties.sessionNetworkConfiguration.status,"
Q+="state:properties.provisioningState}"
$SP show -g "$RG" -n "$P" --query "$Q" -o yaml $F
printf 'role: %s\nhost: %s\n' "$R" "$HOST"
