# Lesson 10-01: Store, Retrieve, and Cache Secrets with Azure Key Vault and RBAC

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/security` against resource group `rg-coppergate` (`swedencentral`).

> **Naming note:** Azure Key Vault names are globally unique (3–24 alphanumeric/hyphen characters). If `kv-coppergate26` is already taken, choose a unique name such as `kv-coppergate-<initials>` and export `KEY_VAULT_URL="https://<your-vault>.vault.azure.net"`.

> **Idle cost & security note:** A **Standard** Azure Key Vault costs **`$0.00/hr` idle** (you pay only per 10,000 secret transactions). Runtime apps authenticate passwordlessly through `DefaultAzureCredential` (local Azure CLI in development, Managed Identity in Azure) and never store partner tokens in code, container images, or environment variables.

## Files Included

- `setup-keyvault.sh` — Provisions Standard RBAC-authorized Key Vault `kv-coppergate26` (`--enable-rbac-authorization true`, `--retention-days 7`), assigns `Key Vault Secrets Officer` to the signed-in user for setup and rotation labs, and stores the synthetic placeholder secret `customs-api-token` with an Entra RBAC propagation retry loop.
- `kv_client.py` — Passwordless Python `SecretClient` wrapper (`CachedSecret`) using `DefaultAzureCredential`, a 300-second `time.monotonic()` in-memory TTL cache, versionless `get_secret()` lookup, masked terminal logging (`mask()` + 8-character version tag), and an `invalidate()` refresh hook for `HTTP 401` secret rotation.
- `cache_latency_test.py` — Warms Entra authentication and TLS once, then compares 20 consecutive uncached `SecretClient.get_secret()` HTTPS round-trips against 20 lookups served through `CachedSecret(ttl_sec=300)`.

## Prerequisites

- Azure CLI signed in (`az login`) with permission to create resources and assign RBAC roles in `rg-coppergate` (`swedencentral`).
- Python 3.10+ installed locally.
- Copy `setup-keyvault.sh`, `kv_client.py`, and `cache_latency_test.py` into `~/coppergate/security/`.

---

## Step 1 — Install Python SDKs and Provision RBAC-Authorized Key Vault

### Linux / macOS / WSL (Bash)
```bash
mkdir -p ~/coppergate/security && cd ~/coppergate/security
export AZURE_CORE_ONLY_SHOW_ERRORS=1
python3 -m venv .venv && source .venv/bin/activate
pip install --disable-pip-version-check azure-keyvault-secrets azure-identity

# Provision Standard RBAC Key Vault (7-day soft-delete), grant Secrets Officer, store demo token
bash setup-keyvault.sh
```

### Windows (PowerShell)
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\security" | Out-Null
Set-Location "$HOME\coppergate\security"
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --disable-pip-version-check azure-keyvault-secrets azure-identity

$RG = "rg-coppergate"; $KV = "kv-coppergate26"; $LOC = "swedencentral"
az keyvault create -g $RG -n $KV -l $LOC --sku standard `
  --enable-rbac-authorization true --retention-days 7 -o none

$ME = az ad signed-in-user show --query id -o tsv
$KV_ID = az keyvault show -g $RG -n $KV --query id -o tsv
az role assignment create --role "Key Vault Secrets Officer" `
  --assignee-object-id $ME --assignee-principal-type User --scope $KV_ID -o none

Start-Sleep -Seconds 30
az keyvault secret set --vault-name $KV -n customs-api-token `
  --value "demo-tariff-rule-v1" --content-type "text/plain" -o none
```

Expected output:
```text
vault_ready: kv-coppergate26 (rbac=true, secret=customs-api-token)
```

> **Production note:** We omit `--enable-purge-protection` during labs so the vault can be purged cleanly at teardown. In production vaults, enable `--enable-purge-protection true` (irreversible) to block permanent deletion during the soft-delete retention window.

---

## Step 2 — Verify Vault Configuration, Secret Metadata, and RBAC Roles

### Linux / macOS / WSL (Bash)
```bash
Q="{vault:name,sku:properties.sku.name,rbac:properties.enableRbacAuthorization"
Q+=",softDeleteDays:properties.softDeleteRetentionInDays"
Q+=",state:properties.provisioningState}"
az keyvault show -g rg-coppergate -n kv-coppergate26 --query "$Q" -o yaml

# Safe metadata-only check (never prints secret values or subscription IDs)
az keyvault secret show --vault-name kv-coppergate26 -n customs-api-token \
  --query "{secret:name,enabled:attributes.enabled,type:contentType}" -o yaml

# Compare least-privilege runtime role vs setup/rotation role
az role definition list --name "Key Vault Secrets User" \
  --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
az role definition list --name "Key Vault Secrets Officer" \
  --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
```

### Windows (PowerShell)
```powershell
$Q = "{vault:name,sku:properties.sku.name,rbac:properties.enableRbacAuthorization,softDeleteDays:properties.softDeleteRetentionInDays,state:properties.provisioningState}"
az keyvault show -g rg-coppergate -n kv-coppergate26 --query $Q -o yaml

az keyvault secret show --vault-name kv-coppergate26 -n customs-api-token `
  --query "{secret:name,enabled:attributes.enabled,type:contentType}" -o yaml

az role definition list --name "Key Vault Secrets User" `
  --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
az role definition list --name "Key Vault Secrets Officer" `
  --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
```

---

## Step 3 — Retrieve and Cache Secrets Passwordlessly in Python

With `.venv` active (set `KEY_VAULT_URL` if you used a custom vault name):

```bash
python kv_client.py
```

Expected output (masked preview + 8-character version tag, zero raw credentials):
```text
first  [vault ] demo-***-v1 (len=19)  ver8=<8-hex>  calls=1
repeat [memory] demo-***-v1 (len=19)  ver8=<8-hex>  calls=1
```

---

## Step 4 — Benchmark 20 Uncached Calls vs 5-Minute TTL Cache

With `.venv` active:

```bash
python cache_latency_test.py
```

Expected behavior:
- `uncached`: `calls=20`, multi-second total (`~100–350 ms` average per HTTPS lookup).
- `cached`: `calls=1` (95% fewer vault calls), 19 microsecond in-memory hits (`< 0.01 ms`).
- **Burst protection (Exam AI-200):** Azure Key Vault enforces **4,000 GET secret transactions per 10 seconds per vault** (`HTTP 429 Too Many Requests`). Pair a bounded in-memory TTL cache (5–15 minutes), `SecretClient`'s built-in exponential backoff (`RetryPolicy`), and an explicit `invalidate()` hook on `HTTP 401` errors.

---

## Key Vault RBAC Quick Reference (Exam AI-200)

| Role / Model | Secret Permissions | When to Use |
|---|---|---|
| **Key Vault Secrets User** (RBAC) | Read secret values & metadata (`getSecret`, `readMetadata`) | **Recommended for runtime Managed Identities** (App Service, Container Apps, AKS, Functions) |
| **Key Vault Secrets Officer** (RBAC) | Full secret lifecycle (`secrets/*`) | Developer setup, CI/CD, and secret rotation workflows |
| **Key Vault Administrator** (RBAC) | Full data-plane control over keys, secrets, and certificates | Break-glass / security admins only (too broad for runtime apps) |
| Legacy Vault Access Policies | Vault-wide permission lists | Legacy compatibility only — prefer Azure RBAC on all new vaults |

---

## Cleanup Note

Keep `kv-coppergate26` (`Standard` tier is `$0.00/hr` idle) live while continuing Module 10 (zero-downtime secret rotation, soft-delete recovery, and App Configuration Key Vault references). When you finish Module 10 and want to delete and permanently purge the vault:

```bash
az keyvault delete -g rg-coppergate -n kv-coppergate26 -o none
az keyvault purge -n kv-coppergate26 -l swedencentral -o none
```
