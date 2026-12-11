# Zero-Downtime Secret Rotation & Soft-Delete Checklist (AI-200 · Module 10)

Use this checklist whenever you design or review Azure Key Vault secret rotation and recovery on production backends or Exam AI-200 scenarios.

## 1. Versionless URI vs Pinned Version URI

| Choice | Secret Reference / SDK Call | What Happens on Rotation | When to Use |
|---|---|---|---|
| **Versionless (Recommended)** | `https://<vault>.vault.azure.net/secrets/<name>` or `client.get_secret("<name>")` | Always returns the latest enabled version automatically with zero redeployment | Production services, Managed Identity apps, App Service / Container Apps / App Configuration Key Vault references |
| **Pinned Version (Avoid in live apps)** | `https://<vault>.vault.azure.net/secrets/<name>/<version-id>` or `client.get_secret("<name>", version="<id>")` | Fails with HTTP `403` `SecretDisabled` once the old version is disabled | Only for explicit forensic audits or tightly coordinated immutable rollbacks |

## 2. Three-Phase Zero-Downtime Rotation Rule

1. **Create `v2` while `v1` stays enabled (dual-version overlap):**
   - Run `az keyvault secret set --vault-name <vault> --name <secret> --value "<new-value>" --only-show-errors -o none`.
   - Confirm the upstream dependency accepts both `v1` and `v2` during the transition window.
2. **Let running apps reload `v2` smoothly:**
   - Bounded in-memory caches (`TTL`, e.g., 5–30 minutes) pick up `v2` naturally on expiry.
   - Add **refresh-on-401** (single guarded cache invalidation + `client.get_secret("<name>")` retry) so an early cutover recovers on the very first rejected call with zero dropped requests.
3. **Disable `v1` only after traffic moves to `v2`:**
   - Run `az keyvault secret set-attributes --vault-name <vault> --name <secret> --version "<v1-id>" --enabled false --only-show-errors -o none`.
   - Keep `v1` disabled (rather than deleting the whole secret, which deletes *all* versions!) so you can re-enable `v1` instantaneously if a rollback is ever required.

## 3. Soft-Delete Protection vs Purge Protection

| Protection | Default State | Retention Window | Reversible? | Guidance |
|---|---|---|---|---|
| **Soft-delete protection** | **Enabled automatically** on every Azure Key Vault | `7` to `90` days (configurable at creation; default `90` days) | Cannot be turned off | Keeps deleted vaults and secrets recoverable via `az keyvault secret recover` or `az keyvault recover`. Deleting a secret removes all versions into the deleted state; you cannot reuse the same name until it is recovered or purged. |
| **Purge protection** | **Off by default** | Enforces the full soft-delete retention window | **Irreversible** once enabled (`--enable-purge-protection true`) | **Enable on production vaults** so not even a privileged administrator can permanently purge a vault or secret before retention expires. **Leave OFF on temporary dev/study vaults** so cleanup can run `az keyvault purge` immediately without waiting 7–90 days to reuse a vault name. |

## 4. Quick Diagnostic Ladder for Sudden Key Vault `403` Errors

1. **Read the inner error code first (`HttpResponseError`):**
   - `SecretDisabled` -> the app is calling a **pinned version URI** whose version was disabled (`set-attributes --enabled false`). Switch to a versionless lookup (`get_secret(name)`).
   - `Forbidden` (without `SecretDisabled`, or `Caller is not authorized`) -> missing Key Vault RBAC role (`Key Vault Secrets User` for reads, `Key Vault Secrets Officer` for writes/rotation/recovery) or firewall/private-endpoint block.
2. **Inspect active versions without printing secret values:**
   - `az keyvault secret list-versions --vault-name <vault> --name <secret> --query "[].{enabled:attributes.enabled,updated:attributes.updated}" -o yaml`
3. **Check soft-deleted secrets if `404 SecretNotFound` appears:**
   - `az keyvault secret list-deleted --vault-name <vault> --query "[].{name:name,days:attributes.recoverableDays,level:attributes.recoveryLevel}" -o yaml`
   - Recover with `az keyvault secret recover --vault-name <vault> --name <secret> --only-show-errors -o none`.
