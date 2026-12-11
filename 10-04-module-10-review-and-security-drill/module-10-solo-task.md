# Module 10 Solo Task: Zero-Secret Configuration Verification & Cost Continuity

Inside your existing `rg-coppergate` resource group (`swedencentral`) with your Module 10 folder (`~/coppergate/security`) and active Python virtual environment, verify all three live security and configuration proofs end to end: first, confirm `kv-coppergate26` runs RBAC-only with 7-day soft-delete, run `kv_client.py` to observe a masked `[vault]` fetch followed by a `[memory]` repeat at `calls=1`, and run `cache_latency_test.py` to prove `cached: calls=1` with microsecond hits against `uncached: calls=20`; second, stack `rotation_test.py pinned` (`FAIL (SecretDisabled) CG-4821 blocked`) directly above `rotation_test.py versionless` (`stale demo-***-v1 -> HTTP 401`, `reload demo-***-v2`, `CG-4821 -> HTTP 200 (zero downtime)`), then run `soft-delete-demo.sh` to verify `[1/3]` vault protection, `[2/3]` `Recoverable` deletion, and `[3/3]` active recovery of `customs-temp-flag`; third, verify `appcs-coppergate26` runs Entra-only (`disableLocalAuth: true`), inspect the raw `triage:partner_token` entry to confirm `keyvaultref+json` stores only a versionless URI with zero secret bytes copied, compare `appconfig_provider.py dev` (`surcharge=0.050`, `SemanticCache=False`, `token=none`) against `prod` (`surcharge=0.062`, `SemanticCache=True`, `token=demo-***-v2 (len=19)`), and flip `SemanticCache` live to `False` without redeploying (then re-enable it when done). Keep zero-idle `kv-coppergate26` (`Standard`, `$0.00/hr` idle) and `appcs-coppergate26` (`Free`, `$0.00/hr`) live for upcoming observability labs, or review the soft-delete purge rules below if pausing for weeks. You are done when your proofs show `cached: calls= 1`, `CG-4821 -> HTTP 200 (zero downtime)` beside recovered `enabled: true`, raw `keyvaultref+json` with zero secret bytes, and `SemanticCache=False` live after toggling the flag.

---

## Prerequisites

- Active Azure CLI login (`az login`) targeting your subscription with `rg-coppergate` (`swedencentral`) containing:
  - `kv-coppergate26` (`Standard`, `--enable-rbac-authorization true`, `7`-day soft-delete, purge protection off, `customs-api-token` `v1` disabled and `v2` active).
  - `appcs-coppergate26` (`Free`, `--disable-local-auth true`, unlabeled `triage:port=RTM`, `dev`/`prod` `triage:surcharge_pct`, `SemanticCache` flag on `prod`, and versionless Key Vault reference `triage:partner_token` on `prod`).
- Completed Module 10 directory `~/coppergate/security` containing `.venv`, `kv_client.py`, `cache_latency_test.py`, `rotation_test.py`, `soft-delete-demo.sh`, and `appconfig_provider.py`.

---

## Proof 1 (`10-01`): RBAC Key Vault, Masked Client & 20-Call Caching Benchmark (`B17`)

Verify RBAC authorization and 7-day soft-delete metadata without printing secrets or GUIDs, confirm `kv_client.py` fetches once from Key Vault and repeats from memory, and prove `cache_latency_test.py` cuts 20 vault calls down to 1.

### Linux / macOS (Bash)
```bash
cd ~/coppergate/security
source .venv/bin/activate
export AZURE_CORE_ONLY_SHOW_ERRORS=1
export KEY_VAULT_NAME="kv-coppergate26"
export KEY_VAULT_URL="https://kv-coppergate26.vault.azure.net"

# Verify vault RBAC and soft-delete metadata (zero GUIDs, zero secret values)
az keyvault show -g rg-coppergate -n "$KEY_VAULT_NAME" \
  --query "{vault:name,sku:properties.sku.name,rbac:properties.enableRbacAuthorization,softDeleteDays:properties.softDeleteRetentionInDays,state:properties.provisioningState}" \
  -o yaml

# Verify masked [vault] -> [memory] lookup and 20-call B17 benchmark
python kv_client.py
python cache_latency_test.py
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\security"
.\.venv\Scripts\Activate.ps1
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
$env:KEY_VAULT_NAME = "kv-coppergate26"
$env:KEY_VAULT_URL = "https://kv-coppergate26.vault.azure.net"

az keyvault show -g rg-coppergate -n $env:KEY_VAULT_NAME `
  --query "{vault:name,sku:properties.sku.name,rbac:properties.enableRbacAuthorization,softDeleteDays:properties.softDeleteRetentionInDays,state:properties.provisioningState}" `
  -o yaml

python kv_client.py
python cache_latency_test.py
```

**Expected Proof 1 Outputs:**
- `az keyvault show`: `rbac: true`, `sku: standard`, `softDeleteDays: 7`, `state: Succeeded`, `vault: kv-coppergate26`.
- `kv_client.py`:
  - `first  [vault ] demo-***-v2 (len=19)  ver8=<8hex>  calls=1`
  - `repeat [memory] demo-***-v2 (len=19)  ver8=<8hex>  calls=1`
- `cache_latency_test.py`:
  - `uncached: calls=20  total=<~2000-5000> ms  avg=<~100-250> ms`
  - `cached:   calls= 1  total=<~100-250> ms  hit=<~0.002> ms`

---

## Proof 2 (`10-02`): Pinned `SecretDisabled` vs Versionless Refresh-on-401 & Soft-Delete Recovery

Silently capture the disabled `v1` version ID (never echo it to screen), stack the failing pinned run directly above the zero-downtime versionless reload for manifest `CG-4821`, and run the 7-day soft-delete recovery proof on disposable secret `customs-temp-flag`.

### Linux / macOS (Bash)
```bash
cd ~/coppergate/security
source .venv/bin/activate
export KEY_VAULT_NAME="kv-coppergate26"
export KEY_VAULT_URL="https://kv-coppergate26.vault.azure.net"

# Capture the disabled v1 version ID silently (never echo $V1_VER)
V1_VER=$(az keyvault secret list-versions --vault-name "$KEY_VAULT_NAME" \
  --name customs-api-token --only-show-errors \
  --query "[?attributes.enabled==\`false\`].id | [0]" -o tsv | awk -F/ '{print $NF}')

# Stack pinned failure directly above versionless zero-downtime recovery
python rotation_test.py pinned "$V1_VER"
python rotation_test.py versionless

# Run 7-day soft-delete deletion and live recovery on disposable customs-temp-flag
bash soft-delete-demo.sh
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\security"
.\.venv\Scripts\Activate.ps1
$env:KEY_VAULT_NAME = "kv-coppergate26"
$env:KEY_VAULT_URL = "https://kv-coppergate26.vault.azure.net"

# Capture the disabled v1 version ID silently (never print $V1Ver)
$v1Id = az keyvault secret list-versions --vault-name $env:KEY_VAULT_NAME `
  --name customs-api-token --only-show-errors `
  --query "[?attributes.enabled==``false``].id | [0]" -o tsv
$V1Ver = ($v1Id -split "/")[-1]

python rotation_test.py pinned $V1Ver
python rotation_test.py versionless

# Inspect vault soft-delete metadata and test delete + recover on customs-temp-flag
az keyvault show -n $env:KEY_VAULT_NAME --only-show-errors `
  --query "{vault:name,softDelete:properties.enableSoftDelete,retentionDays:properties.softDeleteRetentionInDays,purgeProtection:properties.enablePurgeProtection}" -o yaml
az keyvault secret set --vault-name $env:KEY_VAULT_NAME --name customs-temp-flag --value "demo-temp-flag-v1" --only-show-errors -o none
az keyvault secret delete --vault-name $env:KEY_VAULT_NAME --name customs-temp-flag --only-show-errors -o none
Start-Sleep -Seconds 6
az keyvault secret show-deleted --vault-name $env:KEY_VAULT_NAME --name customs-temp-flag --only-show-errors `
  --query "{name:name,days:attributes.recoverableDays,level:attributes.recoveryLevel}" -o yaml
az keyvault secret recover --vault-name $env:KEY_VAULT_NAME --name customs-temp-flag --only-show-errors -o none
Start-Sleep -Seconds 6
az keyvault secret show --vault-name $env:KEY_VAULT_NAME --name customs-temp-flag --only-show-errors `
  --query "{name:name,enabled:attributes.enabled,level:attributes.recoveryLevel}" -o yaml
```

**Expected Proof 2 Outputs:**
- `rotation_test.py pinned`: `[pinned] FAIL (SecretDisabled) CG-4821 blocked`
- `rotation_test.py versionless`:
  - `[cache]  stale demo-***-v1 len=19 -> HTTP 401`
  - `[reload] ver8=<v2[:8]> demo-***-v2 len=19`
  - `[retry]  CG-4821 -> HTTP 200 (zero downtime)`
- Soft-delete recovery:
  - `[1/3] vault protection`: `softDelete: true`, `retentionDays: 7`, `purgeProtection: null`
  - `[2/3] deleted (recoverable)`: `days: 7`, `level: Recoverable`, `name: customs-temp-flag`
  - `[3/3] recovered (active)`: `enabled: true`, `name: customs-temp-flag`

---

## Proof 3 (`10-03`): Entra-Only App Configuration, Raw `keyvaultref+json` Pointer (`B18`) & Live `SemanticCache` Toggle

Verify `appcs-coppergate26` keeps local auth disabled, prove the raw Key Vault reference stores only a versionless pointer with zero secret bytes copied, compare `dev` and `prod` layered overrides, and flip `SemanticCache` live with zero redeployment.

### Linux / macOS (Bash)
```bash
cd ~/coppergate/security
source .venv/bin/activate
export AZURE_CORE_ONLY_SHOW_ERRORS=1
export APPCONFIG_ENDPOINT="https://appcs-coppergate26.azconfig.io"

# 1. Confirm Entra-only hardening
az appconfig show -g rg-coppergate -n appcs-coppergate26 \
  --query "{store:name,sku:sku.name,disableLocalAuth:disableLocalAuth,state:provisioningState}" -o yaml

# 2. Prove Belief B18 false: inspect raw Key Vault reference (pointer only, zero secret bytes)
az appconfig kv show -n appcs-coppergate26 --key triage:partner_token --label prod \
  --auth-mode login --query "{key:key,label:label,contentType:contentType,value:value}" -o yaml

# 3. Ensure SemanticCache starts enabled, compare dev vs prod, then toggle live
az appconfig feature enable -n appcs-coppergate26 --feature SemanticCache --label prod --auth-mode login --yes -o none
python appconfig_provider.py dev
python appconfig_provider.py prod

az appconfig feature disable -n appcs-coppergate26 --feature SemanticCache --label prod --auth-mode login --yes -o none
python appconfig_provider.py prod

# Restore SemanticCache=True so Platform v10 stays ready
az appconfig feature enable -n appcs-coppergate26 --feature SemanticCache --label prod --auth-mode login --yes -o none
```

### Windows (PowerShell)
```powershell
Set-Location "$HOME\coppergate\security"
.\.venv\Scripts\Activate.ps1
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
$env:APPCONFIG_ENDPOINT = "https://appcs-coppergate26.azconfig.io"

az appconfig show -g rg-coppergate -n appcs-coppergate26 `
  --query "{store:name,sku:sku.name,disableLocalAuth:disableLocalAuth,state:provisioningState}" -o yaml

az appconfig kv show -n appcs-coppergate26 --key triage:partner_token --label prod `
  --auth-mode login --query "{key:key,label:label,contentType:contentType,value:value}" -o yaml

az appconfig feature enable -n appcs-coppergate26 --feature SemanticCache --label prod --auth-mode login --yes -o none
python appconfig_provider.py dev
python appconfig_provider.py prod

az appconfig feature disable -n appcs-coppergate26 --feature SemanticCache --label prod --auth-mode login --yes -o none
python appconfig_provider.py prod

az appconfig feature enable -n appcs-coppergate26 --feature SemanticCache --label prod --auth-mode login --yes -o none
```

**Expected Proof 3 Outputs:**
- `az appconfig show`: `disableLocalAuth: true`, `sku: Free`, `state: Succeeded`, `store: appcs-coppergate26`.
- `az appconfig kv show`:
  - `contentType: application/vnd.microsoft.appconfig.keyvaultref+json;charset=utf-8`
  - `value: '{"uri":"https://kv-coppergate26.vault.azure.net/secrets/customs-api-token"}'` (zero secret bytes!)
- `appconfig_provider.py dev`: `[dev ] port=RTM  surcharge=0.050` / `[dev ] SemanticCache=False  token=none`
- `appconfig_provider.py prod` (before disable): `[prod] port=RTM  surcharge=0.062` / `[prod] SemanticCache=True  token=demo-***-v2 (len=19)`
- `appconfig_provider.py prod` (after disable): `[prod] port=RTM  surcharge=0.062` / `[prod] SemanticCache=False  token=demo-***-v2 (len=19)`

---

## Resource Continuity vs Pause Cleanup

| Resource | SKU / Hourly Idle Cost | Keep Live? | Soft-Delete / Cleanup Note |
|---|---|---|---|
| `kv-coppergate26` | `Standard` (`$0.00/hr` idle) | **Yes — keep live** for upcoming observability labs | If deleted while pausing, soft-delete reserves the global name `kv-coppergate26` for 7 days unless you run `az keyvault purge -n kv-coppergate26 --location swedencentral` (only possible because study vaults leave purge protection off). |
| `appcs-coppergate26` | `Free` (`$0.00/hr`) | **Yes — keep live** for upcoming observability labs | App Configuration also retains deleted store names briefly in soft-delete if deleted (`az appconfig purge`). |

If you are pausing the course for weeks and want to remove Module 10 resources cleanly:
```bash
# Optional pause cleanup only — skip if continuing directly into observability labs
az appconfig delete -g rg-coppergate -n appcs-coppergate26 --yes
az keyvault delete -g rg-coppergate -n kv-coppergate26
# Only if you want to release the global vault name immediately (works because purge protection is off):
# az keyvault purge -n kv-coppergate26 --location swedencentral
```

---

## Self-Check Walkthroughs (Recall & Exam AI-200 Drills)

### Active Recall (`10-03` — Key Vault Reference Boundary & Dual RBAC)
- **Question:** When you link a secret inside Azure App Configuration, does that store hold a copy of the secret value, or only a pointer? Which two least-privilege RBAC roles does your running Managed Identity need?
- **Answer:** App Configuration stores **only a versionless pointer** (`contentType: application/vnd.microsoft.appconfig.keyvaultref+json;charset=utf-8` with `{"uri":"https://kv-coppergate26.vault.azure.net/secrets/customs-api-token"}`). Zero secret bytes ever leave Key Vault (refuting Belief `B18`). Because the client follows the pointer directly to Key Vault, your Managed Identity requires **both `App Configuration Data Reader`** (on App Configuration) **and `Key Vault Secrets User`** (on Key Vault).

### Drill 1 (`D4.1.1`) — Key Vault RBAC & High-Throughput Secret Caching -> **Option B**
- **Why Option B wins:** Assigning **`Key Vault Secrets User`** enforces least-privilege read-only access for runtime Managed Identities, while a bounded `5`-minute in-memory cache cuts remote calls by 95% (preventing latency spikes and `HTTP 429` throttling past `4,000 GET/10s`), backed by automatic SDK exponential backoff and refresh on `HTTP 401`.
- **Why Option A fails:** Repeats Belief `B17` (per-request vault calls risk `HTTP 429` throttling under Monday's 600-manifest burst) and grants `Key Vault Secrets Officer` write/delete permissions that runtime apps should never hold.
- **Why Option C fails:** Uses legacy Vault Access Policies instead of RBAC and persists unrotated secrets onto local disk indefinitely.

### Drill 2 (`D4.1.1`) — Zero-Downtime Rotation & Vault Deletion Safeguards -> **Option C**
- **Why Option C wins:** Versionless secret lookups paired with two-phase `v1`/`v2` overlap and cache invalidation on `HTTP 401` let apps load `v2` automatically with zero downtime on manifest `CG-4821`, while soft-delete retention plus **purge protection** prevents accidental or malicious permanent destruction in production.
- **Why Option A fails:** Pinning a fixed version ID and disabling `v1` immediately triggers `SecretDisabled` outages that even manual container restarts cannot fix until config changes.
- **Why Option B fails:** Soft-delete is enforced by default on modern Key Vaults, and swapping without an overlap window drops in-flight callers.

### Drill 3 (`D4.1.1` + `D4.1.2`) — Unified Platform v10 Security Architecture -> **Option A**
- **Why Option A wins:** Completes all four layers of the **Zero-Secret Configuration Flow** — Entra-only App Configuration holds `dev`/`prod` `T-302` surcharge labels, the live `SemanticCache` feature flag, and a versionless Key Vault reference; RBAC Key Vault backs the partner token with cached refresh-on-401; and runtime Managed Identity holds dual read roles (`App Configuration Data Reader` + `Key Vault Secrets User`), protecting `$42,000` cold-chain cargo with zero stored passwords.
- **Why Option B fails:** Copies secrets straight into App Configuration (repeating Belief `B18`) and grants over-privileged `App Configuration Data Owner` write rights to runtime code.
- **Why Option C fails:** Uses shared connection strings (violating passwordless compliance) and pins secret versions inside App Configuration (causing `SecretDisabled` outages on rotation).
