#!/usr/bin/env bash
set -euo pipefail
APP="${APPINSIGHTS_NAME:-appi-coppergate26}"
RG="${RESOURCE_GROUP:-rg-coppergate}"
MODE="${1:-percentiles}"
Q=$(awk -v m="$MODE" '/^\/\/ Q[0-9]:/{on=($3==m);next} on' \
  coppergate-queries.kql)
case "$MODE" in
  percentiles) FMT='{printf "[p95] total=%s avg=%.0fms p50=%.0fms '
    FMT+='p95=%.0fms p99=%.0fms fail=%s\n",$1,$2,$3,$4,$5,$6}' ;;
  dependencies) FMT='{printf "%-8s %-7s req=%5.0fms '
    FMT+='dep=%-15s %5.0fms ok=%s\n",$1,$2,$3,$4,$5,$6}' ;;
  failures) FMT='{printf "%-8s %-7s HTTP %s %s: %s\n'
    FMT+='  trace: %s\n",$1,$2,$3,$4,$5,$6}' ;;
  *) echo "usage: $0 percentiles|dependencies|failures" >&2; exit 1 ;;
esac
az monitor app-insights query -a "$APP" -g "$RG" --analytics-query "$Q" \
  --query "tables[0].rows" -o tsv --only-show-errors | awk -F'\t' "$FMT"
