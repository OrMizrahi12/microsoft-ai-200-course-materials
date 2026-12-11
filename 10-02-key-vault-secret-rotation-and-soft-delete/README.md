# Lesson 10-02: Rotate Secrets Without Downtime Using Key Vault Versions and Managed Identity

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/security` against Key Vault `kv-coppergate26` in resource group `rg-coppergate` (`swedencentral`).

> **Continuity & security note:** This lab continues from Lesson 10-01 using your RBAC-authorized Key Vault (`kv-coppergate26`, 7-day soft-delete, purge protection off) and Python virtual environment `~/coppergate/security/.venv`. Never print raw secret values or full 32-character version IDs in terminal logs — store version IDs in shell variables and display only 8-character prefixes and masked previews.

## Files Included

- `rotation_test.py` — Passwordless Python `SecretClient` test harness using `DefaultAzureCredential` that compares a **pinned** version lookup (`kv.get_secret(NAME, version=...)`, surfacing `HttpResponseError` innererror `SecretDisabled`) against a **versionless** lookup (`kv.get_secret(NAME)`) with bounded-TTL caching and refresh-on-`401` reload.
- `soft-delete-demo.sh` — Inspects Key Vault soft-delete and purge-protection settings in YAML, creates and deletes a disposable secret (`customs-temp-flag`) so `customs-api-token` stays untouched, polls `az keyvault secret show-deleted` until the 7-day recoverable state appears, and restores it live with `az keyvault secret recover`.
- `versionless-uri-checklist.md` — Exam AI-200 and production decision checklist covering versionless vs pinned secret URIs, the three-phase zero-downtime rotation rule, soft-delete vs irreversible purge protection, and the HTTP `403` / `404` Key Vault diagnostic ladder.

## Prerequisites

- Lesson `10-01` completed:
  - RBAC-enabled Key Vault `kv-coppergate26` in `rg-coppergate` (`swedencentral`, 7-day soft-delete, purge protection off)
  - Role `Key Vault Secrets Officer` assigned to your signed-in identity on `kv-coppergate26`
  - Synthetic secret `customs-api-token` set to `v1` (`"demo-tariff-rule-v1"`)
  - Python virtual environment `~/coppergate/security/.venv` with `azure-keyvault-secrets` and `azure-identity` installed
- Copy `rotation_test.py` and `soft-delete-demo.sh` into `~/coppergate/security/`.

---

## Step 1 — Capture `v1` Silently and Verify the Baseline

Store the active `v1` version ID in a shell variable and print only its 8-character prefix before verifying the pinned client.

### Linux / macOS / WSL (Bash)
```bash
cd ~/coppergate/security
source .venv/bin/activate
export KEY_VAULT_NAME="kv-coppergate26"
export KEY_VAULT_URL="https://${KEY_VAULT_NAME}.vault.azure.net"
V1_VER=$(az keyvault secret show \
  --vault-name "$KEY_VAULT_NAME" \
  --name customs-api-token --query id -o tsv \
  | awk -F/ '{print $NF}')
echo "v1_prefix=${V1_VER:0:8}"
python rotation_test.py pinned "$V1_VER"
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\security"
.\.venv\Scripts\Activate.ps1
$env:KEY_VAULT_NAME = "kv-coppergate26"
$env:KEY_VAULT_URL = "https://$($env:KEY_VAULT_NAME).vault.azure.net"
$V1_ID = az keyvault secret show --vault-name $env:KEY_VAULT_NAME `
  --name customs-api-token --query id -o tsv
$V1_VER = ($V1_ID -split '/')[-1]
Write-Output "v1_prefix=$($V1_VER.Substring(0,8))"
python rotation_test.py pinned $V1_VER
```

Expected output:
```text
v1_prefix=<8-hex>
[pinned] ver8=<8-hex> demo-***-v1 len=19
```

---

## Step 2 — Add `v2` During the Overlap Window (Phase 1)

Create `v2` while `v1` remains enabled so running services can transition smoothly.

### Linux / macOS / WSL (Bash)
```bash
az keyvault secret set \
  --vault-name "$KEY_VAULT_NAME" \
  --name customs-api-token \
  --value "demo-tariff-rule-v2" \
  --only-show-errors -o none
az keyvault secret list-versions \
  --vault-name "$KEY_VAULT_NAME" \
  --name customs-api-token \
  --query "[].{enabled:attributes.enabled}" \
  -o yaml
```

### Windows (PowerShell)
```powershell
az keyvault secret set --vault-name $env:KEY_VAULT_NAME `
  --name customs-api-token --value "demo-tariff-rule-v2" `
  --only-show-errors -o none
az keyvault secret list-versions --vault-name $env:KEY_VAULT_NAME `
  --name customs-api-token `
  --query "[].{enabled:attributes.enabled}" -o yaml
```

Expected output (both versions enabled in parallel):
```yaml
- enabled: true
- enabled: true
```

---

## Step 3 — Disable `v1` and Diagnose `SecretDisabled`

Simulate retiring the older credential version and reproduce why pinned references fail even after restarts.

### Linux / macOS / WSL (Bash)
```bash
az keyvault secret set-attributes \
  --vault-name "$KEY_VAULT_NAME" \
  --name customs-api-token \
  --version "$V1_VER" --enabled false \
  --only-show-errors -o none
python rotation_test.py pinned "$V1_VER"
az keyvault secret list-versions \
  --vault-name "$KEY_VAULT_NAME" \
  --name customs-api-token \
  --query "[].{enabled:attributes.enabled}" \
  -o yaml
```

### Windows (PowerShell)
```powershell
az keyvault secret set-attributes --vault-name $env:KEY_VAULT_NAME `
  --name customs-api-token --version $V1_VER `
  --enabled false --only-show-errors -o none
python rotation_test.py pinned $V1_VER
az keyvault secret list-versions --vault-name $env:KEY_VAULT_NAME `
  --name customs-api-token `
  --query "[].{enabled:attributes.enabled}" -o yaml
```

Expected output:
```text
[pinned] FAIL (SecretDisabled) CG-4821 blocked
- enabled: false
- enabled: true
```

---

## Step 4 — Compare Pinned Failure vs Versionless Zero-Downtime Recovery

Run both paths back-to-back on one screen to verify automatic refresh-on-`401` reload of `v2`.

### Linux / macOS / WSL (Bash)
```bash
python rotation_test.py pinned "$V1_VER"
python rotation_test.py versionless
```

### Windows (PowerShell)
```powershell
python rotation_test.py pinned $V1_VER
python rotation_test.py versionless
```

Expected output:
```text
[pinned] FAIL (SecretDisabled) CG-4821 blocked
[cache]  stale demo-***-v1 len=19 -> HTTP 401
[reload] ver8=<v2-8-hex> demo-***-v2 len=19
[retry]  CG-4821 -> HTTP 200 (zero downtime)
```

---

## Step 5 — Run the Live Soft-Delete and Recovery Demo

Uses disposable secret `customs-temp-flag` so `customs-api-token` (`v2`) stays untouched.

### Linux / macOS / WSL (Bash)
```bash
bash soft-delete-demo.sh
```

### Windows (PowerShell)
```powershell
$KV = $env:KEY_VAULT_NAME
$SEC = "customs-temp-flag"
$QV = "{vault:name,softDelete:properties.enableSoftDelete,retentionDays:properties.softDeleteRetentionInDays,purgeProtection:properties.enablePurgeProtection}"
$QS = "{name:name,enabled:attributes.enabled,days:attributes.recoverableDays,level:attributes.recoveryLevel}"
az keyvault show -n $KV --query $QV -o yaml
az keyvault secret set --vault-name $KV --name $SEC --value "demo-temp-flag-v1" --only-show-errors -o none
az keyvault secret delete --vault-name $KV --name $SEC --only-show-errors -o none
do {
  $del = az keyvault secret show-deleted --vault-name $KV --name $SEC --query $QS -o yaml 2>$null
  if (-not $del) { Start-Sleep -Seconds 2 }
} until ($del)
$del
az keyvault secret recover --vault-name $KV --name $SEC --only-show-errors -o none
do {
  $rec = az keyvault secret show --vault-name $KV --name $SEC --query $QS -o yaml 2>$null
  if (-not $rec) { Start-Sleep -Seconds 2 }
} until ($rec)
$rec
```

---

## Step 6 — Confirm `customs-api-token` (`v2`) Remains Active

### Linux / macOS / WSL (Bash) & Windows (PowerShell)
```bash
az keyvault secret show \
  --vault-name kv-coppergate26 \
  --name customs-api-token --only-show-errors \
  --query "{name:name,enabled:attributes.enabled,level:attributes.recoveryLevel}" \
  -o yaml
```

Expected output:
```yaml
enabled: true
level: CustomizedRecoverable+Purgeable
name: customs-api-token
```

Keep `kv-coppergate26` (`Standard`, `$0.00/hr` idle) and `customs-api-token` (`v2`, enabled) live for the Azure App Configuration Key Vault reference lab. See `versionless-uri-checklist.md` for the full Exam AI-200 rotation and vault-protection decision reference.
