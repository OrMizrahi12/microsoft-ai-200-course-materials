# Lesson 04-03: Diagnose CrashLoopBackOff, ImagePullBackOff, and Broken Service Routing on AKS

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/aks` against the live `aks-coppergate` cluster created
in Lesson 04-01 and configured with `secret/api-sec` in Lesson 04-02.

Copy `broken-pull.yaml`, `broken-crash.yaml`, `broken-selector.yaml`, and `diagnose-aks.sh`
into `~/coppergate/aks`. Replace `acrcoppergate26` with your own Azure Container Registry
name from Lesson 01-02 before applying each manifest.

Set your working directory and registry variable before Step 1:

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

> **Prerequisite check:** If you did not run Lesson 04-02 yet, create the synthetic
> `secret/api-sec` object once so Step 4 can inject `CUSTOMS_RULE_KEY`:
> ```bash
> kubectl create secret generic api-sec \
>   --from-literal=CUSTOMS_RULE_KEY=DEMO-ONLY-PLACEHOLDER-4821 \
>   --dry-run=client -o yaml | kubectl apply -f -
> ```

---

## Four-Step `kubectl` Troubleshooting Checklist

Use this exact ladder whenever an AKS workload fails to start, keeps restarting, or refuses
traffic:

| Step | Command | What it catches | Next action |
|---|---|---|---|
| 1 | `kubectl get pods` | Pod state (`ImagePullBackOff`, `CrashLoopBackOff`, `Running 0/1`, `Running 1/1`) | Branch to Step 2, 3, or 4 based on status |
| 2 | `kubectl describe pod <pod>` (Events) | Bad image tag/name, missing `AcrPull` RBAC, scheduling errors, failing readiness probe | Fix image tag, attach ACR (`--attach-acr`), or repair probe path |
| 3 | `kubectl logs <pod> --previous` | Exact Python traceback or fatal startup message from a crashed container | Supply missing ConfigMap/Secret env var or fix application code |
| 4 | `kubectl get endpoints <svc>` | `<none>` endpoints when pods are `1/1 Running` (or unready `0/1` pods removed by readiness probe) | Fix the Service `pod selector` label filter to match pod template labels |

---

## Step 1: Reproduce `ImagePullBackOff` and diagnose it via `kubectl describe pod` Events

Apply `broken-pull.yaml` (which references non-existent tag `triage-api:v9.9-missing`), wait
~15–25 seconds for `ImagePullBackOff`, observe why `kubectl logs` fails on an unstarted
container, and inspect the `Events:` section with `kubectl describe pod`:

**Linux / macOS (Bash):**
```bash
sed "s/acrcoppergate26/$ACR_NAME/g" broken-pull.yaml | kubectl apply -f -
kubectl get pods -l app=triage-pull

P=$(kubectl get pod -l app=triage-pull -o jsonpath='{.items[0].metadata.name}')
kubectl logs "$P" 2>&1 | sed 's/^.*pod "[^"]*" /pod /'
bash diagnose-aks.sh events app=triage-pull
```

**Windows (PowerShell):**
```powershell
(Get-Content broken-pull.yaml) -replace 'acrcoppergate26', $env:ACR_NAME | kubectl apply -f -
kubectl get pods -l app=triage-pull

$P = kubectl get pod -l app=triage-pull -o jsonpath='{.items[0].metadata.name}'
kubectl describe pod $P | Select-String -Pattern "Events:" -Context 0,15
```

Look for `Failed to pull image ".../triage-api:v9.9-missing"` and `Error: ImagePullBackOff`.
(In production, also check whether AKS has `AcrPull` permission via `az aks update --attach-acr`.)

---

## Step 2: Fix the `triage-pull` image tag and confirm `1/1 Running`

Update the Deployment to the locked `triage-api:v1.0` image and confirm a clean rollout:

**Linux / macOS (Bash):**
```bash
kubectl set image deploy/triage-pull \
  triage-api="${ACR_NAME}.azurecr.io/triage-api:v1.0"
kubectl rollout status deploy/triage-pull --timeout=120s
kubectl get pods -l app=triage-pull
```

**Windows (PowerShell):**
```powershell
kubectl set image deploy/triage-pull "triage-api=$($env:ACR_NAME).azurecr.io/triage-api:v1.0"
kubectl rollout status deploy/triage-pull --timeout=120s
kubectl get pods -l app=triage-pull
```

---

## Step 3: Reproduce `CrashLoopBackOff` and pull the crash with `kubectl logs --previous`

Apply `broken-crash.yaml` (which runs `triage-api:v1.1` without `CUSTOMS_RULE_KEY`), wait
~15–25 seconds for `CrashLoopBackOff`, see that `describe` Events only says
`Back-off restarting failed container`, and pull the exact Python error using `--previous`:

**Linux / macOS (Bash):**
```bash
sed "s/acrcoppergate26/$ACR_NAME/g" broken-crash.yaml | kubectl apply -f -
kubectl get pods -l app=triage-crash

bash diagnose-aks.sh events app=triage-crash
P=$(kubectl get pod -l app=triage-crash -o jsonpath='{.items[0].metadata.name}')
kubectl logs "$P" --previous
```

**Windows (PowerShell):**
```powershell
(Get-Content broken-crash.yaml) -replace 'acrcoppergate26', $env:ACR_NAME | kubectl apply -f -
kubectl get pods -l app=triage-crash

$P = kubectl get pod -l app=triage-crash -o jsonpath='{.items[0].metadata.name}'
kubectl logs $P --previous
```

Expected output from `--previous`:
```text
FATAL: missing required env var CUSTOMS_RULE_KEY
```

---

## Step 4: Inject `secret/api-sec` into `triage-crash` and confirm `1/1 Running`

Wire `CUSTOMS_RULE_KEY` from `04-02`'s existing `secret/api-sec` without hardcoding any value:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
kubectl set env deploy/triage-crash --from=secret/api-sec
kubectl rollout status deploy/triage-crash --timeout=120s
kubectl get pods -l app=triage-crash
```

---

## Step 5: Reproduce zero Service endpoints on a healthy `1/1 Running` pod

Apply `broken-selector.yaml` (`Deployment/triage-v4` has label `app: triage-v4` and passes
its `/health` readiness probe, while `Service/triage-v4` selects `app: triage-wrong`), then
inspect `kubectl get endpoints triage-v4`:

**Linux / macOS (Bash):**
```bash
sed "s/acrcoppergate26/$ACR_NAME/g" broken-selector.yaml | kubectl apply -f -
kubectl rollout status deploy/triage-v4 --timeout=120s
kubectl get pods -l app=triage-v4
kubectl get endpoints triage-v4 2>&1 | grep -v 'deprecated'
```

**Windows (PowerShell):**
```powershell
(Get-Content broken-selector.yaml) -replace 'acrcoppergate26', $env:ACR_NAME | kubectl apply -f -
kubectl rollout status deploy/triage-v4 --timeout=120s
kubectl get pods -l app=triage-v4
kubectl get endpoints triage-v4
```

Notice the pod is `1/1 Running` (readiness probe passed), yet `ENDPOINTS` prints `<none>`
because the Service `pod selector` does not match the pod's labels.

---

## Step 6: Fix the `pod selector`, confirm live endpoints, and test `CG-4821`

Patch `service/triage-v4` to select `app: triage-v4`, confirm live pod endpoints appear
alongside all three `1/1 Running` pods, and call `/health` and `/triage` through
`kubectl port-forward`:

**Linux / macOS (Bash):**
```bash
kubectl patch svc triage-v4 -p '{"spec":{"selector":{"app":"triage-v4"}}}'
kubectl get endpoints triage-v4 2>&1 | grep -v 'deprecated'
kubectl get pods -l tier=diag

kubectl port-forward svc/triage-v4 8084:80 >/dev/null 2>&1 &
PF_PID=$!
sleep 2

curl -fsS http://127.0.0.1:8084/health; echo
BODY='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
BODY+='"cold_chain":true,"value_usd":42000}'
curl -fsS -H "Content-Type: application/json" -d "$BODY" \
  http://127.0.0.1:8084/triage; echo

kill "$PF_PID" 2>/dev/null || true
```

**Windows (PowerShell):**
```powershell
kubectl patch svc triage-v4 --type=merge -p '{\"spec\":{\"selector\":{\"app\":\"triage-v4\"}}}'
kubectl get endpoints triage-v4
kubectl get pods -l tier=diag

$PF = Start-Process kubectl -ArgumentList "port-forward svc/triage-v4 8084:80" -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 2

Invoke-RestMethod -Uri "http://127.0.0.1:8084/health"
$BODY = '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}'
Invoke-RestMethod -Uri "http://127.0.0.1:8084/triage" -Method Post -ContentType "application/json" -Body $BODY

Stop-Process -Id $PF.Id -ErrorAction SilentlyContinue
```

Expected responses:
```json
{"status":"ok","service":"triage-api","version":"v4.3-aks"}
{"manifest_id":"CG-4821","lane":"priority","version":"v4.3-aks"}
```

---

## Step 7: Clean up the diagnostic manifests and delete `aks-coppergate` (Cost Control)

Remove the three diagnostic manifests first, then **delete `aks-coppergate` right away** so
hourly AKS VM and Azure Disk charges drop to `$0.00/hr`. Keep `rg-coppergate` and your
Azure Container Registry (`acrcoppergate26` / `$ACR_NAME`) alive for Domain 2 (Modules 5–7)!

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
kubectl delete -f broken-pull.yaml -f broken-crash.yaml -f broken-selector.yaml

az aks delete --resource-group rg-coppergate --name aks-coppergate --yes --no-wait
```

> **Important:** Do NOT delete `rg-coppergate` or your Azure Container Registry. Only delete
> `aks-coppergate` so Module 5 starts cleanly with zero idle cluster billing.
