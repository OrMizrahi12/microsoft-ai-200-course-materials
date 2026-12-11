# Lesson 09-04: Stream Real-Time AI Progress to Clients with Azure Web PubSub

Step numbers below match the on-screen step plates in the video.
All commands run inside `~/coppergate/webpubsub` against resource group `rg-coppergate`
(`swedencentral`) with zero stored access keys (`--disable-local-auth true`) and **Microsoft Entra ID**
(`Web PubSub Service Owner` RBAC).

> **Zero-secret & idle-cost note:** `wps-coppergate26` runs on **`Free_F1` (`$0.00/hr`, up to 20 concurrent
> connections and 20,000 messages/day)** with local key authentication disabled. Browsers receive
> short-lived (15-minute), read-only `webpubsub.joinLeaveGroup.<group>` tokens via `/negotiate` without
> logging raw tokens or connection URLs.

## Files Included

- `setup-webpubsub.sh` — Installs the `webpubsub` Azure CLI extension idempotently, provisions `Free_F1` `wps-coppergate26` in `swedencentral`, disables local key auth (`az webpubsub update --disable-local-auth true`), assigns **Web PubSub Service Owner** RBAC to your signed-in account, and probes `:generateToken` until permissions settle.
- `webpubsub_server.py` — Flask + `WebPubSubServiceClient` (`DefaultAzureCredential`) backend serving `POST /negotiate` (read-only group-scoped token, 15-minute expiry, zero raw token logging) and `POST /api/push` (persist-before-publish via `record_event`, then `send_to_group`).
- `board_app.py` — Flask static host, quiet request logging, and per-group sequence store (`GET /api/state/<group>`).
- `live-board.html`, `board-ui.js`, `board.css` — Coppergate Freight Live Clearance Board connecting via native `new WebSocket(url, "json.webpubsub.azure.v1")`, reconciling `/api/state/port-RTM` on `ws.onopen` with sequence deduplication, and providing the `Simulate Disconnect` / `Reconnect` toggle.
- `push_demo.py` — Deterministic event pusher for live Rotterdam streaming + Hamburg isolation contrast (`stream`), offline Stage 3 approval (`approve`), and post-reconnect live Stage 4 dispatch (`dispatch`).
- `requirements.txt` — Python dependencies (`flask`, `azure-identity`, `azure-messaging-webpubsubservice`).

## Prerequisites

- Signed in with Azure CLI (`az login`) and resource group `rg-coppergate` available in `swedencentral`.
- Python `3.11+` installed locally.
- Copy all eight files from this folder into `~/coppergate/webpubsub/` (`mkdir -p ~/coppergate/webpubsub`).

---

## Step 1: Provision Passwordless Azure Web PubSub and Set Up Python

### Linux / macOS (Bash)
```bash
cd ~/coppergate/webpubsub
bash setup-webpubsub.sh
python3 -m venv .venv
source .venv/bin/activate
pip install -q --disable-pip-version-check -r requirements.txt
H="wps-coppergate26.webpubsub.azure.com"
export WEBPUBSUB_ENDPOINT="https://$H"
```

### Windows (PowerShell)
```powershell
az extension add --name webpubsub --only-show-errors
az webpubsub create -g rg-coppergate -n wps-coppergate26 -l swedencentral `
  --sku Free_F1 --unit-count 1 --only-show-errors -o none
az webpubsub update -g rg-coppergate -n wps-coppergate26 `
  --disable-local-auth true --only-show-errors -o none
$me = az ad signed-in-user show --query id -o tsv
$id = az webpubsub show -g rg-coppergate -n wps-coppergate26 --query id -o tsv
az role assignment create --assignee-object-id $me --scope $id `
  --assignee-principal-type User --role "Web PubSub Service Owner" `
  --only-show-errors -o none
az webpubsub show -g rg-coppergate -n wps-coppergate26 `
  --query "{name:name,sku:sku.name,host:hostName,localAuthOff:disableLocalAuth}" -o yaml

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:WEBPUBSUB_ENDPOINT = "https://wps-coppergate26.webpubsub.azure.com"
```

> **Entra RBAC propagation note:** On a brand-new Web PubSub resource, data-plane RBAC propagation can take a few minutes before `:generateToken` returns HTTP 200. `setup-webpubsub.sh` is idempotent and polls silently until `RBAC ready` prints.

Expected output:
```yaml
host: wps-coppergate26.webpubsub.azure.com
localAuthOff: true
name: wps-coppergate26
sku: Free_F1
RBAC ready
```

---

## Step 2: Start the Server, Connect the Live Board, and Prove Group Isolation

Start the backend in Terminal 1 (with `.venv` activated and `WEBPUBSUB_ENDPOINT` exported):

### Linux / macOS (Bash)
```bash
rm -f /tmp/wps.log
python3 webpubsub_server.py > /tmp/wps.log 2>&1 &
curl -s -o /dev/null -w "HTTP=%{http_code}\n" http://127.0.0.1:8089/
```

### Windows (PowerShell)
```powershell
python webpubsub_server.py
```

Open `http://127.0.0.1:8089` in your browser and confirm the green header pill shows **`CONNECTED · port-RTM`** with counters at `port-RTM: 0 · Recovered: 0 · Other: 0`.

In Terminal 2 (with `.venv` activated), stream Stage 1 (`CG-4821` -> `port-RTM`), the isolation contrast (`CG-4824` -> `port-HAM`), and Stage 2 (`CG-4821` -> `port-RTM`):

```bash
python3 push_demo.py stream
```

Confirm on the board and in the server log (`cat /tmp/wps.log`):
- `Stage 1: Tariff T-302 (6.2%) (RUNNING)` and `Stage 2: Cold-chain +2..+8C OK (RUNNING)` arrive with **`LIVE`** badges (`port-RTM: 2 · Recovered: 0 · Other: 0`).
- `/tmp/wps.log` proves `[push] port-HAM seq=1 CG-4824 RUNNING` was delivered to Azure Web PubSub while zero Hamburg events appeared on Maya Lin's Rotterdam board, with zero raw JWTs or connection URLs logged.

---

## Step 3: Simulate Disconnect and Push Stage 3 Approval Offline

1. On `http://127.0.0.1:8089`, click **`Simulate Disconnect`** in the top right corner and confirm the pill flips red to **`DISCONNECTED · offline`** while the button switches to **`Reconnect`**.
2. Push Stage 3 approval while the browser is offline:

```bash
python3 push_demo.py approve
```

Expected terminal output:
```text
pushed offline: port-RTM seq=3 CG-4821 CLEARED
```

3. Return to the browser and confirm the board stays frozen at `port-RTM: 2` under `DISCONNECTED · offline` — live WebSocket connections do not buffer broadcasts for disconnected clients.

---

## Step 4: Reconnect, Recover Missed State, and Resume Live Streaming

1. Click **`Reconnect`** in the top right corner.
   - The browser calls `POST /negotiate?group=port-RTM` for a fresh 15-minute token, opens a new `json.webpubsub.azure.v1` WebSocket, and reconciles `GET /api/state/port-RTM`.
   - Confirm the pill turns green (`CONNECTED · port-RTM`) and `Stage 3: Maya Lin approved (CLEARED)` appears with an amber **`RECOVERED`** badge (`port-RTM: 3 · Recovered: 1 · Other: 0`) with zero duplicate rows.
2. Push Stage 4 to confirm live pushes resume on the restored socket:

```bash
python3 push_demo.py dispatch
```

3. Confirm `Stage 4: Ferry slot RTM-09 (DISPATCHED)` arrives immediately with a blue **`LIVE`** badge (`port-RTM: 4 · Recovered: 1 · Other: 0`).
4. Inspect `/tmp/wps.log` to confirm two clean `[negotiate]` lines and all five pushes (`4` `port-RTM`, `1` `port-HAM`), then stop the background server cleanly when finished.

---

## Architecture Quick Reference (Exam AI-200)

| Pattern | When to Choose | Watch Out For |
|---|---|---|
| **Azure Web PubSub + `send_to_group`** | Serverless handlers (Azure Functions, Container Apps) pushing live progress or bidirectional updates to many browsers | Always persist state before pushing (`record_event` -> `send_to_group`) so disconnected browsers recover missed updates on reconnect |
| **Read-only client tokens** | Browser dashboards that subscribe to one tenant or port group | Set `groups=[grp]` + `roles=[f"webpubsub.joinLeaveGroup.{grp}"]`, short expiry (`minutes_to_expire=15`), and omit `sendToGroup` |
| **HTTP Polling** | Infrequent status checks where latency is acceptable | Wastes serverless executions and adds visible lag during high-volume bursts |
| **Raw WebSockets in Azure Functions** | Avoid for persistent client connections | Execution timeouts and scale-to-zero recycling sever live sockets unpredictably |
| **Global Broadcast (`send_to_all`)** | Public announcements shared by every connected client | Leaks tenant/port data whenever isolation is required |

## Module 9 Cost & Cleanup Notes

- `wps-coppergate26` (`Free_F1`): **`$0.00/hr`**.
- `func-coppergate26` (`FC1`, `alwaysReady: []`), `cosmos-coppergate26` (`Serverless`), and `egt-coppergate26`: **`$0.00/hr`** idle.
- `sb-coppergate26` (`Standard`, `~$0.01/hr`): keep live if continuing directly into distributed tracing, or delete `rg-coppergate` when pausing for several days.
- To delete only Web PubSub:
  ```bash
  az webpubsub delete -g rg-coppergate -n wps-coppergate26 --only-show-errors
  ```
