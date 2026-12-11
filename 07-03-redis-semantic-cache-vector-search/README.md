# Lesson 07-03: Build a Semantic Cache with RediSearch Vector Indexing

Follow-along commands and Python scripts for creating an HNSW cosine vector index (`idx:semcache`) on Coppergate Freight's passwordless Azure Managed Redis cluster (`amr-coppergate26`), proving a >10x latency win on rephrased broker questions despite exact-key misses, verifying dual false-positive guards (cosine distance threshold + `@port` tag filter), and tearing down the hourly cluster cleanly after Module 7.

## Included Files
- `redis_semantic_cache.py` — Connects over TLS on port `10000` with `DefaultAzureCredential` (`redis-entraid`) and `decode_responses=False`, packs 8-D vectors into IEEE 754 little-endian `float32` bytes via pure stdlib `struct.pack("<8f", *v)` (no `numpy` required), creates the HNSW cosine hash index `idx:semcache` on `semcache:*` keys using `redis.commands.search.index_definition`, and defines the hybrid pre-filtered `knn(p, v)` helper (`(@port:{p})=>[KNN 1 @vec $blob AS dist]` with `DIALECT 2`).
- `hit_latency_test.py` — Warms the connection (`r.ping()`), resets `idx:semcache`, and benchmarks four broker requests (`b1` cold Rotterdam vaccine surcharge miss paying a 450 ms simulated AI backend and saving `semcache:q1` with a 300 s TTL; `b2` rephrased Rotterdam cold-vials question scoring a semantic hit at `d=0.043 < 0.15`; `b3` unrelated Rotterdam dry-pallet question blocked at `d=0.771 > 0.15`; `b4` Hamburg dry-pallet question isolated to `hits=0` by `@port:{HAM}`).

## Prerequisites
- Live `amr-coppergate26` (`Balanced_B0`, `swedencentral`, `EnterpriseCluster`, `NoEviction`, `RediSearch`, Entra-only auth on port `10000`) and `~/coppergate/redis/.venv` (`redis` + `redis-entraid`) from Lesson `07-01`
- Active Azure CLI sign-in (`az login`) with the `coppergate-dev` Entra ID access policy on the `default` database
- Zero `numpy` install needed: vectors are serialized with Python's built-in `struct.pack("<8f", *v)`

---

## Step 1 — Verify `RediSearch` module and export `REDIS_HOST`

### Bash (Linux / macOS)
```bash
cd ~/coppergate/redis
source .venv/bin/activate
export REDIS_HOST=$(az redisenterprise show -g rg-coppergate -n amr-coppergate26 --query hostName -o tsv --only-show-errors)
az redisenterprise database show -g rg-coppergate --cluster-name amr-coppergate26 \
  --query "{port:port,keys:accessKeysAuthentication,cluster:clusteringPolicy,eviction:evictionPolicy,module:modules[0].name}" \
  -o yaml --only-show-errors
```

### PowerShell (Windows)
```powershell
Set-Location "$HOME\coppergate\redis"
.\.venv\Scripts\Activate.ps1
$env:REDIS_HOST = az redisenterprise show -g rg-coppergate -n amr-coppergate26 --query hostName -o tsv --only-show-errors
az redisenterprise database show -g rg-coppergate --cluster-name amr-coppergate26 `
  --query "{port:port,keys:accessKeysAuthentication,cluster:clusteringPolicy,eviction:evictionPolicy,module:modules[0].name}" `
  -o yaml --only-show-errors
```

Expected output confirms `cluster: EnterpriseCluster`, `eviction: NoEviction`, `keys: Disabled`, `module: RediSearch`, and `port: 10000`.

---

## Step 2 — Create the RediSearch HNSW vector index (`redis_semantic_cache.py`)

```bash
python redis_semantic_cache.py
```

Expected output:
```text
idx:semcache ready
```

`idx:semcache` indexes `HASH` keys prefixed with `semcache:` using `TagField("port")`, `TextField("answer")`, and `VectorField("vec", "HNSW", {"TYPE": "FLOAT32", "DIM": 8, "DISTANCE_METRIC": "COSINE"})` over passwordless Entra ID + TLS port `10000`.

---

## Step 3 — Benchmark semantic hits and false-positive guards (`hit_latency_test.py`)

```bash
python hit_latency_test.py
```

Expected output (exact timing varies with your round-trip latency to `swedencentral`; inside `swedencentral` Container Apps each Redis hop stays under `2 ms`, dropping `b2` under `5 ms`):
```text
b1 [RTM] exact=MISS sem=MISS llm 300s            840.8 ms
b2 [RTM] exact=MISS sem=HIT  d=0.043 T-302 6.20% 156.5 ms
b3 [RTM] exact=MISS sem=MISS d=0.771>0.15        156.0 ms
b4 [HAM] exact=MISS sem=MISS hits=0              155.9 ms
```

- `b1` — Cold broker question misses both caches, pays the 450 ms simulated AI backend, and stores `semcache:q1` (`T-302 6.20%`) with `TTL=300s`.
- `b2` — Rephrased Rotterdam vaccine question misses exact string lookup yet hits `semcache:q1` at `d=0.043 < 0.15` with zero AI model tokens (>5x faster over workstation WAN; >10x / sub-5 ms inside `swedencentral`).
- `b3` — Unrelated Rotterdam dry-cargo question is blocked by the cosine distance threshold (`d=0.771 > 0.15`), preventing false-positive cache poisoning.
- `b4` — Hamburg query is isolated cleanly by the hybrid `@port:{HAM}` tag filter (`hits=0`) before KNN scoring.

---

## Quick Decision Guide: Threshold Tuning & HNSW vs. FLAT

- **Exact key-value cache vs. semantic cache** — Use exact keys (`tariff:T-302`) for deterministic IDs; use a semantic cache for rephrased natural-language AI prompts.
- **Cosine distance threshold (`THRESH`)** — Too loose (e.g., `0.45`) risks false-positive cache poisoning that quotes wrong duties; too tight (e.g., `0.02`) collapses your hit rate and wastes AI tokens. Calibrate on real logged prompts (`0.10–0.20`) and pair with metadata tag filters (`@port`).
- **RediSearch `FLAT` vs. `HNSW`** — Choose `FLAT` for smaller caches (under ~10k entries) when 100% exact recall, lower memory, and zero graph-build overhead win; choose `HNSW` for large high-throughput semantic caches needing sub-millisecond approximate nearest-neighbor lookups.

---

## Step 4 — Mandatory Cost-Control Teardown (Stop Hourly Managed Redis Billing)

Once you finish Module 7, delete `amr-coppergate26` immediately to stop hourly cluster billing while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` (`$0.00/hr` idle) intact:

```bash
az redisenterprise delete -g rg-coppergate -n amr-coppergate26 --yes --only-show-errors
az redisenterprise list -g rg-coppergate -o tsv
```

Confirm `az redisenterprise list -g rg-coppergate -o tsv` returns empty.
