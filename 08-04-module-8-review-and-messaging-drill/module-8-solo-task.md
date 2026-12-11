# Module 8 Solo Task: End-to-End Service Bus Queue, Topic Fan-Out, Event Grid CloudEvents & Continuity Verification

Inside your existing `rg-coppergate` resource group (`swedencentral`) with `~/coppergate/messaging/.venv` active, verify all three live Module 8 proofs against your passwordless Entra-only `sb-coppergate26` (`Standard`, `disableLocalAuth: true`) and `egt-coppergate26` (`CloudEventSchemaV1_0`, `SystemAssigned` Managed Identity, `disableLocalAuth: true`): first, run `sb_queue_worker.py` and `dlq_replay.py` on queue `manifests` (`lockDuration: PT30S`, `maxDeliveryCount: 3`) to prove `CG-4822` crash recovery on attempt 2 and poison `CG-9904` dead-letter quarantine (`MaxDeliveryCountExceeded`) plus safe send-before-complete replay back to `active_count=0 dlq_count=0`; second, verify `$Default` is removed on `sub-cold-priority` and `sub-rotterdam-ops` while retained on `sub-compliance-audit` and run `sb_topic_fanout.py` on `shipment-events` to prove `2/2/3` selective fan-out with `tier=urgent` stamped only on `sub-cold-priority` before draining all three subscriptions to `active: 0, dlq: 0`; third, run `eg_publish.py` on `egt-coppergate26` to prove `3 -> 1` server-side `CloudEvents 1.0` filtering delivering `evt-t302-001` (`rate=0.075`, `key=tariff:T-302`) onto `tariff-alerts` and inspect `tariff-rtm` retry settings (`attempts: 30, ttlMin: 1440`) beside `manifests` pull settings (`lock: PT30S, maxDeliveries: 3`). Keep `sb-coppergate26` (`~$0.01/hr` Standard) and `egt-coppergate26` (`$0.00/hr` idle) live if you are continuing straight into Module 9 Azure Functions triggers, or delete `sb-coppergate26` if pausing the course for several days. You are done when your terminal shows `manifests: active_count=0 dlq_count=0`, `sub-cold-priority count=2` (`CG-4821(RTM,urgent) CG-4824(HAM,urgent)`), `sub-rotterdam-ops count=2`, `sub-compliance-audit count=3` with drained `active: 0, dlq: 0`, and `sent=3` / `delivered=1` for `id=evt-t302-001 spec=1.0` (`rate=0.075 key=tariff:T-302`).

---

## Prerequisites

- Active Azure CLI login (`az login`) targeting your subscription with `rg-coppergate`, `sb-coppergate26`, and `egt-coppergate26` provisioned from Lessons `08-01`, `08-02`, and `08-03`.
- Python virtual environment (`~/coppergate/messaging/.venv`) with `azure-servicebus`, `azure-eventgrid`, and `azure-identity` installed.

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/messaging
source .venv/bin/activate
export RG="rg-coppergate"
export SB="sb-coppergate26"
export EG="egt-coppergate26"
export SERVICE_BUS_FQDN="${SB}.servicebus.windows.net"
export EVENTGRID_ENDPOINT=$(az eventgrid topic show -g "$RG" -n "$EG" \
  --query endpoint -o tsv --only-show-errors)
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\messaging"
.\.venv\Scripts\Activate.ps1
$env:RG = "rg-coppergate"
$env:SB = "sb-coppergate26"
$env:EG = "egt-coppergate26"
$env:SERVICE_BUS_FQDN = "$($env:SB).servicebus.windows.net"
$env:EVENTGRID_ENDPOINT = az eventgrid topic show -g $env:RG -n $env:EG `
  --query endpoint -o tsv --only-show-errors
```

---

## Proof 1 (`08-01`): Service Bus Queue `PEEK_LOCK` Crash Recovery & Safe `DLQ` Replay (`B13`)

Verify Entra-only namespace & `manifests` queue policy, run the worker (`CG-4822` crash recovery on attempt 2 + poison `CG-9904` quarantine), and run safe send-before-complete DLQ replay.

**Linux / macOS (Bash):**
```bash
az servicebus namespace show -g "$RG" -n "$SB" --only-show-errors -o yaml \
  --query "{sku:sku.name,noLocalAuth:disableLocalAuth,state:provisioningState}"
az servicebus queue show -g "$RG" --namespace-name "$SB" -n manifests \
  --only-show-errors -o yaml \
  --query "{queue:name,lock:lockDuration,maxDeliveries:maxDeliveryCount}"

python sb_queue_worker.py
python dlq_replay.py
```

**Windows (PowerShell):**
```powershell
az servicebus namespace show -g $env:RG -n $env:SB --only-show-errors -o yaml `
  --query "{sku:sku.name,noLocalAuth:disableLocalAuth,state:provisioningState}"
az servicebus queue show -g $env:RG --namespace-name $env:SB -n manifests `
  --only-show-errors -o yaml `
  --query "{queue:name,lock:lockDuration,maxDeliveries:maxDeliveryCount}"

python sb_queue_worker.py
python dlq_replay.py
```

**Expected Proof 1 Outputs:**
- Namespace YAML: `noLocalAuth: true`, `sku: Standard`, `state: Succeeded`.
- Queue YAML: `lock: PT30S`, `maxDeliveries: 3`, `queue: manifests`.
- `sb_queue_worker.py`: `completed CG-4821 attempt=1 (hs=3002.41)`, `abandoned CG-4822 attempt=1 (crash)`, `recovered CG-4822 attempt=2 (hs=3004.90)`, and three `abandoned CG-9904 attempt=1..3 (missing hs_code)` lines.
- `dlq_replay.py`: `dlq_read CG-9904 reason=MaxDeliveryCountExceeded`, `replayed CG-9904 hs=3002.20`, `cleared CG-9904 hs=3002.20`, and **`manifests: active_count=0 dlq_count=0`**.

---

## Proof 2 (`08-02`): Service Bus Topic `2/2/3` Selective Fan-Out & `$Default` Removal

Verify that `$Default` is removed on `sub-cold-priority` and `sub-rotterdam-ops` while kept on `sub-compliance-audit`, run the 3-shipment wave, and confirm clean zero drain across all three subscriptions.

**Linux / macOS (Bash):**
```bash
for S in sub-cold-priority sub-rotterdam-ops sub-compliance-audit; do
  echo "=== $S ==="
  az servicebus topic subscription rule list -g "$RG" --namespace-name "$SB" \
    --topic-name shipment-events --subscription-name "$S" \
    --only-show-errors -o yaml \
    --query "[].{rule:name,type:filterType,expr:sqlFilter.sqlExpression || correlationFilter.label}"
done

python sb_topic_fanout.py

az servicebus topic subscription list -g "$RG" --namespace-name "$SB" \
  --topic-name shipment-events --only-show-errors -o yaml \
  --query "[].{sub:name,active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Windows (PowerShell):**
```powershell
foreach ($S in @("sub-cold-priority", "sub-rotterdam-ops", "sub-compliance-audit")) {
  Write-Output "=== $S ==="
  az servicebus topic subscription rule list -g $env:RG --namespace-name $env:SB `
    --topic-name shipment-events --subscription-name $S `
    --only-show-errors -o yaml `
    --query "[].{rule:name,type:filterType,expr:sqlFilter.sqlExpression || correlationFilter.label}"
}

python sb_topic_fanout.py

az servicebus topic subscription list -g $env:RG --namespace-name $env:SB `
  --topic-name shipment-events --only-show-errors -o yaml `
  --query "[].{sub:name,active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Expected Proof 2 Outputs:**
- Rule checks:
  - `sub-cold-priority`: `cold-high-risk` (`SqlFilter`, `cold_chain = true AND risk_score >= 0.80`) — **no `$Default`**.
  - `sub-rotterdam-ops`: `rotterdam-port` (`CorrelationFilter`, `RTM`) — **no `$Default`**.
  - `sub-compliance-audit`: `$Default` (`SqlFilter`, `1=1`).
- `sb_topic_fanout.py`:
  - `sub-cold-priority    count=2: CG-4821(RTM,urgent) CG-4824(HAM,urgent)`
  - `sub-rotterdam-ops    count=2: CG-4821(RTM,-) CG-4823(RTM,-)`
  - `sub-compliance-audit count=3: CG-4821(RTM,-) CG-4823(RTM,-) CG-4824(HAM,-)`
- Drain YAML: `active: 0` and `dlq: 0` across all three subscriptions.

---

## Proof 3 (`08-03`): Event Grid `CloudEvents 1.0` `3 -> 1` Filtering & Live Belief `B14` Check

Publish the three CloudEvents passwordlessly, confirm only Rotterdam's cold-chain tariff `T-302` alert arrives on `tariff-alerts`, and compare live Event Grid push retry policy against Service Bus `manifests` pull lock policy.

**Linux / macOS (Bash):**
```bash
python eg_publish.py

TOPIC_ID=$(az eventgrid topic show -g "$RG" -n "$EG" --query id -o tsv --only-show-errors)
echo "=== Event Grid push policy (tariff-rtm) ==="
az eventgrid event-subscription show -n tariff-rtm --source-resource-id "$TOPIC_ID" \
  --only-show-errors -o yaml \
  --query "{attempts:retryPolicy.maxDeliveryAttempts,ttlMin:retryPolicy.eventTimeToLiveInMinutes,deadLetterBlob:deadLetterDestination}"

echo "=== Service Bus pull policy (manifests) ==="
az servicebus queue show -g "$RG" --namespace-name "$SB" -n manifests \
  --only-show-errors -o yaml \
  --query "{lock:lockDuration,maxDeliveries:maxDeliveryCount,dlq:countDetails.deadLetterMessageCount}"

echo "=== Event Grid target queue drained (tariff-alerts) ==="
az servicebus queue show -g "$RG" --namespace-name "$SB" -n tariff-alerts \
  --only-show-errors -o yaml \
  --query "{active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Windows (PowerShell):**
```powershell
python eg_publish.py

$TopicId = az eventgrid topic show -g $env:RG -n $env:EG --query id -o tsv --only-show-errors
Write-Output "=== Event Grid push policy (tariff-rtm) ==="
az eventgrid event-subscription show -n tariff-rtm --source-resource-id $TopicId `
  --only-show-errors -o yaml `
  --query "{attempts:retryPolicy.maxDeliveryAttempts,ttlMin:retryPolicy.eventTimeToLiveInMinutes,deadLetterBlob:deadLetterDestination}"

Write-Output "=== Service Bus pull policy (manifests) ==="
az servicebus queue show -g $env:RG --namespace-name $env:SB -n manifests `
  --only-show-errors -o yaml `
  --query "{lock:lockDuration,maxDeliveries:maxDeliveryCount,dlq:countDetails.deadLetterMessageCount}"

Write-Output "=== Event Grid target queue drained (tariff-alerts) ==="
az servicebus queue show -g $env:RG --namespace-name $env:SB -n tariff-alerts `
  --only-show-errors -o yaml `
  --query "{active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Expected Proof 3 Outputs:**
- `eg_publish.py`:
  - `sent=3`
  - `delivered=1`
  - `id=evt-t302-001 spec=1.0 type=Coppergate.Tariff.Updated`
  - `subject=/tariffs/RTM/T-302 rate=0.075 key=tariff:T-302`
- Event Grid push YAML: `attempts: 30`, `ttlMin: 1440`, `deadLetterBlob: null`.
- Service Bus pull YAML: `lock: PT30S`, `maxDeliveries: 3`, `dlq: 0`.
- `tariff-alerts` YAML: `active: 0`, `dlq: 0`.

---

## Step 4: Module 9 Continuity vs Pause-Cleanup

| Situation | Recommended Action | Hourly Cost |
|---|---|---|
| **Continuing straight into Module 9 (Azure Functions Service Bus & Event Grid triggers)** | **Keep both `sb-coppergate26` and `egt-coppergate26` LIVE** inside `rg-coppergate` alongside `acrcoppergate26` and serverless `cosmos-coppergate26`. Module 9 connects directly to `sb-coppergate26`! | `sb-coppergate26` (`Standard`): `~$0.01/hr` · `egt-coppergate26`: `$0.00/hr` idle |
| **Pausing the course for several days** | Delete `sb-coppergate26` to stop the `~$0.01/hr` Standard charge; keep `$0.00/hr` `egt-coppergate26`, `rg-coppergate`, `acrcoppergate26`, and `cosmos-coppergate26`. Re-run `setup-servicebus.sh` when resuming Module 9. | `$0.00/hr` |

**Optional Pause-Only Cleanup (run ONLY if pausing the course for days):**

*Linux / macOS (Bash):*
```bash
az servicebus namespace delete -g "$RG" -n "$SB" --only-show-errors
az servicebus namespace list -g "$RG" --query "[].name" -o tsv --only-show-errors
```

*Windows (PowerShell):*
```powershell
az servicebus namespace delete -g $env:RG -n $env:SB --only-show-errors
az servicebus namespace list -g $env:RG --query "[].name" -o tsv --only-show-errors
```

---

## Self-Check Answers (Recall & Exam Drills)

- **Recall (`08-03`, Belief `B14`):** Replacing Service Bus with Event Grid for Monday's 600 heavy manifest jobs breaks under load because Event Grid is a push router without `PEEK_LOCK` or a replayable broker dead-letter queue — slow workers get hammered by exponential push retries (up to 24h / 30 attempts) until events expire or dump to a static Storage blob. Pairing **Event Grid -> Service Bus Queue** (`tariff-alerts`) gives you instant push routing plus durable worker-paced pull buffering.
- **Drill 1 (Answer: Option B):** `Standard` tier + `disableLocalAuth: true` + `DefaultAzureCredential` + `PEEK_LOCK` + bounded `MaxDeliveryCount` + send-before-complete `DLQ` replay satisfies Belief `B13`, Tariq Mansour's zero-SAS-key rule, and future topic support. Option A fails (`Basic` lacks topics, SAS keys violate compliance, `RECEIVE_AND_DELETE` drops crashed work); Option C fails (local container disk vanishes on restarts, skipping `PEEK_LOCK` drops in-flight work).
- **Drill 2 (Answer: Option C):** `Standard` tier + `$Default` retained ONLY on `sub-compliance-audit` + `$Default` deleted on filtered subscriptions + fast `CorrelationFilter` for Rotterdam + `SqlFilter` with SQL action (`SET tier = 'urgent'`) on application properties for urgent cold cargo. Option A fails (leaving `$Default` matches `1=1` and filters never inspect JSON bodies); Option B fails (`Basic` has no topics and `CorrelationFilter` cannot execute SQL actions).
- **Drill 3 (Answer: Option A):** Event Grid (`CloudEvents 1.0`, exponential retries, Storage blob dead-letter) for reactive tariff alerts + Service Bus Queue for 600 heavy manifests + Service Bus Topic for multi-team filtered fan-out + Redis Streams consumer groups for sub-millisecond in-memory handoffs. Option B repeats Belief `B14`; Option C drops offline worker messages on ephemeral `Redis Pub/Sub` and lacks worker-paced buffering for heavy jobs.
