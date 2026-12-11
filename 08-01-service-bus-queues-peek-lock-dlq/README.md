# Lesson 08-01: Queue Reliable AI Jobs and Handle Dead-Letter Queues in Azure Service Bus

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/messaging` against your `rg-coppergate` resource group
in `swedencentral`.

Copy `setup-servicebus.sh`, `sb_queue_worker.py`, and `dlq_replay.py` into
`~/coppergate/messaging` before Step 1. Because Service Bus namespace names are globally
unique across Azure (`<name>.servicebus.windows.net`), choose a unique lowercase name for
`SB_NAMESPACE` if `sb-coppergate26` is already taken (for example, adding your initials or
digits).

Set your working folder and variables before Step 1:

**Linux / macOS (Bash):**
```bash
mkdir -p ~/coppergate/messaging && cd ~/coppergate/messaging
export RG="rg-coppergate"
export LOC="swedencentral"
export SB_NAMESPACE="sb-coppergate26"
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\messaging" | Out-Null
Set-Location "$HOME\coppergate\messaging"
$env:RG = "rg-coppergate"
$env:LOC = "swedencentral"
$env:SB_NAMESPACE = "sb-coppergate26"
```

---

## Step 1: Install the Python SDKs and provision an Entra-only Standard Service Bus namespace

Create a clean Python virtual environment, install `azure-servicebus` and `azure-identity`,
and create a `Standard` tier Azure Service Bus namespace with `--disable-local-auth true`
so shared access keys (SAS) are blocked completely:

**Linux / macOS (Bash):**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check azure-servicebus azure-identity

az servicebus namespace create -g "$RG" -n "$SB_NAMESPACE" -l "$LOC" \
  --sku Standard --disable-local-auth true --only-show-errors -o none

az servicebus namespace show -g "$RG" -n "$SB_NAMESPACE" --only-show-errors -o yaml \
  --query "{sku:sku.name,noLocalAuth:disableLocalAuth,state:provisioningState}"
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -q --disable-pip-version-check azure-servicebus azure-identity

az servicebus namespace create -g $env:RG -n $env:SB_NAMESPACE -l $env:LOC `
  --sku Standard --disable-local-auth true --only-show-errors -o none

az servicebus namespace show -g $env:RG -n $env:SB_NAMESPACE --only-show-errors -o yaml `
  --query "{sku:sku.name,noLocalAuth:disableLocalAuth,state:provisioningState}"
```

> **Note:** Namespace creation typically takes 45 to 75 seconds. Choosing `Standard` (~$0.01/hr)
> supports both queues here and topics/subscriptions later in Module 8.

---

## Step 2: Create queue `manifests` and assign passwordless RBAC

Create the `manifests` queue with `--max-delivery-count 3` (Azure's default is `10`; `3` lets
us observe automatic dead-lettering in seconds) and `--lock-duration PT30S`, then grant your
signed-in Entra ID account the **Azure Service Bus Data Owner** role scoped to the namespace:

**Linux / macOS (Bash):**
```bash
az servicebus queue create -g "$RG" --namespace-name "$SB_NAMESPACE" -n manifests \
  --max-delivery-count 3 --lock-duration PT30S --only-show-errors -o none

SB_ID=$(az servicebus namespace show -g "$RG" -n "$SB_NAMESPACE" \
  --query id -o tsv --only-show-errors)
USER_ID=$(az ad signed-in-user show --query id -o tsv --only-show-errors)

az role assignment create --role "Azure Service Bus Data Owner" \
  --scope "$SB_ID" --assignee-object-id "$USER_ID" \
  --assignee-principal-type User --only-show-errors -o none

az servicebus queue show -g "$RG" --namespace-name "$SB_NAMESPACE" -n manifests \
  --only-show-errors -o yaml \
  --query "{queue:name,lock:lockDuration,maxDeliveries:maxDeliveryCount}"

COUNT=$(az role assignment list --scope "$SB_ID" \
  --assignee-object-id "$USER_ID" --role "Azure Service Bus Data Owner" \
  --query "length(@)" -o tsv --only-show-errors)
echo "rbac_owner_count: $COUNT"
```

**Windows (PowerShell):**
```powershell
az servicebus queue create -g $env:RG --namespace-name $env:SB_NAMESPACE -n manifests `
  --max-delivery-count 3 --lock-duration PT30S --only-show-errors -o none

$SB_ID = az servicebus namespace show -g $env:RG -n $env:SB_NAMESPACE `
  --query id -o tsv --only-show-errors
$USER_ID = az ad signed-in-user show --query id -o tsv --only-show-errors

az role assignment create --role "Azure Service Bus Data Owner" `
  --scope $SB_ID --assignee-object-id $USER_ID `
  --assignee-principal-type User --only-show-errors -o none

az servicebus queue show -g $env:RG --namespace-name $env:SB_NAMESPACE -n manifests `
  --only-show-errors -o yaml `
  --query "{queue:name,lock:lockDuration,maxDeliveries:maxDeliveryCount}"

$COUNT = az role assignment list --scope $SB_ID `
  --assignee-object-id $USER_ID --role "Azure Service Bus Data Owner" `
  --query "length(@)" -o tsv --only-show-errors
Write-Output "rbac_owner_count: $COUNT"
```

You can also run Steps 1 and 2 together on Linux or macOS with `bash setup-servicebus.sh`.
Wait about 15 to 20 seconds after assigning RBAC before running Python for the first time.

---

## Step 3: Run the `PEEK_LOCK` worker for crash recovery and poison-pill isolation

Export `SERVICE_BUS_FQDN` and run `sb_queue_worker.py` to send valid vaccine manifest
`CG-4821`, transient-crash test `CG-4822`, and malformed poison manifest `CG-9904` (missing
`hs_code`), then check live queue active and dead-letter counts:

**Linux / macOS (Bash):**
```bash
export SERVICE_BUS_FQDN="${SB_NAMESPACE}.servicebus.windows.net"
python sb_queue_worker.py

az servicebus queue show -g "$RG" --namespace-name "$SB_NAMESPACE" -n manifests \
  --only-show-errors -o yaml \
  --query "{active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Windows (PowerShell):**
```powershell
$env:SERVICE_BUS_FQDN = "$($env:SB_NAMESPACE).servicebus.windows.net"
python sb_queue_worker.py

az servicebus queue show -g $env:RG --namespace-name $env:SB_NAMESPACE -n manifests `
  --only-show-errors -o yaml `
  --query "{active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

Expected output:
```text
completed CG-4821 attempt=1 (hs=3002.41)
abandoned CG-4822 attempt=1 (crash)
recovered CG-4822 attempt=2 (hs=3004.90)
abandoned CG-9904 attempt=1 (missing hs_code)
abandoned CG-9904 attempt=2 (missing hs_code)
abandoned CG-9904 attempt=3 (missing hs_code)
active: 0
dlq: 1
```

---

## Step 4: Inspect the dead-letter queue, patch `CG-9904`, and replay safely

Run `dlq_replay.py` to read `CG-9904` from `ServiceBusSubQueue.DEAD_LETTER`, inspect
`dead_letter_reason` (`MaxDeliveryCountExceeded`) and `dead_letter_error_description`, patch
its missing `hs_code` to `3002.20`, re-enqueue onto `manifests` before completing the DLQ copy,
process the repaired message, and verify both counts return to zero:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python dlq_replay.py
```

Expected output:
```text
dlq_read CG-9904 reason=MaxDeliveryCountExceeded
dlq_err  Message could not be consumed after 3 delivery attempts.
replayed CG-9904 hs=3002.20
cleared  CG-9904 hs=3002.20
manifests: active_count=0 dlq_count=0
```

---

## Continuity & Cost Control Note

- **Keep `sb-coppergate26` live** (`Standard`, `swedencentral`, ~$0.01/hr) along with queue
  `manifests` and `~/coppergate/messaging/.venv` — the upcoming Service Bus topics &
  subscriptions lab and the Azure Functions Service Bus trigger lab build directly on this
  exact namespace.
- When you finish Modules 8 and 9, delete the namespace cleanly with:
  ```bash
  az servicebus namespace delete -g rg-coppergate -n "$SB_NAMESPACE" --only-show-errors
  ```
