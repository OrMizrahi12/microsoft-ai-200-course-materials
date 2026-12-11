# Lesson 10-03: Centralize Settings, Labels, Feature Flags, and Key Vault References in App Configuration

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/security` against Azure App Configuration store `appcs-coppergate26` and Key Vault `kv-coppergate26` in resource group `rg-coppergate` (`swedencentral`).

> **Continuity & security note:** This lab continues from Lessons `10-01` and `10-02` using your RBAC-authorized Key Vault (`kv-coppergate26`, `customs-api-token` active at `v2`) and Python virtual environment `~/coppergate/security/.venv`. Azure App Configuration store names are globally unique (5–50 alphanumeric or hyphen characters): if `appcs-coppergate26` is already taken globally, pick a unique name such as `appcs-coppergate-<initials>` and set `APPCONFIG_ENDPOINT="https://<your-store>.azconfig.io"`. Never print raw secret values or access keys in terminal logs.

## Files Included

- `feature-flag-demo.sh` — Provisions a Free Entra-only Azure App Configuration store (`--disable-local-auth true`), assigns `App Configuration Data Owner` for setup with an RBAC propagation retry loop, seeds unlabeled `triage:port=RTM` plus `dev` (`0.050`) and `prod` (`0.062`) `triage:surcharge_pct` labels, creates and enables the `SemanticCache` feature flag on `prod`, and links a versionless Key Vault reference (`triage:partner_token`) to `kv-coppergate26`.
- `appconfig_provider.py` — Passwordless Python client using `DefaultAzureCredential` and `azure.appconfiguration.provider.load()` that stacks unlabeled defaults underneath `dev` or `prod` labels, transparently resolves the versionless Key Vault reference via `AzureAppConfigurationKeyVaultOptions`, masks the resolved secret (`demo-***-v2 (len=19)`), and reads the `SemanticCache` feature flag.
- `README-kit-commands.md` — Complete Bash (Linux / macOS / WSL) and PowerShell (Windows) step-by-step command reference plus an Exam AI-200 App Configuration vs Key Vault and dual least-privilege RBAC quick reference table.

## Prerequisites

- Lessons `10-01` and `10-02` completed:
  - RBAC-enabled Key Vault `kv-coppergate26` in `rg-coppergate` (`swedencentral`) with `customs-api-token` active at `v2` (`"demo-tariff-rule-v2"`)
  - Signed-in user holds `Key Vault Secrets User` (or `Key Vault Secrets Officer`) on `kv-coppergate26`
  - Python virtual environment `~/coppergate/security/.venv` with `azure-keyvault-secrets` and `azure-identity` installed
- Copy `feature-flag-demo.sh` and `appconfig_provider.py` into `~/coppergate/security/`.

## Quick Start (Steps 1–5)

1. **Install `azure-appconfiguration-provider` and provision the Entra-only store:**
   ```bash
   cd ~/coppergate/security && source .venv/bin/activate
   pip install --disable-pip-version-check azure-appconfiguration-provider
   bash feature-flag-demo.sh
   ```
2. **Verify `disableLocalAuth: true` and least-privilege `App Configuration Data Reader`:**
   ```bash
   Q="{store:name,sku:sku.name,disableLocalAuth:disableLocalAuth,endpoint:endpoint,state:provisioningState}"
   az appconfig show -g rg-coppergate -n appcs-coppergate26 --query "$Q" -o yaml
   az role definition list --name "App Configuration Data Reader" \
     --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
   ```
3. **Inspect the raw Key Vault reference entry inside App Configuration (zero secret bytes copied):**
   ```bash
   az appconfig kv show --name appcs-coppergate26 \
     --key triage:partner_token --label prod --auth-mode login \
     --only-show-errors -o yaml \
     --query "{key:key,label:label,contentType:contentType,value:value}"
   ```
4. **Load layered `dev` and `prod` labels and resolve the masked Key Vault secret in Python:**
   ```bash
   python appconfig_provider.py dev
   python appconfig_provider.py prod
   ```
5. **Toggle `SemanticCache` live without redeploying:**
   ```bash
   python appconfig_provider.py prod
   az appconfig feature disable --name appcs-coppergate26 \
     --feature SemanticCache --label prod --auth-mode login --yes -o none
   python appconfig_provider.py prod
   ```

See `README-kit-commands.md` for Windows PowerShell equivalents, expected outputs, the Exam AI-200 App Configuration vs Key Vault decision table, and cleanup commands.

## Cost & Continuity

Both `appcs-coppergate26` (`Free` tier) and `kv-coppergate26` (`Standard` tier idle) run at **`$0.00/hr`**. Keep them live for the observability and monitoring labs, or delete the store anytime with `az appconfig delete -g rg-coppergate -n appcs-coppergate26 --yes -o none`.
