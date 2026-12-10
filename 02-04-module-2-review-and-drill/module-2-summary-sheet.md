# Module 2 Quick-Reference Sheet: Container Hosting with Azure App Service (Exam AI-200 D1.1)

A concise architecture and CLI reference covering Coppergate Freight Platform v2 and Exam AI-200 Domain 1.1 (`D1.1.1`, `D1.1.2`, `D1.1.3`).

---

## 1. Coppergate Freight Platform v2 Architecture

```
Private ACR (acrcoppergate26, adminUserEnabled: false)
  ├── triage-api:v2.0    [write: false, delete: false]
  └── tariff-scorer:v1.0 [write: false, delete: false]
          │
          │  Passwordless pull via System-Assigned Managed Identity
          │  + RBAC role: AcrPull (scoped strictly to ACR resource ID)
          ▼
Azure App Service (Linux Plan: asp-coppergate-web, SKU B1, SITECONTAINERS mode)
  ├── Runtime Application Settings (injected as env vars at startup):
  │     WEBSITES_PORT=8000 · PORT=8000 · CUSTOMS_RULE_KEY=<runtime value>
  │     APP_VERSION=v2.0-sidecar · SCORER_URL=http://127.0.0.1:8001/score
  │
  ├── [main]          triage-api:v2.0    (targetPort: 8000, isMain: true)  ◀── Public HTTPS
  │        │
  │        └── Private localhost HTTP call: http://127.0.0.1:8001/score (single-digit ms)
  │        ▼
  └── [tariff-scorer] tariff-scorer:v1.0 (targetPort: 8001, isMain: false) ◀── Private only (404 externally)
```

---

## 2. Core CLI Reference

### Cloud Build, Immutable Tags, and Image Locks (`D1.1.1`, `D1.1.2`)
```bash
# Build a container image directly in Azure Container Registry (no local Docker engine required)
az acr build --registry "$ACR_NAME" --file Dockerfile.main --image triage-api:v2.0 .

# Lock a released tag against accidental overwrite or deletion
az acr repository update --name "$ACR_NAME" --image triage-api:v2.0 \
  --write-enabled false --delete-enabled false

# Verify lock state (write: false, delete: false)
az acr repository show --name "$ACR_NAME" --image triage-api:v2.0 \
  --query "{tag:name, write:changeableAttributes.writeEnabled, delete:changeableAttributes.deleteEnabled}" -o yaml

# Confirm registry admin account stays disabled
az acr show -g "$RG_NAME" -n "$ACR_NAME" \
  --query "{registry:name, adminUserEnabled:adminUserEnabled}" -o yaml
```

### Passwordless App Service Setup & RBAC `AcrPull` (`D1.1.3`)
```bash
# Create Linux App Service Plan and Web App
az appservice plan create -g "$RG_NAME" -n asp-coppergate-web --location swedencentral --is-linux --sku B1
az webapp create -g "$RG_NAME" -p asp-coppergate-web -n "$APP_NAME" \
  --container-image-name "$ACR_NAME.azurecr.io/triage-api:v2.0"

# Attach System-Assigned Managed Identity (capture IDs without printing them)
az webapp identity assign -g "$RG_NAME" -n "$APP_NAME" --query "{identityType:type}" -o yaml
PRINCIPAL_ID=$(az webapp identity show -g "$RG_NAME" -n "$APP_NAME" --query principalId -o tsv)
ACR_ID=$(az acr show -g "$RG_NAME" -n "$ACR_NAME" --query id -o tsv)

# Grant least-privilege AcrPull scoped strictly to the registry
az role assignment create \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$ACR_ID" \
  --query "{role:roleDefinitionName, principalType:principalType}" -o yaml

# Switch single-container App Service to Managed Identity registry pulls + Always On
az webapp config set -g "$RG_NAME" -n "$APP_NAME" \
  --generic-configurations '{"acrUseManagedIdentityCreds": true}' \
  --always-on true
```

### Secret-Free Runtime Settings & Startup Log Diagnosis (`D1.1.3`)
```bash
# Inject runtime configuration (never bake keys into Dockerfile ENV or .env files)
az webapp config appsettings set -g "$RG_NAME" -n "$APP_NAME" \
  --settings WEBSITES_PORT=8000 PORT=8000 CUSTOMS_RULE_KEY="<runtime-value>" APP_VERSION=v2.0-sidecar

# Enable filesystem container logging
az webapp log config -g "$RG_NAME" -n "$APP_NAME" --docker-container-logging filesystem

# Download logs archive containing both app stdout (*default_docker.log) and host startup (*docker.log)
az webapp log download -g "$RG_NAME" -n "$APP_NAME" --log-file /tmp/app-logs.zip
```

### Multi-Container Sidecar Mode (`SITECONTAINERS`, `D1.1.3`)
```bash
# Convert single-container Linux Web App to SITECONTAINERS mode
az webapp sitecontainers convert -g "$RG_NAME" -n "$APP_NAME" --mode sitecontainers --yes

# Configure main public container (port 8000, Managed Identity pull)
az webapp sitecontainers update -g "$RG_NAME" -n "$APP_NAME" \
  --container-name main --image "$ACR_NAME.azurecr.io/triage-api:v2.0" \
  --target-port 8000 --is-main true --system-assigned-identity true

# Attach private localhost sidecar container (port 8001, Managed Identity pull)
az webapp sitecontainers create -g "$RG_NAME" -n "$APP_NAME" \
  --container-name tariff-scorer --image "$ACR_NAME.azurecr.io/tariff-scorer:v1.0" \
  --target-port 8001 --is-main false --system-assigned-identity true

# Inspect registered containers and stream per-container logs
az webapp sitecontainers list -g "$RG_NAME" -n "$APP_NAME" \
  --query "[].{name:name, isMain:isMain, port:targetPort, auth:authType}" -o yaml
az webapp sitecontainers log -g "$RG_NAME" -n "$APP_NAME" --container-name tariff-scorer
```

---

## 3. Startup Log Triage Habit (HTTP 503 on App Service)

| Log Stream | File Pattern in Log Archive | What It Proves | First Fix |
|---|---|---|---|
| **App stdout / stderr** | `*_default_docker.log` | Container process crashed on startup (e.g., `FATAL: missing required env var CUSTOMS_RULE_KEY`) or printed its real listening port (`Uvicorn running on http://0.0.0.0:8000`) | Inject missing runtime application settings or fix startup code |
| **Host startup & warmup** | `*_docker.log` | App Service host failed image pull (`AcrPull` / auth) or timed out waiting for HTTP pings on a mismatched port (`didn't respond to HTTP pings on port: 9000`) | Verify `AcrPull` + `SystemIdentity` or align `WEBSITES_PORT` with the container's listening port |

---

## 4. Exam AI-200 D1.1 Decision Rules & Traps

| Exam Trap | Why It Fails | Correct Azure Pattern |
|---|---|---|
| Pushing every release to `:latest` | Mutable tags silently overwrite working builds and break rollback | Pin immutable version tags (`:v2.0`) and apply an **image lock** (`--write-enabled false --delete-enabled false`) |
| Enabling ACR admin credentials | Creates a shared static password that violates least privilege and compliance | Keep `adminUserEnabled: false`; use **System-Assigned Managed Identity** + registry-scoped **RBAC `AcrPull`** |
| Granting `Owner` or `Contributor` at subscription scope | Massive unnecessary blast radius beyond reading container images | Scope **`AcrPull`** strictly to the single Azure Container Registry resource ID |
| Baking `.env` or `ENV` keys into a private ACR image | Anyone with `AcrPull` can inspect image layers and environment variables in plain text | Keep images 100% secret-free; supply configuration via runtime **application settings** |
| Restarting blindly or scaling up on HTTP `503` | Extra CPU/RAM never fixes missing env vars or a wrong `WEBSITES_PORT` | Enable `--docker-container-logging filesystem` and inspect `default_docker.log` + `docker.log` first |
| Baking heavy AI models into the main API image or calling a remote public web app | Bloats main deploys and couples release cadences, or adds network latency and public exposure | Run the model server as a non-main **sidecar container** (`--is-main false`) in `SITECONTAINERS` mode over `127.0.0.1:8001` |
