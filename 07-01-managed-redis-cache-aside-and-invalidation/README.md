# Lesson 07-01: Cache AI responses with expiration and invalidation on Azure Managed Redis

## Files in this kit

- `setup-redis.sh` — Provisions Coppergate Freight's Entra-only `Balanced_B0` Azure Managed Redis cluster (`amr-coppergate26`) in `swedencentral` with `EnterpriseCluster`, `NoEviction`, `RediSearch`, and disabled access keys, assigns the `default` Entra ID access policy on `--database-name default`, and prints GUID-free YAML status.
- `redis_cache.py` — Connects from Python over TLS on port `10000` using `redis-entraid` (`create_from_default_azure_credential(("https://redis.azure.com/.default",))`), implements cache-aside with a 300-second TTL (`r.setex`), and compares cold primary-store miss latency against a warm memory hit for tariff `T-302`.
- `invalidation_demo.py` — Seeds `tariff:T-302` at `6.20%` with a 300-second TTL, raises the primary source store rate to `7.50%`, demonstrates that TTL alone serves stale `6.20%`, and clears `tariff:T-302` with `r.delete()` so the very next read reloads fresh `7.50%`.

> **Prerequisites:** Azure CLI signed in (`az login`), resource group `rg-coppergate` in `swedencentral`, and Python 3.12+ with `venv`.

---

## Step 1: Create Python environment and provision `amr-coppergate26`

### Bash (Linux / macOS)
```bash
mkdir -p ~/coppergate/redis && cd ~/coppergate/redis
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check redis redis-entraid
az extension add -n redisenterprise --only-show-errors

RG=rg-coppergate; LOC=swedencentral; AMR=amr-coppergate26
az redisenterprise create -g "$RG" -n "$AMR" -l "$LOC" \
  --sku Balanced_B0 --public-network-access Enabled \
  --clustering-policy EnterpriseCluster --eviction-policy NoEviction \
  --modules name=RediSearch --high-availability Disabled \
  --access-keys-auth Disabled --only-show-errors -o none

az redisenterprise show -g "$RG" -n "$AMR" \
  --query "{name:name,sku:sku.name,state:provisioningState,host:hostName}" \
  -o yaml --only-show-errors
```

### PowerShell (Windows)
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\redis" | Out-Null
Set-Location "$HOME\coppergate\redis"
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -q --disable-pip-version-check redis redis-entraid
az extension add -n redisenterprise --only-show-errors

$RG = "rg-coppergate"; $LOC = "swedencentral"; $AMR = "amr-coppergate26"
az redisenterprise create -g $RG -n $AMR -l $LOC `
  --sku Balanced_B0 --public-network-access Enabled `
  --clustering-policy EnterpriseCluster --eviction-policy NoEviction `
  --modules name=RediSearch --high-availability Disabled `
  --access-keys-auth Disabled --only-show-errors -o none

az redisenterprise show -g $RG -n $AMR `
  --query "{name:name,sku:sku.name,state:provisioningState,host:hostName}" `
  -o yaml --only-show-errors
```

> **Why `EnterpriseCluster`, `NoEviction`, and `RediSearch` at creation time?**
> Azure Managed Redis locks module selection once a cluster exists, and `RediSearch` requires `EnterpriseCluster` and `NoEviction`. `NoEviction` only controls out-of-memory behavior — explicit TTL timers (`SETEX` / `EXPIRE`) still expire keys automatically on schedule.

---

## Step 2: Grant passwordless Microsoft Entra ID access (`default` database)

### Bash (Linux / macOS)
```bash
USER_ID=$(az ad signed-in-user show --query id -o tsv)
az redisenterprise database access-policy-assignment create -g "$RG" \
  --cluster-name "$AMR" --database-name default -n coppergate-dev \
  --access-policy-name default --object-id "$USER_ID" \
  --only-show-errors -o none

az redisenterprise database show -g "$RG" --cluster-name "$AMR" \
  --query "{port:port,keys:accessKeysAuthentication,cluster:clusteringPolicy,module:modules[0].name}" \
  -o yaml --only-show-errors

az redisenterprise database access-policy-assignment show -g "$RG" \
  --cluster-name "$AMR" --database-name default -n coppergate-dev \
  --query "{policy:accessPolicyName,state:provisioningState}" \
  -o yaml --only-show-errors
```

### PowerShell (Windows)
```powershell
$USER_ID = az ad signed-in-user show --query id -o tsv
az redisenterprise database access-policy-assignment create -g $RG `
  --cluster-name $AMR --database-name default -n coppergate-dev `
  --access-policy-name default --object-id $USER_ID `
  --only-show-errors -o none

az redisenterprise database show -g $RG --cluster-name $AMR `
  --query "{port:port,keys:accessKeysAuthentication,cluster:clusteringPolicy,module:modules[0].name}" `
  -o yaml --only-show-errors

az redisenterprise database access-policy-assignment show -g $RG `
  --cluster-name $AMR --database-name default -n coppergate-dev `
  --query "{policy:accessPolicyName,state:provisioningState}" `
  -o yaml --only-show-errors
```

Wait ~20 seconds for the Entra ID access policy assignment to propagate before connecting from Python.

---

## Step 3: Measure cache-aside with TTL (`redis_cache.py`)

### Bash (Linux / macOS)
```bash
export REDIS_HOST=$(az redisenterprise show -g "$RG" -n "$AMR" --query hostName -o tsv --only-show-errors)
python redis_cache.py
```

### PowerShell (Windows)
```powershell
$env:REDIS_HOST = az redisenterprise show -g $RG -n $AMR --query hostName -o tsv --only-show-errors
python redis_cache.py
```

Expected output (exact timing varies with your round-trip latency to `swedencentral`):
```text
first  [MISS] T-302=6.20%  502.5 ms  ttl=300s
repeat [HIT ] T-302=6.20%   78.1 ms  ttl=300s
```

---

## Step 4: Expose stale TTL reads and fix with active invalidation (`invalidation_demo.py`)

### Bash (Linux / macOS) and PowerShell (Windows)
```bash
python invalidation_demo.py
```

Expected output:
```text
ttl_only_read:  [HIT ] T-302=6.20%  ttl=300s  (source=7.50%)
active_delete:  removed=1  key=tariff:T-302
reloaded_read:  [MISS] T-302=7.50%  ttl=300s  (source=7.50%)
```

---

## Quick reference: invalidation strategies & Azure Managed Redis tiers

- **Active delete + TTL safety net** — Delete cached keys (`r.delete(key)`) whenever authoritative records change, and keep `r.setex()` TTL bounds to cap memory if an update path fails. Best for financially or operationally sensitive data such as customs tariffs.
- **TTL-only cache-aside** — Suitable only when serving a few minutes of stale data carries no operational or financial harm (for example, reference weather summaries).
- **Write-through caching** — Avoid for full catalogs with many cold keys: it consumes memory on records nobody queries and risks out-of-order overwrites under concurrent edits.
- **Balanced** — Even memory-to-compute ratio for everyday AI response caches (`Balanced_B0` for dev/test).
- **Memory Optimized** — Maximum memory per dollar for large session histories and giant prompt caches.
- **Compute Optimized** — Extra compute cores for high-throughput calculations or vector queries on smaller datasets.
- **Flash Optimized** — Extends memory with NVMe flash for terabyte-scale warm working sets at lower cost.

## Cost-control note

Keep `amr-coppergate26` running while you continue through Module 7. Delete the cluster as soon as you finish Module 7 to stop hourly billing:

```bash
az redisenterprise delete -g rg-coppergate -n amr-coppergate26 --yes --only-show-errors
```
