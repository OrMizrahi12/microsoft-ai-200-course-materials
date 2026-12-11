import json, os, urllib.request as ur
URL = os.getenv("MCP_URL", "http://localhost:7071/runtime/webhooks/mcp")
HDR = {"Content-Type": "application/json",
       "Accept": "application/json, text/event-stream"}
def rpc(m, p=None, i=None, sid=None):
    b = {"jsonrpc": "2.0", "method": m} | ({"id": i} if i else {})
    if p is not None: b["params"] = p
    h = HDR | ({"Mcp-Session-Id": sid} if sid else {})
    with ur.urlopen(ur.Request(URL, json.dumps(b).encode(), h)) as r:
        sid = r.headers.get("Mcp-Session-Id") or sid
        d = [s[6:] for s in r.read().decode().splitlines() if s[:6] == "data: "]
        return sid, (json.loads(d[0]) if d else None)
sid, r1 = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
    "clientInfo": {"name": "coppergate", "version": "1.0"}}, 1)
rpc("notifications/initialized", sid=sid)
_, r2 = rpc("tools/list", {}, 2, sid)
_, r3 = rpc("tools/call", {"name": "lookup_tariff",
    "arguments": {"tariff_code": "T-302", "port": "RTM"}}, 3, sid)
print("server:", r1["result"]["serverInfo"]["name"],
      "tools:", [x["name"] for x in r2["result"]["tools"]])
print("out:", r3["result"]["content"][0]["text"])
