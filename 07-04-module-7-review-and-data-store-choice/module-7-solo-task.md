# Module 7 Solo Task: Entra-Only Azure Managed Redis, Active Invalidation, Streams Recovery, Semantic Cache, and Teardown

Inside your existing `rg-coppergate` resource group, provision a passwordless Entra-only Azure Managed Redis `Balanced_B0` cluster (`amr-coppergate26` in `swedencentral`) with `--clustering-policy EnterpriseCluster`, `--eviction-policy NoEviction`, `--modules name=RediSearch`, `--access-keys-auth Disabled`, and a `coppergate-dev` access policy assignment on `--database-name default`; run three terminal proofs using `DefaultAzureCredential` over TLS port `10000`: prove Belief `B12` by showing a `300`-second TTL still serves stale `T-302=6.20%` after the source store updates to `7.50%` before `r.delete("tariff:T-302")` reloads `7.50%`, prove Redis Streams replays three offline manifests and recovers crashed worker `w1`'s `CG-4822` from `pending=1` back to `pending=0` via `XAUTOCLAIM`, and prove RediSearch `idx:semcache` returns a rephrased Rotterdam semantic `HIT` at `d=0.043` while blocking Rotterdam dry cargo (`d=0.771>0.15`) and Hamburg (`hits=0` via `@port:{HAM}`); finally, **delete `amr-coppergate26` immediately afterward** (`az redisenterprise delete`) so hourly billing drops to `$0.00/hr` while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` live. You are done when your terminal shows `reloaded_read: [MISS] T-302=7.50%`, `reclaimed: by=w2 acked=CG-4822 pending=0`, `b2 [RTM] exact=MISS sem=HIT d=0.043 T-302 6.20%` alongside `b3`/`b4` misses, and empty `az redisenterprise list -g rg-coppergate -o tsv` output.

---

## Prerequisites

- Active Azure CLI login (`az login`) targeting your subscription with existing `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26`.
- Python virtual environment (`~/coppergate/redis/.venv`) with `redis`, `redis-entraid`, and `azure-identity` installed (zero `numpy` required):
  ```bash
  mkdir -p ~/coppergate/redis && cd ~/coppergate/redis
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -q redis redis-entraid azure-identity
  ```

---

## Step 1: Provision Entra-Only `Balanced_B0` Managed Redis with `RediSearch`

**Linux / macOS (Bash):**
```bash
export RG="rg-coppergate"
export LOC="swedencentral"
export AMR="amr-coppergate26"

az extension add -n redisenterprise --only-show-errors

az redisenterprise create -g "$RG" -n "$AMR" -l "$LOC" \
  --sku Balanced_B0 --public-network-access Enabled \
  --clustering-policy EnterpriseCluster --eviction-policy NoEviction \
  --modules name=RediSearch --high-availability Disabled \
  --access-keys-auth Disabled --only-show-errors -o none

USER_ID=$(az ad signed-in-user show --query id -o tsv)
az redisenterprise database access-policy-assignment create -g "$RG" \
  --cluster-name "$AMR" --database-name default -n coppergate-dev \
  --access-policy-name default --object-id "$USER_ID" \
  --only-show-errors -o none

az redisenterprise database show -g "$RG" --cluster-name "$AMR" \
  --query "{port:port,keys:accessKeysAuthentication,cluster:clusteringPolicy,eviction:evictionPolicy,module:modules[0].name}" \
  -o yaml --only-show-errors

export REDIS_HOST=$(az redisenterprise show -g "$RG" -n "$AMR" --query hostName -o tsv --only-show-errors)
```

Confirm the YAML summary prints `port: 10000`, `keys: Disabled`, `cluster: EnterpriseCluster`, `eviction: NoEviction`, and `module: RediSearch`.

---

## Step 2: Proof 1 — Belief `B12` Stale TTL vs Active `r.delete()` Invalidation

Save `solo_invalidation.py` and run `python solo_invalidation.py`:

```python
import json, os, redis
from redis_entraid.cred_provider import create_from_default_azure_credential

KEY, SOURCE = "tariff:T-302", {"T-302": {"port": "RTM", "rate": "6.20%"}}
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=True, credential_provider=cp)

def read_aside(code, ttl=300):
    if (raw := r.get(KEY)) is not None:
        return json.loads(raw)["rate"], "HIT", r.ttl(KEY)
    r.setex(KEY, ttl, json.dumps(SOURCE[code]))
    return SOURCE[code]["rate"], "MISS", r.ttl(KEY)

r.setex(KEY, 300, json.dumps(SOURCE["T-302"]))
SOURCE["T-302"]["rate"] = "7.50%"  # EU customs raises T-302 mid-morning
rate, tag, left = read_aside("T-302")
print(f"ttl_only_read:  [{tag:4}] T-302={rate}  ttl={left}s  (source=7.50%)")
print(f"active_delete:  removed={r.delete(KEY)}  key={KEY}")
rate, tag, left = read_aside("T-302")
print(f"reloaded_read:  [{tag:4}] T-302={rate}  ttl={left}s  (source=7.50%)")
```

---

## Step 3: Proof 2 — Redis Streams Offline Replay and `XAUTOCLAIM` Crash Recovery

Save `solo_streams.py` and run `python solo_streams.py`:

```python
import os, time, redis
from redis_entraid.cred_provider import create_from_default_azure_credential

S, G = "coppergate:manifests", "triage-workers"
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=True, credential_provider=cp)

r.delete(S)
for m in ("CG-4821", "CG-4822", "CG-4825"):
    r.xadd(S, {"manifest": m, "port": "RTM"}, maxlen=1000, approximate=True)
r.xgroup_create(S, G, id="0", mkstream=True)
print(f"appended:  count={r.xlen(S)}  stream={S}  (before workers)")

w1 = r.xreadgroup(G, "w1", {S: ">"}, count=2)[0][1]
r.xack(S, G, w1[0][0])  # w1 ACKs CG-4821, crashes before CG-4822
print(f"worker_w1: acked={w1[0][1]['manifest']}  crashed={w1[1][1]['manifest']}")

w2 = r.xreadgroup(G, "w2", {S: ">"}, count=2)[0][1]
r.xack(S, G, w2[0][0])
p1 = r.xpending(S, G)["pending"]
print(f"worker_w2: acked={w2[0][1]['manifest']}  pending={p1}")

time.sleep(0.2)
cid, doc = r.xautoclaim(S, G, "w2", min_idle_time=100)[1][0]
r.xack(S, G, cid)
p2 = r.xpending(S, G)["pending"]
print(f"reclaimed: by=w2  acked={doc['manifest']}  pending={p2}")
```

---

## Step 4: Proof 3 — RediSearch Semantic Cache HIT + Cosine and `@port` Miss Guards

Save `solo_semantic_cache.py` and run `python solo_semantic_cache.py`:

```python
import os, struct, redis
from time import perf_counter as now, sleep
from redis.commands.search.field import TagField, TextField, VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType
from redis.commands.search.query import Query
from redis_entraid.cred_provider import create_from_default_azure_credential

TTL, THRESH, ANS = 300, 0.15, "T-302 6.20%"
pack = lambda v: struct.pack("<8f", *v)
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=False, credential_provider=cp)
ft = r.ft("idx:semcache")

try:
    ft.dropindex(True)
except redis.ResponseError:
    pass

ft.create_index(
    (TagField("port"), TextField("answer"),
     VectorField("vec", "HNSW", {"TYPE": "FLOAT32", "DIM": 8, "DISTANCE_METRIC": "COSINE"})),
    definition=IndexDefinition(["semcache:"], index_type=IndexType.HASH),
)

def knn(port, vec):
    q = Query(f"(@port:{{{port}}})=>[KNN 1 @vec $blob AS dist]").dialect(2)
    q.return_fields("answer", "dist").sort_by("dist")
    return ft.search(q, query_params={"blob": pack(vec)}).docs

V1 = [.92, .88, .12, .08, .84, .79, .15, .10]
V2 = [.76, .94, .34, .28, .62, .88, .36, .30]
V3 = [.08, .10, .92, .89, .11, .07, .88, .85]
CASES = [
    ("b1", "RTM", "Rotterdam vaccine surcharge?", V1, True),
    ("b2", "RTM", "EU duty on cold vials RTM?", V2, False),
    ("b3", "RTM", "Rotterdam dry pallet fee?", V3, False),
    ("b4", "HAM", "Hamburg dry pallet fee?", V3, False),
]

r.ping()
r.delete(f"ex:{CASES[0][2]}")
for tag, p, q_text, v, fill in CASES:
    t0 = now()
    ex = "HIT " if r.get(f"ex:{q_text}") else "MISS"
    docs = knn(p, v)
    d = float(docs[0].dist) if docs else None
    if d is not None and d < THRESH:
        out = f"sem=HIT  d={d:.3f} {docs[0].answer}"
    elif fill:
        sleep(0.45)
        r.setex(f"ex:{q_text}", TTL, ANS)
        r.hset("semcache:q1", mapping={"port": p, "prompt": q_text, "answer": ANS, "vec": pack(v)})
        r.expire("semcache:q1", TTL)
        out = f"sem=MISS llm {TTL}s"
    else:
        out = f"sem=MISS d={d:.3f}>0.15" if docs else "sem=MISS hits=0"
    print(f"{tag} [{p}] exact={ex} {out:28} {(now()-t0)*1000:5.1f} ms")
```

---

## Step 5: Mandatory Teardown — Delete Azure Managed Redis to Stop Hourly Billing!

Run this immediately once Steps 2–4 confirm your outputs, while keeping `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` (`$0.00/hr` idle) live:

```bash
az redisenterprise delete -g "$RG" -n "$AMR" --yes --only-show-errors
az redisenterprise list -g "$RG" -o tsv
```

**Expected end-screen indicators:**
- Step 2 prints **`ttl_only_read: [HIT ] T-302=6.20% ... (source=7.50%)`**, **`active_delete: removed=1 key=tariff:T-302`**, and **`reloaded_read: [MISS] T-302=7.50%`**.
- Step 3 prints **`appended: count=3`**, **`worker_w2: acked=CG-4825 pending=1`**, and **`reclaimed: by=w2 acked=CG-4822 pending=0`**.
- Step 4 prints **`b2 [RTM] exact=MISS sem=HIT d=0.043 T-302 6.20%`** (over 10x faster than `b1`), **`b3 [RTM] exact=MISS sem=MISS d=0.771>0.15`**, and **`b4 [HAM] exact=MISS sem=MISS hits=0`**.
- Step 5 prints **empty output** from `az redisenterprise list -g rg-coppergate -o tsv` (`$0.00/hr` Redis spend!), while `rg-coppergate`, `acrcoppergate26`, and serverless `cosmos-coppergate26` remain active.

---

## Self-Check Answers (Confirm Your Reasoning)

1. **Why did `amr-coppergate26` need `--clustering-policy EnterpriseCluster`, `--eviction-policy NoEviction`, and `--modules name=RediSearch` at creation time, and does `NoEviction` disable key TTL?**
   Azure Managed Redis allows enabling modules like `RediSearch` only at cluster creation time and requires `EnterpriseCluster` + `NoEviction`. `NoEviction` only stops Redis from evicting keys when memory is full; explicit expirations (`SETEX` / `EXPIRE`) still expire keys automatically on schedule.
2. **Why does a `300`-second TTL alone fail Belief `B12`, and why does Redis Pub/Sub fail restarting workers?**
   TTL counts down passively, so cache-aside keeps serving stale `6.20%` as a `HIT` until `300` seconds elapse; active `r.delete()` inside the update path forces immediate reload. Redis Pub/Sub stores zero history, so offline or restarting listeners permanently miss broadcasts, whereas Redis Streams persists entries in a consumer group's Pending Entries List until `XACK` or `XAUTOCLAIM`.
3. **Why must a RediSearch semantic cache pair a tight cosine threshold (`d < 0.15`) with a metadata pre-filter (`@port:{RTM}`), and how do Cosmos DB, PostgreSQL `pgvector`, and Managed Redis split Domain 2?**
   Without a tight cosine cutoff and `@port` filter, unrelated dry-cargo or Hamburg prompts can falsely match cached Rotterdam vaccine answers (cache poisoning). Across Domain 2, assign flexible JSON, DiskANN incidents, session agent memory, and Change Feed streams to **Cosmos DB for NoSQL**, strict foreign-key billing tables and SQL date-filtered RAG to **PostgreSQL `pgvector`**, and sub-5 ms hot/semantic caching plus fast worker streams to **Azure Managed Redis**.
