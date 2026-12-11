# Lesson 06-03: Tune pgvector HNSW vs IVFFlat indexes and inspect EXPLAIN ANALYZE

## Files in this kit

- `seed_archive.sql` — Expands `tariff_clauses` from 5 rows to 10,000 deterministic EU clauses (`100` active Rotterdam cold-chain matches = 1.0% selectivity, `397` close non-matching decoys, and `9,500` broader EU archive clauses) and runs `ANALYZE tariff_clauses`.
- `index_benchmark.sql` — Creates full HNSW (`m = 16, ef_construction = 64`), partial HNSW (`m = 8, ef_construction = 32` with `WHERE port_code = 'RTM' AND cold_chain = true`), and IVFFlat (`lists = 100`) indexes with `vector_cosine_ops`, updates planner statistics, and reports index sizes via `pg_size_pretty(pg_relation_size(...))`.
- `explain_demo.py` — Connects via `psycopg` v3 (reading standard `PGHOST`, `PGDATABASE`, `PGSSLMODE`, `PGUSER`, `PGPASSWORD` environment variables), detects the installed `pgvector` version (`0.7` vs `0.8+`), runs `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`, and prints the leaf scan node, index name, execution time, buffer hits, `Rows Removed by Filter`, and top match across modes (`filtered`, `unfiltered`, `iter`, `ivf1`, `ivf10`).
- `explain-plan-guide.md` — Quick reference for reading `EXPLAIN (ANALYZE, BUFFERS)`, resolving HNSW post-filter starvation, and choosing between HNSW, IVFFlat, partial HNSW, and composite B-tree indexes.

> **Prerequisite:** This lesson builds directly on `pg-coppergate26`, database `coppergate`, the `vector` extension, `tariff_clauses` (5 rows, no vector index yet), `psql`, and `~/coppergate/postgres/.venv` from Lessons `06-01` and `06-02`.

---

## Step 1: Refresh Entra ID token, seed 10,000 rows, and measure baseline `Seq Scan`

### Bash (Linux / macOS)
```bash
cd ~/coppergate/postgres && source .venv/bin/activate
export PGHOST="pg-coppergate26.postgres.database.azure.com"
export PGDATABASE="coppergate"
export PGSSLMODE="require"
export PGUSER=$(az ad signed-in-user show --query userPrincipalName -o tsv)
export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)

psql -q -v ON_ERROR_STOP=1 -f seed_archive.sql
psql -tA -F ': ' -c "SELECT 'total', count(*) FROM tariff_clauses UNION ALL SELECT 'rtm_cold_active', count(*) FROM tariff_clauses WHERE port_code='RTM' AND cold_chain AND effective_to>=CURRENT_DATE;"
python explain_demo.py filtered
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\postgres"; .\.venv\Scripts\Activate.ps1
$env:PGHOST = "pg-coppergate26.postgres.database.azure.com"
$env:PGDATABASE = "coppergate"
$env:PGSSLMODE = "require"
$env:PGUSER = az ad signed-in-user show --query userPrincipalName -o tsv
$env:PGPASSWORD = az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv

psql -q -v ON_ERROR_STOP=1 -f seed_archive.sql
psql -tA -F ": " -c "SELECT 'total', count(*) FROM tariff_clauses UNION ALL SELECT 'rtm_cold_active', count(*) FROM tariff_clauses WHERE port_code='RTM' AND cold_chain AND effective_to>=CURRENT_DATE;"
python explain_demo.py filtered
```

Expected baseline: `total: 10000`, `rtm_cold_active: 100`, and `Seq Scan [none] removed=9900 top=CL-2026-RTM 0.095` with `rows=5/5`.

---

## Step 2: Build full HNSW and verify unfiltered speed

```bash
psql -v ON_ERROR_STOP=1 -c "CREATE INDEX IF NOT EXISTS idx_clauses_hnsw ON tariff_clauses USING hnsw (embedding vector_cosine_ops) WITH (m=16, ef_construction=64); ANALYZE tariff_clauses;"
python explain_demo.py unfiltered
```

Expected: `Index Scan [idx_clauses_hnsw] removed=0` with `rows=5/5` in sub-millisecond execution time.

---

## Step 3: Trigger HNSW post-filter starvation (zero rows returned)

```bash
python explain_demo.py filtered
```

Expected: `Index Scan [idx_clauses_hnsw] removed=40 top=none` with **`rows=0/5`**. With default `hnsw.ef_search = 40` and `hnsw.iterative_scan = off`, all 40 global HNSW candidates come from closer non-matching clauses and are stripped by the SQL `WHERE` filter.

---

## Step 4: Fix filtered recall with iterative scan and a partial HNSW index

```bash
python explain_demo.py iter
psql -q -v ON_ERROR_STOP=1 -tA -F ': ' -f index_benchmark.sql
python explain_demo.py filtered
```

- `iter` sets `SET LOCAL hnsw.iterative_scan=strict_order` on `pgvector 0.8+` (or `hnsw.ef_search=500` on `0.7.x`), restoring **`rows=5/5`** and **`top=CL-2026-RTM 0.095`**.
- `index_benchmark.sql` builds the tiny partial HNSW (`idx_clauses_rtm_cold_hnsw`, `32 kB`) and `idx_clauses_ivf` (`lists = 100`, `848 kB`) beside full HNSW (`3272 kB`) and prints all three index sizes.
- Re-running `filtered` automatically chooses **`Index Scan [idx_clauses_rtm_cold_hnsw]`** with **`rows=5/5`**, **`removed=1`**, and **`top=CL-2026-RTM 0.095`**.

---

## Step 5: Benchmark IVFFlat (`probes=1` vs `probes=10`) and restore clean HNSW state

```bash
psql -q -v ON_ERROR_STOP=1 -c "DROP INDEX idx_clauses_hnsw, idx_clauses_rtm_cold_hnsw;"
python explain_demo.py ivf1
python explain_demo.py ivf10
```

Restore clean production HNSW indexes so `pg-coppergate26` stays fast and ready for memory and connection-pooling benchmarks:
```bash
psql -q -v ON_ERROR_STOP=1 -tA -F ': ' -c "DROP INDEX idx_clauses_ivf; CREATE INDEX idx_clauses_hnsw ON tariff_clauses USING hnsw (embedding vector_cosine_ops) WITH (m=16, ef_construction=64); CREATE INDEX idx_clauses_rtm_cold_hnsw ON tariff_clauses USING hnsw (embedding vector_cosine_ops) WITH (m=8, ef_construction=32) WHERE port_code='RTM' AND cold_chain=true; ANALYZE tariff_clauses; SELECT indexname, pg_size_pretty(pg_relation_size(indexname::regclass)) FROM pg_indexes WHERE tablename='tariff_clauses' AND indexname LIKE 'idx_clauses_%';"
```
