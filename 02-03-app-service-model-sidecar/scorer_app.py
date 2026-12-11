import os, time
from fastapi import FastAPI
from pydantic import BaseModel

MODEL_VERSION = os.getenv("MODEL_VERSION", "tariff-risk-v1")
app = FastAPI(title="Coppergate Tariff Scorer", version=MODEL_VERSION)
class ScoreRequest(BaseModel):
    manifest_id: str; port: str = "Rotterdam"
    hs_code: str; cold_chain: bool = False; value_usd: float = 0.0
@app.get("/health")
def health():
    return {"status": "ok", "model_version": MODEL_VERSION, "port": 8001}
@app.post("/score")
def score(item: ScoreRequest):
    t0 = time.perf_counter()
    risk = 0.15 + 0.35 * item.cold_chain + 0.25 * (item.value_usd > 25000)
    risk += 0.17 * item.hs_code.startswith("3002")
    ms = round((time.perf_counter() - t0) * 1000, 2)
    return {"risk_score": round(min(risk, 0.99), 2),
            "model_version": MODEL_VERSION, "latency_ms": ms}
