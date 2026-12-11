#!/usr/bin/env bash
set -euo pipefail
RG="rg-coppergate"; APP="appi-coppergate26"; LOC="swedencentral"
OUT='{display:displayName,category:category,kind:kind,version:version}'

APP_ID=$(az monitor app-insights component show -g "$RG" -a "$APP" \
  --query id -o tsv --only-show-errors)
WB_ID=$(python3 -c \
  'import uuid; print(uuid.uuid5(uuid.NAMESPACE_DNS, "coppergate.ops.wb"))')
DATA=$(cat workbook-template.json)

az monitor app-insights workbook create \
  -g "$RG" -n "$WB_ID" -l "$LOC" \
  --source-id "$APP_ID" \
  --display-name "Coppergate AI Operations" \
  --category workbook --kind shared --version "Notebook/1.0" \
  --serialized-data "$DATA" \
  --query "$OUT" -o yaml --only-show-errors
