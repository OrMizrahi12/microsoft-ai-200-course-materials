#!/usr/bin/env bash
set -euo pipefail
APP="${APPINSIGHTS_NAME:-appi-coppergate26}"
RG="${RESOURCE_GROUP:-rg-coppergate}"
if [ "${1:-waterfall}" = "waterfall" ]; then
  Q='let op = toscalar(requests | where timestamp > ago(2h)
    and tostring(customDimensions["manifest.id"]) == "CG-4821"
    | top 1 by timestamp desc | project operation_Id);
    union withsource=tbl requests, dependencies | where operation_Id == op
    | project op8=substring(operation_Id,0,8), tbl, name,
      ms=round(duration,0), itemCount | order by ms desc'
  FMT='{printf "%-8s %-12s %-16s %5.0fms count=%s\n",$1,$2,$3,$4,$5}'
else
  Q='requests | where timestamp > ago(2h)
    and tostring(customDimensions["batch"]) == "s25"
    | summarize rows=count(), est=sum(itemCount),
      weight=round(avg(todouble(itemCount)),1)'
  FMT='{printf "[sampled] stored=%s est=%s itemCount=%s\n",$1,$2,$3}'
fi
az monitor app-insights query -a "$APP" -g "$RG" --analytics-query "$Q" \
  --query "tables[0].rows" -o tsv --only-show-errors | awk -F'\t' "$FMT"
