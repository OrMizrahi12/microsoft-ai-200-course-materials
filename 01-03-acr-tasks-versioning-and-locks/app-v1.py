import os
from fastapi import FastAPI
from pydantic import BaseModel

APP_VERSION = os.getenv("APP_VERSION", "v1.0")
app = FastAPI(title="Coppergate Triage API", version=APP_VERSION)

class Manifest(BaseModel):
    manifest_id: str
    port: str
    hs_code: str
    cold_chain: bool = False
    value_usd: float = 0.0

@app.get("/health")
def health():
    return {"status": "ok", "service": "triage-api", "version": APP_VERSION}

@app.post("/triage")
def triage(item: Manifest):
    lane = "priority" if (item.cold_chain or item.value_usd > 25000) else "standard"
    return {"manifest_id": item.manifest_id, "lane": lane, "version": APP_VERSION}
