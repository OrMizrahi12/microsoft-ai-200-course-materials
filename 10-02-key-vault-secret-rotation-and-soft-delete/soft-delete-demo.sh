#!/usr/bin/env bash
set -euo pipefail
KV="${KEY_VAULT_NAME:-kv-coppergate26}"
SEC="customs-temp-flag"
F=(--vault-name "$KV" --name "$SEC" --only-show-errors)
QV="{vault:name,softDelete:properties.enableSoftDelete,\
retentionDays:properties.softDeleteRetentionInDays,\
purgeProtection:properties.enablePurgeProtection}"
QS="{name:name,enabled:attributes.enabled,\
days:attributes.recoverableDays,level:attributes.recoveryLevel}"
echo "[1/3] vault protection"
az keyvault show -n "$KV" --query "$QV" -o yaml
az keyvault secret set "${F[@]}" --value "demo-temp-flag-v1" -o none
az keyvault secret delete "${F[@]}" -o none
echo "[2/3] deleted (recoverable)"
until az keyvault secret show-deleted "${F[@]}" \
  --query "$QS" -o yaml 2>/dev/null; do sleep 2; done
az keyvault secret recover "${F[@]}" -o none
echo "[3/3] recovered (active)"
until az keyvault secret show "${F[@]}" \
  --query "$QS" -o yaml 2>/dev/null; do sleep 2; done
