# Lesson 07-02: Coordinate Live AI Worker Events with Redis Pub/Sub and Redis Streams

Follow-along commands and Python scripts for comparing fire-and-forget **Redis Pub/Sub** fan-out against durable **Redis Streams** with consumer groups, pending-entry inspection (`XPENDING`), and crash recovery (`XAUTOCLAIM`) on Coppergate Freight's passwordless Azure Managed Redis cluster (`amr-coppergate26`).

## Included Files
- `redis_pubsub.py` — Connects passwordlessly with `DefaultAzureCredential` (`redis-entraid`), publishes `T-302 -> 7.50%` to `tariff_alerts` for an online subscriber, and connects a second subscriber 1 second later to prove `received=0 (missed offline)`.
- `redis_streams.py` — Appends three cold-chain manifests (`CG-4821`, `CG-4822`, `CG-4825`) to `coppergate:manifests` (`MAXLEN ~ 1000`) before workers start, creates consumer group `triage-workers` at `id="0"`, simulates worker `w1` crashing before acknowledging `CG-4822` (`pending=1`), and reclaims `CG-4822` with worker `w2` via `XAUTOCLAIM` back to `pending=0`.

## Prerequisites
- Live `amr-coppergate26` (`Balanced_B0`, `swedencentral`, `EnterpriseCluster`, `NoEviction`, `RediSearch`, Entra-only auth on port `10000`) and `~/coppergate/redis/.venv` (`redis` + `redis-entraid`) from Lesson `07-01`
- Active Azure CLI sign-in (`az login`) with the `coppergate-dev` Entra ID access policy on the `default` database

---

## Step 1 — Verify `EnterpriseCluster` proxy settings and export `REDIS_HOST`

```bash
cd ~/coppergate/redis
source .venv/bin/activate
export REDIS_HOST=$(az redisenterprise show -g rg-coppergate -n amr-coppergate26 --query hostName -o tsv --only-show-errors)
az redisenterprise database show -g rg-coppergate --cluster-name amr-coppergate26 \
  --query "{port:port,keys:accessKeysAuthentication,cluster:clusteringPolicy,state:provisioningState}" \
  -o yaml --only-show-errors
```

> **Why standard `redis.Redis` works on `EnterpriseCluster`:**
> Azure Managed Redis `EnterpriseCluster` routes commands through its managed proxy on port `10000` (TLS), so standard `redis.Redis` runs Pub/Sub channels and single-key Streams (`coppergate:manifests`) identically to standalone Redis without cluster redirect handling or hash tags.

---

## Step 2 — Run Redis Pub/Sub online vs offline subscriber contrast (`redis_pubsub.py`)

```bash
python redis_pubsub.py
```

Expected behavior:
- `online_sub` receives `'T-302 -> 7.50%'` immediately (`subs=1`) over TLS with Entra ID auth.
- `late_sub` connects 1 second after publish and receives **`0`** messages (`missed offline`) because Pub/Sub keeps zero message history.

---

## Step 3 — Run Redis Streams offline replay and crash recovery (`redis_streams.py`)

```bash
python redis_streams.py
```

Expected behavior:
- `appended:  count=3  stream=coppergate:manifests  (before workers)` — three manifests (`CG-4821`, `CG-4822`, `CG-4825`) are written with bounded approximate trimming (`MAXLEN ~ 1000`) before any worker connects.
- `worker_w1: acked=CG-4821  crashed=CG-4822` — consumer group `triage-workers` starts at `id="0"`, `w1` pulls 2 items, ACKs `CG-4821`, and simulates a crash before ACKing `CG-4822`.
- `worker_w2: acked=CG-4825  pending=1` — `w2` pulls and ACKs `CG-4825`, and `XPENDING` reveals `1` unacknowledged item stuck in the Pending Entries List.
- `reclaimed: by=w2  acked=CG-4822  pending=0` — `XAUTOCLAIM` transfers idle `CG-4822` to `w2`, which ACKs it and brings pending entries back to `0`.

---

## Quick Decision Rule: Pub/Sub vs. Streams vs. Enterprise Broker

- **Redis Pub/Sub**: live dashboards, browser tickers, or online cache-invalidation broadcasts where missing an event while disconnected is harmless.
- **Redis Streams (consumer groups)**: high-throughput, low-latency worker pipelines already running on Managed Redis that need ordered replay, competing workers, and crash recovery (`XPENDING`/`XACK`/`XAUTOCLAIM`) within bounded memory (`MAXLEN ~ 1000`).
- **Azure Service Bus**: dedicated enterprise message broker for regulated workloads requiring disk-backed durability, built-in dead-letter quarantine queues, ordered message sessions, and long-term compliance retention.

---

## Cost-Control Note

Keep `amr-coppergate26` running for the RediSearch vector semantic cache lab in Module 7. Delete the cluster immediately after finishing Module 7 to stop hourly billing:

```bash
az redisenterprise delete -g rg-coppergate -n amr-coppergate26 --yes --only-show-errors
```
