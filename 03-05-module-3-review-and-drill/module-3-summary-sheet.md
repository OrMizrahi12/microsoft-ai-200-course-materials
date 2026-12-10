# Module 3 Quick-Reference Sheet: Serverless Containers with Azure Container Apps (Exam AI-200 D1.2)

A concise architecture and CLI reference covering Coppergate Freight Platform v3 and Exam AI-200 Domain 1.2 (`D1.2.1`, `D1.2.2`, `D1.2.4`).

---

## 1. Coppergate Freight Platform v3 Architecture

```
Private ACR (acrcoppergate26, adminUserEnabled: false)
  ├── triage-api:v1.0 / v1.1       (canary revisions)
  ├── triage-api:v1.2-slow         (15s warm-up + /readyz & /healthz)
  └── triage-api:v1.3-worker       (I/O-waiting worker for KEDA bursts)
          │
          │  Pre-authorized User-Assigned Managed Identity (id-coppergate-aca)
          │  + RBAC role: AcrPull (scoped strictly to ACR resource ID)
          ▼
Container Apps Environment: cae-coppergate (region: eastus2, shared network & logs)
  └── Container App: ca-triage-api (external HTTPS ingress, targetPort: 8000)
        ├── Revision Mode: multiple  (e.g., --v10 at 80% / --v11 at 20% -> promote 100%)
        ├── Health Probes:
        │     Startup   -> HTTP GET /readyz:8000 (initialDelay 3s, period 5s, threshold 10)
        │     Readiness -> HTTP GET /readyz:8000 (gates live HTTPS traffic until warm)
        │     Liveness  -> HTTP GET /healthz:8000 (restarts only genuinely frozen processes)
        ├── Diagnostics:
        │     --type system  (platform probe failures, scaling, and revision events; JSON only)
        │     --type console --revision <rev> --format text  (Python app stdout/stderr)
        └── KEDA Scaling:
              http-burst rule -> concurrentRequests: 5 · minReplicas: 0 · maxReplicas: 6
              (deactivate older minReplicas: 1 revisions so idle cost drops to $0.00)

Standalone Dynamic Session Pool: sp-coppergate-py (region: swedencentral)
  ├── Container Type: PythonLTS · Hyper-V micro-container per session
  ├── Network Status: EgressDisabled · Max Sessions: 5 · Cooldown: 300s
  ├── RBAC Role:      Azure ContainerApps Session Executor (scoped to pool ID)
  └── REST Data Plane (api-version=2025-10-02-preview, token scope dynamicsessions.io/.default):
        POST /files (/mnt/data) -> POST /executions (Inline, Synchronous) -> GET /files -> DELETE /session (204)
```

---

## 2. Core CLI Reference

### Pre-Authorized Identity, Environment, Ingress, and Canary Revisions (`D1.2.1`)
```bash
# 1. Create User-Assigned Managed Identity and grant registry-scoped AcrPull BEFORE app creation
az identity create -g "$RG_NAME" -n id-coppergate-aca -l eastus2 -o none
ID_RES=$(az identity show -g "$RG_NAME" -n id-coppergate-aca --query id -o tsv)
ID_PID=$(az identity show -g "$RG_NAME" -n id-coppergate-aca --query principalId -o tsv)
ACR_ID=$(az acr show -g "$RG_NAME" -n "$ACR_NAME" --query id -o tsv)

az role assignment create \
  --assignee-object-id "$ID_PID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$ACR_ID" -o none

# 2. Create the shared Container Apps environment and deploy v1.0 with external HTTPS ingress
az containerapp env create -g "$RG_NAME" -n cae-coppergate -l eastus2 --only-show-errors \
  --query "{env:name, state:properties.provisioningState}" -o yaml

az containerapp create -g "$RG_NAME" -n ca-triage-api --environment cae-coppergate \
  --image "$ACR_NAME.azurecr.io/triage-api:v1.0" \
  --registry-server "$ACR_NAME.azurecr.io" \
  --user-assigned "$ID_RES" --registry-identity "$ID_RES" \
  --ingress external --target-port 8000 --revision-suffix v10 \
  --env-vars APP_VERSION=v1.0 --min-replicas 1 --max-replicas 3 --only-show-errors \
  --query "{app:name, rev:properties.latestRevisionName, fqdn:properties.configuration.ingress.fqdn}" -o yaml

# 3. Switch to multiple revisions, pin v10 at 100%, store a secret ref, deploy v11 dark, and split 80/20
az containerapp revision set-mode -g "$RG_NAME" -n ca-triage-api --mode multiple -o none
az containerapp ingress traffic set -g "$RG_NAME" -n ca-triage-api --revision-weight ca-triage-api--v10=100 -o none
az containerapp secret set -g "$RG_NAME" -n ca-triage-api -s customs-rule-key="<runtime-value>" -o none

az containerapp update -g "$RG_NAME" -n ca-triage-api \
  --image "$ACR_NAME.azurecr.io/triage-api:v1.1" --revision-suffix v11 \
  --set-env-vars APP_VERSION=v1.1 CUSTOMS_RULE_KEY=secretref:customs-rule-key -o none

az containerapp ingress traffic set -g "$RG_NAME" -n ca-triage-api \
  --revision-weight ca-triage-api--v10=80 ca-triage-api--v11=20 \
  --query "[].{rev:revisionName, weight:weight}" -o yaml

# 4. Promote v11 to 100% (v10 stays active at 0% for one-command rollback)
az containerapp ingress traffic set -g "$RG_NAME" -n ca-triage-api \
  --revision-weight ca-triage-api--v11=100 \
  --query "[].{rev:revisionName, weight:weight}" -o yaml
```

### Health Probes (`--yaml` PATCH) and System vs Console Logs (`D1.2.1`, `D1.2.4`)
```yaml
# probe-config.yaml (applied with az containerapp update --yaml, preserving ingress/identity/secrets)
properties:
  template:
    revisionSuffix: v12-fixed
    scale: {minReplicas: 1, maxReplicas: 3}
    containers:
      - name: ca-triage-api
        image: "<acr>.azurecr.io/triage-api:v1.2-slow"
        resources: {cpu: 0.5, memory: 1Gi}
        env: [{name: CUSTOMS_RULE_KEY, secretRef: customs-rule-key}]
        probes:
          - type: Startup
            httpGet: {path: /readyz, port: 8000, scheme: HTTP}
            initialDelaySeconds: 3
            periodSeconds: 5
            failureThreshold: 10
          - type: Readiness
            httpGet: {path: /readyz, port: 8000, scheme: HTTP}
            periodSeconds: 5
            failureThreshold: 3
          - type: Liveness
            httpGet: {path: /healthz, port: 8000, scheme: HTTP}
            periodSeconds: 10
            failureThreshold: 3
```

```bash
# Apply probe configuration and inspect revision health
az containerapp update -g "$RG_NAME" -n ca-triage-api --yaml /tmp/probe-config.yaml --only-show-errors \
  --query "{latest:properties.latestRevisionName, state:properties.provisioningState}" -o yaml

az containerapp revision list -g "$RG_NAME" -n ca-triage-api --only-show-errors \
  --query "[].{rev:name, weight:properties.trafficWeight, health:properties.healthState, state:properties.runningState}" -o yaml

# Read platform probe/scaling events (JSON only; never pass --revision)
az containerapp logs show -g "$RG_NAME" -n ca-triage-api --type system --follow false --tail 30

# Read Python container stdout/stderr for one specific revision
az containerapp logs show -g "$RG_NAME" -n ca-triage-api --type console \
  --revision ca-triage-api--v12-fixed --follow false --tail 20 --format text
```

### KEDA HTTP Concurrency Scaling and Scale-to-Zero (`D1.2.2`)
```bash
# Replace CPU scaling with a KEDA HTTP concurrency rule and min-replicas 0
az containerapp update -g "$RG_NAME" -n ca-triage-api \
  --revision-suffix v13-keda \
  --min-replicas 0 --max-replicas 6 \
  --scale-rule-name http-burst \
  --scale-rule-type http \
  --scale-rule-http-concurrency 5 \
  --only-show-errors --query "{rev:properties.latestRevisionName}" -o yaml

# Shift 100% traffic to the new scale revision and deactivate older minReplicas: 1 revisions
az containerapp ingress traffic set -g "$RG_NAME" -n ca-triage-api \
  --revision-weight ca-triage-api--v13-keda=100 -o none
az containerapp revision deactivate -g "$RG_NAME" -n ca-triage-api --revision <old-revision-name> -o none

# Confirm scale rule YAML and active replicas during load
az containerapp show -g "$RG_NAME" -n ca-triage-api --query properties.template.scale -o yaml
az containerapp replica list -g "$RG_NAME" -n ca-triage-api --revision ca-triage-api--v13-keda \
  --query "[].{replica:name, state:properties.runningState}" -o yaml
```

### Dynamic Sessions (`PythonLTS`, `EgressDisabled`, `2025-10-02-preview`, `D1.2.1`)
```bash
# Provision standalone PythonLTS session pool with outbound networking disabled
az containerapp sessionpool create -g "$RG_NAME" -n sp-coppergate-py -l swedencentral \
  --container-type PythonLTS --max-sessions 5 --cooldown-period 300 \
  --network-status EgressDisabled --only-show-errors -o none

# Grant the calling identity Azure ContainerApps Session Executor scoped to the pool
POOL_ID=$(az containerapp sessionpool show -g "$RG_NAME" -n sp-coppergate-py --query id -o tsv)
USER_ID=$(az ad signed-in-user show --query id -o tsv)
az role assignment create --role "Azure ContainerApps Session Executor" \
  --assignee-object-id "$USER_ID" --assignee-principal-type User --scope "$POOL_ID" -o none

# Acquire an Entra ID data-plane token (audience: https://dynamicsessions.io/.default)
# Data-plane REST sequence (api-version=2025-10-02-preview&identifier=<session-id>):
#   1. POST /files       (multipart upload -> lands in /mnt/data/<filename>)
#   2. POST /executions  (codeInputType: Inline, executionType: Synchronous; verify ex["status"] == "Succeeded")
#   3. GET  /files       (verify generated output files inside /mnt/data)
#   4. DELETE /session   (explicit immediate teardown -> HTTP 204)
```

---

## 3. Probe & Log Triage Reference (`D1.2.4`)

| Mechanism | Target Path / Flag | Responsibility | Failure Behavior |
|---|---|---|---|
| **Startup probe** | `/readyz` (`initialDelaySeconds`, `periodSeconds`, `failureThreshold`) | Grants slow-booting AI containers grace time while models warm up | Holds back Readiness and Liveness until Startup succeeds; restarts only if total grace expires |
| **Readiness probe** | `/readyz` | Gates live HTTPS ingress traffic until the container is warm | Stops routing new requests to the unready replica without killing the process |
| **Liveness probe** | `/healthz` | Detects deadlocked or frozen processes after boot | Kills and restarts the container so healthy service resumes |
| **System logs** | `--type system` (JSON only, no `--revision`) | Shows platform probe kills, image pull failures, and KEDA scaling events | Confirms whether Container Apps killed the container (`Liveness probe failed ... 503`) |
| **Console logs** | `--type console --revision <rev> --format text` | Shows Python stdout/stderr for one revision | Confirms boot progress (`loading model` vs `ready`) or application exceptions |

---

## 4. Exam AI-200 D1.2 Decision Rules & Traps

| Exam Trap | Why It Fails | Correct Azure Container Apps Pattern |
|---|---|---|
| Deploying canary changes in `single` revision mode | Replaces the lone active revision with zero percentage split or dark test | Set `--mode multiple`, pin existing revision at `100`, deploy new revision dark, split `80/20`, then promote `100` |
| Pointing a short Liveness probe at `/readyz` without a Startup probe | Kills slow-booting AI containers mid-warm-up in an endless restart loop | Pair **Startup** and **Readiness** on `/readyz`, and point **Liveness** at lightweight `/healthz` |
| Stretching one Liveness window to 5 minutes or disabling probes | Leaves deadlocked containers stuck for 5 minutes, or sends live HTTP requests into unready replicas (`503`) | Keep all three probes separated by responsibility |
| Scaling I/O-bound AI APIs on 70% CPU utilization | Containers wait on remote model HTTP calls at low CPU while requests queue past latency targets | Configure a **KEDA** HTTP concurrency (`concurrentRequests`) or queue-depth **scale rule** |
| Setting `min-replicas 0` on a new revision while old `min-replicas 1` revisions remain active | Active older revisions keep billing warm replicas even at `0%` traffic | Deactivate superseded `min-replicas 1` revisions with `az containerapp revision deactivate` |
| Running AI-generated Python with `exec()` inside your live API container (even with blocked imports) | Python object-graph introspection escapes in-process guards and exposes host env vars and files | Execute untrusted code in a `PythonLTS` **dynamic session pool** with `EgressDisabled`, `/mnt/data` exchange, and `DELETE /session` |
| Checking only HTTP `200` on `POST /executions` | Transport returns `200` even when the submitted Python script threw an exception | Always inspect `response["status"] == "Succeeded"` and handle `stderr` safely |

---

## 5. End of Module 3 Cost-Control Teardown (Keep `rg-coppergate` and Private ACR!)

Delete Module 3 Container Apps resources once your solo task passes while **keeping** `rg-coppergate` and your private Azure Container Registry (`$ACR_NAME` / `acrcoppergate26`) intact:

```bash
az containerapp sessionpool delete -g "$RG_NAME" -n sp-coppergate-py --yes --only-show-errors -o none
az containerapp delete -g "$RG_NAME" -n ca-triage-api --yes --only-show-errors -o none
az containerapp env delete -g "$RG_NAME" -n cae-coppergate --yes --only-show-errors -o none
az identity delete -g "$RG_NAME" -n id-coppergate-aca --only-show-errors -o none
```
