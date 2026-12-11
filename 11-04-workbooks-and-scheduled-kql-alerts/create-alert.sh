#!/usr/bin/env bash
set -euo pipefail
RG="rg-coppergate"; APP="appi-coppergate26"; LOC="swedencentral"
Q='requests | summarize p95=percentile(duration,95) by bin(timestamp,5m)'
OUT='{rule:name,on:enabled,sev:severity,freq:evaluationFrequency,'
OUT+='win:windowSize,mitigate:autoMitigate,p95_gt:criteria.allOf[0].threshold}'

APP_ID=$(az monitor app-insights component show -g "$RG" -a "$APP" \
  --query id -o tsv --only-show-errors)
AG_ID=$(az monitor action-group create -g "$RG" -n ag-coppergate-oncall \
  --short-name cg-oncall \
  --action webhook oncall https://func-coppergate26.azurewebsites.net/oncall \
    usecommonalertschema \
  --query id -o tsv --only-show-errors)

az monitor scheduled-query create -g "$RG" -n alert-coppergate-p95-sla \
  -l "$LOC" --scopes "$APP_ID" --action-groups "$AG_ID" \
  --condition "max 'p95' from 'Q' > 1000" --condition-query Q="$Q" \
  --evaluation-frequency 5m --window-size 15m --severity 2 \
  --auto-mitigate true --description "Coppergate p95 SLA guard" \
  --query "$OUT" -o yaml --only-show-errors
