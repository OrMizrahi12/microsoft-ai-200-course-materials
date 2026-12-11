# Lesson 08-03: Route Reactive Domain Events with Azure Event Grid, Filters, and Retries

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/messaging` using the live Entra-only `Standard` Service Bus
namespace `sb-coppergate26` (`rg-coppergate`, `swedencentral`) and Python virtual environment
`.venv` created in Lesson 08-01.

> **Cost note:** An Azure Event Grid Custom Topic has **$0.00/hr idle cost** (pay-per-operation,
> with 100,000 operations/month free). All authentication in this lab uses passwordless Microsoft
> Entra ID (`disableLocalAuth: true`) and System-Assigned Managed Identity delivery — zero access
> keys or connection strings.

Copy `eg-subscription-setup.sh` and `eg_publish.py` into `~/coppergate/messaging` and activate
your virtual environment before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/messaging && source .venv/bin/activate
export RG="rg-coppergate"
export SB="sb-coppergate26"
export EG="egt-coppergate26"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\messaging"
.\.venv\Scripts\Activate.ps1
$env:RG = "rg-coppergate"
$env:SB = "sb-coppergate26"
$env:EG = "egt-coppergate26"
```

---

## Step 1: Install `azure-eventgrid`, create Entra-only topic `egt-coppergate26`, and attach filtered subscription `tariff-rtm`

This step:
1. Installs the Python `azure-eventgrid` SDK into `.venv`.
2. Creates queue `tariff-alerts` on `sb-coppergate26` as the durable push destination.
3. Creates custom topic `egt-coppergate26` in `swedencentral` using **CloudEvents 1.0**
   (`--input-schema cloudeventschemav1_0`) with a System-Assigned Managed Identity
   (`--identity systemassigned`) and disables shared access keys (`properties.disableLocalAuth=true`).
4. Assigns `"EventGrid Data Sender"` to your signed-in user on `egt-coppergate26` and
   `"Azure Service Bus Data Sender"` to `egt-coppergate26`'s Managed Identity on `tariff-alerts`.
5. Creates event subscription `tariff-rtm` using Managed Identity delivery
   (`--delivery-identity systemassigned --delivery-identity-endpoint-type servicebusqueue`),
   `--event-delivery-schema cloudeventschemav1_0`, three filters (`--included-event-types Coppergate.Tariff.Updated`,
   `--subject-begins-with /tariffs/RTM/`, `--advanced-filter data.cold_chain BoolEquals true`),
   and exponential retry limits (`--max-delivery-attempts 30 --event-ttl 1440`).

> **CLI flag note:** Assign `"Azure Service Bus Data Sender"` to the Event Grid topic's Managed
> Identity **before** creating the event subscription and wait ~20 seconds for RBAC propagation.
> On Azure CLI 2.94, use `--identity systemassigned` on `az eventgrid topic create` and
> `BoolEquals` for boolean advanced filters.

**Linux / macOS (Bash):**
```bash
pip install -q --disable-pip-version-check azure-eventgrid
bash eg-subscription-setup.sh

T=$(az eventgrid topic show -g "$RG" -n "$EG" --query id -o tsv --only-show-errors)
az eventgrid topic show -g "$RG" -n "$EG" --only-show-errors -o yaml \
  --query "{state:provisioningState,schema:inputSchema,noLocalAuth:disableLocalAuth,identity:identity.type}"
az eventgrid event-subscription show -n tariff-rtm --source-resource-id "$T" \
  --only-show-errors -o yaml \
  --query "{state:provisioningState,schema:eventDeliverySchema,type:filter.includedEventTypes[0],prefix:filter.subjectBeginsWith,advKey:filter.advancedFilters[0].key}"
```

**Windows (PowerShell):**
```powershell
pip install -q --disable-pip-version-check azure-eventgrid

$Q = az servicebus queue create -g $env:RG --namespace-name $env:SB -n tariff-alerts `
  --query id -o tsv --only-show-errors
az eventgrid topic create -g $env:RG -n $env:EG -l swedencentral `
  --input-schema cloudeventschemav1_0 --identity systemassigned --only-show-errors -o none
$T = az eventgrid topic show -g $env:RG -n $env:EG --query id -o tsv --only-show-errors
$P = az eventgrid topic show -g $env:RG -n $env:EG --query identity.principalId -o tsv --only-show-errors
$U = az ad signed-in-user show --query id -o tsv --only-show-errors
az rest -m patch -u "$T?api-version=2025-02-15" --body '{"properties":{"disableLocalAuth":true}}' --only-show-errors -o none

az role assignment create --role "EventGrid Data Sender" --scope $T `
  --assignee-object-id $U --assignee-principal-type User --only-show-errors -o none
az role assignment create --role "Azure Service Bus Data Sender" --scope $Q `
  --assignee-object-id $P --assignee-principal-type ServicePrincipal --only-show-errors -o none
Start-Sleep -Seconds 20

az eventgrid event-subscription create -n tariff-rtm --source-resource-id $T `
  --event-delivery-schema cloudeventschemav1_0 --delivery-identity systemassigned `
  --delivery-identity-endpoint $Q --delivery-identity-endpoint-type servicebusqueue `
  --event-ttl 1440 --max-delivery-attempts 30 `
  --included-event-types Coppergate.Tariff.Updated --subject-begins-with /tariffs/RTM/ `
  --advanced-filter data.cold_chain BoolEquals true --only-show-errors -o none

az eventgrid topic show -g $env:RG -n $env:EG --only-show-errors -o yaml `
  --query "{state:provisioningState,schema:inputSchema,noLocalAuth:disableLocalAuth,identity:identity.type}"
az eventgrid event-subscription show -n tariff-rtm --source-resource-id $T --only-show-errors -o yaml `
  --query "{state:provisioningState,schema:eventDeliverySchema,type:filter.includedEventTypes[0],prefix:filter.subjectBeginsWith,advKey:filter.advancedFilters[0].key}"
```

Expected output:
```yaml
identity: SystemAssigned
noLocalAuth: true
schema: CloudEventSchemaV1_0
state: Succeeded
advKey: data.cold_chain
prefix: /tariffs/RTM/
schema: CloudEventSchemaV1_0
state: Succeeded
type: Coppergate.Tariff.Updated
```

---

## Step 2: Publish three CloudEvents and verify 3-to-1 server-side filtering

`eg_publish.py` imports `CloudEvent` from `azure.core.messaging` and `EventGridPublisherClient`
from `azure.eventgrid`, authenticates passwordlessly via `DefaultAzureCredential`, and sends
three distinct CloudEvents in one batch:
1. `evt-t302-001` — `Coppergate.Tariff.Updated`, subject `/tariffs/RTM/T-302`, `cold_chain=True`, `rate=0.075` (**matches** all three filter rules -> delivered to `tariff-alerts`).
2. `evt-t401-002` — `Coppergate.Tariff.Updated`, subject `/tariffs/HAM/T-401`, `cold_chain=True`, `rate=0.041` (**filtered out** by `--subject-begins-with /tariffs/RTM/`).
3. `evt-cg4821-003` — `Coppergate.Manifest.Archived`, subject `/tariffs/RTM/CG-4821`, `cold_chain=True` (**filtered out** by `--included-event-types Coppergate.Tariff.Updated`).

**Linux / macOS (Bash):**
```bash
export EVENTGRID_ENDPOINT=$(az eventgrid topic show -g "$RG" -n "$EG" \
  --query endpoint -o tsv --only-show-errors)
export SERVICE_BUS_FQDN="${SB}.servicebus.windows.net"
python eg_publish.py
```

**Windows (PowerShell):**
```powershell
$env:EVENTGRID_ENDPOINT = az eventgrid topic show -g $env:RG -n $env:EG `
  --query endpoint -o tsv --only-show-errors
$env:SERVICE_BUS_FQDN = "$($env:SB).servicebus.windows.net"
python eg_publish.py
```

Expected output:
```text
sent=3
delivered=1
id=evt-t302-001 spec=1.0 type=Coppergate.Tariff.Updated
subject=/tariffs/RTM/T-302 rate=0.075 key=tariff:T-302
```

---

## Step 3: Compare live Event Grid push retries against Service Bus pull queues

Inspect the live Event Grid subscription `tariff-rtm` directly alongside Service Bus queue
`manifests` (from Lesson 08-01) and drained queue `tariff-alerts`:

**Linux / macOS (Bash):**
```bash
T=$(az eventgrid topic show -g "$RG" -n "$EG" --query id -o tsv --only-show-errors)
echo "# Event Grid subscription tariff-rtm:"
az eventgrid event-subscription show -n tariff-rtm --source-resource-id "$T" \
  --only-show-errors -o yaml \
  --query "{attempts:retryPolicy.maxDeliveryAttempts,ttlMin:retryPolicy.eventTimeToLiveInMinutes,deadLetterBlob:deadLetterDestination}"
echo "# Service Bus queue manifests (08-01):"
az servicebus queue show -g "$RG" --namespace-name "$SB" -n manifests \
  --only-show-errors -o yaml \
  --query "{lock:lockDuration,maxDeliveries:maxDeliveryCount,dlq:countDetails.deadLetterMessageCount}"
echo "# Service Bus queue tariff-alerts (drained):"
az servicebus queue show -g "$RG" --namespace-name "$SB" -n tariff-alerts \
  --only-show-errors -o yaml \
  --query "{active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Windows (PowerShell):**
```powershell
$T = az eventgrid topic show -g $env:RG -n $env:EG --query id -o tsv --only-show-errors
Write-Output "# Event Grid subscription tariff-rtm:"
az eventgrid event-subscription show -n tariff-rtm --source-resource-id $T --only-show-errors -o yaml `
  --query "{attempts:retryPolicy.maxDeliveryAttempts,ttlMin:retryPolicy.eventTimeToLiveInMinutes,deadLetterBlob:deadLetterDestination}"
Write-Output "# Service Bus queue manifests (08-01):"
az servicebus queue show -g $env:RG --namespace-name $env:SB -n manifests --only-show-errors -o yaml `
  --query "{lock:lockDuration,maxDeliveries:maxDeliveryCount,dlq:countDetails.deadLetterMessageCount}"
Write-Output "# Service Bus queue tariff-alerts (drained):"
az servicebus queue show -g $env:RG --namespace-name $env:SB -n tariff-alerts --only-show-errors -o yaml `
  --query "{active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

Expected output:
```yaml
# Event Grid subscription tariff-rtm:
attempts: 30
deadLetterBlob: null
ttlMin: 1440
# Service Bus queue manifests (08-01):
dlq: 0
lock: PT30S
maxDeliveries: 3
# Service Bus queue tariff-alerts (drained):
active: 0
dlq: 0
```

---

## Key Exam AI-200 Rules to Remember

- **Event Grid vs. Service Bus (not interchangeable):**
  - Use **Azure Event Grid** for **push-based, reactive state-change notifications** ("a tariff changed", "a blob was uploaded") with subject/type/advanced filtering and zero polling.
  - Use **Azure Service Bus Queue** for **pull-based reliable work items and commands** needing worker-paced backpressure, `PEEK_LOCK`, FIFO sessions, transactions, and a replayable broker dead-letter queue.
  - Use **Azure Service Bus Topic + Subscriptions** when one durable work message must fan out independently to multiple worker groups with SQL or correlation filters.
  - **Pair them** (`Event Grid -> Service Bus Queue`) when you want reactive event filtering plus durable buffered pull processing.
- **Schemas:** Prefer CNCF **CloudEvents 1.0** (`cloudeventschemav1_0`) for cross-platform interoperability; use native **Event Grid Schema** only for legacy Azure-only endpoints.
- **Retries and dead-lettering:** Event Grid retries failed push deliveries with exponential backoff up to **30 attempts or 24 hours (`1440` minutes)** — whichever limit is reached first. To preserve undeliverable events instead of dropping them after expiry, attach an **Azure Storage blob container** dead-letter destination (using Managed Identity with `--deadletter-identity systemassigned`).

---

## Continuity Note

Keep both `egt-coppergate26` (`$0.00/hr` idle) and `sb-coppergate26` (`Standard`, `swedencentral`)
plus `~/coppergate/messaging/.venv` live — upcoming serverless trigger labs connect directly to
these messaging resources.
