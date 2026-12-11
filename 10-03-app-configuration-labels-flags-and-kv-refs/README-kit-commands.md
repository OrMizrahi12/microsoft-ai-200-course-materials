# Lesson 10-03 Kit Commands: Azure App Configuration, Labels, Feature Flags, and Key Vault References

All commands below follow the exact step order shown in Lesson `10-03` for both **Bash** (Linux / macOS / WSL) and **PowerShell** (Windows).

> **Naming & prerequisites note:** This lesson builds on `kv-coppergate26` (`customs-api-token` active at `v2`) and `~/coppergate/security/.venv` from Lessons `10-01` and `10-02`. Azure App Configuration store names are globally unique (5–50 alphanumeric/hyphen characters). If `appcs-coppergate26` is already taken globally, pick a unique name such as `appcs-coppergate-<initials>` and set `APPCONFIG_ENDPOINT="https://<your-store>.azconfig.io"`.

---

## Step 1 — Install `azure-appconfiguration-provider` and provision Entra-only App Configuration

### Bash (Linux / macOS / WSL)
```bash
cd ~/coppergate/security
source .venv/bin/activate
export AZURE_CORE_ONLY_SHOW_ERRORS=1
pip install --disable-pip-version-check azure-appconfiguration-provider

# Provision Free Entra-only store (--disable-local-auth true), assign Data Owner,
# seed unlabeled default + dev/prod labels, enable SemanticCache, and link Key Vault v2
bash feature-flag-demo.sh
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\security"
.\.venv\Scripts\Activate.ps1
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
pip install --disable-pip-version-check azure-appconfiguration-provider

$RG = "rg-coppergate"; $AC = "appcs-coppergate26"; $LOC = "swedencentral"
$SEC = "https://kv-coppergate26.vault.azure.net/secrets/customs-api-token"

az appconfig create -g $RG -n $AC -l $LOC --sku Free --disable-local-auth true -o none
$ME = az ad signed-in-user show --query id -o tsv
$ID = az appconfig show -g $RG -n $AC --query id -o tsv
az role assignment create --role "App Configuration Data Owner" `
  --assignee-object-id $ME --assignee-principal-type User --scope $ID -o none

Start-Sleep -Seconds 25
az appconfig kv set --name $AC --auth-mode login --yes --key triage:port --value RTM -o none
az appconfig kv set --name $AC --auth-mode login --yes --key triage:surcharge_pct --value 0.050 --label dev -o none
az appconfig kv set --name $AC --auth-mode login --yes --key triage:surcharge_pct --value 0.062 --label prod -o none
az appconfig feature set --name $AC --auth-mode login --yes --feature SemanticCache --label prod -o none
az appconfig feature enable --name $AC --auth-mode login --yes --feature SemanticCache --label prod -o none
az appconfig kv set-keyvault --name $AC --auth-mode login --yes --key triage:partner_token --label prod --secret-identifier $SEC -o none
```

---

## Step 2 — Verify store configuration and least-privilege App Configuration RBAC

### Bash
```bash
Q="{store:name,sku:sku.name,disableLocalAuth:disableLocalAuth"
Q+=",endpoint:endpoint,state:provisioningState}"
az appconfig show -g rg-coppergate -n appcs-coppergate26 --query "$Q" -o yaml

# Compare least-privilege runtime reader role (never assign Data Owner to production apps)
az role definition list --name "App Configuration Data Reader" \
  --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
```

### PowerShell
```powershell
$Q = "{store:name,sku:sku.name,disableLocalAuth:disableLocalAuth,endpoint:endpoint,state:provisioningState}"
az appconfig show -g rg-coppergate -n appcs-coppergate26 --query $Q -o yaml

az role definition list --name "App Configuration Data Reader" `
  --query "[0].{role:roleName,actions:permissions[0].dataActions}" -o yaml
```

---

## Step 3 — Inspect the raw Key Vault reference entry inside App Configuration

### Bash
```bash
az appconfig kv show --name appcs-coppergate26 \
  --key triage:partner_token --label prod --auth-mode login \
  --only-show-errors -o yaml \
  --query "{key:key,label:label,contentType:contentType,value:value}"
```

### PowerShell
```powershell
az appconfig kv show --name appcs-coppergate26 `
  --key triage:partner_token --label prod --auth-mode login `
  --only-show-errors -o yaml `
  --query "{key:key,label:label,contentType:contentType,value:value}"
```

Expected output (zero secret bytes copied into App Configuration — only a versionless URI pointer):
```yaml
contentType: application/vnd.microsoft.appconfig.keyvaultref+json;charset=utf-8
key: triage:partner_token
label: prod
value: '{"uri":"https://kv-coppergate26.vault.azure.net/secrets/customs-api-token"}'
```

---

## Step 4 — Load layered labels (`dev` vs `prod`) and resolve the Key Vault reference in Python

### Bash / PowerShell (with `.venv` active)
```bash
# Optional if you chose a custom store name:
# export APPCONFIG_ENDPOINT="https://<your-store>.azconfig.io"   # Bash
# $env:APPCONFIG_ENDPOINT = "https://<your-store>.azconfig.io"   # PowerShell

python appconfig_provider.py dev
python appconfig_provider.py prod
```

Expected output (unlabeled `port=RTM` inherited by both; `surcharge` overridden per label; Key Vault `v2` resolved and masked only in `prod`):
```text
[dev ] port=RTM  surcharge=0.050
[dev ] SemanticCache=False  token=none
[prod] port=RTM  surcharge=0.062
[prod] SemanticCache=True  token=demo-***-v2 (len=19)
```

---

## Step 5 — Toggle the `SemanticCache` feature flag live without redeploying

### Bash
```bash
python appconfig_provider.py prod
az appconfig feature disable --name appcs-coppergate26 \
  --feature SemanticCache --label prod --auth-mode login --yes -o none
python appconfig_provider.py prod
```

### PowerShell
```powershell
python appconfig_provider.py prod
az appconfig feature disable --name appcs-coppergate26 `
  --feature SemanticCache --label prod --auth-mode login --yes -o none
python appconfig_provider.py prod
```

To re-enable `SemanticCache` later:
```bash
az appconfig feature enable --name appcs-coppergate26 \
  --feature SemanticCache --label prod --auth-mode login --yes -o none
```

---

## App Configuration vs Key Vault & Dual RBAC Quick Reference

| Requirement | Service | Least-Privilege Runtime RBAC Role |
|---|---|---|
| Plain settings, URLs, thresholds (`triage:port`, `triage:surcharge_pct`) | **Azure App Configuration** | `App Configuration Data Reader` |
| Environment overrides (`dev`, `prod` layered on unlabeled defaults) | **Azure App Configuration** (`configuration label`) | `App Configuration Data Reader` |
| Live runtime toggles (`SemanticCache` ON/OFF without redeploy) | **Azure App Configuration** (`feature flag`) | `App Configuration Data Reader` |
| Sensitive API tokens, keys, certificates, rotation, soft-delete | **Azure Key Vault** | `Key Vault Secrets User` |
| Unified config + secret loading via `AzureAppConfigurationKeyVaultOptions` | **App Configuration pointer -> Key Vault secret** | **BOTH** `App Configuration Data Reader` **AND** `Key Vault Secrets User` |

---

## Cost & Cleanup Note
Both `appcs-coppergate26` (`Free` tier) and `kv-coppergate26` (`Standard` tier idle) cost **`$0.00/hr`**. Keep them live as you continue into Module 11, or remove `appcs-coppergate26` at any time with:

```bash
az appconfig delete -g rg-coppergate -n appcs-coppergate26 --yes -o none
```
