#!/usr/bin/env bash
set -euo pipefail
RG=rg-coppergate; LOC=eastus2; SRV=pg-coppergate26; DB=coppergate
USER_ID=$(az ad signed-in-user show --query id -o tsv)
PGUSER=$(az ad signed-in-user show --query userPrincipalName -o tsv)
MY_IP=$(curl -s https://api.ipify.org)
az postgres flexible-server create -g "$RG" -n "$SRV" -l "$LOC" \
  --tier Burstable --sku-name Standard_B1ms --storage-size 32 --version 16 \
  --microsoft-entra-auth Enabled --password-auth Disabled \
  --public-access "$MY_IP" --yes --only-show-errors -o none
az postgres flexible-server microsoft-entra-admin create -g "$RG" -s "$SRV" \
  --object-id "$USER_ID" --display-name "$PGUSER" --type User \
  --only-show-errors -o none
az postgres flexible-server db create -g "$RG" -s "$SRV" -n "$DB" \
  --only-show-errors -o none
Q="{name:name,state:state,host:fullyQualifiedDomainName,version:version}"
az postgres flexible-server show -g "$RG" -n "$SRV" --only-show-errors \
  --query "$Q" -o yaml
Q2="{entra:authConfig.activeDirectoryAuth,password:authConfig.passwordAuth}"
az postgres flexible-server show -g "$RG" -n "$SRV" --only-show-errors \
  --query "$Q2" -o yaml
