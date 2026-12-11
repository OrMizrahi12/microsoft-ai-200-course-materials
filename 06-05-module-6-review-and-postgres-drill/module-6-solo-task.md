# Module 6 Solo Task: End-to-End Entra PostgreSQL, pgvector RAG, EXPLAIN ANALYZE, Pooling, and Teardown

Inside your existing `rg-coppergate` resource group, provision a passwordless Entra-only Azure Database for PostgreSQL Flexible Server (`pg-coppergate26` in `eastus2`, PostgreSQL `16`) with `pgvector` allowlisted (`azure.extensions=vector`) and `CREATE EXTENSION vector` enabled; seed the relational `tariffs` table (`T-302` at `6.20%`, `T-303` at `2.10%`), the foreign-keyed `shipments` table (`fk_tariff`) with a GIN-indexed `JSONB` metadata column, and `tariff_clauses` embeddings (expanded with decoys and an HNSW index); verify that SQL metadata-filtered RAG evicts expired `CL-2025-RTM` (`4.5%`) and Hamburg `CL-2026-HAM` while ranking active Rotterdam `CL-2026-RTM` first joined to `T-302` (`6.20%`), confirm `EXPLAIN ANALYZE` uses your HNSW index and returns all `5/5` filtered rows (using `hnsw.iterative_scan=strict_order` or an immutable partial HNSW index), benchmark `psycopg_pool` (and built-in PgBouncer on port `6432` if upgraded to `GeneralPurpose`) against fresh per-request port `5432` connections to prove the latency drop, and **delete the PostgreSQL server immediately afterward** (`az postgres flexible-server delete`) so hourly billing drops to `$0.00/hr` while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` live; you are done when your terminal shows active Rotterdam `CL-2026-RTM` ranked first with `T-302 6.20%`, `EXPLAIN ANALYZE` `Index Scan` returning `rows=5/5`, pooled latency beating fresh port `5432` connections cleanly, and `az postgres flexible-server list -g rg-coppergate -o tsv` returning empty.

---

## Prerequisites

- Active Azure CLI login (`az login`) targeting your subscription with existing `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26`.
- Local `psql` client (`postgresql-client` on Linux, `brew install libpq` on macOS, or `winget install PostgreSQL.PostgreSQL` on Windows).
- Python virtual environment (`~/coppergate/postgres/.venv`) with `psycopg[binary]`, `psycopg-pool`, and `azure-identity` installed:
  ```bash
  python3 -m venv ~/coppergate/postgres/.venv
  source ~/coppergate/postgres/.venv/bin/activate
  pip install -q "psycopg[binary]" psycopg-pool azure-identity
  ```

---

## Step 1: Provision Entra-Only PostgreSQL 16 and Allowlist `pgvector`

**Linux / macOS (Bash):**
```bash
export RG="rg-coppergate"
export PG="pg-coppergate26"
MY_IP=$(curl -s https://api.ipify.org)

az postgres flexible-server create -g "$RG" -n "$PG" -l eastus2 \
  --version 16 --tier Burstable --sku-name Standard_B1ms --storage-size 32 \
  --microsoft-entra-auth Enabled --password-auth Disabled \
  --public-access "$MY_IP" --yes --only-show-errors -o none

USER_ID=$(az ad signed-in-user show --query id -o tsv)
USER_UPN=$(az ad signed-in-user show --query userPrincipalName -o tsv)
az postgres flexible-server microsoft-entra-admin create -g "$RG" -s "$PG" \
  --object-id "$USER_ID" --display-name "$USER_UPN" --type User --only-show-errors -o none

az postgres flexible-server db create -g "$RG" -s "$PG" -d coppergate --only-show-errors -o none
az postgres flexible-server parameter set -g "$RG" -s "$PG" \
  --name azure.extensions --value vector --only-show-errors -o none

while [ "$(az postgres flexible-server show -g "$RG" -n "$PG" --query state -o tsv --only-show-errors)" != "Ready" ]; do
  sleep 10
done

export PGHOST="${PG}.postgres.database.azure.com"
export PGDATABASE="coppergate"
export PGSSLMODE="require"
export PGUSER="$USER_UPN"
export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)
```

---

## Step 2: Seed Relational + GIN `JSONB` Schema, `pgvector` Clauses, Decoys, and HNSW Indexes

Save `module6_solo_seed.sql` and run `psql -v ON_ERROR_STOP=1 -f module6_solo_seed.sql`:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS tariffs (
  tariff_code TEXT PRIMARY KEY,
  description TEXT NOT NULL,
  surcharge_pct NUMERIC(5,2) NOT NULL CHECK (surcharge_pct >= 0)
);

CREATE TABLE IF NOT EXISTS shipments (
  manifest_id TEXT PRIMARY KEY,
  tariff_code TEXT NOT NULL CONSTRAINT fk_tariff REFERENCES tariffs(tariff_code),
  port_code TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_shipments_meta_gin ON shipments USING GIN (metadata);

CREATE TABLE IF NOT EXISTS tariff_clauses (
  clause_id TEXT PRIMARY KEY,
  tariff_code TEXT NOT NULL REFERENCES tariffs(tariff_code),
  port_code TEXT NOT NULL,
  cold_chain BOOLEAN NOT NULL,
  effective_from DATE NOT NULL,
  effective_to DATE NOT NULL,
  clause_text TEXT NOT NULL,
  embedding vector(8) NOT NULL
);

INSERT INTO tariffs (tariff_code, description, surcharge_pct) VALUES
  ('T-302', 'EU cold-chain vaccine surcharge', 6.20),
  ('T-303', 'EU standard dry cargo tariff', 2.10)
ON CONFLICT DO NOTHING;

INSERT INTO shipments (manifest_id, tariff_code, port_code, metadata) VALUES
  ('CG-4821', 'T-302', 'RTM', '{"cold_chain":true,"hs":"3002.41","temp_c":"+2 to +8"}'::jsonb),
  ('CG-4822', 'T-303', 'RTM', '{"cold_chain":false,"hs":"8471.30"}'::jsonb)
ON CONFLICT DO NOTHING;

TRUNCATE tariff_clauses;
INSERT INTO tariff_clauses VALUES
  ('CL-2025-RTM','T-302','RTM',true,'2025-01-01','2025-12-31','Expired 2025 Rotterdam 4.5% rule','[0.68,0.52,0.38,0.34,0,0,0,0]'),
  ('CL-2026-HAM','T-302','HAM',true,'2026-01-01','2030-12-31','Hamburg cold-chain customs surcharge','[0.60,0.62,0.36,0.35,0,0,0,0]'),
  ('CL-2026-RTM','T-302','RTM',true,'2026-01-01','2030-12-31','Active Rotterdam cold-chain vaccine surcharge','[0.52,0.48,0.45,0.42,0.34,0,0,0]'),
  ('CL-2026-RTM2','T-302','RTM',true,'2026-01-01','2030-12-31','Rotterdam 4-hour ferry cutoff cold-chain hold','[0.48,0.44,0.40,0.38,0.42,0.30,0,0]'),
  ('CL-2026-DRY','T-303','RTM',false,'2026-01-01','2030-12-31','Rotterdam dry container invoice rule','[0.10,0.12,0.20,0.15,0.55,0.50,0.45,0.38]');

-- Expand to 10,000 rows: 98 more active Rotterdam cold-chain + 397 close decoys + 9,500 archive rows
INSERT INTO tariff_clauses
SELECT 'CL-RTM-' || lpad(i::text,3,'0'),'T-302','RTM',true,'2026-01-01','2030-12-31','Rotterdam cold clause',
       ARRAY[0.50-i*0.0004,0.46-i*0.0003,0.42,0.39,0.36+i*0.0005,0.15,0,0]::real[]::vector
FROM generate_series(3,100) i;

INSERT INTO tariff_clauses
SELECT 'CL-DEC-' || lpad(i::text,3,'0'),'T-302',
       CASE WHEN i%2=0 THEN 'HAM' ELSE 'RTM' END, i%2=0, '2026-01-01','2030-12-31','Close non-matching decoy',
       ARRAY[0.64+(i%7)*0.001,0.56-(i%5)*0.001,0.40,0.34,0.01,0,0,0]::real[]::vector
FROM generate_series(1,397) i;

INSERT INTO tariff_clauses
SELECT 'CL-ARC-' || lpad(i::text,4,'0'),'T-303',
       CASE WHEN i%5=0 THEN 'RTM' ELSE 'ANR' END, i<=1000, '2026-01-01','2030-12-31','EU archive clause',
       ARRAY[0.05,0.08,abs(sin(i::real)),abs(cos(i::real)),0.4,0.4,0.3,0.2]::real[]::vector
FROM generate_series(1,9500) i;

CREATE INDEX idx_clauses_hnsw ON tariff_clauses USING hnsw (embedding vector_cosine_ops) WITH (m=16, ef_construction=64);
CREATE INDEX idx_clauses_rtm_cold_hnsw ON tariff_clauses USING hnsw (embedding vector_cosine_ops)
  WHERE port_code = 'RTM' AND cold_chain = true;
ANALYZE tariff_clauses;
```

---

## Step 3: Verify Filtered RAG, `EXPLAIN ANALYZE` Index Scan, and Pooled vs Fresh Latency

*(Optional PgBouncer upgrade before running: scale to `GeneralPurpose` `Standard_D2ds_v5` and set `pgbouncer.enabled=true`, then pass `--port 6432` to the script below. Keep Step 4 teardown ready either way!)*

Save `module6_solo_verify.py` and run `python module6_solo_verify.py` (or `python module6_solo_verify.py 6432` if built-in PgBouncer is enabled):

```python
import sys, time, psycopg
from concurrent.futures import ThreadPoolExecutor
from psycopg_pool import ConnectionPool

q = "[0.64,0.56,0.40,0.34,0,0,0,0]"
pool_port = int(sys.argv[1]) if len(sys.argv) > 1 else 5432

SQL_RAG = (
    "SELECT c.clause_id, c.tariff_code, t.surcharge_pct, c.embedding <=> %s::vector AS dist "
    "FROM tariff_clauses c JOIN tariffs t USING (tariff_code) "
    "WHERE c.port_code='RTM' AND c.cold_chain AND CURRENT_DATE BETWEEN c.effective_from AND c.effective_to "
    "ORDER BY dist LIMIT 5"
)

# 1. Verify metadata-filtered RAG & EXPLAIN ANALYZE HNSW index usage
with psycopg.connect(prepare_threshold=None) as conn:
    ver = conn.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()[0]
    if tuple(map(int, ver.split(".")[:2])) >= (0, 8):
        conn.execute("SET LOCAL hnsw.iterative_scan = strict_order")
    else:
        conn.execute("SET LOCAL hnsw.ef_search = 500")
    plan_json = conn.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + SQL_RAG, (q,)).fetchone()[0][0]
    rows = conn.execute(SQL_RAG, (q,)).fetchall()

node = plan_json["Plan"]
while "Plans" in node and "Scan" not in node["Node Type"]:
    node = node["Plans"][0]
print(f"rag_top: {rows[0][0]} tariff={rows[0][1]} rate={rows[0][2]}% dist={rows[0][3]:.3f} rows={len(rows)}/5")
print(f"explain: {node['Node Type']} [{node.get('Index Name', 'none')}] ms={plan_json['Execution Time']:.2f}")

# 2. Benchmark fresh port 5432 connects vs pooled connects (Belief B11)
def run_bench(mode, port):
    kw = {"port": port, "prepare_threshold": None}
    pool = None if mode == "fresh" else ConnectionPool("", kwargs=kw, min_size=4)
    get = pool.connection if pool else (lambda: psycopg.connect(**kw))
    def hit(_):
        t0 = time.perf_counter()
        with get() as c, c.transaction():
            c.execute("SET LOCAL hnsw.ef_search = 40")
            top = c.execute(SQL_RAG, (q,)).fetchone()[0]
        return (time.perf_counter() - t0) * 1000, top
    if pool: pool.wait()
    t1 = time.perf_counter()
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(hit, range(24)))
    tot, p95 = time.perf_counter() - t1, sorted(r[0] for r in res)[22]
    if pool: pool.close()
    print(f"{mode:8s} port={port} total={tot:.2f}s p95={p95:.1f}ms top={res[0][1]}")

run_bench("fresh", 5432)
run_bench("pooled", pool_port)
```

---

## Step 4: Mandatory Teardown — Delete PostgreSQL Server to Stop Hourly Billing!

Run this immediately once Step 3 confirms your outputs, while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` live:

```bash
az postgres flexible-server delete -g "$RG" -n "$PG" --yes --only-show-errors
az postgres flexible-server list -g "$RG" -o tsv
```

**Expected end screen indicators:**
- Filtered RAG prints **`rag_top: CL-2026-RTM tariff=T-302 rate=6.20% dist=0.095 rows=5/5`** (zero expired `CL-2025-RTM` or Hamburg `CL-2026-HAM` leakage).
- Execution plan prints **`explain: Index Scan [idx_clauses_rtm_cold_hnsw]`** (or `idx_clauses_hnsw`) in low single-digit milliseconds.
- Pooling benchmark shows **`pooled`** slashing total seconds and `p95` milliseconds sharply compared to **`fresh`** on port `5432`.
- **`az postgres flexible-server list -g rg-coppergate -o tsv` returns empty** (`$0.00/hr` PostgreSQL spend!), while `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` remain active.

---

## Self-Check Answers (Confirm Your Reasoning)

1. **Why must SQL `WHERE` filters run before `ORDER BY embedding <=> %s::vector LIMIT k` instead of filtering results in Python afterward?**
   Closer expired clauses (`CL-2025-RTM`) or wrong-port clauses (`CL-2026-HAM`) can outrank active Rotterdam rules by cosine distance and occupy every `LIMIT k` slot, leaving Python post-filtering with zero valid clauses.
2. **Why did `EXPLAIN ANALYZE` show `0/5` rows on a full HNSW index under a selective Rotterdam filter, and why wasn't `CURRENT_DATE` put inside the partial HNSW index predicate?**
   An HNSW index returns its `hnsw.ef_search` globally closest candidates before PostgreSQL applies the `WHERE` filter (Belief `B10`), so 40 closer decoys starve the query to `0/5` rows; enabling `hnsw.iterative_scan=strict_order` or creating a partial HNSW index fixes it. PostgreSQL requires partial index predicates to be `IMMUTABLE`, so volatile `CURRENT_DATE` stays in the query `WHERE` clause.
3. **Why does built-in PgBouncer require `GeneralPurpose` or `MemoryOptimized`, listen on port `6432`, and require `prepare_threshold=None` plus `SET LOCAL` in `transaction` mode?**
   Azure restricts built-in PgBouncer to `GeneralPurpose` and `MemoryOptimized` tiers and exposes it on port `6432` while direct PostgreSQL remains on `5432`. Because `transaction` mode reassigns backend sessions between transactions, `psycopg`'s automatic prepared statements (`prepare_threshold=5` default) fail across backends and session-level `SET` leaks settings across unrelated callers.
