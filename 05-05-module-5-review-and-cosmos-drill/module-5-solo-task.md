# Module 5 Solo Task: Serverless Cosmos DB Optimization, Vector Search, and Soft-Delete Verification

Using your existing `rg-coppergate` resource group and live serverless `cosmos-coppergate26` account in `swedencentral` (with `EnableServerless EnableNoSQLVectorSearch`, `Session` consistency, and Data Plane RBAC `Cosmos DB Built-in Data Contributor`), create a selective-indexed container (`drill_incidents`, `/portCode`) with `/rawNotes/?` and `/embedding/*` excluded from range indexing, a `diskANN` vector index on `/embedding`, and per-item expiry enabled (`--ttl -1`); run one point read versus SQL query Request Unit comparison proving the ~2.8x gap (`1.00 RU` vs `~2.82 RU`), run one port-filtered `VectorDistance` query confirming Rotterdam precedent `INC-401` ranks first ahead of dry-cargo `INC-403` while blocking Hamburg `INC-402`, and prove hard-deleting temporary `INC-499` emits `events: 0` on the default `LatestVersion` Change Feed while upserting soft-delete tombstone `INC-498` (`deleted=True`, `ttl=120`) emits immediately; keep serverless `cosmos-coppergate26` live afterward at `$0.00/hr` idle (removing only the temporary `drill_incidents` container if desired); you are done when your terminal shows `vecIndex: diskANN` and `defaultTtl: -1`, `point_read: 1.00 RU` beside `sql_query: ~2.82 RU`, Rotterdam `INC-401` ranked `#1`, `hard_delete INC-499 -> events: 0` directly beside `soft_delete INC-498 (deleted=True, ttl=120)`, and `cosmos-coppergate26` active in `swedencentral`.

---

## Prerequisites

- Active Azure CLI login (`az login`) targeting your subscription with `rg-coppergate` and live serverless `cosmos-coppergate26` from Lessons `05-01`–`05-04`.
- Python virtual environment (`~/coppergate/cosmos/.venv`) with `azure-cosmos` and `azure-identity` installed.
- Set environment variables in your shell:

**Linux / macOS (Bash):**
```bash
export RG="rg-coppergate"
export ACCT="cosmos-coppergate26"
export COSMOS_ENDPOINT="https://${ACCT}.documents.azure.com:443/"
```

**Windows (PowerShell):**
```powershell
$env:RG = "rg-coppergate"
$env:ACCT = "cosmos-coppergate26"
$env:COSMOS_ENDPOINT = "https://$($env:ACCT).documents.azure.com:443/"
```

---

## Step 1: Create a Selective-Indexed, DiskANN, Per-Item-TTL Container

Save `drill-vector-policy.json`:
```json
{
  "vectorEmbeddings": [
    {
      "path": "/embedding",
      "dataType": "float32",
      "distanceFunction": "cosine",
      "dimensions": 8
    }
  ]
}
```

Save `drill-index-policy.json` (excludes both `/rawNotes/?` and `/embedding/*` from range indexing while attaching `diskANN`):
```json
{
  "indexingMode": "consistent",
  "automatic": true,
  "includedPaths": [
    { "path": "/*" }
  ],
  "excludedPaths": [
    { "path": "/rawNotes/?" },
    { "path": "/embedding/*" },
    { "path": "/\"_etag\"/?" }
  ],
  "vectorIndexes": [
    { "path": "/embedding", "type": "diskANN" }
  ]
}
```

Create `drill_incidents` with `--ttl -1` and verify with a GUID-free YAML projection:
```bash
az cosmosdb sql container create -g "$RG" -a "$ACCT" -d coppergate \
  -n drill_incidents -p /portCode --ttl -1 \
  --vector-embeddings @drill-vector-policy.json \
  --idx @drill-index-policy.json --only-show-errors -o none

az cosmosdb sql container show -g "$RG" -a "$ACCT" -d coppergate -n drill_incidents \
  --query "{container:resource.id,pk:resource.partitionKey.paths[0],vecIndex:resource.indexingPolicy.vectorIndexes[0].type,defaultTtl:resource.defaultTtl,excluded:resource.indexingPolicy.excludedPaths[*].path}" \
  --only-show-errors -o yaml
```

---

## Step 2: Run the Point Read vs SQL Query, Filtered VectorDistance, and Hard vs Soft Delete Script

Save `module5_solo_verify.py` and run `python module5_solo_verify.py`:

```python
import json, math, os, pathlib
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential

def embed(text):
    t = text.lower()
    raw = [
        float(any(w in t for w in ("cold", "chilled", "vaccine", "reefer"))),
        float(any(w in t for w in ("tariff", "customs", "hold", "delay"))),
        float(any(w in t for w in ("ferry", "port", "rtm"))),
        float("dry" in t or "invoice" in t),
        0.5, 0.25, 0.15, 0.10,
    ]
    norm = math.hypot(*raw) or 1.0
    return [round(x / norm, 4) for x in raw]

client = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential())
db = client.get_database_client("coppergate")
shipments = db.get_container_client("shipments")
drill = db.get_container_client("drill_incidents")

# 1. Point read vs SQL query RU check (Belief B7) on CG-4821
item = shipments.read_item("CG-4821", partition_key="RTM")
pr_ru = float(item.get_response_headers()["x-ms-request-charge"])

pages = shipments.query_items(
    "SELECT * FROM c WHERE c.id = @id",
    parameters=[{"name": "@id", "value": "CG-4821"}],
    enable_cross_partition_query=True,
).by_page()
sql_ru = 0.0
for page in pages:
    list(page)
    sql_ru += float(pages.get_response_headers()["x-ms-request-charge"])
print(f"point_read: {pr_ru:.2f} RU | sql_query: {sql_ru:.2f} RU | ratio: {sql_ru / pr_ru:.2f}x")

# 2. Seed and run port-filtered VectorDistance search
records = [
    {"id": "INC-401", "portCode": "RTM", "text": "vaccine reefer customs hold rtm"},
    {"id": "INC-402", "portCode": "HAM", "text": "vaccine reefer customs hold ferry"},
    {"id": "INC-403", "portCode": "RTM", "text": "dry invoice tariff"},
]
for rec in records:
    rec["embedding"] = embed(rec["text"])
    drill.upsert_item(rec)

qvec = embed("cold chilled tariff delay")
rows = list(drill.query_items(
    "SELECT TOP 2 c.id, c.portCode, VectorDistance(c.embedding, @q) AS score "
    "FROM c WHERE c.portCode = @port ORDER BY VectorDistance(c.embedding, @q)",
    parameters=[{"name": "@q", "value": qvec}, {"name": "@port", "value": "RTM"}],
    partition_key="RTM",
    enable_cross_partition_query=False,
))
for rank, row in enumerate(rows, 1):
    print(f"rank {rank}: {row['id']} [{row['portCode']}] score={row['score']:.2f}")

# 3. Hard delete (events: 0, Belief B9) vs Soft delete tombstone (emitted + auto-purges in 120s)
tok_file = pathlib.Path(".drill-cf-token.json")
_ = list(drill.query_items_change_feed(start_time="Beginning"))
tok_file.write_text(json.dumps({"token": drill.client_connection.last_response_headers["etag"]}))

def poll():
    tok = json.loads(tok_file.read_text())["token"]
    ev = list(drill.query_items_change_feed(continuation=tok))
    tok_file.write_text(json.dumps({"token": drill.client_connection.last_response_headers["etag"]}))
    return ev

drill.upsert_item({"id": "INC-499", "portCode": "RTM", "text": "temp hold"})
print(f"insert INC-499      -> events: {len(poll())}")
drill.delete_item("INC-499", partition_key="RTM")
print(f"hard_delete INC-499 -> events: {len(poll())}")

drill.upsert_item({"id": "INC-498", "portCode": "RTM", "deleted": True, "ttl": 120})
for ev in poll():
    print(f"soft_delete {ev['id']} (deleted={ev['deleted']}, ttl={ev['ttl']})")
```

---

## Step 3: Verify Expected End Screen & Keep Serverless Account Live

Confirm your serverless account remains active at `$0.00/hr` idle (optionally delete only the temporary `drill_incidents` container):

```bash
# Optional: remove only your practice container while keeping shipments, incidents, and agent_memory
az cosmosdb sql container delete -g "$RG" -a "$ACCT" -d coppergate -n drill_incidents --yes -o none

# Confirm serverless cosmos-coppergate26 stays live in swedencentral ($0.00/hr idle)
az cosmosdb show -g "$RG" -n "$ACCT" \
  --query "{account:name,location:location,consistency:consistencyPolicy.defaultConsistencyLevel,state:provisioningState}" -o yaml
```

**Expected end screen indicators:**
- Container inspection prints `pk: /portCode`, `vecIndex: diskANN`, `defaultTtl: -1`, and excluded paths containing `/rawNotes/?` and `/embedding/*`.
- RU benchmark prints `point_read: 1.00 RU` directly beside `sql_query: ~2.82 RU` (`~2.82x` ratio).
- Filtered vector query ranks **`INC-401 [RTM]`** at `rank 1` ahead of `INC-403 [RTM]` with zero Hamburg (`INC-402`) leakage.
- Change Feed check prints `insert INC-499 -> events: 1`, **`hard_delete INC-499 -> events: 0`**, and **`soft_delete INC-498 (deleted=True, ttl=120)`**.
- `az cosmosdb show` confirms `account: cosmos-coppergate26`, `location: Sweden Central`, `consistency: Session`, and `state: Succeeded`.

---

## Self-Check Answers (Confirm Your Reasoning)

1. **Why did `read_item("CG-4821", partition_key="RTM")` cost `1.00 RU` while `SELECT * FROM c WHERE c.id = @id` cost `~2.82 RU`?**
   A point read supplies both `id` and `partition_key`, allowing Cosmos DB to fetch the document directly from storage without invoking the SQL query engine or fanning out across physical partitions.
2. **Why must you keep `Session` consistency instead of switching `cosmos-coppergate26` to `Strong`, and why did `incidents` choose `diskANN` over `flat`?**
   `Strong` consistency reads from a two-replica quorum, doubling every 1 KB point read from `1.00 RU` to `2.00 RU` and blocking multi-region writes, whereas `Session` guarantees read-your-own-writes at `1.00 RU`. `flat` vector indexes cap at 505 dimensions and scan exhaustively, while `diskANN` supports up to 4,096 dimensions and scales cleanly to millions of embeddings.
3. **Why did `hard_delete INC-499` return `events: 0`, and why wasn't `AllVersionsAndDeletes` chosen for serverless `"Beginning"` replay?**
   The default `LatestVersion` Change Feed tracks only live documents by internal timestamp, so hard-deleted documents vanish silently. `AllVersionsAndDeletes` requires Continuous Backup and rejects `start_time="Beginning"` (it reads only from `"Now"` forward within the backup retention window), whereas `--ttl -1` plus a soft-delete tombstone works on any serverless account and preserves full `"Beginning"` replay.
