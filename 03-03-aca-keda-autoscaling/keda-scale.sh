#!/usr/bin/env bash
set -euo pipefail
IMG="$ACR_NAME.azurecr.io/triage-api:v1.3-worker"
CA=(-g "$RG_NAME" -n "$ACA_APP" --only-show-errors)
KEY="CUSTOMS_RULE_KEY=secretref:customs-rule-key"
Q="{rev:properties.latestRevisionName}"
case "${1:-scale}" in
cpu) az containerapp update "${CA[@]}" --image "$IMG" \
  --revision-suffix cpu-v13 --set-env-vars APP_VERSION=v1.3-worker "$KEY" \
  --min-replicas 1 --max-replicas 6 --scale-rule-name cpu-rule \
  --scale-rule-type cpu --scale-rule-metadata type=Utilization value=70 \
  --query "$Q" -o yaml ;;
keda) az containerapp update "${CA[@]}" --revision-suffix keda-v13 \
  --min-replicas 0 --max-replicas 6 --scale-rule-name http-burst \
  --scale-rule-type http --scale-rule-http-concurrency 5 \
  --query "$Q" -o yaml ;;
scale) az containerapp show "${CA[@]}" \
  --query properties.template.scale -o yaml ;;
replicas) az containerapp replica list "${CA[@]}" --revision "${2:?rev}" \
  --query "[].{replica:name, state:properties.runningState}" -o yaml ;;
esac
