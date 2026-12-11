# Lesson 08-02: Fan Out AI Workflows with Service Bus Topics, Subscriptions, and Filters

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/messaging` using the live Entra-only `Standard` namespace
`sb-coppergate26` (`rg-coppergate`, `swedencentral`) and Python virtual environment `.venv`
created in Lesson 08-01.

> **Tier requirement:** Service Bus **topics and subscriptions** require the **`Standard`** or
> **`Premium`** tier. The `Basic` tier supports queues only.

Copy `filter-rules.sh` and `sb_topic_fanout.py` into `~/coppergate/messaging` and activate your
virtual environment before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/messaging && source .venv/bin/activate
export RG="rg-coppergate"
export SB_NAMESPACE="sb-coppergate26"
export TOP="shipment-events"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\messaging"
.\.venv\Scripts\Activate.ps1
$env:RG = "rg-coppergate"
$env:SB_NAMESPACE = "sb-coppergate26"
$env:TOP = "shipment-events"
```

---

## Step 1: Create topic `shipment-events`, three subscriptions, and property filter rules

Create topic `shipment-events` and three independent subscriptions:
- `sub-cold-priority` — **SQL filter** (`cold_chain = true AND risk_score >= 0.80`) plus a **SQL action** (`SET tier = 'urgent'`) that stamps `tier=urgent` inside the broker.
- `sub-rotterdam-ops` — **Correlation filter** (`--filter-type CorrelationFilter --label RTM --correlation-filter port_code=RTM`) using fast hash-table exact matching.
- `sub-compliance-audit` — keeps the built-in **`$Default`** (`1=1` TrueFilter) rule to capture every shipment independently for compliance auditing.

> **Critical `$Default` rule gotcha:** Every new subscription starts with a built-in `$Default`
> (`1=1`) rule. Because Service Bus evaluates all rules on a subscription with a logical **OR**,
> delete `'$Default'` (single-quoted so your shell does not expand `$Default`) on every filtered
> subscription, or all messages will bypass your custom filter.

**Linux / macOS (Bash):**
```bash
bash filter-rules.sh

for S in sub-cold-priority sub-rotterdam-ops sub-compliance-audit; do
  echo "$S:"
  az servicebus topic subscription rule list -g "$RG" --namespace-name "$SB_NAMESPACE" \
    --topic-name "$TOP" --subscription-name "$S" --only-show-errors -o yaml \
    --query "[].{rule:name,type:filterType,expr:sqlFilter.sqlExpression || correlationFilter.label}"
done
```

**Windows (PowerShell):**
```powershell
az servicebus topic create -g $env:RG --namespace-name $env:SB_NAMESPACE -n $env:TOP `
  --only-show-errors -o none

foreach ($S in @("sub-cold-priority", "sub-rotterdam-ops", "sub-compliance-audit")) {
  az servicebus topic subscription create -g $env:RG --namespace-name $env:SB_NAMESPACE `
    --topic-name $env:TOP -n $S --only-show-errors -o none
}

foreach ($S in @("sub-cold-priority", "sub-rotterdam-ops")) {
  az servicebus topic subscription rule delete -g $env:RG --namespace-name $env:SB_NAMESPACE `
    --topic-name $env:TOP --subscription-name $S -n '$Default' --only-show-errors 2>$null
}

az servicebus topic subscription rule create -g $env:RG --namespace-name $env:SB_NAMESPACE `
  --topic-name $env:TOP --subscription-name sub-cold-priority -n cold-high-risk `
  --filter-sql-expression "cold_chain = true AND risk_score >= 0.80" `
  --action-sql-expression "SET tier = 'urgent'" --only-show-errors -o none

az servicebus topic subscription rule create -g $env:RG --namespace-name $env:SB_NAMESPACE `
  --topic-name $env:TOP --subscription-name sub-rotterdam-ops -n rotterdam-port `
  --filter-type CorrelationFilter --label RTM --correlation-filter port_code=RTM `
  --only-show-errors -o none

foreach ($S in @("sub-cold-priority", "sub-rotterdam-ops", "sub-compliance-audit")) {
  Write-Output "${S}:"
  az servicebus topic subscription rule list -g $env:RG --namespace-name $env:SB_NAMESPACE `
    --topic-name $env:TOP --subscription-name $S --only-show-errors -o yaml `
    --query "[].{rule:name,type:filterType,expr:sqlFilter.sqlExpression || correlationFilter.label}"
}
```

Expected output:
```yaml
sub-cold-priority:
- expr: cold_chain = true AND risk_score >= 0.80
  rule: cold-high-risk
  type: SqlFilter
sub-rotterdam-ops:
- expr: RTM
  rule: rotterdam-port
  type: CorrelationFilter
sub-compliance-audit:
- expr: 1=1
  rule: $Default
  type: SqlFilter
```

---

## Step 2: Trace single shipment `CG-4821` across all three subscriptions

Publish only Rotterdam cold-chain vaccine manifest `CG-4821` (`$42,000`, `port_code=RTM`,
`cold_chain=True`, `risk_score=0.92`, `subject=RTM`) once onto `shipment-events` and read each
subscription independently:

**Linux / macOS (Bash):**
```bash
export SERVICE_BUS_FQDN="${SB_NAMESPACE}.servicebus.windows.net"
python sb_topic_fanout.py CG-4821
```

**Windows (PowerShell):**
```powershell
$env:SERVICE_BUS_FQDN = "$($env:SB_NAMESPACE).servicebus.windows.net"
python sb_topic_fanout.py CG-4821
```

Expected output:
```text
sub-cold-priority    count=1: CG-4821(RTM,urgent)
sub-rotterdam-ops    count=1: CG-4821(RTM,-)
sub-compliance-audit count=1: CG-4821(RTM,-)
```

Notice two behaviors:
1. Completing `CG-4821` on `sub-cold-priority` does **not** remove it from `sub-rotterdam-ops` or `sub-compliance-audit` — each subscription receives its own independent copy.
2. The SQL action `SET tier = 'urgent'` stamped `tier=urgent` only onto `sub-cold-priority`'s copy, while the other two copies remain untouched (`-`).

---

## Step 3: Run the full three-shipment wave and verify clean drain

Publish all three Coppergate Freight shipments together — `CG-4821` (Rotterdam cold-chain,
`$42,000`, `risk_score=0.92`), `CG-4823` (Rotterdam dry cargo, `$14,000`, `risk_score=0.25`), and
`CG-4824` (Hamburg cold biologics, `$31,000`, `risk_score=0.88`) — then verify all three
subscriptions drained back to `active: 0` and `dlq: 0`:

**Linux / macOS (Bash):**
```bash
python sb_topic_fanout.py

az servicebus topic subscription list -g "$RG" --namespace-name "$SB_NAMESPACE" \
  --topic-name "$TOP" --only-show-errors -o yaml \
  --query "[].{sub:name,active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

**Windows (PowerShell):**
```powershell
python sb_topic_fanout.py

az servicebus topic subscription list -g $env:RG --namespace-name $env:SB_NAMESPACE `
  --topic-name $env:TOP --only-show-errors -o yaml `
  --query "[].{sub:name,active:countDetails.activeMessageCount,dlq:countDetails.deadLetterMessageCount}"
```

Expected output:
```text
sub-cold-priority    count=2: CG-4821(RTM,urgent) CG-4824(HAM,urgent)
sub-rotterdam-ops    count=2: CG-4821(RTM,-) CG-4823(RTM,-)
sub-compliance-audit count=3: CG-4821(RTM,-) CG-4823(RTM,-) CG-4824(HAM,-)
- active: 0
  dlq: 0
  sub: sub-cold-priority
- active: 0
  dlq: 0
  sub: sub-compliance-audit
- active: 0
  dlq: 0
  sub: sub-rotterdam-ops
```

---

## Key Exam AI-200 Rules to Remember

- **Queue vs. Topic:** Use a **Queue** for point-to-point competing consumers (each job runs once). Use a **Topic + Subscriptions** when one message must fan out independently to multiple teams or services.
- **Filter choice:** Prefer a **Correlation filter** (fast hash-table exact match on `subject`/`label`, `correlation_id`, `content_type`, or exact custom `application_properties`) whenever exact equality is enough. Use a **SQL filter** when you need `AND`/`OR`, numeric comparisons (`risk_score >= 0.80`), `IN`/`LIKE`, or **SQL actions** (`SET tier = 'urgent'`). Keep **Boolean `TrueFilter` (`$Default`, `1=1`)** for catch-all audit logs (or `FalseFilter` `1=0` to mute a subscription temporarily).
- **Properties only:** Subscription filters evaluate **system properties and `application_properties` only** — they never inspect the JSON message body.
- **Tier check:** Topics and subscriptions require **`Standard`** or **`Premium`** (`Basic` supports queues only).

---

## Continuity Note

Keep `sb-coppergate26` (`Standard`, `swedencentral`, ~$0.01/hr) and `~/coppergate/messaging/.venv`
live — the upcoming Event Grid comparison and Python v2 Azure Functions Service Bus trigger labs
continue directly from this namespace.
