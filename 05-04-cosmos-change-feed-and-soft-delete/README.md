# Lesson 05-04: React to Document Changes Automatically with the Change Feed

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/cosmos` against your live serverless Cosmos DB account
(`cosmos-coppergate26`, with the DiskANN-indexed `incidents` container seeded with `INC-401`,
`INC-402`, and `INC-403` from Lesson `05-03`).

Copy `change_feed_worker.py`, `soft_delete_demo.py`, and `enable-ttl.sh` into `~/coppergate/cosmos`
before Step 1.

Set your working folder, virtual environment, and environment variables before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/cosmos && source .venv/bin/activate
export RG="rg-coppergate"
export COSMOS_ACCOUNT="cosmos-coppergate26"
export COSMOS_ENDPOINT=$(az cosmosdb show -g "$RG" -n "$COSMOS_ACCOUNT" \
  --query documentEndpoint --only-show-errors -o tsv)
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\cosmos"
.\.venv\Scripts\Activate.ps1
$env:RG = "rg-coppergate"
$env:COSMOS_ACCOUNT = "cosmos-coppergate26"
$env:COSMOS_ENDPOINT = az cosmosdb show -g $env:RG -n $env:COSMOS_ACCOUNT `
  --query documentEndpoint --only-show-errors -o tsv
```

---

## Step 1: Poll the Change Feed with a continuation token and refresh embeddings on edit

Run `change_feed_worker.py`. It first drains the Change Feed from `"Beginning"` to bookmark the
container's current position inside `.cf-token.json` (never printing the raw opaque token), then
updates Rotterdam incident `INC-401` with the EU tariff `T-302` surcharge jump to `6.2%`, and polls
again using the saved continuation token so only the single modified incident is emitted and
re-embedded:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python change_feed_worker.py
```

Expected output:
```text
poll 1 (Beginning): events=3 token_saved=True
poll 2: events=1 re-embed INC-401 dims=8 v0=0.58
```

---

## Step 2: Test a hard delete (`delete_item`) against the default Change Feed

Run `soft_delete_demo.py hard`. It inserts a temporary Rotterdam test incident (`INC-499`), polls
the Change Feed to prove `INC-499` is emitted (`events: 1`) and advances `.cf-token.json`, then
hard-deletes `INC-499` with `delete_item` and polls again with the saved continuation token:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python soft_delete_demo.py hard
```

Expected output:
```text
insert INC-499      -> events: 1
hard_delete INC-499 -> events: 0
```

Notice why downstream AI indexes go stale on hard delete: default **Latest Version** Change Feed
only emits live inserts and updates. Once `delete_item` removes a document, it returns `events: 0`.

---

## Step 3: Enable per-item TTL (`--ttl -1`) on `incidents` without touching DiskANN

Enable container-level TTL set to `-1` (**On, no default**): existing incidents (`INC-401`,
`INC-402`, `INC-403`) never expire automatically, while any soft-delete tombstone carrying a
per-item `"ttl"` field is purged automatically after that many seconds. Updating `--ttl -1`
preserves your existing DiskANN vector index and vector embedding policy intact.

**Linux / macOS (Bash):**
```bash
bash enable-ttl.sh
```

**Windows (PowerShell):**
```powershell
az cosmosdb sql container update -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate `
  -n incidents --ttl -1 --only-show-errors -o none

$Q = "{container:resource.id,defaultTtl:resource.defaultTtl,vecIndex:resource.indexingPolicy.vectorIndexes[0].type}"
az cosmosdb sql container show -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate `
  -n incidents --query $Q --only-show-errors -o yaml
```

Expected YAML confirmation:
```yaml
container: incidents
defaultTtl: -1
vecIndex: diskANN
```

---

## Step 4: Upsert a soft-delete tombstone with `ttl: 120` and verify Change Feed delivery

Run `soft_delete_demo.py soft` to upsert soft-delete tombstone `INC-498` (`"deleted": True`,
`"ttl": 120`) and poll with `.cf-token.json`:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python soft_delete_demo.py soft
```

Expected output:
```text
soft_delete INC-498 (deleted=True, ttl=120)
```

Because a soft delete is an upsert, the default Change Feed emits `INC-498` immediately so
downstream vector indexes and caches evict it right away, and Cosmos DB purges the tombstone
automatically after `120` seconds (the background TTL purge itself emits zero extra events).

> **Cost note:** Serverless `cosmos-coppergate26` costs `$0.00/hr` when idle. Keep it live in
> `rg-coppergate` as **Coppergate Freight Platform v5**; you will connect Azure Functions triggers
> to it later.

---

## Change Feed mode & removal pattern quick reference

| Pattern / Mode | Emits hard deletes? | Replay from `"Beginning"`? | Account requirement | Best workload |
|---|---|---|---|---|
| `LatestVersion` + continuation token | No | Yes (`Beginning`, point-in-time, `Now`) | Any Cosmos DB for NoSQL account (including serverless) | Incremental embedding refresh, cache sync, index rebuilds |
| `LatestVersion` + soft delete (`deleted: true`, `ttl`) | Via tombstone upsert | Yes | Any account with container `--ttl -1` | Propagating removals to AI vector indexes & caches with auto-purge |
| `AllVersionsAndDeletes` | Yes (explicit deletes & TTL) | No (`Now` or continuation token only) | Continuous Backup enabled (7- or 30-day retention window) | Compliance & audit logs needing every intermediate write and hard delete |
