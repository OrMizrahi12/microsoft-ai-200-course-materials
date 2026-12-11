import json, os, redis
from redis_entraid.cred_provider import create_from_default_azure_credential

KEY, SOURCE = "tariff:T-302", {"T-302": {"port": "RTM", "rate": "6.20%"}}
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=True, credential_provider=cp)

def read_aside(code, ttl=300):
    if (raw := r.get(KEY)) is not None:
        return json.loads(raw)["rate"], "HIT", r.ttl(KEY)
    r.setex(KEY, ttl, json.dumps(SOURCE[code]))
    return SOURCE[code]["rate"], "MISS", r.ttl(KEY)

r.setex(KEY, 300, json.dumps(SOURCE["T-302"]))
SOURCE["T-302"]["rate"] = "7.50%"  # EU customs raises T-302
rate, tag, left = read_aside("T-302")
print(f"ttl_only_read:  [{tag:4}] T-302={rate}  ttl={left}s  (source=7.50%)")
print(f"active_delete:  removed={r.delete(KEY)}  key={KEY}")
rate, tag, left = read_aside("T-302")
print(f"reloaded_read:  [{tag:4}] T-302={rate}  ttl={left}s  (source=7.50%)")
