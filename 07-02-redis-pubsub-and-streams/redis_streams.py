import os, time, redis
from redis_entraid.cred_provider import create_from_default_azure_credential
S, G = "coppergate:manifests", "triage-workers"
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=True, credential_provider=cp)

r.delete(S)
for m in ("CG-4821", "CG-4822", "CG-4825"):
    r.xadd(S, {"manifest": m, "port": "RTM"}, maxlen=1000, approximate=True)
r.xgroup_create(S, G, id="0", mkstream=True)
print(f"appended:  count={r.xlen(S)}  stream={S}  (before workers)")
w1 = r.xreadgroup(G, "w1", {S: ">"}, count=2)[0][1]
r.xack(S, G, w1[0][0])  # w1 ACKs CG-4821, crashes before CG-4822
print(f"worker_w1: acked={w1[0][1]['manifest']}  crashed={w1[1][1]['manifest']}")
w2 = r.xreadgroup(G, "w2", {S: ">"}, count=2)[0][1]
r.xack(S, G, w2[0][0]); p1 = r.xpending(S, G)["pending"]
print(f"worker_w2: acked={w2[0][1]['manifest']}  pending={p1}")
time.sleep(0.2); cid, doc = r.xautoclaim(S, G, "w2", min_idle_time=100)[1][0]
r.xack(S, G, cid); p2 = r.xpending(S, G)["pending"]
print(f"reclaimed: by=w2  acked={doc['manifest']}  pending={p2}")
