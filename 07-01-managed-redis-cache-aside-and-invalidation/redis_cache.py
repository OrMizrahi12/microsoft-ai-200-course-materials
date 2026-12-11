import json, os, time, redis
from redis_entraid.cred_provider import create_from_default_azure_credential

SOURCE = {"T-302": {"port": "RTM", "rate": "6.20%"}}
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=True, credential_provider=cp)

def get_tariff(code, ttl=300):
    key, t0, tag = f"tariff:{code}", time.perf_counter(), "HIT"
    if (raw := r.get(key)) is None:
        time.sleep(0.35)  # Simulated primary DB + AI tariff lookup
        raw, tag = json.dumps(SOURCE[code]), "MISS"
        r.setex(key, ttl, raw)
    ms = (time.perf_counter() - t0) * 1000
    return json.loads(raw), tag, ms, r.ttl(key)

r.delete("tariff:T-302")  # Warm TLS + Entra auth, start cold
for step in ("first ", "repeat"):
    val, tag, ms, left = get_tariff("T-302")
    print(f"{step} [{tag:4}] T-302={val['rate']}  {ms:5.1f} ms  ttl={left}s")
