# Lesson 06-04: Size compute, memory, storage, and PgBouncer connection pooling for vector load

## Files in this kit

- `enable-pgbouncer.sh` — Scales `pg-coppergate26` from `Burstable` (`Standard_B1ms`) to `GeneralPurpose` (`Standard_D2ds_v5`, 2 vCores, 8 GiB RAM, 3,750 max IOPS), polls until `state == Ready`, enables built-in PgBouncer dynamically (`pgbouncer.enabled=true`) on port `6432`, and prints clean verification lines (`tier`, `sku`, `gb`, `state`, `pgbouncer.enabled`, `pgbouncer.pool_mode`, `pgbouncer.default_pool_size`).
- `pool_benchmark.py` — Runs 40 concurrent Rotterdam cold-chain vector lookups (`ThreadPoolExecutor(8)`) against `tariff_clauses` across three modes: `fresh` (direct port `5432`, new `psycopg.connect()` per call), `pool` (direct port `5432`, `psycopg_pool.ConnectionPool` with `min_size=8`), and `pgbouncer` (built-in PgBouncer on port `6432` in `transaction` mode with `prepare_threshold=None` and `SET LOCAL hnsw.ef_search = 40`).
- `postgresql-sizing-worksheet.md` — Reference worksheet for sizing HNSW index RAM vs `shared_buffers`, selecting between `Burstable`, `GeneralPurpose`, and `MemoryOptimized` tiers (plus `halfvec`, `pg_diskann`, and storage auto-grow), choosing PgBouncer pooling modes (`transaction`, `session`, `statement`), and refreshing Microsoft Entra ID tokens on long-lived pools.

> **Prerequisite:** This lesson builds directly on `pg-coppergate26`, database `coppergate`, 10,000-row `tariff_clauses`, active HNSW indexes (`idx_clauses_hnsw` and partial `idx_clauses_rtm_cold_hnsw`), `psql`, and `~/coppergate/postgres/.venv` from Lesson `06-03`.

---

## Step 1: Inspect live `shared_buffers`, `max_connections`, and HNSW index sizes (`Standard_B1ms`)

### Bash (Linux / macOS)
```bash
cd ~/coppergate/postgres && source .venv/bin/activate
export PGHOST="pg-coppergate26.postgres.database.azure.com"
export PGDATABASE="coppergate"
export PGSSLMODE="require"
export PGUSER=$(az ad signed-in-user show --query userPrincipalName -o tsv)
export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)

psql -tA -F ': ' -c "\
  SELECT 'shared_buffers', current_setting('shared_buffers') UNION ALL \
  SELECT 'maintenance_work_mem', current_setting('maintenance_work_mem') UNION ALL \
  SELECT 'max_connections', current_setting('max_connections') UNION ALL \
  SELECT indexname, pg_size_pretty(pg_relation_size(indexname::regclass)) \
  FROM pg_indexes WHERE tablename='tariff_clauses' AND indexname LIKE 'idx_clauses_%';"
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\postgres"; .\.venv\Scripts\Activate.ps1
$env:PGHOST = "pg-coppergate26.postgres.database.azure.com"
$env:PGDATABASE = "coppergate"
$env:PGSSLMODE = "require"
$env:PGUSER = az ad signed-in-user show --query userPrincipalName -o tsv
$env:PGPASSWORD = az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv

psql -tA -F ": " -c "SELECT 'shared_buffers', current_setting('shared_buffers') UNION ALL SELECT 'maintenance_work_mem', current_setting('maintenance_work_mem') UNION ALL SELECT 'max_connections', current_setting('max_connections') UNION ALL SELECT indexname, pg_size_pretty(pg_relation_size(indexname::regclass)) FROM pg_indexes WHERE tablename='tariff_clauses' AND indexname LIKE 'idx_clauses_%';"
```

Expected baseline on `Standard_B1ms` (2 GiB RAM): `shared_buffers: 256MB`, `maintenance_work_mem: 97MB`, `max_connections: 50`, `idx_clauses_hnsw: 3280 kB`, and `idx_clauses_rtm_cold_hnsw: 32 kB`.

---

## Step 2: Upgrade to `GeneralPurpose` and enable built-in PgBouncer (port `6432`)

Built-in PgBouncer is rejected on `Burstable` and requires `GeneralPurpose` or `MemoryOptimized`. Run the upgrade script (in Git Bash / WSL on Windows, or run the `az postgres flexible-server` commands inside `enable-pgbouncer.sh` directly in PowerShell):

```bash
bash enable-pgbouncer.sh
```

Refresh your Microsoft Entra ID access token after the resize completes and re-check memory settings on the 8 GiB `Standard_D2ds_v5` tier:

```bash
export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)
psql -tA -F ': ' -c "\
  SELECT 'shared_buffers', current_setting('shared_buffers') UNION ALL \
  SELECT 'maintenance_work_mem', current_setting('maintenance_work_mem') UNION ALL \
  SELECT 'max_connections', current_setting('max_connections');"
```

Expected: `tier: GeneralPurpose`, `sku: Standard_D2ds_v5`, `state: Ready`, `pgbouncer.enabled: true`, `pgbouncer.pool_mode: transaction`, `pgbouncer.default_pool_size: 50`, and `shared_buffers: 2GB` (8x jump from `256MB`), `maintenance_work_mem: 211MB`, `max_connections: 50`.

---

## Step 3: Install `psycopg-pool` and measure fresh per-request connections (port `5432`)

```bash
pip install -q psycopg-pool
python pool_benchmark.py fresh
```

Observe the high total and `p95` latency caused by 40 repeated TCP, TLS, Entra ID, and backend fork cycles on port `5432`.

---

## Step 4: Compare app-side pooling (port `5432`) and built-in PgBouncer `transaction` mode (port `6432`)

```bash
python pool_benchmark.py pool
python pool_benchmark.py pgbouncer
```

Confirm both pooled modes drop total runtime nearly 3x and cut over a full second off `p95` latency while `pgbouncer` executes all 40 parameterized queries cleanly on port `6432` with `prepare_threshold=None` and `SET LOCAL hnsw.ef_search = 40`.

---

## Step 5: Cost-control cleanup (delete `pg-coppergate26` after benchmarking)

`GeneralPurpose` compute bills hourly while running. Delete the lab server as soon as you finish Module 6:

```bash
az postgres flexible-server delete -g rg-coppergate -n pg-coppergate26 --yes --only-show-errors
az postgres flexible-server list -g rg-coppergate -o tsv
```

Confirm `az postgres flexible-server list -g rg-coppergate -o tsv` returns empty output (`$0.00/hr` PostgreSQL spend) while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` intact.

---

## Module 6 Practice Task (Try It Alone)

Using `postgresql-sizing-worksheet.md` and `pool_benchmark.py`, update the benchmark to test 60 concurrent lookups across `ThreadPoolExecutor(12)` on port `6432` while confirming zero prepared-statement errors, then calculate the exact compute tier (`GeneralPurpose` vs `MemoryOptimized`) and `shared_buffers` target needed if `tariff_clauses` grows to 500,000 1,536-dimensional `float32` rows and 30 Container Apps replicas connect concurrently. End with your terminal showing both the 60-lookup `pgbouncer port=6432` result line (`top=CL-2026-RTM`) and empty output from `az postgres flexible-server list -g rg-coppergate -o tsv` after deleting the lab server.
