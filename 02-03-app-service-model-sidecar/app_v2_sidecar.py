import json, os, time, urllib.request as urlreq
from fastapi import FastAPI, HTTPException; from pydantic import BaseModel
APP_VERSION = os.getenv("APP_VERSION", "v2.0")
SCORER_URL = os.getenv("SCORER_URL", "http://127.0.0.1:8001/score")
app = FastAPI(title="Coppergate Triage API", version=APP_VERSION)
class Manifest(BaseModel):
    manifest_id: str; hs_code: str
    cold_chain: bool = False; value_usd: float = 0.0
@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION, "scorer": SCORER_URL}
@app.post("/triage")
def triage(item: Manifest):
    body = item.model_dump_json().encode()
    req = urlreq.Request(SCORER_URL, body, {"content-type": "application/json"})
    t0 = time.perf_counter()
    try: res = json.loads(urlreq.urlopen(req, timeout=3).read())
    except Exception: raise HTTPException(503, "sidecar unavailable")
    lane = "priority" if item.cold_chain or res["risk_score"] >= 0.7 else "standard"
    return {"manifest_id": item.manifest_id, "lane": lane, **res,
            "sidecar_ms": round((time.perf_counter() - t0) * 1000, 2)}
