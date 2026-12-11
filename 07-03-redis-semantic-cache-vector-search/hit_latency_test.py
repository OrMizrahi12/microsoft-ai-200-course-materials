from time import perf_counter as now, sleep
from redis_semantic_cache import TTL, knn, pack, r, reset_index
THRESH, ANS = 0.15, "T-302 6.20%"
V1 = [.92, .88, .12, .08, .84, .79, .15, .10]
V2 = [.76, .94, .34, .28, .62, .88, .36, .30]
V3 = [.08, .10, .92, .89, .11, .07, .88, .85]
CASES = [("b1", "RTM", "Rotterdam vaccine surcharge?", V1, 1),
    ("b2", "RTM", "EU duty on cold vials RTM?", V2, 0),
    ("b3", "RTM", "Rotterdam dry pallet fee?", V3, 0),
    ("b4", "HAM", "Hamburg dry pallet fee?", V3, 0)]
r.ping(); reset_index(); r.delete(f"ex:{CASES[0][2]}")
for tag, p, q, v, fill in CASES:
    t0, ex = now(), "HIT " if r.get(f"ex:{q}") else "MISS"
    docs = knn(p, v); d = float(docs[0].dist) if docs else None
    if d is not None and d < THRESH: out = f"sem=HIT  d={d:.3f} {docs[0].answer}"
    elif fill:
        sleep(0.45); r.setex(f"ex:{q}", TTL, ANS); out = f"sem=MISS llm {TTL}s"
        m = {"port": p, "prompt": q, "answer": ANS, "vec": pack(v)}
        r.hset("semcache:q1", mapping=m); r.expire("semcache:q1", TTL)
    else: out = f"sem=MISS d={d:.3f}>0.15" if docs else "sem=MISS hits=0"
    print(f"{tag} [{p}] exact={ex} {out:28} {(now()-t0)*1000:5.1f} ms")
