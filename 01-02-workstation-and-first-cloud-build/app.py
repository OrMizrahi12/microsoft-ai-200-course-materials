from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Coppergate Triage API")

class Manifest(BaseModel):
    manifest_id: str
    port: str
    hs_code: str
    cold_chain: bool = False
    value_usd: float = 0.0

@app.get("/health")
def health():
    return {"status": "ok", "service": "triage-api", "version": "0.1.0"}

@app.post("/triage")
def triage(item: Manifest):
    urgent = item.cold_chain or item.value_usd > 25000
    lane = "priority" if urgent else "standard"
    return {"manifest_id": item.manifest_id, "lane": lane, "port": item.port}
