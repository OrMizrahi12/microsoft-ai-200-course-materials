import asyncio, os, socket, sys
from fastapi import FastAPI
if not os.getenv("CUSTOMS_RULE_KEY", "").strip(): sys.exit("FATAL: no key")
VER = os.getenv("APP_VERSION", "v1.3-worker")
WAIT = float(os.getenv("AI_WAIT_SECONDS", "1.4"))
SLOTS = asyncio.Semaphore(int(os.getenv("WORKER_SLOTS", "4")))
HOST = socket.gethostname()[-16:]
app = FastAPI(title="Coppergate Triage Worker", version=VER)
@app.get("/healthz")
def healthz(): return {"status": "alive", "version": VER}
@app.get("/readyz")
def readyz(): return {"ready": True, "version": VER}
@app.post("/triage")
async def triage(m: dict):
    async with SLOTS:
        await asyncio.sleep(WAIT)
    lane = "priority" if m.get("cold_chain") else "standard"
    return {"manifest_id": m["manifest_id"], "lane": lane,
            "version": VER, "replica": HOST}
