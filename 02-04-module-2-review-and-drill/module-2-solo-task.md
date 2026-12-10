# Module 2 Solo Task: Deploy a Locked, Secret-Free API and Local Sidecar Pair

In your own `~/coppergate/triage-api` project (using your `rg-coppergate` resource group and private `$ACR_NAME`), build a clean secret-free `triage-api:v2.1` main image and a companion `tariff-scorer:v1.1` sidecar image with `MODEL_VERSION="tariff-risk-v1.1"`, apply an image lock (`--write-enabled false --delete-enabled false`) to both tags in Azure Container Registry, deploy the two-container pair in `SITECONTAINERS` mode onto your own Linux `B1` Azure App Service instance using a system-assigned Managed Identity granted registry-scoped `AcrPull` (with `adminUserEnabled: false`) and runtime application settings (`WEBSITES_PORT=8000`, `CUSTOMS_RULE_KEY`, `SCORER_URL=http://127.0.0.1:8001/score`), and verify live HTTPS `/triage` on manifest `CG-4821` alongside public `/score` isolation; you are done when your terminal shows live `/triage` JSON containing `"model_version": "tariff-risk-v1.1"` and single-digit `"sidecar_ms"`, `public_score_status: 404`, and `write: false` on both locked tags (`triage-api:v2.1` and `tariff-scorer:v1.1`).

---

## Verification Checklist (Expected End Screen)

Run these five checks once your deployment finishes:

```bash
# 1. Confirm both released tags are write-locked in private ACR
az acr repository show --name "$ACR_NAME" --image triage-api:v2.1 \
  --query "{tag:name, write:changeableAttributes.writeEnabled, delete:changeableAttributes.deleteEnabled}" -o yaml

az acr repository show --name "$ACR_NAME" --image tariff-scorer:v1.1 \
  --query "{tag:name, write:changeableAttributes.writeEnabled, delete:changeableAttributes.deleteEnabled}" -o yaml

# 2. Confirm ACR admin stays off and both containers use SystemIdentity
az acr show -g "$RG_NAME" -n "$ACR_NAME" \
  --query "{registry:name, adminUserEnabled:adminUserEnabled}" -o yaml

az webapp sitecontainers list -g "$RG_NAME" -n "$APP_NAME" \
  --query "[].{name:name, isMain:isMain, port:targetPort, auth:authType}" -o yaml

# 3. Confirm port 8001 stays private (404) and live /triage returns sidecar_ms
APP_HOST=$(az webapp show -g "$RG_NAME" -n "$APP_NAME" --query defaultHostName -o tsv)

curl -sS -o /dev/null -w "public_score_status: %{http_code}\n" "https://$APP_HOST/score"

curl -fsS "https://$APP_HOST/triage" \
  -H "content-type:application/json" \
  -d '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}' \
  | python3 -m json.tool
```

**Expected end screen indicators:**
- `triage-api:v2.1` -> `write: false`, `delete: false`
- `tariff-scorer:v1.1` -> `write: false`, `delete: false`
- `adminUserEnabled: false` and both `main` (`isMain: true`, `port: 8000`) and `tariff-scorer` (`isMain: false`, `port: 8001`) showing `auth: SystemIdentity`
- `public_score_status: 404`
- Live `/triage` JSON returning `"manifest_id": "CG-4821"`, `"lane": "priority"`, `"model_version": "tariff-risk-v1.1"`, and single-digit `"sidecar_ms"`

---

## Self-Check Answers (Confirm Your Reasoning)

1. **Why must `adminUserEnabled` stay `false` on `$ACR_NAME`?**
   Enabling the admin account creates a shared static username and password that fails least-privilege compliance; attaching a system-assigned Managed Identity with registry-scoped `AcrPull` lets App Service pull both container images with zero stored passwords.
2. **Why does `https://$APP_HOST/score` return `404` even though `tariff-scorer` is listening on port `8001`?**
   In App Service `SITECONTAINERS` mode, only the container marked `--is-main true` (`main` on port `8000`) receives external HTTPS requests. Companion sidecar containers (`--is-main false`) stay strictly private inside the instance and are reachable only over localhost (`127.0.0.1:8001`).
3. **If `/health` returns `503` right after your deploy, what is your very first diagnostic move?**
   Enable `--docker-container-logging filesystem`, download the logs archive, and inspect `*_default_docker.log` (app stdout/stderr for missing runtime variables like `CUSTOMS_RULE_KEY`) beside `*_docker.log` (host startup pings for `WEBSITES_PORT` mismatches or `AcrPull` permission errors) before restarting or changing tiers.

---

## Cost-Control Teardown Reminder (Do This Right After Verifying)

Your Linux `B1` App Service Plan bills hourly while provisioned. As soon as your solo task passes all five checks above, delete the App Service web app and App Service Plan while **keeping** `rg-coppergate` and your private Azure Container Registry (`$ACR_NAME`) intact so your locked container images remain ready:

```bash
az webapp delete -g "$RG_NAME" -n "$APP_NAME"
az appservice plan delete -g "$RG_NAME" -n asp-coppergate-web --yes
```
