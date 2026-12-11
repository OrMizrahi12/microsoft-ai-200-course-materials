# Azure Database for PostgreSQL Sizing & PgBouncer Worksheet (Lesson 06-04)

Use this worksheet to size compute, memory, storage, and connection pooling for `pgvector` AI
workloads on **Azure Database for PostgreSQL Flexible Server**.

---

## 1. Estimate HNSW Index RAM vs `shared_buffers`

HNSW graph search stays in single-digit milliseconds only while the active graph resides in memory
(`shared_buffers` + OS page cache). If the graph spills to disk, random graph hops trigger storage
IOPS saturation and severe tail-latency spikes.

### Quick Sizing Formula
1. **Raw `vector` bytes (`float32`, 4 bytes/dim):**
   `raw_bytes = rows * dimensions * 4`
2. **HNSW index size (rule of thumb for `m=16`):**
   `hnsw_bytes ≈ 1.5x to 2.0x * raw_bytes`
3. **Target server RAM:**
   - Azure Flexible Server defaults `shared_buffers` to ~`25%` of total RAM (with the OS page cache
     helping hold warm pages).
   - Size total RAM so the active HNSW index fits comfortably inside `shared_buffers` + available
     OS page cache alongside working queries (`total_ram >= 2x to 4x active HNSW size`).
4. **Index build memory (`maintenance_work_mem`):**
   - Temporarily raise `SET maintenance_work_mem = '2GB'` (or higher on larger SKUs) before
     `CREATE INDEX ... USING hnsw` so the graph builds in RAM instead of spilling to disk.
5. **Escape hatches when vectors outgrow RAM:**
   - **`halfvec` (2 bytes/dim):** cuts raw vector storage and HNSW index memory in half with minimal
     recall loss on normalized embeddings.
   - **Partial HNSW indexes (`WHERE ...`):** index only hot active partitions (e.g., active
     Rotterdam cold-chain rules) at a fraction of the memory footprint.
   - **`pg_diskann` (DiskANN extension):** keeps high recall and low latency on SSD storage when
     tens of millions of vectors exceed practical RAM budgets.

### Worked Reference Table (1,536-dim `float32` embeddings)

| Vector Rows | Raw Vectors | Est. HNSW Index | Recommended Starting Tier & Strategy |
|---|---|---|---|
| 10,000 | ~60 MB | ~90–120 MB | `GeneralPurpose` 2 vCore / 8 GiB (`Standard_D2ds_v5`) + PgBouncer |
| 100,000 | ~600 MB | ~0.9–1.2 GB | `GeneralPurpose` 2–4 vCore (8–16 GiB RAM) + `maintenance_work_mem` bump |
| 1,000,000 | ~6.0 GB | ~9–12 GB | `MemoryOptimized` (e.g., 4–8 vCore, 32–64 GiB RAM) or `halfvec` / `pg_diskann` |

---

## 2. Choose Compute Tier and Storage IOPS

| Compute Tier | RAM per vCore | Example 2-vCore SKU (`eastus2`) | Max IOPS (2 vCore) | Built-in PgBouncer | Best Fit |
|---|---|---|---|---|---|
| **Burstable** | 2–4 GiB | `Standard_B1ms` (1 vCore / 2 GiB), `Standard_B2s` | 640–1,280 | **Not supported** | Dev/test and low-traffic prototypes |
| **General Purpose** | 4 GiB | `Standard_D2ds_v5` (2 vCore / 8 GiB) | 3,750 | **Supported (port 6432)** | Production AI APIs, balanced CPU/RAM, built-in pooling |
| **Memory Optimized** | 8 GiB | `Standard_E2ds_v5` (2 vCore / 16 GiB) | 3,750 | **Supported (port 6432)** | Multi-GB HNSW indexes and high concurrent memory pressure |

### Storage Rules
- Enable **`--storage-auto-grow Enabled`** in production so vector bulk loads never stall on full
  disks.
- Standard Premium SSD ties baseline IOPS to disk size (or custom `--performance-tier`); **Premium
  SSD v2** lets you tune `--iops` and `--throughput` independently when index builds or disk-backed
  scans need higher IOPS without over-allocating storage capacity.

---

## 3. Connection Pooling & PgBouncer Decision Matrix

Opening a fresh PostgreSQL connection per HTTP request pays TCP + TLS + Microsoft Entra ID token
validation + PostgreSQL backend process fork (~5–10 MB RAM per backend) on every call.

| Approach | Port | When to Choose | Limitations & Guardrails |
|---|---|---|---|
| **Fresh `psycopg.connect()` per request** | `5432` | Never in production APIs | Exhausts `max_connections` and spikes p95 latency under bursts |
| **App-side `psycopg_pool.ConnectionPool` only** | `5432` | Single long-lived API process with low replica count | Across 25+ Container Apps or Functions replicas, `replicas * max_size` still overwhelms `max_connections` |
| **Built-in PgBouncer `transaction` mode (default)** | `6432` | **Default for production AI APIs and serverless bursts** — multiplexes hundreds of clients onto small `pgbouncer.default_pool_size` backends | Disable server-side prepared statements (`prepare_threshold=None` in `psycopg` v3); use `SET LOCAL` inside transactions; avoid session temp tables and `LISTEN/NOTIFY` |
| **Built-in PgBouncer `session` mode** | `6432` | Legacy apps that require session-level `SET`, temporary tables, or advisory locks | Holds a server backend until the client disconnects — far lower multiplexing than `transaction` mode |
| **Built-in PgBouncer `statement` mode** | `6432` | Single-statement autocommit analytics only | Multi-statement transactions fail immediately |

### Pool Sizing & Entra ID Token Hygiene
- **Backend budget check:** `number_of_db_user_pools * pgbouncer.default_pool_size <= max_connections`
  (leave headroom for admin/maintenance connections).
- **Entra ID token expiry (~60 min):** On long-lived production pools, set `max_lifetime=2700`
  (45 minutes) and supply fresh tokens via a custom connection factory/callback so rotating
  connections never reuse an expired access token.

---

## 4. Cost-Control Cleanup After Module 6 Labs

`GeneralPurpose` compute bills hourly while running. Delete the lab server as soon as you finish
benchmarking:

```bash
az postgres flexible-server delete \
  -g rg-coppergate -n pg-coppergate26 --yes --only-show-errors
az postgres flexible-server list -g rg-coppergate -o tsv
```
