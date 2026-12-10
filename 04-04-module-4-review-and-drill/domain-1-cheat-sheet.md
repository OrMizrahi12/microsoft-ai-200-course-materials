# Domain 1 Complete Cheat Sheet: Containerized AI Apps on Azure (Exam AI-200 D1.1 & D1.2)

A unified architecture, CLI, and troubleshooting reference covering Modules 1 through 4 (Coppergate Freight Platform v1–v4) and Exam AI-200 Domain 1 (`D1.1.1`–`D1.2.4`).

---

## 1. Coppergate Freight Domain 1 Architecture Map

```
Private Azure Container Registry (acrcoppergate26, adminUserEnabled: false)
  ├── Built in the cloud with ACR Tasks (az acr build / az acr task create)
  ├── Versioned with immutable image tags (triage-api:v1.0, v1.1, v1.2-slow, v1.3-worker)
  └── Protected with image locks (writeEnabled: false, deleteEnabled: false)
          │
          │  Passwordless RBAC AcrPull via Managed Identity (zero stored registry passwords)
          │
          ├──► Azure App Service (Module 2 · Platform v2)
          │      • Steady web API + local model-serving sidecar container on localhost
          │      • Runtime application settings (WEBSITES_PORT, never baked in image layers)
          │      • Diagnose: App Service container logs (az webapp log tail / download)
          │
          ├──► Azure Container Apps (Module 3 · Platform v3)
          │      • Shared Container Apps environment + external HTTPS ingress
          │      • Multiple revisions (80/20 canary traffic splitting, instant rollback)
          │      • Three separated probes (Startup + Readiness on /readyz, Liveness on /healthz)
          │      • KEDA HTTP concurrency scale rules (min-replicas 0 overnight)
          │      • Standalone PythonLTS dynamic session pool (EgressDisabled, /mnt/data, DELETE 204)
          │      • Diagnose: --type system (platform probes/scaling) + --type console (app stdout/stderr)
          │
          └──► Azure Kubernetes Service — AKS (Module 4 · Platform v4)
                 • Single-node swedencentral cluster (Standard_D2alds_v6, --tier free, --attach-acr)
                 • Declarative YAML manifests: Deployment + LoadBalancer Service (port 80 -> 8000)
                 • ConfigMap (plain settings), Kubernetes Secret (base64 != encrypted -> RBAC + external vault)
                 • PersistentVolumeClaim (managed-csi, ReadWriteOnce, 1Gi) + strategy: Recreate
                 • Diagnose: 4-step kubectl ladder (get pods -> describe pod -> logs --previous -> get endpoints)
```

---

## 2. Container Host Comparison Matrix (`D1.1` & `D1.2`)

| Dimension | Azure Container Registry (ACR) | Azure App Service | Azure Container Apps (ACA) | Azure Kubernetes Service (AKS) |
|---|---|---|---|---|
| **Primary role** | Cloud image builds, storage, tags, and locks | Steady web APIs + localhost model sidecars | Serverless microservices, canary splits, bursts, sandboxes | Full Kubernetes YAML, custom storage, node/GPU control |
| **Tiers / SKUs** | Basic, Standard, Premium (geo-replication, private link, content trust) | App Service Plans (Free/Basic `B1`, Standard, Premium) | Consumption (scale to zero) or Dedicated workload profiles | `--tier free` (dev/lab) or Standard/Premium SLA control plane |
| **Passwordless ACR pull** | `adminUserEnabled: false`; RBAC `AcrPull` | System/User Managed Identity + `acrUseManagedIdentityCreds=true` + `AcrPull` | Pre-authorized User-Assigned Managed Identity + `--registry-identity` + `AcrPull` | `az aks create --attach-acr <acr>` grants kubelet Managed Identity `AcrPull` |
| **Rollouts & routing** | Immutable version tags + image locks | Deployment slots / container updates | Multiple revisions + percentage `traffic splitting` behind one FQDN | `Kubernetes Deployment` (`RollingUpdate` or `Recreate`) + `Kubernetes Service` (`ClusterIP`, `NodePort`, `LoadBalancer`) |
| **Health probes** | Build-time test steps inside `ACR Task` | Startup port check (`WEBSITES_PORT`) + HTTP health path | `Startup` (`/readyz`), `Readiness` (`/readyz`), `Liveness` (`/healthz`) | `startupProbe`, `readinessProbe`, `livenessProbe` in pod spec |
| **Scaling model** | On-demand cloud build agents | Plan scale-up / scale-out rules (always-on baseline) | **KEDA** HTTP concurrency or event `scale rule`, `min-replicas 0` | Horizontal Pod Autoscaler / node pool scaling (cluster nodes bill hourly) |
| **Config, secrets & storage** | Never bake `.env` or keys into image layers | Application settings injected as env vars; sidecar on `localhost` | Env vars + `secretref:<name>`; isolated `/mnt/data` in dynamic sessions | `ConfigMap` (plain), `Kubernetes Secret` (base64 only — pair with RBAC + external vault), `PersistentVolumeClaim` (`managed-csi`) |
| **Primary troubleshooting** | `az acr task logs`, `az acr manifest show-metadata` | `az webapp log config` + `az webapp log tail` (`container log`) | `az containerapp logs show --type system` + `--type console --revision <rev>` | 4-step `kubectl` ladder: `get pods` -> `describe pod` -> `logs --previous` -> `get endpoints` |

---

## 3. Module 4 AKS Core Commands & Manifests (`D1.2.3`, `D1.2.4`)

### Provision AKS Attached to ACR and Connect `kubectl`
```bash
# 1. Install kubectl (if not already installed) and verify client
sudo az aks install-cli --only-show-errors
kubectl version --client

# 2. Create single-node AKS cluster in swedencentral wired to private ACR via Managed Identity
az aks create -g "$RG_NAME" -n aks-coppergate -l swedencentral \
  --node-count 1 --node-vm-size Standard_D2alds_v6 --tier free \
  --attach-acr "$ACR_NAME" --generate-ssh-keys --only-show-errors \
  --query "{cluster:name, loc:location, vm:agentPoolProfiles[0].vmSize, tier:sku.tier, state:provisioningState}" -o yaml

# 3. Merge kubeconfig credentials and verify node readiness (never print ~/.kube/config)
az aks get-credentials -g "$RG_NAME" -n aks-coppergate --overwrite-existing
kubectl get nodes
```

### ConfigMap, Secret Verification, and `Recreate`-Strategy `ReadWriteOnce` PVC
```yaml
# pvc-deployment.yaml (excerpt)
apiVersion: v1
kind: PersistentVolumeClaim
metadata: { name: triage-pvc }
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: managed-csi
  resources: { requests: { storage: 1Gi } }
---
apiVersion: apps/v1
kind: Deployment
metadata: { name: triage-api }
spec:
  replicas: 1
  strategy: { type: Recreate, rollingUpdate: null }
  selector: { matchLabels: { app: triage-api } }
  template:
    metadata: { labels: { app: triage-api } }
    spec:
      volumes: [{ name: models, persistentVolumeClaim: { claimName: triage-pvc } }]
      containers:
      - name: triage-api
        image: acrcoppergate26.azurecr.io/triage-api:v1.0
        envFrom: [{ configMapRef: { name: api-cfg } }, { secretRef: { name: api-sec } }]
        volumeMounts: [{ name: models, mountPath: /models }]
        readinessProbe: { httpGet: { path: /health, port: 8000 } }
```

```bash
# Apply manifests and inspect PVC cleanly with custom-columns
kubectl apply -f configmap.yaml -f secret-example.yaml -f pvc-deployment.yaml -f service.yaml
kubectl rollout status deploy/triage-api --timeout=240s
kubectl get pvc triage-pvc \
  -o custom-columns="NAME:.metadata.name,STATUS:.status.phase,SIZE:.status.capacity.storage,CLASS:.spec.storageClassName"

# Prove Belief B6: Kubernetes Secret data is base64-encoded, NOT encrypted
kubectl get secret api-sec -o jsonpath='{.data.CUSTOMS_RULE_KEY}' | base64 -d; echo
```

---

## 4. The Four-Step `kubectl` Diagnostic Ladder (`D1.2.4`)

| Step | Command | What It Exposes | Common Trap Avoided |
|---|---|---|---|
| **1. Pod status** | `kubectl get pods -l <label>` | Separates `ImagePullBackOff`, `CrashLoopBackOff`, `0/1 Running` (readiness), and `1/1 Running` | Jumping straight into blind restarts without knowing the failure phase |
| **2. Pod events** | `kubectl describe pod <pod>` (`Events:` section) | Exposes bad image tags, missing `AcrPull` RBAC (`ImagePullBackOff`), or failing `readinessProbe` checks | Running `kubectl logs` on a container that never finished pulling its image |
| **3. Previous logs** | `kubectl logs <pod> --previous` | Prints exact Python stdout/stderr crash lines (such as missing required env vars) behind `CrashLoopBackOff` | Stopping at `describe pod` Events, which only says `Back-off restarting failed container` |
| **4. Service endpoints** | `kubectl get endpoints <svc>` | Shows `<none>` when a Service's `pod selector` does not match healthy `1/1 Running` pod labels | Running `logs --previous` on a `0`-restart pod or deleting and recreating the Deployment behind the same bad selector |

---

## 5. Domain 1 Exam AI-200 Traps & Rules

| Exam Trap | Why It Fails | Correct Domain 1 Pattern |
|---|---|---|
| Pushing every build as `:latest` | Overwrites the previous reference and breaks deterministic rollbacks | Use immutable version `image tag` values plus `image lock` (`writeEnabled: false`, `deleteEnabled: false`) |
| Baking `.env` or API keys into a container image because ACR is private | Anyone with pull access can inspect image layers and extract secrets | Inject runtime settings via App Service application settings, ACA `secretref`, or AKS `ConfigMap`/vault-backed secrets |
| Enabling ACR admin credentials for App Service, ACA, or AKS | Introduces shared static passwords that violate least privilege | Attach a Managed Identity (`--attach-acr` on AKS) and grant registry-scoped `AcrPull` RBAC |
| Choosing `ClusterIP` or `NodePort` for a public AKS API | `ClusterIP` is internal-only; `NodePort` exposes raw worker node ports | Use a `LoadBalancer` `Kubernetes Service` mapping port `80` to container `targetPort: 8000` |
| Committing `Kubernetes Secret` YAML to git because base64 looks scrambled | Base64 is plain reversible encoding (`base64 -d`), not encryption | Never commit raw Secret YAML; restrict cluster RBAC and back production secrets with an external vault (Module 10) |
| Running a rolling update with `replicas: 2` on a `ReadWriteOnce` Azure Disk PVC | Two pods cannot attach the same single-writer disk (`Multi-Attach` deadlock) | Use `replicas: 1` with `strategy: { type: Recreate, rollingUpdate: null }` for single-writer disk volumes |
| Scaling I/O-waiting AI workers on CPU percentage or leaving old ACA `min-replicas 1` revisions active | Requests queue at low CPU and active `min-replicas 1` revisions block `$0.00` idle scale-to-zero | Use a KEDA HTTP concurrency `scale rule` with `min-replicas 0` and deactivate superseded `min-1` revisions |
| Running untrusted AI-generated Python with `exec()` inside a live container | Object-graph introspection escapes in-process blocks and reads host env vars | Run untrusted code in a `PythonLTS` `dynamic session pool` with `EgressDisabled` and `DELETE /session` |

---

## 6. Mandatory Post-Module-4 AKS Cost-Control Teardown

AKS worker nodes bill by the hour while running. Delete `aks-coppergate` as soon as you finish your Module 4 solo task while **keeping** `rg-coppergate` and your private Azure Container Registry (`$ACR_NAME` / `acrcoppergate26`) intact:

```bash
az aks delete -g "$RG_NAME" -n aks-coppergate --yes --no-wait
```
