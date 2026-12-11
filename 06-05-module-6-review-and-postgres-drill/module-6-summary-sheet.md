# Module 6 Quick-Reference Sheet: Azure Database for PostgreSQL & pgvector RAG (Exam AI-200 D2.2)

A unified architecture, CLI, SQL, Python, and exam decision reference covering Module 6 (Coppergate Freight Platform v6) and Exam AI-200 Domain 2.2 (`D2.2.1`–`D2.2.6`).

---

## 1. Coppergate Freight Platform v6 Architecture Map

```
Azure Database for PostgreSQL Flexible Server: pg-coppergate26 (rg-coppergate, eastus2, PostgreSQL 16)
  • Auth: --microsoft-entra-auth Enabled --password-auth Disabled (TLS sslmode=require; single-IP firewall)
  • Clients: psql (libpq token via az account get-access-token --resource-type oss-rdbms)
             Python psycopg v3 + psycopg_pool (DefaultAzureCredential scope ossrdbms-aad)
  • Extensions: azure.extensions=vector (server allowlist) + CREATE EXTENSION vector (database)
  • Compute & Pooling:
      - Dev / Schema / Index tuning: Burstable Standard_B1ms (1 vCore, 2 GiB RAM, 640 IOPS, NO PgBouncer)
      - Production / PgBouncer: GeneralPurpose Standard_D2ds_v5 (2 vCores, 8 GiB RAM, 3,750 IOPS)
        or MemoryOptimized Standard_E2ds_v5 (16 GiB RAM for multi-GB HNSW graphs)
      - Built-in PgBouncer: port 6432 (direct PG stays on 5432), transaction mode, default_pool_size=50
          │
          └── Database: coppergate
                ├── Table: tariffs (PK: tariff_code)
                │     • T-302 (6.20% EU cold-chain surcharge), T-303 (2.10% dry cargo)
                │
                ├── Table: shipments (PK: manifest_id, FK: fk_tariff -> tariffs)
                │     • Relational integrity blocks orphan manifests (CG-9904 -> T-999 rejected immediately)
                │     • Flexible cargo attributes in metadata JSONB + GIN index (idx_shipments_meta_gin)
                │
                └── Table: tariff_clauses (vector(8) embedding, port_code, cold_chain, effective_to, FK -> tariffs)
                      • Filtered RAG: SQL WHERE (port_code, cold_chain, date) BEFORE ORDER BY embedding <=> q LIMIT k
                      • Evicts expired CL-2025-RTM (4.5%) & Hamburg CL-2026-HAM -> ranks CL-2026-RTM (0.095) + T-302 6.20%
                      • Indexes: idx_clauses_hnsw (full HNSW) + idx_clauses_rtm_cold_hnsw (immutable partial HNSW)
```

---

## 2. Passwordless Entra Auth, Relational + JSONB Schemas (`D2.2.1`, `D2.2.2`)

### Core Provisioning & Extension Commands (GUID-Free, Passwordless)
```bash
# 1. Provision Entra-only PostgreSQL 16 Flexible Server with single-IP firewall
MY_IP=$(curl -s https://api.ipify.org)
az postgres flexible-server create -g "$RG" -n "$PG" -l eastus2 \
  --version 16 --tier Burstable --sku-name Standard_B1ms --storage-size 32 \
  --microsoft-entra-auth Enabled --password-auth Disabled \
  --public-access "$MY_IP" --yes --only-show-errors -o none

# 2. Register signed-in Entra user as PostgreSQL admin and create database
USER_ID=$(az ad signed-in-user show --query id -o tsv)
USER_UPN=$(az ad signed-in-user show --query userPrincipalName -o tsv)
az postgres flexible-server microsoft-entra-admin create -g "$RG" -s "$PG" \
  --object-id "$USER_ID" --display-name "$USER_UPN" --type User --only-show-errors -o none
az postgres flexible-server db create -g "$RG" -s "$PG" -d coppergate --only-show-errors -o none

# 3. Allowlist pgvector at server level (then run CREATE EXTENSION IF NOT EXISTS vector; in SQL)
az postgres flexible-server parameter set -g "$RG" -s "$PG" \
  --name azure.extensions --value vector --only-show-errors -o none
```

### Passwordless `psql` & Python `psycopg` v3 Authentication
- **Terminal (`psql` via standard `libpq` env vars):**
  ```bash
  export PGHOST="${PG}.postgres.database.azure.com"
  export PGDATABASE="coppergate"
  export PGSSLMODE="require"
  export PGUSER=$(az ad signed-in-user show --query userPrincipalName -o tsv)
  export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)
  ```
- **Python (`psycopg` v3 + `DefaultAzureCredential`):**
  - Token scope: `"https://ossrdbms-aad.database.windows.net/.default"`
  - Always enforce `sslmode="require"`; refresh short-lived Entra tokens before expiry (e.g., `max_lifetime` on pools).
- **Schema Placement Rule (SQL Columns vs `JSONB` vs Cosmos DB):**
  - **Strict relational SQL columns + foreign keys:** Billing rates, tariff codes, primary/foreign keys (`tariffs`, `shipments.tariff_code` with `fk_tariff`) where orphan references must fail immediately.
  - **`JSONB` + GIN index (`USING GIN (metadata)`):** Variable per-shipment attributes queried with containment (`@>`) beside relational joins in the same transaction.
  - **Cosmos DB for NoSQL:** Globally distributed unstructured incidents, persistent session agent memory, and Change Feed streams without relational joins.

---

## 3. `pgvector` Distance Operators & Metadata-Filtered RAG (`D2.2.5`)

### Distance Operators Reference (and Critical Cosmos DB Contrast!)

| Operator | Distance Metric | Best Score | Sort Order (`ORDER BY`) | Notes & Index Opclass |
|---|---|---|---|---|
| **`<=>`** | **Cosine distance** (`1 - cosine_similarity`) | **`0.0`** (identical direction; `2.0` opposite) | **Ascending** (`ORDER BY embedding <=> %s::vector`) | Default for normalized text embeddings (`vector_cosine_ops`). **Opposite of Cosmos DB `VectorDistance` cosine similarity (`+1` best)!** |
| **`<->`** | **L2 (Euclidean) distance** | **`0.0`** (identical point) | **Ascending** | Sensitive to vector magnitude (`vector_l2_ops`). |
| **`<#>`** | **Negative inner product** (`-(a · b)`) | **Most negative** (e.g., `-0.95`) | **Ascending** (PostgreSQL returns the negated dot product specifically so `ASC` ranks highest dot products first!) | Fastest on unit-normalized vectors (`vector_ip_ops`). Sorting `DESC` flips worst matches to the top! |

### Metadata-Filtered SQL RAG Pattern
- Always apply business-rule filters (`port_code`, `cold_chain`, `effective_from`/`effective_to`) in the SQL **`WHERE` clause BEFORE `ORDER BY embedding <=> %s::vector LIMIT k`** and `JOIN tariffs` in the same SQL query.
- **Why unfiltered `LIMIT k` + Python post-filtering fails:** Expired clauses (`CL-2025-RTM`, `dist=0.015`) or wrong-port clauses (`CL-2026-HAM`, `dist=0.035`) can sit closer to the query vector than active Rotterdam clauses (`CL-2026-RTM`, `dist=0.095`), filling all `LIMIT k` slots so filtering afterward in Python returns **zero valid rows**.
- Cast bracketed string parameters explicitly in `psycopg` v3: `%s::vector`.

---

## 4. HNSW vs IVFFlat Indexes & `EXPLAIN ANALYZE` (`D2.2.2`, `D2.2.3`, Belief `B10`)

### HNSW vs IVFFlat Comparison

| Dimension | `HNSW` (`USING hnsw`) | `IVFFlat` (`USING ivfflat`) |
|---|---|---|
| **Structure** | Hierarchical Navigable Small World multi-layer graph | Inverted file clustering vectors into `lists` Voronoi cells |
| **Build parameters** | `m` (links/node, default `16`), `ef_construction` (build candidate list, default `64`) | `lists` (cluster count, rule of thumb `~sqrt(rows)` up to 1M rows) |
| **Query parameters** | `hnsw.ef_search` (default `40`), `hnsw.iterative_scan` (`off` / `relaxed_order` / `strict_order`) | `ivfflat.probes` (clusters scanned per query, default `1`; often tuned near `sqrt(lists)`) |
| **Memory & build speed** | Higher RAM footprint and slower build; **can be created on an empty table** | Lower RAM footprint and faster build; **must be created AFTER bulk loading representative data** |
| **Best fit** | Production RAG with high recall and ongoing inserts/updates | Static or batch-rebuilt archives under tight memory limits |

### Diagnosing & Fixing Belief `B10` (Post-Filter Starvation)
- **The trap:** With a selective `WHERE` filter (e.g., `1%` active Rotterdam cold-chain rows), PostgreSQL's `Index Scan` on a full HNSW index grabs the default `hnsw.ef_search = 40` globally closest vectors first and discards non-matching rows afterward. If `40` closer decoys fail the `WHERE` predicate, `EXPLAIN (ANALYZE, BUFFERS)` reports `Rows Removed by Filter: 40` and returns **`0/5` rows** with no error!
- **Two production fixes (verified in `EXPLAIN ANALYZE`):**
  1. **Iterative index scan (`pgvector 0.8+`):** Run `SET LOCAL hnsw.iterative_scan = strict_order;` inside a transaction so HNSW continues traversing the graph until all `LIMIT k` post-filter rows are found in exact distance order. (On `pgvector 0.7.x`, raise `SET LOCAL hnsw.ef_search` above the decoy count.)
  2. **Immutable partial HNSW index:** Narrow the graph to high-frequency predicates using **immutable** conditions only:
     ```sql
     CREATE INDEX idx_clauses_rtm_cold_hnsw
       ON tariff_clauses USING hnsw (embedding vector_cosine_ops)
       WHERE port_code = 'RTM' AND cold_chain = true;
     ```
     *(PostgreSQL forbids volatile functions like `CURRENT_DATE` inside partial index predicates — keep the date predicate in your query `WHERE` clause!)*

---

## 5. Compute Tiers, `shared_buffers`, & Built-in PgBouncer (`D2.2.4`, `D2.2.6`, Belief `B11`)

### Compute Tier & Memory Sizing Rules

| Tier | Example `eastus2` SKU | vCores / RAM | Max IOPS | Built-in PgBouncer | Best Fit |
|---|---|---|---|---|---|
| **`Burstable`** | `Standard_B1ms` | 1 vCore / 2 GiB | 640 | **Not supported (`rc=1`)** | Low-cost dev/test, small tables, schema work |
| **`GeneralPurpose`** | `Standard_D2ds_v5` | 2 vCores / 8 GiB | 3,750 | **Supported (port `6432`)** | Balanced production RAG when HNSW fits in RAM + cache |
| **`MemoryOptimized`** | `Standard_E2ds_v5` | 2 vCores / 16 GiB | 3,750 | **Supported (port `6432`)** | Multi-GB HNSW graphs needing double RAM per vCore |

- **Keep HNSW in memory:** `shared_buffers` (~25% of server RAM) plus OS page cache must hold the active HNSW index; spilling to disk causes severe latency spikes under concurrency. Raise `maintenance_work_mem` during heavy HNSW index builds, and consider `halfvec` or DiskANN (`pg_diskann`) if embeddings outgrow RAM.

### Connection Pooling & Built-in PgBouncer Rules (Belief `B11`)
- **Why fresh connections fail at cloud scale:** Opening a new port `5432` connection per Python request pays repeated TCP, TLS, Entra token verification, and PostgreSQL backend process fork overhead, exhausting `max_connections` and spiking latency under bursts.
- **Two-layer pooling:** Pair app-side `psycopg_pool.ConnectionPool` inside each Python worker with Azure's built-in **PgBouncer** (`pgbouncer.enabled=true`, dynamic with no restart) listening on **TCP port `6432`** (direct PostgreSQL stays on **`5432`**).
- **PgBouncer pooling modes:**
  - **`transaction` (default, recommended):** Returns the backend connection to the pool after each transaction commits — maximum multiplexing for bursty serverless workers. **Requires two mandatory client adjustments:**
    1. Pass **`prepare_threshold=None`** to `psycopg` / `ConnectionPool` (disables automatic server-side prepared statements that trigger after 5 executions and break across multiplexed backends).
    2. Use **`SET LOCAL ...`** inside `with conn.transaction():` instead of session-level `SET` (which leaks state across unrelated pooled requests).
  - **`session`:** Holds one backend connection until client disconnect — use only for legacy apps needing session-level `SET`, temp tables, or `LISTEN/NOTIFY` (minimal multiplexing).
  - **`statement`:** Releases backend after every single SQL statement — disallows multi-statement transactions.

---

## 6. Exam AI-200 Domain 2.2 Traps & Rules

| Exam Trap | Why It Fails | Correct PostgreSQL Pattern |
|---|---|---|
| Filtering `pgvector` results in Python after unfiltered `LIMIT k` | Closer expired or wrong-port clauses fill `LIMIT k` -> `0` valid rows | Apply SQL `WHERE` metadata filters **before** `ORDER BY embedding <=> %s::vector LIMIT k` |
| Assuming `<=>` ranks `+1` best like Cosmos DB, or sorting `<#>` `DESC` | `<=>` is cosine **distance** (`0.0` best); `<#>` is **negative** inner product (`ASC` is best) | Always sort `<=>`, `<->`, and `<#>` **ascending** (`ASC`) |
| Doubling HNSW `m` / `ef_construction` to fix `0/5` filtered rows (Belief `B10`) | Raises RAM/build time without lifting the post-filter candidate cap | Verify with `EXPLAIN ANALYZE`; use `SET LOCAL hnsw.iterative_scan=strict_order` or an immutable partial HNSW index |
| Putting `CURRENT_DATE` in a partial HNSW index `WHERE` clause | PostgreSQL rejects volatile functions in index predicates | Put immutable columns (`port_code`, `cold_chain`) in the partial index; keep date checks in the query `WHERE` |
| Leaving `IVFFlat` at `probes=1` or creating it before bulk inserts | Single-cluster probe misses filtered rows; empty-table clusters skew recall | Bulk-load first, set `lists` near `sqrt(rows)`, and raise `ivfflat.probes` |
| Enabling built-in PgBouncer on `Burstable` or connecting on port `5432` | `Burstable` rejects `pgbouncer.enabled=true`; port `5432` bypasses PgBouncer | Scale to `GeneralPurpose` or `MemoryOptimized` and connect via port **`6432`** |
| Using PgBouncer `transaction` mode with default `psycopg` settings (Belief `B11`) | Default `prepare_threshold=5` breaks prepared statements; session `SET` leaks across callers | Pass **`prepare_threshold=None`** and use **`SET LOCAL`** inside a transaction |

---

## 7. Mandatory Cost Control (Delete Hourly PostgreSQL Server!)

Unlike serverless Cosmos DB (`$0.00/hr` idle), Azure Database for PostgreSQL Flexible Server bills by the hour while running (especially `GeneralPurpose` `Standard_D2ds_v5`). **Always delete `pg-coppergate26` immediately after completing your lab or solo drill** while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` live:

```bash
az postgres flexible-server delete -g rg-coppergate -n pg-coppergate26 --yes --only-show-errors
az postgres flexible-server list -g rg-coppergate -o tsv   # Must return empty!
```
