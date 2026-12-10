# Module 3 Solo Task: Two-Revision Probed Container App, KEDA Scale-to-Zero, and Isolated Duty Sandbox

Using your existing `rg-coppergate` resource group and private Azure Container Registry (`$ACR_NAME`), deploy Coppergate Freight's `ca-triage-api` onto `cae-coppergate` in `eastus2` in `multiple` revision mode with two active revisions (starting from `triage-api:v1.2-slow` protected by separate `Startup` and `Readiness` probes on `/readyz` and a `Liveness` probe on `/healthz`, then adding a second revision configured with a KEDA HTTP concurrency scale rule of `concurrentRequests: 5`, `min-replicas 0`, and `max-replicas 6` receiving `100%` traffic after deactivating any older `min-replicas 1` revision), execute Coppergate's tariff duty calculation snippet against uploaded `sample-tariffs.csv` inside a `PythonLTS` dynamic session pool (`sp-coppergate-py` with `EgressDisabled` and `Azure ContainerApps Session Executor` RBAC), and tear down all four Module 3 resources right after verifying while keeping `rg-coppergate` and `acrcoppergate26` intact; you are done when your terminal shows `health: Healthy` and `weight: 100` on your KEDA revision beside `minReplicas: 0` and `concurrentRequests: '5'`, plus `host_env: NOT_FOUND`, `egress: BLOCKED`, `duty_usd: 2604.00`, and `deleted: 204` from your dynamic session run.

---

## Verification Checklist (Expected End Screen)

Run these four checks before cleaning up your Module 3 resources:

```bash
# 1. Confirm your latest probed KEDA revision is Healthy at 100% traffic (and older min-1 revisions are inactive)
az containerapp revision list -g "$RG_NAME" -n ca-triage-api --only-show-errors \
  --query "[].{rev:name, weight:properties.trafficWeight, health:properties.healthState, state:properties.runningState}" -o yaml

# 2. Confirm KEDA HTTP concurrency scale rule and minReplicas: 0
az containerapp show -g "$RG_NAME" -n ca-triage-api --only-show-errors \
  --query properties.template.scale -o yaml

# 3. Confirm all three separated health probes (Startup/Readiness on /readyz, Liveness on /healthz)
az containerapp show -g "$RG_NAME" -n ca-triage-api --only-show-errors \
  --query "properties.template.containers[0].probes[].{type:type, path:httpGet.path, port:httpGet.port}" -o yaml

# 4. Run the isolated Dynamic Session duty check with a synthetic host env var set locally
cd ~/coppergate/dynamic-sessions
DEMO_API_ENV="coppergate-host-secret-demo" python3 dynamic_sessions_client.py
```

**Expected end screen indicators:**
- Revision list shows your active KEDA revision with `health: Healthy`, `state: Running`, and `weight: 100` (with earlier `minReplicas: 1` revisions deactivated so the app can scale to zero cleanly).
- Scale YAML shows `minReplicas: 0`, `maxReplicas: 6`, and HTTP concurrency metadata `concurrentRequests: '5'`.
- Probe YAML shows `Startup` (`/readyz`), `Readiness` (`/readyz`), and `Liveness` (`/healthz`) on port `8000`.
- Dynamic Sessions client output shows `host_env: NOT_FOUND`, `egress: BLOCKED`, `manifest: CG-4821 (T-302, HS 3002.41)`, `duty_usd: 2604.00`, `files: duty-report.json, sample-tariffs.csv`, and `deleted: 204`.

---

## Self-Check Answers (Confirm Your Reasoning)

1. **Why do you separate Startup, Readiness, and Liveness probes across `/readyz` and `/healthz`?**
   `Startup` on `/readyz` gives slow model loading an initial grace window while holding back the other probes; `Readiness` on `/readyz` blocks live HTTPS traffic until warm-up finishes without killing the container; and `Liveness` on `/healthz` checks only that the process is alive so genuinely deadlocked containers restart quickly without causing false warm-up kills.
2. **Why can a Container App still stay at 1 replica overnight even after deploying a new revision with `--min-replicas 0`?**
   In `multiple` revision mode, any older active revision that still declares `minReplicas: 1` continues keeping its replica alive even at `0%` traffic weight. Deactivating superseded `min-replicas 1` revisions unlocks true `$0.00` idle scale-to-zero after the cooldown period.
3. **Why does stripping `import` keywords inside `exec()` fail to protect your live API container, whereas a `PythonLTS` dynamic session pool succeeds?**
   Python code running inside the same process can still traverse built-in class hierarchies to read host environment variables and local files. A dynamic session pool executes untrusted scripts inside a dedicated Hyper-V micro-container with `EgressDisabled`, isolated `/mnt/data` file exchange, and explicit `DELETE /session` (`204`) teardown.

---

## Cost-Control Teardown Reminder (Keep `rg-coppergate` and Your Private ACR!)

As soon as your end screen matches all four checks above, delete your Module 3 Container Apps resources so nothing bills while you move forward, keeping `rg-coppergate` and your private Azure Container Registry (`$ACR_NAME` / `acrcoppergate26`) intact:

**Linux / macOS (Bash):**
```bash
az containerapp sessionpool delete -g "$RG_NAME" -n sp-coppergate-py --yes --only-show-errors -o none
az containerapp delete -g "$RG_NAME" -n ca-triage-api --yes --only-show-errors -o none
az containerapp env delete -g "$RG_NAME" -n cae-coppergate --yes --only-show-errors -o none
az identity delete -g "$RG_NAME" -n id-coppergate-aca --only-show-errors -o none
```

**Windows (PowerShell):**
```powershell
az containerapp sessionpool delete -g $env:RG_NAME -n sp-coppergate-py --yes --only-show-errors -o none
az containerapp delete -g $env:RG_NAME -n ca-triage-api --yes --only-show-errors -o none
az containerapp env delete -g $env:RG_NAME -n cae-coppergate --yes --only-show-errors -o none
az identity delete -g $env:RG_NAME -n id-coppergate-aca --only-show-errors -o none
```
