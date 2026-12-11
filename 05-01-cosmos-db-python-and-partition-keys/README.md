# Lesson 05-01: Connect to Cosmos DB for NoSQL with Python and Model Partition Keys

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/cosmos` against your `rg-coppergate` resource group
in `swedencentral`.

Copy `setup-cosmos.sh`, `cosmos_crud.py`, and `ru_benchmark.py` into `~/coppergate/cosmos`
before Step 1. Because Cosmos DB account names are globally unique across Azure, pick a
unique lowercase name for `COSMOS_ACCOUNT` (for example, adding your initials or digits).

Set your working folder and variables before Step 1:

**Linux / macOS (Bash):**
```bash
mkdir -p ~/coppergate/cosmos && cd ~/coppergate/cosmos
export RG="rg-coppergate"
export LOC="swedencentral"
export COSMOS_ACCOUNT="cosmos-coppergate26"
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\cosmos" | Out-Null
Set-Location "$HOME\coppergate\cosmos"
$env:RG = "rg-coppergate"
$env:LOC = "swedencentral"
$env:COSMOS_ACCOUNT = "cosmos-coppergate26"
```

---

## Step 1: Install the Python SDKs and provision a serverless Cosmos DB account

Create a clean Python virtual environment, install `azure-cosmos` and `azure-identity`,
and create a serverless Azure Cosmos DB for NoSQL account (`$0.00/hr` when idle) with
vector-search capability ready for later Module 5 labs:

**Linux / macOS (Bash):**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check azure-cosmos azure-identity

az cosmosdb create -g "$RG" -n "$COSMOS_ACCOUNT" \
  --locations regionName="$LOC" --default-consistency-level Session \
  --capabilities EnableServerless EnableNoSQLVectorSearch -o none

az cosmosdb show -g "$RG" -n "$COSMOS_ACCOUNT" \
  --query "{name:name,state:provisioningState,endpoint:documentEndpoint}" -o yaml
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -q --disable-pip-version-check azure-cosmos azure-identity

az cosmosdb create -g $env:RG -n $env:COSMOS_ACCOUNT `
  --locations "regionName=$env:LOC" --default-consistency-level Session `
  --capabilities EnableServerless EnableNoSQLVectorSearch -o none

az cosmosdb show -g $env:RG -n $env:COSMOS_ACCOUNT `
  --query "{name:name,state:provisioningState,endpoint:documentEndpoint}" -o yaml
```

> **Note:** Provisioning a new Cosmos DB account typically takes 1.5 to 3.5 minutes.

---

## Step 2: Create the database, `/portCode` container, and passwordless Data Plane RBAC

> **Important:** Cosmos DB Data Plane RBAC (`Cosmos DB Built-in Data Contributor`) authorizes
> reading and writing JSON items, **not** control-plane `POST /dbs` calls such as
> `create_database_if_not_exists()`. Always create the database and container with the Azure
> CLI first, then assign Data Plane RBAC so Python connects with `DefaultAzureCredential()`.

**Linux / macOS (Bash):**
```bash
az cosmosdb sql database create -g "$RG" -a "$COSMOS_ACCOUNT" -n coppergate -o none
az cosmosdb sql container create -g "$RG" -a "$COSMOS_ACCOUNT" \
  -d coppergate -n shipments -p /portCode -o none

USER_ID=$(az ad signed-in-user show --query id -o tsv)
az cosmosdb sql role assignment create -g "$RG" -a "$COSMOS_ACCOUNT" \
  --role-definition-name "Cosmos DB Built-in Data Contributor" \
  --principal-id "$USER_ID" --scope "/" -o none

az cosmosdb sql container show -g "$RG" -a "$COSMOS_ACCOUNT" -d coppergate -n shipments \
  --query "{container:resource.id,partitionKey:resource.partitionKey.paths[0]}" -o yaml

COUNT=$(az cosmosdb sql role assignment list -g "$RG" -a "$COSMOS_ACCOUNT" \
  --query "length([?principalId=='$USER_ID'])" -o tsv)
echo "rbac_assignments: $COUNT"
```

**Windows (PowerShell):**
```powershell
az cosmosdb sql database create -g $env:RG -a $env:COSMOS_ACCOUNT -n coppergate -o none
az cosmosdb sql container create -g $env:RG -a $env:COSMOS_ACCOUNT `
  -d coppergate -n shipments -p /portCode -o none

$USER_ID = az ad signed-in-user show --query id -o tsv
az cosmosdb sql role assignment create -g $env:RG -a $env:COSMOS_ACCOUNT `
  --role-definition-name "Cosmos DB Built-in Data Contributor" `
  --principal-id $USER_ID --scope "/" -o none

az cosmosdb sql container show -g $env:RG -a $env:COSMOS_ACCOUNT -d coppergate -n shipments `
  --query "{container:resource.id,partitionKey:resource.partitionKey.paths[0]}" -o yaml

$COUNT = az cosmosdb sql role assignment list -g $env:RG -a $env:COSMOS_ACCOUNT `
  --query "length([?principalId=='$USER_ID'])" -o tsv
Write-Output "rbac_assignments: $COUNT"
```

You can also run Steps 1 and 2 together with `bash setup-cosmos.sh` on Linux or macOS.
Wait about 15 to 20 seconds after assigning Data Plane RBAC before running Python for the
first time.

---

## Step 3: Upsert Coppergate shipments and run a single-partition query

Export your Cosmos DB document endpoint and run `cosmos_crud.py`, which authenticates with
`DefaultAzureCredential()`, upserts three cold-chain manifests (`CG-4821` and `CG-4825` in
`RTM`, plus `CG-4822` in `HAM`), prints each write's `x-ms-request-charge`, and queries the
`RTM` partition without touching `HAM`:

**Linux / macOS (Bash):**
```bash
export COSMOS_ENDPOINT=$(az cosmosdb show -g "$RG" -n "$COSMOS_ACCOUNT" \
  --query documentEndpoint -o tsv)
python cosmos_crud.py
```

**Windows (PowerShell):**
```powershell
$env:COSMOS_ENDPOINT = az cosmosdb show -g $env:RG -n $env:COSMOS_ACCOUNT `
  --query documentEndpoint -o tsv
python cosmos_crud.py
```

Expected output (exact write RU values vary slightly between initial insert and subsequent upserts):
```text
upsert CG-4821 [RTM]: 10.29 RU
upsert CG-4822 [HAM]: 10.29 RU
upsert CG-4825 [RTM]: 10.29 RU
port RTM items: CG-4821 (3002.41), CG-4825 (3004.90)
```

---

## Step 4: Compare Request Units for a SQL query vs a point read

Run `ru_benchmark.py` to fetch the exact same vaccine manifest (`CG-4821`) two ways:
1. A cross-partition SQL query (`SELECT * FROM c WHERE c.id = @id`) through the query engine.
2. A direct point read (`read_item(item="CG-4821", partition_key="RTM")`) bypassing the query engine.

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
python ru_benchmark.py
```

Expected output:
```text
sql_query  CG-4821: 2.82 RU (cross-partition)
point_read CG-4821: 1.00 RU (id + pk=RTM)
ru_ratio:  2.82x higher for SQL query
```

---

## Continuity & Cost Control Note

- Keep `cosmos-coppergate26` live through Module 5 to reuse the account, database, and seeded
  manifests across indexing, vector search, and Change Feed exercises.
- Because the account uses **Serverless** (`EnableServerless`), idle cost is **$0.00/hr**
  and you only pay fractions of a cent for the Request Units you consume.
- When you finish Module 5, you can delete the account cleanly with:
  ```bash
  az cosmosdb delete -g rg-coppergate -n "$COSMOS_ACCOUNT" --yes --no-wait
  ```
