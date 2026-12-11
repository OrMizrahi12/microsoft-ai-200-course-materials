# Lesson 05-03: Store Embeddings and Run Vector Similarity Search in Cosmos DB

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/cosmos` against your live serverless Cosmos DB account
(`cosmos-coppergate26`, created with `EnableServerless EnableNoSQLVectorSearch` in Lesson `05-01`
and restored to `Session` consistency in Lesson `05-02`).

Copy `vector-policy.json`, `vector-index-policy.json`, `setup-vector-containers.sh`,
`semantic_search.py`, and `agent_memory.py` into `~/coppergate/cosmos` before Step 1.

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

## Step 1: Create the DiskANN vector container and TTL-backed agent memory container

Create `incidents` (`/portCode`) with `vector-policy.json` (8-dim `float32` cosine embeddings on
`/embedding`) and `vector-index-policy.json` (excluding `/embedding/*` from standard range indexing
and indexing `/embedding` with `diskANN`), plus `agent_memory` (`/sessionId`) with a 30-day default
TTL (`2592000` seconds). Omit `--throughput` because `cosmos-coppergate26` is serverless.

**Linux / macOS (Bash):**
```bash
bash setup-vector-containers.sh
```

**Windows (PowerShell):**
```powershell
az cosmosdb sql container create -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate `
  -n incidents -p /portCode --vector-embeddings "@vector-policy.json" `
  --idx "@vector-index-policy.json" --only-show-errors -o none

az cosmosdb sql container create -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate `
  -n agent_memory -p /sessionId --ttl 2592000 --only-show-errors -o none

$Q1 = "{container:resource.id,pk:resource.partitionKey.paths[0],vecIndex:resource.indexingPolicy.vectorIndexes[0].type,dims:resource.vectorEmbeddingPolicy.vectorEmbeddings[0].dimensions}"
$Q2 = "{container:resource.id,pk:resource.partitionKey.paths[0],defaultTtl:resource.defaultTtl}"
az cosmosdb sql container show -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate `
  -n incidents --query $Q1 --only-show-errors -o yaml
az cosmosdb sql container show -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate `
  -n agent_memory --query $Q2 --only-show-errors -o yaml
```

Expected YAML confirmation:
```yaml
container: incidents
dims: 8
pk: /portCode
vecIndex: diskANN
container: agent_memory
defaultTtl: 2592000
pk: /sessionId
```

---

## Step 2: Store embeddings and run unfiltered vs port-filtered `VectorDistance` search

Run `semantic_search.py`. It uses a deterministic 8-dimensional pure-Python `embed()` helper so you
can run the exact Cosmos DB float32 vector pipeline with zero extra API keys or cost (in production,
swap `embed()` for your embedding model endpoint such as `text-embedding-3-small` and update
`dimensions` in `vector-policy.json` at container creation time).

It seeds three Coppergate Freight port incidents (`INC-401 [RTM]`, `INC-402 [HAM]`, `INC-403 [RTM]`)
and queries `"cold chilled tariff delay"` twice: once cross-partition (`ALL`), then scoped with
`WHERE c.portCode=@port` and `partition_key="RTM"`:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python semantic_search.py
```

Expected output (Cosmos DB `cosine` `VectorDistance` returns similarity from `-1` to `+1`, sorted
most similar first automatically):
```text
ALL INC-402[HAM]=0.96 INC-401[RTM]=0.93 INC-403[RTM]=0.30
RTM INC-401[RTM]=0.93 INC-403[RTM]=0.30
```

Notice two results:
1. Unfiltered `ALL` lets Hamburg's `INC-402` (`0.96`) hijack rank one; adding `WHERE c.portCode=@port`
   plus `partition_key="RTM"` restricts results strictly to Rotterdam inside one partition.
2. `INC-401` (`0.93`) ranks first despite sharing zero words with `"cold chilled tariff delay"`,
   while dry-cargo `INC-403` sinks to `0.30` even though it shares the literal word `"tariff"`.

---

## Step 3: Persist and recall multi-turn agent memory inside one session partition

Run `agent_memory.py` to store three ordered turns for Maya Lin's `sess-CG-4821` triage session plus
one turn for `sess-CG-4822`, then retrieve only `sess-CG-4821` in chronological order with a single-
partition query (`partition_key="sess-CG-4821"`):

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python agent_memory.py
```

Expected output (exact RU may vary slightly):
```text
turn 1 [user     ] Check cold hold rules for CG-4821.
turn 2 [assistant] Matched INC-401: verify +2 to +8C.
turn 3 [user     ] Flag priority before 4h ferry cutoff.
session_read_ru: 2.87 RU (single partition)
```

> **TTL tip:** Every turn automatically inherits the container's 30-day default TTL (`2592000` s).
> To keep a durable user preference item indefinitely inside the same container, set `"ttl": -1` on
> that item. Leave both `incidents` and `agent_memory` live on your serverless `cosmos-coppergate26`
> account (`$0.00/hr` idle) for subsequent Module 5 exercises.

---

## Vector index decision quick reference

| Vector index type | Max dimensions | Search method | Best workload |
|---|---|---|---|
| `flat` | 505 | Exact brute-force in main index | Small vector sets (< 1,000 per partition) needing 100% exact recall |
| `quantizedFlat` | 4,096 | Compressed brute-force (quantized) | Medium datasets (~1,000–50,000 vectors per physical partition) |
| `diskANN` | 4,096 | Disk-backed graph ANN (falls back to full scan below ~1,000 vectors) | Large-scale production (> 50,000 to millions of vectors) needing low latency & low RUs |
