#!/usr/bin/env bash
set -euo pipefail
export AZURE_CORE_ONLY_SHOW_ERRORS=1 AZURE_DEFAULTS_GROUP=rg-coppergate
ST=stcoppergatefn26; FN=func-coppergate26
MI=$(az functionapp identity show -n "$FN" --query principalId -o tsv)
ST_ID=$(az storage account show -n "$ST" --query id -o tsv)
SB_ID=$(az servicebus namespace show -n sb-coppergate26 --query id -o tsv)
grant() { az role assignment create --assignee-object-id "$MI" \
  --assignee-principal-type ServicePrincipal --role "$1" --scope "$2" -o none; }
for R in "Blob Data Owner" "Queue Data Contributor" "Table Data Contributor"; do
  grant "Storage $R" "$ST_ID"
done
grant "Azure Service Bus Data Owner" "$SB_ID"
az cosmosdb sql role assignment create -a cosmos-coppergate26 \
  -n "Cosmos DB Built-in Data Contributor" -p "$MI" -s "/" -o none
az functionapp config appsettings delete -n "$FN" \
  --setting-names AzureWebJobsStorage -o none
az functionapp config appsettings set -n "$FN" \
  --settings @identity-settings.json -o none
az storage account update -n "$ST" --allow-shared-key-access false -o none
