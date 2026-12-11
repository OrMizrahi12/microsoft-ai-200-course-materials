# Lesson 11-05 Kit Commands & Study Guide (Bash & PowerShell)

Use this guide to inventory every remaining Coppergate Freight resource in `rg-coppergate`, permanently purge `kv-coppergate26`, delete the resource group cleanly to `$0.00/hr` ongoing spend, and finish your Exam AI-200 preparation.

---

## Step 1 — Inventory Remaining Resources in `rg-coppergate` (Safe Read-Only Check)

Always audit what is still live before running any destructive cleanup command.

### Linux / macOS (Bash)
```bash
cd ~/coppergate/finale
bash cleanup-coppergate.sh list
```

### Windows (PowerShell)
```powershell
$RG = "rg-coppergate"
az resource list -g $RG --query "sort_by([],&name)[].[name,type]" -o tsv --only-show-errors |
  ForEach-Object {
    $parts = $_ -split "`t"
    $name = if ($parts[0] -match '^[0-9a-fA-F-]{36}$') { "coppergate-workbook" } else { $parts[0] }
    "{0,-26} {1}" -f $name.Substring(0, [Math]::Min(26, $name.Length)), ($parts[1] -replace '^Microsoft\.','')
  }
$count = az resource list -g $RG --query "length([])" -o tsv --only-show-errors
Write-Output "live_resources: $count  (group=$RG)"
```

Expected remaining resources right after Lesson `11-04` (paid hourly clusters from Modules 2, 3, 4, 6, and 7 were already deleted at module boundaries):
- `acrcoppergate26` (Container Registry)
- `cosmos-coppergate26` (Serverless Cosmos DB)
- `sb-coppergate26` (Service Bus Standard) and `egt-coppergate26` (Event Grid topic)
- `func-coppergate26`, Flex Consumption plan, `stcoppergatefn26`, and `wps-coppergate26`
- `kv-coppergate26` (Key Vault Standard, 7-day soft-delete, purge protection OFF) and `appcs-coppergate26` (App Configuration Free)
- `law-coppergate26`, `appi-coppergate26`, `coppergate-workbook`, `ag-coppergate-oncall`, `alert-coppergate-p95-sla`

---

## Step 2 — Delete & Purge Key Vault, Delete `rg-coppergate`, and Verify `$0.00/hr`

> **Why delete + purge Key Vault BEFORE `az group delete`?**
> Azure Key Vault enforces soft-delete (7–90 days). Deleting `rg-coppergate` alone leaves `kv-coppergate26` soft-deleted and locks its globally unique name for 7 days. Because we kept purge protection OFF for our study lab, `az keyvault delete` followed by `az keyvault purge` releases the name immediately.
>
> **What about App Configuration?**
> `appcs-coppergate26` uses the **Free** tier, which deletes permanently with `rg-coppergate` (no soft-delete). If you created a **Standard** or **Developer** App Configuration store, also run:
> `az appconfig purge -n <store-name> -l swedencentral --yes`

### Linux / macOS (Bash)
```bash
cd ~/coppergate/finale
bash cleanup-coppergate.sh destroy
```

### Windows (PowerShell)
```powershell
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "1"
$RG = "rg-coppergate"
$KV = "kv-coppergate26"
$AC = "appcs-coppergate26"
$LOC = "swedencentral"

az keyvault delete -g $RG -n $KV
az keyvault purge -n $KV -l $LOC
az group delete -n $RG --yes

$E  = az group exists -n $RG -o tsv
$DK = az keyvault list-deleted --resource-type vault --query "length([?name=='$KV'])" -o tsv
$DA = az appconfig list-deleted --query "length([?name=='$AC'])" -o tsv
Write-Output "rg_exists: $E"
Write-Output "deleted_kv: $DK"
Write-Output "deleted_appconfig: $DA"
Write-Output "monthly_ongoing_spend: `$0.00/hr"
```

### Expected Verification Output
```text
rg_exists: false
deleted_kv: 0
deleted_appconfig: 0
monthly_ongoing_spend: $0.00/hr
```

*(Note: Log Analytics workspace `law-coppergate26` enters Azure's built-in 14-day soft-delete state at `$0.00/hr` and does not block resource group deletion.)*

---

## Final Solo Task & Exam AI-200 Preparation Checkpoint

Run `cleanup-coppergate.sh list`, then `cleanup-coppergate.sh destroy` on your own Azure subscription until your terminal confirms `rg_exists: false`, `deleted_kv: 0`, `deleted_appconfig: 0`, and `monthly_ongoing_spend: $0.00/hr`. Then review `full-course-reference-sheet.md` and `exam-day-checklist.md` in this kit, and sit both **Extra** 50-question timed Practice Exam Simulations (`12-01` and `12-02`) to verify >= 80% accuracy across all four Exam AI-200 domains before exam day.
