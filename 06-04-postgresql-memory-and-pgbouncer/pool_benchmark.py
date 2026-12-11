import sys, time, psycopg
from concurrent.futures import ThreadPoolExecutor
from psycopg_pool import ConnectionPool
SQL=("SELECT clause_id FROM tariff_clauses WHERE port_code='RTM' AND cold_chain "
     "AND effective_to>=CURRENT_DATE ORDER BY embedding <=> %s::vector LIMIT 5")
mode = sys.argv[1] if len(sys.argv) > 1 else "fresh"
kw = {"port": 6432 if mode == "pgbouncer" else 5432, "prepare_threshold": None}
pool = None if mode == "fresh" else ConnectionPool("", kwargs=kw, min_size=8)
get = pool.connection if pool else (lambda: psycopg.connect(**kw))
def hit(_):
    t0 = time.perf_counter()
    with get() as c, c.transaction():
        c.execute("SET LOCAL hnsw.ef_search = 40")
        top = c.execute(SQL, ("[0.64,0.56,0.40,0.34,0,0,0,0]",)).fetchone()[0]
    return (time.perf_counter() - t0) * 1000, top
if pool: pool.wait()
t1 = time.perf_counter()
with ThreadPoolExecutor(8) as ex: res = list(ex.map(hit, range(40)))
tot, p95, p = time.perf_counter() - t1, sorted(r[0] for r in res)[37], kw["port"]
if pool: pool.close()
print(f"{mode:9s} port={p} total={tot:.2f}s p95={p95:.1f}ms top={res[0][1]}")
