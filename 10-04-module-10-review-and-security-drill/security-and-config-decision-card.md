# Security and Configuration Decision Card (Exam AI-200 Domain 4.1)

Consolidated architecture reference card for **Coppergate Freight Platform v10** (**Zero-Secret Configuration Flow**) and **Exam AI-200 Domain 4.1** objectives **`D4.1.1`** (Azure Key Vault RBAC, secret caching, zero-downtime secret rotation, soft-delete and purge protection) and **`D4.1.2`** (Azure App Configuration non-secret settings, layered environment labels, feature flags, and Key Vault references).

---

## 1. Coppergate Freight Platform v10 — Zero-Secret Configuration Flow

```text
+-----------------------------------------------------------------------------+
|            Coppergate Freight Platform v10 — Zero-Secret Flow               |
+-----------------------------------------------------------------------------+
                                      |
                           [1. Managed Identity]
                    DefaultAzureCredential() (passwordless)
                     - Local dev: Azure CLI login (az login)
                     - Azure prod: System/User-Assigned Managed Identity
                                      |
          +---------------------------+---------------------------+
          | Role 1: App Configuration Data Reader                 | Role 2: Key Vault Secrets User
          v                                                       v
[2. Azure App Configuration]                            [3. Azure Key Vault]
appcs-coppergate26 (Free, $0.00/hr)                     kv-coppergate26 (Standard, $0.00/hr idle)
--disable-local-auth true (no conn strings)             --enable-rbac-authorization true
- Unlabeled default: triage:port = RTM                  - Secret: customs-api-token (v1 -> v2)
- Layered labels:                                       - Versionless lookup (always latest enabled)
    dev  -> triage:surcharge_pct = 0.050                - 7-day soft-delete (7-90d default)
    prod -> triage:surcharge_pct = 0.062 (T-302)        - Prod: --enable-purge-protection true
- Feature flag: SemanticCache (True <-> False live)     - Lab:  purge protection omitted
- Key Vault reference (prod):                                     |
    triage:partner_token                                          | Resolve pointer once
    contentType: keyvaultref+json                                 v
    value: {"uri":"https://kv-coppergate26.../customs-api-token"} [4. In-Memory Cache]
    (ZERO secret bytes stored in App Configuration!)              CachedSecret(ttl_sec=300)
                                                                  - 1 vault call vs 20 uncached
                                                                  - Microsecond repeat hits
                                                                  - Built-in SDK RetryPolicy (HTTP 429)
                                                                  - invalidate() + reload on HTTP 401
                                                                  - Masked logs + 8-char version prefix
```

---

## 2. Key Vault vs App Configuration vs Host-Local Config Matrix

| Capability / Requirement | Azure Key Vault (`D4.1.1`) | Azure App Configuration (`D4.1.2`) | App Service App Settings / AKS ConfigMap |
|---|---|---|---|
| **Primary purpose** | Hardened storage, versioning, auditing, and rotation for **secrets, keys, and certificates** | Centralized **non-secret** settings, environment labels, live feature flags, and Key Vault pointers | Single-host runtime environment variables or pod config files |
| **Stores secret values?** | **Yes** (HSM/software backed, versioned, soft-deleted, audited) | **No** — never copy secret values here; store only a **Key Vault reference** (`keyvaultref+json`) | Avoid plain secrets (Kubernetes `Secret` is only base64-encoded, not encrypted by default) |
| **Environment layering** | Separate vaults per environment (`kv-dev`, `kv-prod`) | **Native labels** (`\0` unlabeled default overridden by `dev`, `prod`, etc.) in one store | Separate per-app settings or per-namespace YAML manifests |
| **Live feature flags** | No | **Yes** (`SemanticCache` toggled live with zero code rebuild or redeploy) | Requires restart or rollout unless wired to an external store |
| **Auth hardening flag** | `--enable-rbac-authorization true` (recommended over legacy Vault Access Policies) | `--disable-local-auth true` (disables access keys & connection strings; Entra ID only) | Managed Identity + RBAC (`DefaultAzureCredential`) |
| **Cost tier used in labs** | `Standard` (`$0.00/hr` idle; per-10k transaction metering) | `Free` (`$0.00/hr`, 1,000 requests/day) or `Standard` for production SLAs & snapshots | Included with host compute |
| **Exam AI-200 trigger cue** | *"Store API tokens, rotate credentials without downtime, protect against accidental deletion"* | *"Share settings across services, override by dev/prod label, toggle features live without redeploying"* | *"Simple single-app or single-cluster non-secret wiring with no shared feature flags"* |

---

## 3. RBAC Role Pairings — Setup / Operations vs Runtime Apps

Never assign setup/management roles (`Officer` or `Owner`) to running application Managed Identities, and never fall back to legacy Vault Access Policies or App Configuration connection strings.

| Service | Setup / Rotation / CI-CD Role | Runtime Application Managed Identity Role (Least Privilege) | Exact Runtime Data Actions Permitted |
|---|---|---|---|
| **Azure Key Vault** | `Key Vault Secrets Officer` | **`Key Vault Secrets User`** | `getSecret/action`, `readMetadata/action` ONLY (cannot create, overwrite, disable, or delete secrets) |
| **Azure App Configuration** | `App Configuration Data Owner` | **`App Configuration Data Reader`** | `Microsoft.AppConfiguration/configurationStores/*/read` ONLY (cannot mutate keys, labels, or feature flags) |
| **App Configuration + Key Vault Reference (Dual-RBAC Rule)** | `App Configuration Data Owner` + `Key Vault Secrets Officer` | **`App Configuration Data Reader` AND `Key Vault Secrets User`** | App Configuration reads the `keyvaultref+json` pointer; `AzureAppConfigurationKeyVaultOptions(credential=cred)` then authenticates directly to Key Vault to fetch the secret value |

> **Exam Trap:** Granting `Key Vault Reader` only allows reading Azure Resource Manager **vault metadata** (not secret values). Granting `App Configuration Data Reader` alone causes `Forbidden` when resolving a Key Vault reference because App Configuration never proxies or copies the secret bytes.

---

## 4. Secret Caching & `4,000 GET / 10s` Throttling Guardrails (`10-01`)

Azure Key Vault enforces a per-vault data-plane throttling limit of **`4,000` GET transactions per `10` seconds** per vault (and `2,000` per `10` seconds across other operations), returning **`HTTP 429 Too Many Requests`** when exceeded.

### Three-Part Production Defense
1. **Bounded In-Memory TTL Cache (`5`–`15` minutes):**
   - Use `time.monotonic()` (immune to wall-clock adjustments) so normal requests serve from RAM in microseconds (`1` vault call vs `20` uncached calls = **95% fewer vault transactions**).
   - **Never** cache indefinitely in memory (breaks rotation) and **never** write secrets to local disk files or container layers.
2. **Built-In SDK Exponential Backoff (`RetryPolicy`):**
   - `SecretClient(url, DefaultAzureCredential())` automatically retries transient `HTTP 429` responses with exponential backoff honoring `Retry-After`.
3. **Explicit Cache Invalidation (`invalidate()` / Refresh-on-401):**
   - On an upstream `HTTP 401 Unauthorized` response, call `invalidate(name)` and perform one versionless Key Vault lookup to pick up a newly rotated credential before retrying the request once.
4. **Safe Logging Hygiene:**
   - Never print raw `secret.value` or full 32-hex version IDs to logs; log only masked previews (`demo-***-v2 (len=19)`) and an 8-character version prefix (`s.properties.version[:8]`).

---

## 5. Zero-Downtime Secret Rotation & Soft-Delete / Purge Protection Checklist (`10-02`)

### Three-Phase Zero-Downtime Overlap Pattern
1. **Phase 1 — Add `v2` while `v1` stays enabled:**
   - Run `az keyvault secret set --vault-name kv-coppergate26 --name customs-api-token --value "<new-value>"`.
   - Both `v1` and `v2` are `enabled: true`, so in-flight requests using cached `v1` keep succeeding.
2. **Phase 2 — Transition callers via versionless lookups:**
   - Always call `kv.get_secret("customs-api-token")` with **no `version=` argument** and configure App Configuration Key Vault references with **versionless URIs** (`https://kv-coppergate26.vault.azure.net/secrets/customs-api-token`).
   - As TTL expires or an upstream `HTTP 401` triggers `invalidate()`, callers automatically pull `v2` with zero redeployment and zero downtime.
3. **Phase 3 — Retire `v1` cleanly:**
   - Once telemetry confirms all services have switched to `v2`, disable `v1` (`az keyvault secret set-attributes ... --enabled false`).
   - **Diagnosis cue:** If an app suddenly throws `HttpResponseError` with inner error **`SecretDisabled`** right after rotation, check for a **pinned secret version ID** in app settings or code — restarting the container will not fix a pinned disabled version.

### Soft-Delete vs Purge Protection Rules

| Protection Feature | Behavior | Study / Lab Vaults | Production Vaults |
|---|---|---|---|
| **Soft-Delete** | Enabled by default on all new Key Vaults (`7`–`90` days retention, default `90`d; lab uses `--retention-days 7`). Deleted vaults and secrets enter `Recoverable` state (`az keyvault secret recover`). | **Enabled (7 days)** — proves live secret recovery without permanent loss | **Enabled (90 days recommended)** |
| **Purge Protection** (`--enable-purge-protection true`) | **Irreversible** once enabled. Blocks even subscription owners and admins from permanently purging deleted vaults or secrets until retention expires. | **Omitted (off)** so cleanup can purge vaults and reuse global names cleanly | **Enabled (mandatory)** to prevent malicious or accidental early permanent destruction |

---

## 6. App Configuration Layered Labels & Live Feature Flags (`10-03`)

- **Ordered `selects` layering in `azure.appconfiguration.provider.load()`:**
  1. First selector: `SettingSelector(key_filter="triage:*")` loads unlabeled (`\0`) shared defaults (e.g., `triage:port=RTM`).
  2. Second selector: `SettingSelector(key_filter="triage:*", label_filter=env)` overrides only environment-specific keys (`dev` `0.050` vs `prod` `0.062` for tariff `T-302`).
  3. `trim_prefixes=["triage:"]` strips key prefixes so Python code reads `cfg["port"]` and `cfg["surcharge_pct"]`.
- **Transparent Key Vault Resolution:**
  - Pass `key_vault_options=AzureAppConfigurationKeyVaultOptions(credential=cred)` so the provider automatically detects `contentType: application/vnd.microsoft.appconfig.keyvaultref+json;charset=utf-8` and fetches the latest enabled secret from Key Vault.
- **Live Feature Flags & Dynamic Refresh:**
  - Enable `feature_flag_enabled=True` with `feature_flag_selectors=[SettingSelector(key_filter="*", label_filter=env)]` to read `SemanticCache`.
  - Flip flags live via `az appconfig feature disable` / `enable` with **zero container rebuild or redeploy**.
  - For long-running APIs that stay up for hours, pair `refresh_on=[WatchKey("triage:sentinel", label=env)]` and `feature_flag_refresh_enabled=True` with `cfg.refresh()` to pull changes automatically after the refresh interval.

---

## 7. Exam AI-200 Beliefs Refuted (`B17` & `B18`) and High-Frequency Traps

| ID | Developer Misconception | What Actually Happens | Correct Exam AI-200 Design |
|---|---|---|---|
| **B17** (`10-01`) | *"Reading a secret straight from Key Vault on every incoming HTTP request is safer than caching it."* | Every request pays hundreds of milliseconds of remote HTTPS latency and burns 20x+ transactions, risking **`HTTP 429`** past `4,000 GET/10s`. | Cache secrets in RAM with a bounded TTL (`5`–`15` min), rely on SDK exponential backoff, and clear/reload on `HTTP 401`. |
| **B18** (`10-03`) | *"Azure App Configuration replaces Key Vault so every setting and secret belongs in one service."* | App Configuration is not a secret vault and lacks secret rotation/HSM guarantees; copying secrets there violates compliance. | Keep secrets exclusively in Key Vault and store only a **versionless Key Vault reference** (`keyvaultref+json`) in App Configuration with **dual least-privilege RBAC**. |

### Five Quick Exam AI-200 Elimination Rules
1. **See "Key Vault Access Policy" or "App Configuration connection string"?** Eliminate whenever RBAC / Managed Identity (`--enable-rbac-authorization true` / `--disable-local-auth true`) is available.
2. **See `Key Vault Secrets Officer` or `App Configuration Data Owner` assigned to a runtime web app or Function?** Eliminate — runtime apps take **`Key Vault Secrets User`** and **`App Configuration Data Reader`**.
3. **See `SecretDisabled` right after a secret rotation?** Look for a **pinned version ID** in app settings or a versioned Key Vault reference URI — fix by switching to a **versionless URI** + refresh-on-401.
4. **See "prevent malicious early purge of secrets in production"?** Require **soft-delete + purge protection** (`--enable-purge-protection true`).
5. **See a Key Vault reference returning `403 Forbidden` even though App Configuration settings load fine?** The Managed Identity holds `App Configuration Data Reader` but is missing **`Key Vault Secrets User`** on the target Key Vault.
