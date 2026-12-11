# Lesson 04-02: Externalize Settings, Secrets, and Persistent Storage on AKS

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/aks` against the live `aks-coppergate` cluster and
`triage-api` LoadBalancer Service created in Lesson 04-01.

Copy `configmap.yaml`, `secret-example.yaml`, `pvc-deployment.yaml`, and
`verify-aks-storage.sh` into `~/coppergate/aks`, and replace `acrcoppergate26` inside
`pvc-deployment.yaml` with your own ACR name from Lesson 01-02 before Step 3.

Set your working directory and ACR variable before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/aks
export ACR_NAME="<your-acr-name-from-01-02>"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\aks"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
```

---

## Step 1: Apply the ConfigMap and Kubernetes Secret manifests

Apply `configmap.yaml` (non-secret runtime settings `APP_VERSION`, `PORT_NAME`,
`TARIFF_REGION`) and `secret-example.yaml` (containing a synthetic non-secret placeholder
encoded in base64), then verify both objects exist in the cluster:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
kubectl apply -f configmap.yaml -f secret-example.yaml
kubectl get configmap api-cfg
kubectl get secret api-sec
```

---

## Step 2: Decode the Kubernetes Secret to verify base64 is not encryption

Inspect the `CUSTOMS_RULE_KEY` value stored inside `secret/api-sec` and decode it back
into plain text. This demonstrates why base64 encoding inside a Kubernetes Secret is NOT
encryption: anyone with RBAC permission to read Secrets (or access to the YAML manifest in
source control) can recover the value immediately. For production workloads, keep real
secrets out of Git and pair strict RBAC with Azure Key Vault (covered in Module 10).

**Linux / macOS (Bash):**
```bash
kubectl get secret api-sec \
  -o jsonpath='{.data.CUSTOMS_RULE_KEY}' | base64 -d
echo
```

**Windows (PowerShell):**
```powershell
$B64 = kubectl get secret api-sec -o jsonpath='{.data.CUSTOMS_RULE_KEY}'
[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($B64))
```

Expected decoded output (synthetic placeholder only):
```text
DEMO-ONLY-PLACEHOLDER-4821
```

---

## Step 3: Apply the PVC and updated Deployment, then verify Bound status and env injection

Apply `pvc-deployment.yaml`, which creates a `1Gi` `ReadWriteOnce` `PersistentVolumeClaim`
(`triage-pvc`) on AKS's default `managed-csi` StorageClass and updates `deployment/triage-api`
to `replicas: 1` with `strategy: Recreate` (preventing `ReadWriteOnce` Azure Disk
`Multi-Attach` deadlocks during updates), `envFrom` referencing `api-cfg` and `api-sec`,
and a volume mount at `/models`.

> **Note:** Azure Disk CSI uses `WaitForFirstConsumer` binding, so the PVC binds once the
> pod is scheduled (~25 to 55 seconds on first attach).

**Linux / macOS (Bash):**
```bash
sed "s/acrcoppergate26/$ACR_NAME/g" pvc-deployment.yaml | kubectl apply -f -
kubectl rollout status deploy/triage-api --timeout=240s

C='NAME:.metadata.name,STATUS:.status.phase,SIZE:.status.capacity.storage,'
kubectl get pvc triage-pvc -o custom-columns="${C}CLASS:.spec.storageClassName"

P1=$(kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}')
kubectl exec "$P1" -- sh -c 'env | grep -E "^(APP_VERSION|PORT_NAME|TARIFF_REGION)="'
```

**Windows (PowerShell):**
```powershell
(Get-Content pvc-deployment.yaml) -replace 'acrcoppergate26', $env:ACR_NAME | kubectl apply -f -
kubectl rollout status deploy/triage-api --timeout=240s

$C = 'NAME:.metadata.name,STATUS:.status.phase,SIZE:.status.capacity.storage,CLASS:.spec.storageClassName'
kubectl get pvc triage-pvc -o custom-columns="$C"

$P1 = kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}'
kubectl exec $P1 -- sh -c 'env | grep -E "^(APP_VERSION|PORT_NAME|TARIFF_REGION)="'
```

---

## Step 4: Write durable and ephemeral test files, then delete the running pod

Write a tariff-weights marker file to the mounted Azure Disk at
`/models/tariff-weights-v4.txt` and an ephemeral file to the container's local writable
layer at `/tmp/ephemeral.txt`, confirm both exist, and delete the running pod so the
Deployment replaces it:

**Linux / macOS (Bash):**
```bash
P1=$(kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}')
kubectl exec "$P1" -- sh -c 'echo "v4.1;T-302" > /models/tariff-weights-v4.txt'
kubectl exec "$P1" -- sh -c 'echo "temp-only" > /tmp/ephemeral.txt'
kubectl exec "$P1" -- cat /models/tariff-weights-v4.txt /tmp/ephemeral.txt
kubectl delete pod "$P1" --wait=true
```

**Windows (PowerShell):**
```powershell
$P1 = kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}'
kubectl exec $P1 -- sh -c 'echo "v4.1;T-302" > /models/tariff-weights-v4.txt'
kubectl exec $P1 -- sh -c 'echo "temp-only" > /tmp/ephemeral.txt'
kubectl exec $P1 -- cat /models/tariff-weights-v4.txt /tmp/ephemeral.txt
kubectl delete pod $P1 --wait=true
```

---

## Step 5: Prove `/models` survived pod replacement while `/tmp` vanished

Wait for the Deployment controller to schedule and warm up the replacement pod, then check
both paths inside the new pod:

**Linux / macOS (Bash):**
```bash
sleep 2 && kubectl wait --for=condition=Ready pod -l app=triage-api --timeout=180s
P2=$(kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}')
echo "replaced: $P1 -> $P2"

kubectl exec "$P2" -- cat /models/tariff-weights-v4.txt
kubectl exec "$P2" -- sh -c 'ls /tmp/ephemeral.txt 2>&1 || true'
```

**Windows (PowerShell):**
```powershell
Start-Sleep -Seconds 2
kubectl wait --for=condition=Ready pod -l app=triage-api --timeout=180s
$P2 = kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}'
Write-Output "replaced: $P1 -> $P2"

kubectl exec $P2 -- cat /models/tariff-weights-v4.txt
kubectl exec $P2 -- sh -c 'ls /tmp/ephemeral.txt 2>&1 || true'
```

Expected results:
- `/models/tariff-weights-v4.txt` prints `v4.1;T-302` (survived on the Azure Disk PVC).
- `/tmp/ephemeral.txt` prints `No such file or directory` (discarded with the old pod).

---

## Step 6: Verify live `/health` and `/triage` return ConfigMap version `v4.1-aks-cfg`

Call the existing `LoadBalancer` endpoint from Lesson 04-01 to confirm the locked
`triage-api:v1.0` container image now serves `v4.1-aks-cfg` purely from the ConfigMap
without rebuilding the image:

**Linux / macOS (Bash):**
```bash
EXT_IP=$(kubectl get svc triage-api \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

curl -fsS "http://$EXT_IP/health"
echo

BODY='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
BODY+='"cold_chain":true,"value_usd":42000}'
curl -fsS -H "Content-Type: application/json" -d "$BODY" \
  "http://$EXT_IP/triage"
echo
```

**Windows (PowerShell):**
```powershell
$EXT_IP = kubectl get svc triage-api -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
Invoke-RestMethod -Uri "http://$EXT_IP/health"

$BODY = '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}'
Invoke-RestMethod -Uri "http://$EXT_IP/triage" -Method Post -ContentType "application/json" -Body $BODY
```

Expected responses:
```json
{"status":"ok","service":"triage-api","version":"v4.1-aks-cfg"}
{"manifest_id":"CG-4821","lane":"priority","version":"v4.1-aks-cfg"}
```

You can also run the full workflow end-to-end with `bash verify-aks-storage.sh` after
updating `acrcoppergate26` in `pvc-deployment.yaml` to your own ACR name.

---

## Continuity & Cost Control Note

- **Keep `aks-coppergate` running** as you move straight into Lesson `04-03` (diagnosing
  `CrashLoopBackOff`, `ImagePullBackOff`, and broken `pod selector` routing on AKS).
- **Stop hourly billing immediately after Lesson `04-03`** by deleting the cluster (which
  also releases its dynamically provisioned Azure Disk when the cluster resource group is
  removed):
  ```bash
  az aks delete --resource-group rg-coppergate --name aks-coppergate --yes --no-wait
  ```
