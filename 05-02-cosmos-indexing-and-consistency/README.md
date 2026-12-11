# Lesson 05-02: Cut Request Unit Costs with Indexing Policies and Consistency Levels

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/cosmos` against your live serverless Cosmos DB account
(`cosmos-coppergate26`), database `coppergate`, and container `shipments` (`/portCode`) created
in Lesson `05-01`.

Copy `indexing-policy.json`, `apply-index-policy.sh`, `index_benchmark.py`, and
`consistency_probe.py` into `~/coppergate/cosmos` before Step 1.

Set your working folder, virtual environment, and variables before Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/cosmos && source .venv/bin/activate
export RG="rg-coppergate"
export COSMOS_ACCOUNT="cosmos-coppergate26"
export COSMOS_ENDPOINT=$(az cosmosdb show -g "$RG" -n "$COSMOS_ACCOUNT" \
  --query documentEndpoint -o tsv)
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\cosmos"
.\.venv\Scripts\Activate.ps1
$env:RG = "rg-coppergate"
$env:COSMOS_ACCOUNT = "cosmos-coppergate26"
$env:COSMOS_ENDPOINT = az cosmosdb show -g $env:RG -n $env:COSMOS_ACCOUNT `
  --query documentEndpoint -o tsv
```

---

## Step 1: Measure default indexing write RUs and the blocked multi-field sort

Run `index_benchmark.py` against `shipments` while it still uses Cosmos DB's default `/*`
indexing policy. It upserts manifest `CG-4830` (carrying unqueried `rawNotes` and a 60-entry
timestamped `sensorLog` array, while keeping `CG-4821` untouched under 1 KB) and runs a two-field
`ORDER BY c.hsCode ASC, c.valueUsd DESC` query on partition `RTM`:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python index_benchmark.py
```

Expected baseline output (exact write RU may vary slightly):
```text
index_progress: 100%
upsert CG-4830: 60.19 RU
composite_sort: BLOCKED (400 no composite index)
```

---

## Step 2: Apply the selective indexing policy and composite index

Update `shipments` with `indexing-policy.json`, which excludes `/rawNotes/?`, `/sensorLog/*`,
and `/"_etag"/?` and adds a composite index on `[/hsCode ascending, /valueUsd descending]`.
Remember that `--idx` replaces the entire policy, so `includedPaths: [{"path": "/*"}]` stays
included for queried fields.

**Linux / macOS (Bash):**
```bash
bash apply-index-policy.sh
```

**Windows (PowerShell):**
```powershell
az cosmosdb sql container update -g $env:RG -a $env:COSMOS_ACCOUNT `
  -d coppergate -n shipments --idx "@indexing-policy.json" -o none

$EXCL = "resource.indexingPolicy.excludedPaths[*].path"
$COMP = "resource.indexingPolicy.compositeIndexes[0][*].path"
az cosmosdb sql container show -g $env:RG -a $env:COSMOS_ACCOUNT `
  -d coppergate -n shipments `
  --query "{excluded:$EXCL,composite:$COMP}" -o yaml
```

Expected YAML confirmation:
```yaml
composite:
- /hsCode
- /valueUsd
excluded:
- /rawNotes/?
- /sensorLog/*
- /"_etag"/?
```

---

## Step 3: Re-run the benchmark to measure write RU savings and composite sorting

Wait a few seconds for background index transformation to reach `100%`, then run the exact
same script again:

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python index_benchmark.py
```

Expected optimized output (exact write and query RU may vary slightly):
```text
index_progress: 100%
upsert CG-4830: 13.71 RU
composite_sort: 2.87 RU -> CG-4821, CG-4830, CG-4825
```

---

## Step 4: Switch to Strong consistency, measure read RUs live, and restore Session

Because Cosmos DB clients can only relax consistency below the account default (never request
a stronger level), switch the account to `Strong`, run `consistency_probe.py` against the
`< 1 KB` manifest `CG-4821`, and then restore `Session` for later lessons in Module 5.

**Linux / macOS (Bash):**
```bash
az cosmosdb update -g "$RG" -n "$COSMOS_ACCOUNT" \
  --default-consistency-level Strong --only-show-errors -o none
az cosmosdb show -g "$RG" -n "$COSMOS_ACCOUNT" \
  --query "{account:name,consistency:consistencyPolicy.defaultConsistencyLevel}" \
  --only-show-errors -o yaml

python consistency_probe.py

az cosmosdb update -g "$RG" -n "$COSMOS_ACCOUNT" \
  --default-consistency-level Session --only-show-errors -o none
az cosmosdb show -g "$RG" -n "$COSMOS_ACCOUNT" \
  --query "{account:name,consistency:consistencyPolicy.defaultConsistencyLevel}" \
  --only-show-errors -o yaml
```

**Windows (PowerShell):**
```powershell
az cosmosdb update -g $env:RG -n $env:COSMOS_ACCOUNT `
  --default-consistency-level Strong --only-show-errors -o none
az cosmosdb show -g $env:RG -n $env:COSMOS_ACCOUNT `
  --query "{account:name,consistency:consistencyPolicy.defaultConsistencyLevel}" `
  --only-show-errors -o yaml

python consistency_probe.py

az cosmosdb update -g $env:RG -n $env:COSMOS_ACCOUNT `
  --default-consistency-level Session --only-show-errors -o none
az cosmosdb show -g $env:RG -n $env:COSMOS_ACCOUNT `
  --query "{account:name,consistency:consistencyPolicy.defaultConsistencyLevel}" `
  --only-show-errors -o yaml
```

Expected output from `python consistency_probe.py`:
```text
Strong    CG-4821: 2.00 RU
Session   CG-4821: 1.00 RU
Eventual  CG-4821: 1.00 RU
strong_vs_session: 2.00x read RU cost
```

> **Note:** Each `az cosmosdb update --default-consistency-level` call typically takes 1 to 3
> minutes to propagate on Azure. Always restore `Session` when finished so your account returns
> to `1.00 RU` point reads for the rest of Module 5. See `consistency-tradeoff-matrix.md` for
> all five consistency levels and workload rules.
