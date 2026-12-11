#!/usr/bin/env bash
set -euo pipefail
export AZURE_CORE_ONLY_SHOW_ERRORS=1 AZURE_DEFAULTS_GROUP=rg-coppergate
LOC=swedencentral
ST=stcoppergatefn26
FN=func-coppergate26

az storage account create -n "$ST" -l "$LOC" --sku Standard_LRS \
  --allow-blob-public-access false -o none

az functionapp create -n "$FN" -s "$ST" --flexconsumption-location "$LOC" \
  --runtime python --runtime-version 3.12 --instance-memory 2048 \
  --maximum-instance-count 40 --https-only true --disable-app-insights true \
  --deployment-storage-auth-type SystemAssignedIdentity -o none

Q="{sku:properties.sku,py:properties.functionAppConfig.runtime.version,"
Q+="auth:properties.functionAppConfig.deployment.storage.authentication.type,"
Q+="identity:identity.type}"
az functionapp show -n "$FN" --query "$Q" -o yaml
