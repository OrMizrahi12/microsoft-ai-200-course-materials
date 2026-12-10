# Lesson 01-03: Build, Version, and Lock Container Images with ACR Tasks

Step numbers below match the on-screen step plates in the video.
All commands continue directly from Lesson 01-02 inside
`~/coppergate/triage-api` using the `rg-coppergate` resource group and
your existing Azure Container Registry.

## Files in This Folder

- `app-v1.py`: Updated 22-line FastAPI service reading `APP_VERSION` (default `"v1.0"`) and returning the active version on `/health` and `/triage`.
- `acr-task.yaml`: Multi-step ACR Task YAML pipeline defining `build`, `smoke-test`, and gated `push`.

Set `ACR_NAME` in your terminal before running Step 1:

**Linux / macOS (Bash):**
```bash
cd ~/coppergate/triage-api
ACR_NAME="<your-acr-name-from-01-02>"
```

**Windows (PowerShell):**
```powershell
Set-Location "$HOME\coppergate\triage-api"
$ACR_NAME = "<your-acr-name-from-01-02>"
```

---

## Step 1: Push latest and inspect digests

Confirm your `v0.1` image from Lesson 01-02, push a `:latest` build, and
list each manifest's tags and SHA-256 digest:

```bash
az acr repository show-tags \
  --name "$ACR_NAME" \
  --repository triage-api \
  -o tsv

az acr build \
  --registry "$ACR_NAME" \
  --image triage-api:latest \
  .

az acr manifest list-metadata \
  --registry "$ACR_NAME" \
  --name triage-api \
  --orderby time_desc \
  --query "[].{tags:tags, digest:digest}" \
  -o yaml \
  --only-show-errors
```

---

## Step 2: Simulate a bad latest push

Temporarily change `"status": "ok"` to `"status": "broken"` in `app.py`,
then push to `:latest` again and re-run the manifest metadata query:

```bash
az acr build \
  --registry "$ACR_NAME" \
  --image triage-api:latest \
  .

az acr manifest list-metadata \
  --registry "$ACR_NAME" \
  --name triage-api \
  --orderby time_desc \
  --query "[].{tags:tags, digest:digest}" \
  -o yaml \
  --only-show-errors
```

Notice that the new broken digest stole `tags: [latest]`, leaving the
earlier working digest with `tags: null`.

---

## Step 3: Upgrade `app.py` to `v1.0`

Replace `app.py` with `app-v1.py` from this lesson's folder. It restores
`"status": "ok"`, reads `APP_VERSION` (default `"v1.0"`), and returns the
active version from both `/health` and `/triage`.

---

## Step 4: Add `acr-task.yaml` pipeline

Copy `acr-task.yaml` from this lesson's folder into
`~/coppergate/triage-api`. The pipeline runs three gated steps in Azure
Container Registry:

1. `build`: builds `$Registry/triage-api:{{.Values.tag}}` from `.`.
2. `smoke-test`: runs inside the freshly built container and verifies
   `health()['status'] == 'ok'` before printing `SMOKE PASS`.
3. `push`: pushes the version tag only when `smoke-test` succeeds.

---

## Step 5: Run ACR Task for `v1.0`

**Linux / macOS (Bash):**
```bash
az acr run \
  --registry "$ACR_NAME" \
  --file acr-task.yaml \
  --set tag=v1.0 \
  .
```

**Windows (PowerShell):**
```powershell
az acr run `
  --registry $ACR_NAME `
  --file acr-task.yaml `
  --set tag=v1.0 `
  .
```

Look for `SMOKE PASS: triage-api v1.0` in the `smoke-test` step before
the `push` step publishes `triage-api:v1.0`.

---

## Step 6: Ship `v1.1` and list runs

Update the `APP_VERSION` default in `app.py` from `"v1.0"` to `"v1.1"`,
run the same ACR Task with `--set tag=v1.1`, and list tags plus recent
task runs:

```bash
az acr run \
  --registry "$ACR_NAME" \
  --file acr-task.yaml \
  --set tag=v1.1 \
  .

az acr repository show-tags \
  --name "$ACR_NAME" \
  --repository triage-api \
  --orderby time_desc \
  -o tsv

az acr task list-runs \
  --registry "$ACR_NAME" \
  --top 4 \
  --query "[].{run:runId, status:status, type:runType}" \
  -o yaml
```

---

## Step 7: Lock production tag `v1.0`

Turn off both write and delete attributes on `triage-api:v1.0`:

```bash
az acr repository update \
  --name "$ACR_NAME" \
  --image triage-api:v1.0 \
  --write-enabled false \
  --delete-enabled false \
  --query "changeableAttributes" \
  -o yaml
```

Expected output confirms `deleteEnabled: false` and `writeEnabled: false`,
while `readEnabled` remains `true` so deployments can still pull it.

---

## Step 8: Prove lock blocks overwrite

Attempt to rebuild and overwrite `triage-api:v1.0`:

```bash
az acr build \
  --registry "$ACR_NAME" \
  --image triage-api:v1.0 \
  .
```

Azure Container Registry rejects the push because writes are disabled on
`v1.0`. Verify the locked tag kept its original digest untouched:

```bash
az acr repository show \
  --name "$ACR_NAME" \
  --image triage-api:v1.0 \
  --query "{tag:name, digest:digest, write:changeableAttributes.writeEnabled}" \
  -o yaml
```

---

## Continuity Note

Keep `rg-coppergate` and your locked `triage-api:v1.0` image in
`$ACR_NAME`: Module 2 deploys `triage-api:v1.0` directly to Azure App
Service using Managed Identity.
