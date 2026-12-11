import json, sys, time, urllib.request
API = "http://127.0.0.1:8089/api/push"
def send(group: str, manifest: str, stage: str, detail: str, status: str):
    body = json.dumps({"group": group, "manifest": manifest, "stage": stage,
                       "detail": detail, "status": status}).encode()
    req = urllib.request.Request(API, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r: return json.loads(r.read())
mode = sys.argv[1] if len(sys.argv) > 1 else "stream"
if mode == "stream":
    time.sleep(3.5)
    send("port-RTM", "CG-4821", "Stage 1", "Tariff T-302 (6.2%)", "RUNNING")
    time.sleep(3.0)
    send("port-HAM", "CG-4824", "Stage 1", "Hamburg dry cargo", "RUNNING")
    time.sleep(3.0)
    send("port-RTM", "CG-4821", "Stage 2", "Cold-chain +2..+8C OK", "RUNNING")
elif mode == "approve":
    ev = send("port-RTM", "CG-4821", "Stage 3", "Maya Lin approved", "CLEARED")
    print(f"pushed offline: port-RTM seq={ev['seq']} {ev['manifest']} CLEARED")
elif mode == "dispatch":
    time.sleep(3.5)
    send("port-RTM", "CG-4821", "Stage 4", "Ferry slot RTM-09", "DISPATCHED")
