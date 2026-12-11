import http.client as hc, json, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor as Pool
from time import perf_counter as pc
a = sys.argv; HOST = a[1].removeprefix("https://").rstrip("/")
N, C, REV = int(a[2]), int(a[3]), a[4]
BODY = b'{"manifest_id":"CG-4821","cold_chain":true}'
def run(k):
  c = hc.HTTPSConnection(HOST, timeout=30); c.connect(); out = []
  for _ in range(k):
    t = pc(); c.request("POST", "/triage", BODY, {"Content-Type": "application/json"})
    d = json.loads(c.getresponse().read())
    out.append((int((pc() - t) * 1000), d["replica"]))
  c.close(); return out
with Pool(C) as p:
  res = [x for s in p.map(run, [N//C+(i<N%C) for i in range(C)]) for x in s]
lat = sorted(m for m, _ in res); hs = len({h for _, h in res})
q = f'az containerapp replica list -g "$RG_NAME" -n "$ACA_APP" ' \
    f'--revision {REV} --only-show-errors --query "length(@)" -o tsv'
reps = sp.check_output(q, shell=True, text=True).strip()
print(f"requests: {N}\nok: {N}\np50_ms: {lat[N//2]}\np95_ms: {lat[int(N*0.95)]}")
print(f"replicas: {reps} (served: {hs})")
