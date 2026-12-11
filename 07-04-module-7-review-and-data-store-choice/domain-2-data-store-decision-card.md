# Exam AI-200 Domain 2 Data-Store Decision Card (Platform v7)

A unified architecture, decision matrix, Module 7 Redis quick reference, and **Beliefs `B7`–`B12`** cheat sheet spanning all three Azure AI data stores in **Exam AI-200 Domain 2**:
- **Module 5 (`D2.1`):** Azure Cosmos DB for NoSQL
- **Module 6 (`D2.2`):** Azure Database for PostgreSQL Flexible Server + `pgvector`
- **Module 7 (`D2.3`):** Azure Managed Redis (Cache-Aside, Pub/Sub vs Streams, RediSearch Semantic Cache)

---

## 1. Coppergate Freight Platform v7 — Three-Tier AI Data Architecture

```
Incoming Broker / Triage Request (Passwordless Entra ID / DefaultAzureCredential Everywhere)
  │
  ├── Tier 1 · Hot & Semantic Cache + Worker Streams: Azure Managed Redis (amr-coppergate26)
  │     • Balanced_B0 · EnterpriseCluster · NoEviction · RediSearch · TLS port 10000 · Keys Disabled
  │     • Cache-aside + 300s TTL + active r.delete() invalidation on T-302 updates (Belief B12)
  │     • Redis Pub/Sub (ephemeral live fan-out) vs Redis Streams + XAUTOCLAIM (durable worker recovery)
  │     • RediSearch idx:semcache (HNSW COSINE, d < 0.15 + @port:{RTM} pre-filter, <5 ms in-region)
  │
  ├── Tier 2 · Relational RAG Store: Azure Database for PostgreSQL + pgvector (pg-coppergate26)
  │     • Entra-only PostgreSQL 16 · foreign keys (tariffs <-> shipments) + GIN JSONB metadata
  │     • SQL WHERE metadata filter (port, cold_chain, active dates) BEFORE ORDER BY embedding <=> q LIMIT k
  │     • EXPLAIN ANALYZE catching HNSW post-filter starvation (Belief B10: iterative_scan / partial HNSW)
  │     • shared_buffers RAM sizing + built-in PgBouncer port 6432 transaction pooling (Belief B11)
  │
  └── Tier 3 · Document, Vector & Agent Memory Store: Azure Cosmos DB for NoSQL (cosmos-coppergate26)
        • Serverless ($0.00/hr idle) · Data Plane RBAC · /portCode point reads ≈ 1.00 RU (Belief B7)
        • Selective indexing (/rawNotes/?, /embedding/* excluded) + composite index + Session consistency (Belief B8)
        • DiskANN vector search (incidents) + /sessionId multi-turn agent_memory (TTL expiration)
        • Change Feed continuation tokens + --ttl -1 soft-delete tombstones (Belief B9)
```

### The One-Sentence Domain 2 Decision Rule
> **Pick Cosmos DB for flexible JSON, global scale, session agent memory, and Change Feed; PostgreSQL `pgvector` for strict relational joins and SQL metadata-filtered RAG; and Azure Managed Redis for sub-5 ms hot/semantic caching and fast worker streams.**

**Where the rule flips:**
- Strict legal billing integrity, foreign keys, or complex multi-table `JOIN`s -> always pull records into **PostgreSQL**.
- Globally distributed multi-turn chat history, shifting document schemas, or serverless zero-idle document streams -> **Cosmos DB for NoSQL**.
- Disposable hot lookups, rephrased prompt caching, or low-latency in-memory stream coordination (never primary relational billing truth) -> **Azure Managed Redis**.

---

## 2. Complete Domain 2 Data-Store Decision Matrix

| Decision Dimension | Azure Cosmos DB for NoSQL (`D2.1`) | Azure Database for PostgreSQL + `pgvector` (`D2.2`) | Azure Managed Redis (`D2.3`) |
|---|---|---|---|
| **Primary Role in Platform v7** | Incident precedents, multi-turn `agent_memory`, reactive Change Feed pipelines | Authoritative `tariffs` / `shipments` billing tables + date-filtered tariff RAG | Sub-5 ms hot & rephrased semantic cache + fast worker event streams |
| **Data Model** | Flexible schema-less JSON documents grouped by `partition key` | Strict relational SQL tables + foreign keys + `JSONB` (GIN indexed) | In-memory key-value, hashes, Pub/Sub channels, append-only Streams |
| **Passwordless Entra Auth** | `DefaultAzureCredential` + Data Plane RBAC (`Cosmos DB Built-in Data Contributor`) | `DefaultAzureCredential` (`ossrdbms-aad` scope) + Entra admin + `sslmode=require` | `redis-entraid` `create_from_default_azure_credential(("https://redis.azure.com/.default",))` + `default` DB access policy + TLS port `10000` |
| **Vector Search Engine** | Built-in `VectorDistance` (`flat`, `quantizedFlat`, `diskANN`) | `pgvector` extension (`HNSW`, `IVFFlat`) inside SQL queries | `RediSearch` module (`HNSW`, `FLAT`) over Redis Hashes/JSON |
| **Cosine Score Direction** | Cosine **similarity**: **`+1.0` best** (`ORDER BY ... DESC`) | Cosine **distance** (`<=>`): **`0.0` best** (`ORDER BY ... ASC`) | Cosine **distance** (`COSINE`): **`0.0` best** (`SORTBY dist ASC`) |
| **Pre-Filtering Guard** | Scoped `WHERE c.portCode = 'RTM'` with `VectorDistance` | SQL `WHERE` (`port_code`, `cold_chain`, `CURRENT_DATE`) BEFORE `ORDER BY <=> LIMIT k` | Hybrid pre-filter `(@port:{RTM})=>[KNN 1 @vec $blob AS dist]` (`DIALECT 2`) + strict distance cutoff (e.g., `d < 0.15`) |
| **Scale & Tuning Lever** | High-cardinality partition key, `read_item` point reads, selective/composite indexes, `Session` consistency | `EXPLAIN ANALYZE`, `hnsw.iterative_scan=strict_order` or immutable partial HNSW, `shared_buffers`, PgBouncer port `6432` | `Balanced` / `Memory Optimized` / `Compute Optimized` / `Flash Optimized` tiers; `FLAT` (<10k exact) vs `HNSW` (large scale) |
| **Change / Event Pattern** | `Change Feed` pull with continuation tokens + `--ttl -1` soft deletes | Transactional SQL commits + triggers/outbox | `Redis Pub/Sub` (fire-and-forget live) vs `Redis Streams` (`XREADGROUP`, `XACK`, `XAUTOCLAIM`) |
| **Lab Cost Behavior** | **Serverless = `$0.00/hr` idle** (keep live across modules) | **Hourly billing** (delete server immediately after lab!) | **Hourly billing** (`Balanced_B0` — delete cluster immediately after lab!) |

---

## 3. Module 7 Quick Reference: Azure Managed Redis (`D2.3`)

### Provisioning Rules (Creation-Time Flags!)
- **Modules can ONLY be added at creation time:** `--modules name=RediSearch` requires `--clustering-policy EnterpriseCluster` and `--eviction-policy NoEviction`.
- **`NoEviction` vs TTL:** `NoEviction` only stops Redis from evicting keys when memory fills up (returning errors on new writes instead of dropping vector index entries). Key expirations (`SETEX` / `EXPIRE`) still expire keys automatically on schedule.
- **API & Auth Requirements:** Pass `--public-network-access Enabled`, `--access-keys-auth Disabled`, and always include `--database-name default` on `az redisenterprise database access-policy-assignment create`.
- **`EnterpriseCluster` Proxy Routing:** Port `10000` TLS exposes a single proxy endpoint, so standard `redis.Redis(...)` handles cache-aside, Pub/Sub, Streams, and RediSearch cleanly without cluster redirects or hash tags.

### Cache-Aside vs Invalidation & Pub/Sub vs Streams
- **Cache-Aside + Active Invalidation:** Check Redis first (`r.get`), query primary store on `MISS`, populate with `r.setex(key, ttl, val)`. On source write/update, call `r.delete(key)` immediately so stale data never waits for TTL expiry.
- **Redis Pub/Sub:** Fire-and-forget broadcast to currently connected subscribers (`PUBLISH` / `SUBSCRIBE`). Offline or restarting subscribers receive `0` missed messages.
- **Redis Streams:** Append-only persistent log (`XADD ... MAXLEN ~ 1000`), consumer groups (`XGROUP CREATE ... id="0"` replays history; `"$"` reads new only), delivery tracking via Pending Entries List (`XREADGROUP`, `XACK`, `XPENDING`), and automatic stalled-item crash recovery (`XAUTOCLAIM`).

### RediSearch Semantic Cache (`redis 8.2.0` Verified)
- Use snake_case import `from redis.commands.search.index_definition import IndexDefinition, IndexType`.
- Connect with `decode_responses=False` so raw binary `float32` vectors (`struct.pack("<8f", *v)`) never raise UTF-8 errors while RediSearch `Result` still decodes text fields.
- Always pair a calibrated cosine distance threshold (`d < 0.15`) with metadata tag pre-filters (`@port:{RTM}`) and a TTL (`r.expire(key, 300)`):
  - Threshold too loose (e.g., `0.45`) -> **false-positive cache poisoning** (wrong cargo or wrong surcharge returned!).
  - Threshold too tight (e.g., `0.02`) -> **low hit rate** (rephrased questions fall back to expensive AI calls).
  - **`FLAT` vs `HNSW`:** Use `FLAT` for smaller caches (~10k entries or fewer) needing 100% exact recall and lower RAM; use `HNSW` for larger high-throughput caches needing sub-millisecond approximate nearest-neighbor speed.

### Managed Redis Tier Selector (Exam AI-200)
| Tier | Best Fit |
|---|---|
| **Memory Optimized** | Memory-heavy caches and large datasets needing high RAM-to-vCPU ratio |
| **Balanced (`Balanced_B0`+)** | General-purpose AI caching, Streams, and RediSearch semantic caches |
| **Compute Optimized** | High throughput / heavy RediSearch vector query CPU load |
| **Flash Optimized** | Very large datasets spilling warm keys onto NVMe flash at lower GB cost |

---

## 4. Complete Domain 2 Beliefs Cheat Table (`B7`–`B12`)

| ID | Common Developer Belief (Wrong!) | Reality & Proof | Exact Production Fix |
|---|---|---|---|
| **`B7`** | `SELECT * FROM c WHERE c.id = 'CG-4821'` costs the same Request Units as a point read | SQL queries invoke the query engine (~`2.8+` RU) and fan out across partitions if partition key is omitted | Use `read_item(item=id, partition_key=pk)` for ~`1.00` RU point reads |
| **`B8`** | Turning on `Strong` consistency in Cosmos DB is always worth it just to be safe | `Strong` and `Bounded Staleness` read from a quorum, doubling read RU charges (`2.00` RU vs `1.00` RU) and adding latency | Keep default **`Session`** consistency (read-your-own-writes at `1.00` RU) unless strict global linearizability is legally mandatory |
| **`B9`** | Cosmos DB Change Feed automatically emits delete events when an item is deleted | Default `LatestVersion` Change Feed emits inserts and updates only (`events: 0` on hard delete); `AllVersionsAndDeletes` requires Continuous Backup and disallows `Beginning` replay | Enable `--ttl -1` and write a **soft-delete tombstone** (`{"deleted": true, "ttl": 120}`) so downstream workers purge stale vectors before expiry |
| **`B10`** | Adding a `pgvector` HNSW index guarantees every filtered vector query is fast and returns all `k` matches | HNSW scans its `hnsw.ef_search` globally closest candidates before SQL `WHERE` runs; closer decoys can starve the result down to `0/5` rows | Inspect `EXPLAIN ANALYZE`; enable `hnsw.iterative_scan = strict_order` (`pgvector >= 0.8`) or build an **immutable** partial HNSW index (`WHERE port_code='RTM' AND cold_chain=true`) |
| **`B11`** | Opening a fresh PostgreSQL connection inside each Python API handler is fast enough at cloud scale | Per-request TLS handshakes, Entra auth, and PostgreSQL backend forks burn hundreds of milliseconds and exhaust server connection slots | Use `psycopg_pool` plus Azure's built-in **PgBouncer** on port `6432` (`GeneralPurpose` / `MemoryOptimized`, `transaction` mode, `prepare_threshold=None`, `SET LOCAL`) |
| **`B12`** | Setting a Redis TTL means stale tariff rules will never reach brokers | TTL only expires keys passively after the full window elapses; `read_aside` returns a stale `HIT` (`6.20%` vs `7.50%`) until the countdown reaches `0` | Pair TTL with **active cache invalidation** (`r.delete("tariff:T-302")`) inside every tariff update path |

---

## 5. High-Yield Exam AI-200 Domain 2 Look-Alike Traps

1. **Cosmos DB `VectorDistance` vs PostgreSQL `<=>` vs RediSearch `COSINE`:** Cosmos DB returns cosine **similarity** (`+1` best, `DESC`), while PostgreSQL `<=>` and RediSearch `COSINE` return cosine **distance** (`0.0` best, `ASC`).
2. **Exact-Key Cache vs Semantic Cache:** Exact keys (`tariff:T-302`) fit deterministic IDs; semantic caches (`idx:semcache`) fit reworded natural-language prompts and MUST combine a tight cosine cutoff with metadata tags (`@port`).
3. **Redis Pub/Sub vs Redis Streams:** Ephemeral live dashboards where missed offline messages are acceptable -> **Pub/Sub**; crash-safe worker queues requiring acknowledgments and pending recovery (`XAUTOCLAIM`) -> **Streams**.
4. **In-Memory Cache vs Relational System of Record:** Even with `NoEviction`, Azure Managed Redis is a speed and coordination layer—never a replacement for PostgreSQL foreign keys and transactional SQL auditing.
5. **Cost-Control Rule Across Domain 2:** Keep `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` (`$0.00/hr` idle) live; always delete hourly **PostgreSQL Flexible Server** (`az postgres flexible-server delete`) and hourly **Azure Managed Redis** (`az redisenterprise delete`) immediately once lab verification finishes.
