# Lesson 04-01: Deploy the Coppergate AI Inference API to AKS with YAML Manifests

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/aks` using `rg-coppergate` and your private
Azure Container Registry holding the write-locked `triage-api:v1.0` image from Module 1.

Copy `deployment.yaml`, `service.yaml`, and `setup-aks.sh` into `~/coppergate/aks` and
replace `acrcoppergate26` inside `deployment.yaml` with your own ACR name from Lesson 01-02
before applying the manifests.

Set your environment variables before Step 1:

**Linux / macOS (Bash):**
```bash
mkdir -p ~/coppergate/aks && cd ~/coppergate/aks
export RG_NAME="rg-coppergate"
export AKS_LOCATION="swedencentral"
export AKS_NAME="aks-coppergate"
export ACR_NAME="<your-acr-name-from-01-02>"
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force -Path "$HOME\coppergate\aks" | Out-Null
Set-Location "$HOME\coppergate\aks"
$env:RG_NAME = "rg-coppergate"
$env:AKS_LOCATION = "swedencentral"
$env:AKS_NAME = "aks-coppergate"
$env:ACR_NAME = "<your-acr-name-from-01-02>"
```

---

## Step 1: Install `kubectl` and verify the client version

Install the Kubernetes command-line client `kubectl` (and `kubelogin`) via the Azure CLI
or your platform package manager, then verify the client version:

**Linux (Bash):**
```bash
sudo az aks install-cli --only-show-errors
kubectl version --client
```

**macOS (Bash / Zsh):**
```bash
# Option A: Azure CLI installer
sudo az aks install-cli --only-show-errors
# Option B: Homebrew
brew install kubernetes-cli

kubectl version --client
```

**Windows (PowerShell — Run as Administrator, or install into your user profile):**
```powershell
# Option A: Azure CLI installer (adds C:\Users\<you>\.azure-kubectl to PATH)
az aks install-cli --only-show-errors
# Option B: Windows Package Manager
winget install -e --id Kubernetes.kubectl

# Open a new PowerShell window if PATH updated, then verify:
kubectl version --client
```

---

## Step 2: Create the single-node AKS cluster attached to ACR

Provision `aks-coppergate` in `swedencentral` with one `Standard_D2alds_v6` node on the
free control-plane tier (`--tier free`). Passing `--attach-acr` grants the cluster's
kubelet Managed Identity least-privilege `AcrPull` on your registry automatically so no
registry passwords or pull secrets are needed. Cluster creation typically takes 3.5 to 5
minutes.

> **Region / VM SKU note:** If `Standard_D2alds_v6` is unavailable in your chosen region,
> check available 2-vCPU SKUs with `az vm list-skus -l "$AKS_LOCATION" --resource-type virtualMachines --query "[?restrictions==[]].name" -o tsv | grep -E "D2|B2"`
> (for example, `Standard_D2als_v6`).

**Linux / macOS (Bash):**
```bash
Q="{cluster:name,loc:location,vm:agentPoolProfiles[0].vmSize,"
Q+="tier:sku.tier,state:provisioningState}"
az aks create \
  --resource-group "$RG_NAME" \
  --name "$AKS_NAME" \
  --location "$AKS_LOCATION" \
  --node-count 1 \
  --node-vm-size Standard_D2alds_v6 \
  --tier free \
  --attach-acr "$ACR_NAME" \
  --generate-ssh-keys \
  --only-show-errors \
  --query "$Q" \
  -o yaml
```

**Windows (PowerShell):**
```powershell
$Q = "{cluster:name,loc:location,vm:agentPoolProfiles[0].vmSize,tier:sku.tier,state:provisioningState}"
az aks create `
  --resource-group $env:RG_NAME `
  --name $env:AKS_NAME `
  --location $env:AKS_LOCATION `
  --node-count 1 `
  --node-vm-size Standard_D2alds_v6 `
  --tier free `
  --attach-acr $env:ACR_NAME `
  --generate-ssh-keys `
  --only-show-errors `
  --query $Q `
  -o yaml
```

---

## Step 3: Merge cluster credentials into kubeconfig and verify the node

Download the AKS context into `~/.kube/config` (never print or commit `~/.kube/config`,
because it holds cluster credentials) and confirm the single worker node reports `Ready`:

**Linux / macOS (Bash):**
```bash
az aks get-credentials \
  --resource-group "$RG_NAME" \
  --name "$AKS_NAME" \
  --overwrite-existing

kubectl get nodes
```

**Windows (PowerShell):**
```powershell
az aks get-credentials `
  --resource-group $env:RG_NAME `
  --name $env:AKS_NAME `
  --overwrite-existing

kubectl get nodes
```

---

## Step 4: Apply `deployment.yaml` and `service.yaml` and watch the rollout

Apply both declarative manifests so AKS starts two `triage-api` pods pulling locked
`triage-api:v1.0` with `APP_VERSION=v4.0-aks` and attaches an Azure `LoadBalancer`
Service routing port `80` to container port `8000`:

**Linux / macOS (Bash):**
```bash
sed "s/acrcoppergate26/$ACR_NAME/g" deployment.yaml | kubectl apply -f -
kubectl apply -f service.yaml
kubectl rollout status deployment/triage-api --timeout=180s
```

**Windows (PowerShell):**
```powershell
(Get-Content deployment.yaml) -replace 'acrcoppergate26', $env:ACR_NAME | kubectl apply -f -
kubectl apply -f service.yaml
kubectl rollout status deployment/triage-api --timeout=180s
```

---

## Step 5: Inspect the two Running pods and LoadBalancer external IP

Verify both pods report `1/1 Running` and confirm the `triage-api` Service receives a
public `EXTERNAL-IP` (if `EXTERNAL-IP` still shows `<pending>`, wait 15–30 seconds and
re-run `kubectl get svc triage-api`):

**Linux / macOS (Bash) & Windows (PowerShell):**
```bash
kubectl get pods
kubectl get svc triage-api
```

---

## Step 6: Verify live `/health` and `/triage` clearance for manifest `CG-4821`

Extract the `LoadBalancer` public IP and call both `/health` and `/triage` on cold-chain
vaccine manifest `CG-4821` to confirm live `v4.0-aks` priority clearance:

**Linux / macOS (Bash):**
```bash
EXT_IP=$(kubectl get svc triage-api \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "external_ip: $EXT_IP"

curl -fsS "http://$EXT_IP/health"
echo

BODY='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
BODY+='"cold_chain":true,"value_usd":42000}'
curl -fsS -H "Content-Type: application/json" -d "$BODY" \
  "http://$EXT_IP/triage"
echo
```

**Windows (PowerShell):**
```powershell
$EXT_IP = kubectl get svc triage-api -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
Write-Output "external_ip: $EXT_IP"

Invoke-RestMethod -Uri "http://$EXT_IP/health"

$BODY = '{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41","cold_chain":true,"value_usd":42000}'
Invoke-RestMethod -Uri "http://$EXT_IP/triage" -Method Post -ContentType "application/json" -Body $BODY
```

Expected responses:
```json
{"status":"ok","service":"triage-api","version":"v4.0-aks"}
{"manifest_id":"CG-4821","lane":"priority","version":"v4.0-aks"}
```

You can also run all six steps end-to-end anytime using `setup-aks.sh` with `ACR_NAME`
exported.

---

## Continuity & Cost Control Note

- **Keep `aks-coppergate` running** while moving straight into Lessons `04-02` (ConfigMaps,
  Kubernetes Secrets, and PersistentVolumeClaims) and `04-03` (diagnosing `CrashLoopBackOff`,
  `ImagePullBackOff`, and broken `pod selector` routing).
- **Stop hourly node billing right after Lesson `04-03`** by deleting the cluster:
  ```bash
  az aks delete --resource-group rg-coppergate --name aks-coppergate --yes --no-wait
  ```
  (If you pause for several hours between lessons, you can also stop the cluster temporarily
  with `az aks stop -g rg-coppergate -n aks-coppergate` and restart it with `az aks start`.)
