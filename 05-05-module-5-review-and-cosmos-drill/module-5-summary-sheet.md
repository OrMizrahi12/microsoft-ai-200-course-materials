# Module 5 Quick-Reference Sheet: Azure Cosmos DB for NoSQL & Semantic Retrieval (Exam AI-200 D2.1)

A unified architecture, CLI, SDK, and exam decision reference covering Module 5 (Coppergate Freight Platform v5) and Exam AI-200 Domain 2.1 (`D2.1.1`–`D2.1.4`).

---

## 1. Coppergate Freight Platform v5 Architecture Map

```
Serverless Azure Cosmos DB for NoSQL: cosmos-coppergate26 (rg-coppergate, swedencentral)
  • Capabilities: EnableServerless + EnableNoSQLVectorSearch ($0.00/hr while idle)
  • Default Consistency: Session (1.00 RU per 1 KB point read; read-your-own-writes)
  • Auth: Passwordless DefaultAzureCredential + Data Plane RBAC (Cosmos DB Built-in Data Contributor)
  • Control-Plane Rule: Create database & containers via Azure CLI first (Data Plane RBAC cannot POST /dbs)
          │
          └── Database: coppergate
                ├── Container: shipments (PK: /portCode)
                │     • Point read (id + /portCode): ~1.00 RU vs SQL WHERE c.id=@id: ~2.82 RU (Belief B7)
                │     • Selective indexing policy: excludes /rawNotes/?, /sensorLog/*, /"_etag"/?
                │     • Composite index: [/hsCode ASC, /valueUsd DESC] (prevents HTTP 400 multi-field sort)
                │
                ├── Container: incidents (PK: /portCode, --ttl -1)
                │     • Vector policy (immutable): /embedding, float32, cosine similarity
                │     • Vector index: diskANN + /embedding/* excluded from standard range indexing
                │     • Filtered query: SELECT TOP N ... WHERE c.portCode=@port ORDER BY VectorDistance(...)
                │     • Change Feed (LatestVersion): start_time="Beginning" + V2 token in last_response_headers["etag"]
                │     • Removal pattern: soft delete (deleted=True, ttl=120) because hard delete -> events: 0 (Belief B9)
                │
                └── Container: agent_memory (PK: /sessionId, --ttl 2592000)
                      • 30-day automatic expiry by default; durable preferences override with "ttl": -1
                      • Single-partition queries keep every broker conversation thread isolated
```

---

## 2. Partition Keys, RU Optimization, and Indexing Policies (`D2.1.1`, `D2.1.2`)

### Core Provisioning & Indexing Commands (GUID-Free, Passwordless)
```bash
# 1. Provision serverless + vector-ready Cosmos DB account ($0.00/hr idle)
az cosmosdb create -g "$RG" -n "$ACCT" \
  --locations regionName=swedencentral --default-consistency-level Session \
  --capabilities EnableServerless EnableNoSQLVectorSearch -o none

# 2. Control plane: create database and containers via Azure CLI before Python runs
az cosmosdb sql database create -g "$RG" -a "$ACCT" -n coppergate -o none
az cosmosdb sql container create -g "$RG" -a "$ACCT" -d coppergate -n shipments -p /portCode -o none

# 3. Assign Data Plane RBAC without printing bare GUIDs
USER_ID=$(az ad signed-in-user show --query id -o tsv)
az cosmosdb sql role assignment create -g "$RG" -a "$ACCT" \
  --role-definition-name "Cosmos DB Built-in Data Contributor" \
  --principal-id "$USER_ID" --scope "/" -o none

# 4. Apply selective + composite indexing policy (replaces full policy)
az cosmosdb sql container update -g "$RG" -a "$ACCT" \
  -d coppergate -n shipments --idx @indexing-policy.json -o none
```

### Partition Key & RU Rules
- **Good partition key traits:** High cardinality (many distinct values), aligns with your most frequent `WHERE` filters and point reads (e.g., `/portCode` or `/sessionId`), avoids hot partitions (never a boolean like `/isPriority`).
- **Point read vs SQL query (Belief `B7`):** `container.read_item(item="CG-4821", partition_key="RTM")` bypasses the query engine and bills **`1.00 RU`** for a 1 KB document. `SELECT * FROM c WHERE c.id = @id` runs the query engine and fans out cross-partition for **`~2.82 RU`** — nearly 3x higher on the same document.
- **Selective indexing:** By default Cosmos DB indexes every property (`/*`). Exclude bulky unsearched text and arrays (`/rawNotes/?`, `/sensorLog/*`, `/embedding/*`, `/"_etag"/?`) to slash write RUs.
- **Composite indexes:** Required for multi-field `ORDER BY` (e.g., `ORDER BY c.hsCode ASC, c.valueUsd DESC`); omitting them returns **HTTP 400**. Exact ascending/descending order must match the query (or its exact inverse).

---

## 3. Cosmos DB Five Consistency Levels (`D2.1.2`, Belief `B8`)

Ordered from **strongest freshness** to **lowest cost and latency**:

| Level | Freshness Guarantee | 1 KB Point Read | Multi-Region & Notes | Best Fit Workload |
|---|---|---|---|---|
| **1. Strong** | Linearizable: reads always return the latest committed global write | **2.00 RU** (2-replica quorum) | Single write region only; highest write latency | Financial ledgers, strict inventory locks |
| **2. Bounded Staleness** | Reads lag by at most *K* versions or *T* seconds; global order preserved | **2.00 RU** (2-replica quorum) | Multi-region reads with bounded lag | Live dashboards, leaderboards, tickers |
| **3. Session** *(Default)* | Read-your-own-writes, monotonic reads & writes per session token | **1.00 RU** (1 replica) | Multi-region friendly; low latency | Customs triage APIs, AI chat / agent sessions |
| **4. Consistent Prefix** | Never reads out-of-order writes; may lag slightly behind latest write | **1.00 RU** (1 replica) | Multi-region friendly; low latency | Ordered timelines, activity streams, logs |
| **5. Eventual** | No ordering guarantee; replicas converge when writes settle | **1.00 RU** (1 replica) | Lowest latency, highest availability | Counters, non-critical telemetry rollups |

- **Relaxation rule:** `CosmosClient(endpoint, credential=cred, consistency_level=...)` may **relax** consistency below the account default to halve read RUs, but cannot strengthen above the account default (HTTP 400).

---

## 4. Vector Search & Persistent Agent Memory (`D2.1.3`)

### Vector Index Types Trade-Off Table

| Vector Index Type | Max Dimensions | Search Accuracy & Behavior | Best Fit Scale |
|---|---|---|---|
| **`flat`** | Up to **505** | Exact brute-force scan | Tiny exact audit sets (< ~1,000 items, <= 505 dims) |
| **`quantizedFlat`** | Up to **4,096** | Compressed vectors scanned flat | Mid-sized regional queues (~thousands to tens of thousands) |
| **`diskANN`** | Up to **4,096** | Graph-based approximate nearest neighbor (auto-falls back to exact scan on tiny dev sets) | Production archives scaling to millions of embeddings |

### Vector Policy & Query Rules
- **Vector embedding policies are immutable** after container creation (`path`, `dataType`, `distanceFunction`, `dimensions`).
- **Always exclude `/embedding/*` from standard range indexing** in `--idx` so writes do not burn RUs indexing hundreds of float coordinates.
- **Always pair `ORDER BY VectorDistance(c.embedding, @q)` with `SELECT TOP N`** and a partition filter (`WHERE c.portCode = @port`, `partition_key="RTM"`) so the vector index engages and records from another port (`HAM`) cannot hijack top results.
- With `distanceFunction: "cosine"`, `VectorDistance` returns cosine similarity in `[-1, +1]` (`+1` = most similar) and `ORDER BY VectorDistance(...)` sorts most similar first automatically.
- **Persistent agent memory:** Store chat turns in a dedicated container (`agent_memory`) partitioned by `/sessionId` with container default expiry (`--ttl 2592000`, 30 days) so one single-partition query restores ordered turns cleanly; durable user preferences override with `"ttl": -1`.

---

## 5. Change Feed Pull Model & Soft Delete (`D2.1.4`, Belief `B9`)

| Pattern / Mode | Captures Inserts & Updates | Captures Hard Deletes | Replay from `"Beginning"` | Account Requirements | Best Fit |
|---|---|---|---|---|---|
| **`LatestVersion` pull + continuation token** | Yes (latest state per item) | **No (`events: 0`)** | **Yes** (`start_time="Beginning"`) | Any account (including serverless) | Incremental embedding refresh, full index rebuilds |
| **`LatestVersion` + soft delete + `--ttl -1`** | Yes | **Yes via tombstone upsert** (`deleted=True`, `ttl=120`) | **Yes** | Any account + container `--ttl -1` | Evicting retired items from AI search/caches without Continuous Backup |
| **`AllVersionsAndDeletes`** | Yes (every intermediate write) | **Yes** (explicit deletes & TTL expirations) | **No** (starts from `"Now"` only; rejects `"Beginning"`) | Requires **Continuous Backup** (7- or 30-day retention) | Strict compliance and full change-history audit trails |

### SDK & CLI Implementation Rules (`azure-cosmos 4.17.1` & Azure CLI `2.94.1`)
- Pass `start_time="Beginning"` on initial polls (replaces deprecated `is_start_from_beginning=True`).
- Read `container.client_connection.last_response_headers["etag"]` **immediately after** exhausting `list(container.query_items_change_feed(...))` and **before** any `upsert_item` or `delete_item` call so you save the full V2 composite continuation token cleanly (persist to `.cf-token.json`; never print raw opaque tokens in logs).
- `az cosmosdb sql container update ... --ttl -1` turns on per-item expiry ("On, no default") while **preserving** the container's `diskANN` vector index and vector embedding policy intact.

---

## 6. Exam AI-200 Domain 2.1 Traps & Rules

| Exam Trap | Why It Fails | Correct Cosmos DB Pattern |
|---|---|---|
| Partitioning on a low-cardinality boolean (`/isPriority`) | Packs writes and reads onto two hot partitions | Choose a high-cardinality, query-aligned key (`/portCode`, `/sessionId`) |
| Using `SELECT * FROM c WHERE c.id = @id` for known IDs (Belief `B7`) | Invokes query engine and cross-partition fan-out (`~2.82 RU`) | Call `read_item(id, partition_key)` for a **`1.00 RU`** point read |
| Keeping default `/*` indexing on large logs or embeddings | Inflates write RU bills; multi-field `ORDER BY` throws HTTP 400 | Exclude bulky paths + `/embedding/*`; add matching `compositeIndexes` |
| Turning on `Strong` consistency "just to be safe" (Belief `B8`) | Doubles read RUs (`2.00 RU`) and blocks multi-region writes | Keep default **`Session`** (`1.00 RU`, read-your-own-writes) |
| Choosing `flat` for 1,536-dim vectors or skipping `WHERE` port filter | `flat` caps at 505 dims; unfiltered search returns wrong-port records | Use **`diskANN`** (or `quantizedFlat`) + `SELECT TOP N` + partition filter |
| Calling `delete_item` expecting a `LatestVersion` Change Feed event (Belief `B9`) | Default `LatestVersion` emits **`events: 0`** on hard deletes | Enable `--ttl -1` and upsert a **soft-delete tombstone** (`deleted=True`, `ttl=120`) |
| Using `AllVersionsAndDeletes` to replay a serverless container from `"Beginning"` | Requires Continuous Backup and rejects `start_time="Beginning"` | Use `LatestVersion` + `start_time="Beginning"` + soft deletes |
| Calling `create_database_if_not_exists` under Data Plane RBAC | Data Plane roles cannot execute control-plane `POST /dbs` | Provision DB/containers via Azure CLI or Bicep first, then use `DefaultAzureCredential` |

---

## 7. Serverless Cost Control (Keep `cosmos-coppergate26` Live!)

`cosmos-coppergate26` uses **`EnableServerless`**, which bills **`$0.00/hr` while idle** (you pay only for RUs consumed during active commands plus pennies per GB/month of storage). **Keep `cosmos-coppergate26` live** in `rg-coppergate` — it completes Coppergate Freight Platform v5 and is reused by later modules (including Azure Functions Cosmos DB triggers).
