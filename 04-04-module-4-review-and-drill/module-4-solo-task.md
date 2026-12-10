# Module 4 Solo Task: AKS Persistent Storage, Selector Repair, and Cluster Teardown

Using your existing `rg-coppergate` resource group and locked `triage-api:v1.0` image in your private Azure Container Registry (`$ACR_NAME` / `acrcoppergate26`), deploy Coppergate Freight's `ConfigMap`-configured (`api-cfg`), `PersistentVolumeClaim`-backed (`triage-pvc`, `managed-csi`, `ReadWriteOnce`, `strategy: Recreate`) `triage-api` Deployment behind a `LoadBalancer` Service on your own single-node `aks-coppergate` cluster attached with `--attach-acr`, write a verification file into `/models/tariff-weights-v4.txt` and `/tmp/ephemeral.txt`, delete the running pod to prove `/models/tariff-weights-v4.txt` survives pod replacement while `/tmp/ephemeral.txt` vanishes, apply a deliberately broken `pod selector` Service (`broken-selector.yaml`), diagnose its `<none>` endpoints using `kubectl get endpoints` and patch the selector until live pod endpoints populate, and immediately run `az aks delete -g "$RG_NAME" -n aks-coppergate --yes --no-wait` afterward to stop hourly AKS compute billing while keeping `rg-coppergate` and `acrcoppergate26` intact; you are done when your terminal shows `v4.1;T-302` read back from `/models/tariff-weights-v4.txt` on the replacement pod beside live `v4.1-aks-cfg` JSON from your `LoadBalancer` address, a live `10.244.x.x:8000` endpoint on `service/triage-v4` after patching its selector, and clean acceptance of `az aks delete` with `rg-coppergate` and `acrcoppergate26` still present.

---

## Verification Checklist (Expected End Screen)

Run these five checks in order before deleting `aks-coppergate`:

```bash
# 1. Confirm PVC is Bound with managed-csi (custom-columns avoids printing volume GUIDs)
kubectl get pvc triage-pvc \
  -o custom-columns="NAME:.metadata.name,STATUS:.status.phase,SIZE:.status.capacity.storage,CLASS:.spec.storageClassName"

# 2. Prove /models survives pod replacement while /tmp vanishes
P1=$(kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}')
kubectl exec "$P1" -- sh -c 'echo "v4.1;T-302" > /models/tariff-weights-v4.txt && echo "temp-only" > /tmp/ephemeral.txt'
kubectl delete pod "$P1" --wait=true && sleep 2
kubectl wait --for=condition=Ready pod -l app=triage-api --timeout=180s
P2=$(kubectl get pod -l app=triage-api -o jsonpath='{.items[0].metadata.name}')
echo "replaced: $P1 -> $P2"
kubectl exec "$P2" -- cat /models/tariff-weights-v4.txt
kubectl exec "$P2" -- sh -c 'ls /tmp/ephemeral.txt 2>&1 || true'

# 3. Verify live LoadBalancer /health and /triage return ConfigMap version v4.1-aks-cfg
EXT_IP=$(kubectl get svc triage-api -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl -fsS "http://$EXT_IP/health"; echo
curl -fsS -H "Content-Type: application/json" \
  -d '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}' \
  "http://$EXT_IP/triage"; echo

# 4. Diagnose broken pod selector Service via kubectl get endpoints, patch, and confirm live endpoint
kubectl apply -f broken-selector.yaml
kubectl wait --for=condition=Ready pod -l app=triage-v4 --timeout=120s
kubectl get endpoints triage-v4 2>&1 | grep -v 'deprecated'
kubectl patch svc triage-v4 -p '{"spec":{"selector":{"app":"triage-v4"}}}'
kubectl get endpoints triage-v4 2>&1 | grep -v 'deprecated'

# 5. Immediately tear down AKS to stop hourly billing (KEEP rg-coppergate and ACR!)
az aks delete -g "$RG_NAME" -n aks-coppergate --yes --no-wait
az acr show -g "$RG_NAME" -n "$ACR_NAME" --query "{registry:name, state:provisioningState}" -o yaml
```

**Expected end screen indicators:**
- `triage-pvc` displays `STATUS: Bound`, `SIZE: 1Gi`, and `CLASS: managed-csi`.
- After deleting `$P1`, replacement pod `$P2` prints `v4.1;T-302` from `/models/tariff-weights-v4.txt` and `No such file or directory` for `/tmp/ephemeral.txt`.
- Live `LoadBalancer` calls return `{"status":"ok","service":"triage-api","version":"v4.1-aks-cfg"}` and `"lane":"priority"` for manifest `CG-4821`.
- `kubectl get endpoints triage-v4` moves from `triage-v4   <none>` before patching to a live `10.244.x.x:8000` pod endpoint right after patching `spec.selector.app` to `triage-v4`.
- `az aks delete -g "$RG_NAME" -n aks-coppergate --yes --no-wait` returns cleanly while `az acr show` confirms your private registry remains `Succeeded` inside `rg-coppergate`.

---

## Self-Check Answers (Confirm Your Reasoning)

1. **Why did `pvc-deployment.yaml` set `replicas: 1` and `strategy: { type: Recreate, rollingUpdate: null }`?**
   Azure Disk (`managed-csi`) uses `ReadWriteOnce` access mode, meaning only one node/pod can mount the disk at a time. A default `RollingUpdate` creates the new pod before terminating the old one, causing a `Multi-Attach` deadlock. `Recreate` terminates the old pod and detaches the disk cleanly before starting the replacement pod.
2. **Why is committing a `Kubernetes Secret` YAML manifest into git unsafe even though its values look scrambled?**
   Kubernetes Secrets store `data` fields in plain **base64** encoding, not encryption. Anyone with repository or cluster read access can reveal the original value in one `base64 -d` command. Production credentials require strict cluster RBAC and an external secret vault.
3. **When pods show `1/1 Running` with `0` restarts yet a Kubernetes Service refuses traffic, why is `kubectl get endpoints` the right check instead of `kubectl logs --previous`?**
   Zero restarts means no container crashed, so `--previous` logs have nothing to show. Checking `kubectl get endpoints <service>` immediately exposes `<none>` whenever the Service's `pod selector` fails to match the Deployment's pod labels.

---

## Mandatory Cost-Control Teardown (Keep `rg-coppergate` and Private ACR!)

Run this teardown immediately after confirming your end screen so hourly AKS node billing stops right away:

**Linux / macOS (Bash):**
```bash
az aks delete -g "$RG_NAME" -n aks-coppergate --yes --no-wait
```

**Windows (PowerShell):**
```powershell
az aks delete -g $env:RG_NAME -n aks-coppergate --yes --no-wait
```

Verify that `rg-coppergate` and your private Azure Container Registry (`$ACR_NAME` / `acrcoppergate26`) remain intact for the next modules.
