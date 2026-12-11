#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-coppergate}"; SB="${SB_NAMESPACE:-sb-coppergate26}"
TOP="shipment-events"; NS=(-g "$RG" --namespace-name "$SB" --only-show-errors)
az servicebus topic create "${NS[@]}" -n "$TOP" -o none
for S in sub-cold-priority sub-rotterdam-ops sub-compliance-audit; do
  az servicebus topic subscription create "${NS[@]}" \
    --topic-name "$TOP" -n "$S" -o none
done
for S in sub-cold-priority sub-rotterdam-ops; do
  az servicebus topic subscription rule delete "${NS[@]}" --topic-name "$TOP" \
    --subscription-name "$S" -n '$Default' 2>/dev/null || true
done
az servicebus topic subscription rule create "${NS[@]}" --topic-name "$TOP" \
  --subscription-name sub-cold-priority -n cold-high-risk \
  --filter-sql-expression "cold_chain = true AND risk_score >= 0.80" \
  --action-sql-expression "SET tier = 'urgent'" -o none
az servicebus topic subscription rule create "${NS[@]}" --topic-name "$TOP" \
  --subscription-name sub-rotterdam-ops -n rotterdam-port \
  --filter-type CorrelationFilter --label RTM \
  --correlation-filter port_code=RTM -o none
