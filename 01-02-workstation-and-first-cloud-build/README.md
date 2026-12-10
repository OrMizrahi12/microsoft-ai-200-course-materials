# Lesson 01-02: Workstation Setup and First Cloud Build

Step numbers below match the on-screen step plates in the video.
All Azure commands assume a Pay-As-You-Go or paid Azure subscription
(Azure Container Registry cloud builds require a paid plan).

Files included in this folder:
- `requirements.txt` — pinned FastAPI and Uvicorn dependencies
- `app.py` — Coppergate Freight's starter shipment triage API (`/health` and `/triage`)
- `Dockerfile` — 12-line layer-cached container image recipe

---

## Step 1: Install Visual Studio Code

**Ubuntu / Debian Linux:**
```bash
curl -fsSL -o /tmp/vscode.deb \
  "https://code.visualstudio.com/sha/download?build=stable&os=linux-deb-x64"
sudo apt-get install -y /tmp/vscode.deb
code --version
```

**Windows (PowerShell):**
```powershell
winget install --id Microsoft.VisualStudioCode -e
code --version
```

**macOS (Homebrew):**
```bash
brew install --cask visual-studio-code
code --version
```

---

## Step 2: Configure your editor (optional)

Any source code editor works for this course. Open VS Code settings
(`Ctrl+,` on Linux/Windows or `Cmd+,` on macOS) and set a comfortable
font size and theme so code is easy to read beside your terminal.

---

## Step 3: Install Python venv support and the Azure CLI

**Ubuntu / Debian Linux:**
```bash
sudo apt-get update -qq
sudo apt-get install -y python3.12-venv
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
az version --query '"azure-cli"' -o tsv
```

**Windows (PowerShell):**
- Install Python 3.12+ from python.org or `winget install Python.Python.3.12`
  (includes `venv` automatically).
- Install the Azure CLI:
```powershell
winget install --id Microsoft.AzureCLI -e
az version --query '"azure-cli"' -o tsv
```

**macOS (Homebrew):**
```bash
brew install python@3.12 azure-cli
az version --query '"azure-cli"' -o tsv
```

---

## Step 4: Sign in to Azure (done privately on your machine)

```bash
az login
```

Complete the browser sign-in prompt and pick the subscription you will
use for the course. Never share your subscription ID or tenant ID in
screenshots or commits.

---

## Step 5: Create the Coppergate starter folder and virtual environment

**Linux / macOS (Bash):**
```bash
mkdir -p ~/coppergate/triage-api
cd ~/coppergate/triage-api
python3 -m venv .venv
source .venv/bin/activate
code .
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force "$HOME\coppergate\triage-api"
Set-Location "$HOME\coppergate\triage-api"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
code .
```

---

## Step 6: Add `requirements.txt` and `app.py`

Copy `requirements.txt` and `app.py` from this lesson folder
into `~/coppergate/triage-api`.

- `GET /health` returns service status and version `0.1.0`.
- `POST /triage` routes cold-chain shipments or cargo above `$25,000`
  to the `priority` lane.

---

## Step 7: Install dependencies and verify the API locally

**Linux / macOS (Bash):**
```bash
pip install -r requirements.txt
uvicorn app:app --port 8000 --log-level warning &
API_PID=$!
sleep 2
curl -s http://127.0.0.1:8000/health && echo
curl -s -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{
    "manifest_id": "CG-4821",
    "port": "Rotterdam",
    "hs_code": "3002.41",
    "cold_chain": true,
    "value_usd": 42000
  }' && echo
kill $API_PID
```

Expected response from `/triage`:
```json
{"manifest_id":"CG-4821","lane":"priority","port":"Rotterdam"}
```

---

## Step 8: Add `Dockerfile`

Copy `Dockerfile` from this lesson folder into
`~/coppergate/triage-api`. Installing `requirements.txt` before copying
`app.py` lets future builds reuse the cached dependency layer whenever
only Python code changes.

---

## Step 9: Create the Coppergate resource group

```bash
az group create \
  --name rg-coppergate \
  --location swedencentral \
  --query "{name:name, location:location, state:properties.provisioningState}" \
  -o yaml
```

---

## Step 10: Create an Azure Container Registry (Basic SKU)

Registry names must be 5-50 lowercase letters and digits, globally unique
across Azure. Replace `<your-suffix>` with your own digits or initials.

**Linux / macOS (Bash):**
```bash
ACR_NAME="acrcoppergate<your-suffix>"
az acr create \
  --resource-group rg-coppergate \
  --name "$ACR_NAME" \
  --sku Basic \
  --query "{name:name, loginServer:loginServer, sku:sku.name}" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
$ACR_NAME = "acrcoppergate<your-suffix>"
az acr create `
  --resource-group rg-coppergate `
  --name $ACR_NAME `
  --sku Basic `
  --query "{name:name, loginServer:loginServer, sku:sku.name}" `
  -o yaml
```

---

## Step 11: Build the image in the cloud and verify it

Run from inside `~/coppergate/triage-api` (zero local Docker required):

```bash
az acr build \
  --registry "$ACR_NAME" \
  --image triage-api:v0.1 \
  .
```

Confirm the repository and tag from the CLI:
```bash
az acr repository list \
  --name "$ACR_NAME" \
  -o tsv

az acr repository show-tags \
  --name "$ACR_NAME" \
  --repository triage-api \
  -o tsv
```

Expected output: `triage-api` followed by `v0.1`. You can also open the
Azure portal, navigate to `rg-coppergate` -> your registry ->
**Repositories** -> `triage-api`, and confirm `v0.1` is listed.

---

## Cost Note

`Basic` Azure Container Registry costs roughly `$0.17/day`. Keep
`rg-coppergate` through Module 1 so Lesson 01-03 can reuse your registry,
or delete everything at any time with:

```bash
az group delete --name rg-coppergate --yes --no-wait
```
