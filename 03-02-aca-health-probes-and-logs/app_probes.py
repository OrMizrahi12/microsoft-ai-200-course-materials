import os, sys, time; from fastapi import FastAPI, HTTPException
if not os.getenv("CUSTOMS_RULE_KEY"): sys.exit("FATAL")
VER, WARMUP, START = "v1.2-slow", 15, time.monotonic()
S, app = {"frozen": False, "log": False}, FastAPI()
print(f"[boot] {VER} loading model ({WARMUP}s)", flush=True)
@app.get("/healthz")
def healthz():
    if S["frozen"]: raise HTTPException(503, "frozen")
    return {"status": "alive", "version": VER}
@app.get("/readyz")
def readyz():
    if S["frozen"] or time.monotonic() - START < WARMUP: raise HTTPException(503)
    if not S["log"]: S["log"] = True; print(f"[boot] {VER} ready", flush=True)
    return {"ready": True, "version": VER}
@app.post("/freeze")
def freeze(): S["frozen"] = True; return {"status": "frozen"}
@app.post("/triage")
def triage(m: dict):
    if S["frozen"] or time.monotonic() - START < WARMUP: raise HTTPException(503)
    l = "priority" if m.get("cold_chain") else "standard"
    return {"manifest_id": m["manifest_id"], "lane": l, "version": VER}
