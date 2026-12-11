import os, time, redis
from redis_entraid.cred_provider import create_from_default_azure_credential

CH = "tariff_alerts"
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=True, credential_provider=cp)

r.ping()  # Warm publisher TLS + Entra connection
online = r.pubsub(); online.subscribe(CH); online.get_message(timeout=2.0)
t0 = time.perf_counter()
sent = r.publish(CH, "T-302 -> 7.50%")
msg = online.get_message(timeout=2.0)
ms = (time.perf_counter() - t0) * 1000
print(f"online_sub:  msg={msg['data']!r}  subs={sent}  {ms:5.1f} ms")

time.sleep(1)  # Late subscriber connects 1s after publish
late = r.pubsub(); late.subscribe(CH); late.get_message(timeout=2.0)
got = 1 if late.get_message(timeout=0.5) else 0
print(f"late_sub:    received={got}  channel={CH}  (missed offline)")
online.close(); late.close()
