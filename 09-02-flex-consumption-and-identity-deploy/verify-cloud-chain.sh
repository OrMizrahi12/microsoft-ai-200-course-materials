#!/usr/bin/env bash
set -euo pipefail
export AZURE_CORE_ONLY_SHOW_ERRORS=1 AZURE_DEFAULTS_GROUP=rg-coppergate
ST=stcoppergatefn26; FN=func-coppergate26
SKU=$(az functionapp show -n "$FN" --query properties.sku -o tsv)
KEY_OK=$(az storage account show -n "$ST" --query allowSharedKeyAccess -o tsv)
Q="length([?name=='AzureWebJobsStorage'||(value&&contains(value,'Key='))])"
SEC=$(az functionapp config appsettings list -n "$FN" --query "$Q" -o tsv)
printf "sku: %s\nshared_key_access: %s\nsecret_conn_strings: %s\n" \
  "$SKU" "$KEY_OK" "$SEC"
FK=$(az functionapp function keys list -n "$FN" \
  --function-name triage_http --query default -o tsv)
PAY='{"id":"CG-4821","portCode":"RTM","hsCode":"3002.41",'
PAY+='"coldChain":true,"env":"flex"}'
curl -s -w "\nHTTP=%{http_code}\n" -X POST \
  "https://$FN.azurewebsites.net/api/triage" \
  -H "Content-Type: application/json" -H "x-functions-key: $FK" -d "$PAY"
sleep 12
~/coppergate/cosmos/.venv/bin/python check_cosmos.py
