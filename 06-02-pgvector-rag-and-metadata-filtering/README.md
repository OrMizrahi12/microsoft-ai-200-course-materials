# Lesson 06-02: Build semantic retrieval and metadata-filtered RAG with pgvector

## Files in this kit

- `enable-pgvector.sh` — Allowlists the `vector` extension on `pg-coppergate26` through the Azure CLI server parameter `azure.extensions`, waits until the server state is `Ready`, and verifies the parameter and server state in YAML.
- `coppergate-tariffs-seed.sql` — Enables `pgvector` inside the `coppergate` database (`CREATE EXTENSION IF NOT EXISTS vector`), creates the normalized `tariff_clauses` table (`vector(8)` referencing `tariffs(tariff_code)`), and seeds five EU tariff clauses including an expired 2025 rule (`CL-2025-RTM`) and a Hamburg rule (`CL-2026-HAM`).
- `rag_query.py` — Connects from Python via `psycopg` v3 and `DefaultAzureCredential` (`https://ossrdbms-aad.database.windows.net/.default`) over `sslmode="require"` and runs either `unfiltered` cosine-distance search or `filtered` SQL metadata-filtered RAG joined to `tariffs`.

> **Prerequisite:** This lesson builds directly on `pg-coppergate26`, the `coppergate` database (`tariffs` and `shipments` tables), `psql`, and `~/coppergate/postgres/.venv` (`psycopg[binary]`, `azure-identity`) created in Lesson `06-01`. If you already allowlisted other extensions on your server, pass a comma-separated list to `--value` (for example, `--value vector,pg_stat_statements`).

---

## Step 1: Allowlist `vector` on PostgreSQL Flexible Server

### Bash (Linux / macOS)
```bash
cd ~/coppergate/postgres && source .venv/bin/activate
bash enable-pgvector.sh
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\postgres"; .\.venv\Scripts\Activate.ps1
$RG = "rg-coppergate"; $SRV = "pg-coppergate26"
az postgres flexible-server parameter set `
  -g $RG -s $SRV --name azure.extensions --value vector `
  --only-show-errors -o none
while ((az postgres flexible-server show -g $RG -n $SRV --query state -o tsv --only-show-errors) -ne "Ready") {
  Start-Sleep -Seconds 5
}
az postgres flexible-server parameter show -g $RG -s $SRV --name azure.extensions `
  --only-show-errors --query "{param:name,value:value,pendingRestart:isConfigPendingRestart}" -o yaml
az postgres flexible-server show -g $RG -n $SRV `
  --only-show-errors --query "{server:name,state:state}" -o yaml
```

---

## Step 2: Enable `pgvector` and seed `tariff_clauses` in `psql`

### Bash (Linux / macOS)
```bash
export PGHOST="pg-coppergate26.postgres.database.azure.com"
export PGDATABASE="coppergate"
export PGSSLMODE="require"
export PGUSER=$(az ad signed-in-user show --query userPrincipalName -o tsv)
export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)

psql -v ON_ERROR_STOP=1 -f coppergate-tariffs-seed.sql
psql -tA -F ': ' -c "SELECT 'extension', extname, extversion FROM pg_extension WHERE extname='vector';"
psql -tA -F ': ' -c "SELECT 'clauses', count(*) FROM tariff_clauses;"
```

### PowerShell (Windows)
```powershell
$env:PGHOST = "pg-coppergate26.postgres.database.azure.com"
$env:PGDATABASE = "coppergate"
$env:PGSSLMODE = "require"
$env:PGUSER = az ad signed-in-user show --query userPrincipalName -o tsv
$env:PGPASSWORD = az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv

psql -v ON_ERROR_STOP=1 -f coppergate-tariffs-seed.sql
psql -tA -F ": " -c "SELECT 'extension', extname, extversion FROM pg_extension WHERE extname='vector';"
psql -tA -F ": " -c "SELECT 'clauses', count(*) FROM tariff_clauses;"
```

---

## Step 3: Run unfiltered semantic search (the naive failure)

### Bash (Linux / macOS) and PowerShell (Windows)
```bash
python rag_query.py unfiltered
```

Expected output:
```text
mode: unfiltered
CL-2025-RTM port=RTM to=2025-12-31 dist=0.015 sim=0.985
CL-2026-HAM port=HAM to=2030-12-31 dist=0.035 sim=0.965
```
Without SQL metadata filters, expired 2025 `CL-2025-RTM` (`4.5%`) and Hamburg `CL-2026-HAM` take both `LIMIT 2` slots and push active Rotterdam `CL-2026-RTM` completely out of the result set.

---

## Step 4: Run metadata-filtered RAG and compare distance operators

### Bash (Linux / macOS) and PowerShell (Windows)
```bash
python rag_query.py filtered
```

Expected output:
```text
mode: filtered
CL-2026-RTM port=RTM to=2030-12-31 dist=0.095 sim=0.905
context: [CL-2026-RTM T-302 6.20%] Active Rotterdam vaccine clearance
CL-2026-RTM2 port=RTM to=2030-12-31 dist=0.189 sim=0.811
context: [CL-2026-RTM2 T-302 6.20%] Rotterdam +2 to +8 C ferry cutoff
```

Compare all three `pgvector` distance operators on `CL-2026-RTM`:
```bash
psql -tA -c "WITH q AS (SELECT '[0.64,0.56,0.40,0.34,0,0,0,0]'::vector v) \
SELECT format('%s cos=%s l2=%s ip=%s', clause_id, \
  round((embedding<=>v)::numeric,3), round((embedding<->v)::numeric,3), \
  round((embedding<#>v)::numeric,3)) \
FROM tariff_clauses, q WHERE clause_id='CL-2026-RTM';"
```

Expected output:
```text
CL-2026-RTM cos=0.095 l2=0.436 ip=-0.901
```

---

## Quick reference: `pgvector` operators vs Cosmos DB `VectorDistance`

- **`<=>` (cosine distance, `0.0` best, `2.0` opposite)** — Default for text embeddings where angle/meaning matters regardless of vector length (`1 - (a <=> b)` equals cosine similarity). Opposite sign direction from Cosmos DB `VectorDistance` cosine, which returns **cosine similarity** (`+1` best).
- **`<->` (L2 / Euclidean distance, `0.0` best)** — Use when vector magnitude carries real meaning alongside direction.
- **`<#>` (negative inner product, most negative best)** — Fastest dot-product ranking when every embedding is guaranteed unit-normalized (`norm = 1`), negated so PostgreSQL's ascending `ORDER BY` returns the strongest dot product first.
- **In-database SQL metadata filters vs Python post-filtering** — Always push port, date-window, and cold-chain predicates into SQL `WHERE` before `ORDER BY ... LIMIT k`; post-filtering in application code after `LIMIT 2` returns zero valid Rotterdam rows whenever expired or wrong-port clauses win the top slots.
