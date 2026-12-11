# Lesson 06-01: Connect to Azure Database for PostgreSQL with Python and design AI schemas

## Files in this kit

- `setup-pg.sh` — Provisions `pg-coppergate26` (`Burstable` `Standard_B1ms`, PostgreSQL 16, `eastus2`) with Microsoft Entra ID authentication only (`--password-auth Disabled`), a single-IP firewall rule for your workstation, Entra ID administrator registration, and the `coppergate` database.
- `schema.sql` — Defines normalized `tariffs` and `shipments` tables with `PRIMARY KEY`, `FOREIGN KEY` (`fk_tariff`), and `CHECK` constraints, a flexible `JSONB` `metadata` column, and a `GIN` index (`idx_shipments_meta_gin`).
- `pg_connect.py` — Connects from Python using `psycopg` v3 and `DefaultAzureCredential` (`https://ossrdbms-aad.database.windows.net/.default`) over `sslmode="require"`, seeds Coppergate Freight tariffs and manifests, and runs a joined relational + `JSONB` `@>` containment query.

> **Region and tier note:** This lab uses `eastus2` with `Burstable` `Standard_B1ms` (32 GiB storage) for low hourly cost. If `pg-coppergate26` is already taken globally, set `SRV=pg-coppergate<your-initials>` consistently across all commands. Keep the server live if you are continuing directly through Module 6, and delete it (`az postgres flexible-server delete -g rg-coppergate -n "$SRV" --yes`) once you finish the module to stop hourly charges.

---

## Step 1: Install `psql` and create the Python environment

### Linux (Ubuntu / Debian)
```bash
sudo apt-get update -qq && sudo apt-get install -y -qq postgresql-client
psql --version
mkdir -p ~/coppergate/postgres && cd ~/coppergate/postgres
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check "psycopg[binary]" azure-identity
```

### macOS (Homebrew)
```bash
brew install libpq
brew link --force libpq
psql --version
mkdir -p ~/coppergate/postgres && cd ~/coppergate/postgres
python3 -m venv .venv && source .venv/bin/activate
pip install -q --disable-pip-version-check "psycopg[binary]" azure-identity
```

### Windows (PowerShell + winget)
```powershell
winget install --id PostgreSQL.PostgreSQL.16 -e --source winget
# Add C:\Program Files\PostgreSQL\16\bin to PATH if needed, then verify:
psql --version
mkdir "$HOME\coppergate\postgres" -Force; Set-Location "$HOME\coppergate\postgres"
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -q --disable-pip-version-check "psycopg[binary]" azure-identity
```

---

## Step 2: Provision Entra-only PostgreSQL Flexible Server and database

### Bash (Linux / macOS)
```bash
bash setup-pg.sh
```

### PowerShell (Windows)
```powershell
$RG = "rg-coppergate"; $LOC = "eastus2"; $SRV = "pg-coppergate26"; $DB = "coppergate"
$USER_ID = az ad signed-in-user show --query id -o tsv
$PGUSER = az ad signed-in-user show --query userPrincipalName -o tsv
$MY_IP = (Invoke-RestMethod https://api.ipify.org).Trim()

az postgres flexible-server create -g $RG -n $SRV -l $LOC `
  --tier Burstable --sku-name Standard_B1ms --storage-size 32 --version 16 `
  --microsoft-entra-auth Enabled --password-auth Disabled `
  --public-access $MY_IP --yes --only-show-errors -o none
az postgres flexible-server microsoft-entra-admin create -g $RG -s $SRV `
  --object-id $USER_ID --display-name $PGUSER --type User --only-show-errors -o none
az postgres flexible-server db create -g $RG -s $SRV -n $DB --only-show-errors -o none
az postgres flexible-server show -g $RG -n $SRV --only-show-errors `
  --query "{name:name,state:state,host:fullyQualifiedDomainName,version:version}" -o yaml
```

---

## Step 3: Apply `schema.sql` with passwordless Entra ID `psql`

### Bash (Linux / macOS)
```bash
export PGHOST="pg-coppergate26.postgres.database.azure.com"
export PGDATABASE="coppergate"
export PGSSLMODE="require"
export PGUSER=$(az ad signed-in-user show --query userPrincipalName -o tsv)
export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)

psql -v ON_ERROR_STOP=1 -f schema.sql
psql -tA -F ': ' -c "SELECT 'table', tablename FROM pg_tables WHERE schemaname='public';"
psql -tA -F ': ' -c "SELECT 'index', indexname FROM pg_indexes WHERE tablename='shipments';"
```

### PowerShell (Windows)
```powershell
$env:PGHOST = "pg-coppergate26.postgres.database.azure.com"
$env:PGDATABASE = "coppergate"
$env:PGSSLMODE = "require"
$env:PGUSER = az ad signed-in-user show --query userPrincipalName -o tsv
$env:PGPASSWORD = az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv

psql -v ON_ERROR_STOP=1 -f schema.sql
psql -tA -F ": " -c "SELECT 'table', tablename FROM pg_tables WHERE schemaname='public';"
psql -tA -F ": " -c "SELECT 'index', indexname FROM pg_indexes WHERE tablename='shipments';"
```

> **Token expiry note:** Microsoft Entra ID tokens expire after roughly 60 minutes. Re-run the `PGPASSWORD` assignment whenever a token expires; `pg_connect.py` requests a fresh token automatically through `DefaultAzureCredential`.

---

## Step 4: Run `pg_connect.py` and verify foreign-key enforcement

### Bash (Linux / macOS) and PowerShell (Windows)
```bash
python pg_connect.py
psql -c "INSERT INTO shipments VALUES ('CG-9904','RTM','T-999',9000,'{}');"
```

Expected output:
- `pg_connect.py` prints `cold_chain: CG-4821 port=RTM tariff=T-302 rate=6.20% temp=+2 to +8 C` (dry-cargo manifest `CG-4822` is excluded by the `JSONB` `@>` containment filter).
- The `psql` insert fails immediately on `fk_tariff` because `T-999` does not exist in `tariffs`.

---

## Data placement quick rule

- **Strict relational SQL columns + constraints (`PostgreSQL`)** — Billing rates, HS codes, port codes, cargo values, and foreign keys where invalid writes must be rejected at write time.
- **`JSONB` + `GIN` index (`PostgreSQL`)** — Evolving per-carrier or AI-extracted attributes (`cold_chain`, `temp`, inspection notes) that must be filtered and joined atomically with relational rows.
- **`Azure Cosmos DB for NoSQL`** — Schemaless event streams, multi-turn agent memory, or globally distributed single-digit-millisecond document lookups backed by partition keys and Change Feed.
