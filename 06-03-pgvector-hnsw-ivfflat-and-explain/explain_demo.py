import sys, psycopg
m, q = (sys.argv[1:] or ["filtered"])[0], "[0.64,0.56,0.40,0.34,0,0,0,0]"
w = (" WHERE port_code='RTM' AND cold_chain AND effective_to>=CURRENT_DATE"
  if m in ("filtered","iter") else "")
sql = (f"SELECT clause_id,embedding<=>%s::vector d FROM tariff_clauses{w}"
  " ORDER BY d LIMIT 5")
with psycopg.connect() as c:
  e = c.execute
  v = e("SELECT extversion FROM pg_extension WHERE extname='vector'")
  v = v.fetchone()[0]; ok = tuple(map(int,v.split(".")[:2]))>=(0,8)
  g = {"filtered": "hnsw.iterative_scan=off" if ok else "",
    "iter": "hnsw.iterative_scan=strict_order" if ok else "hnsw.ef_search=500"
    }.get(m, f"ivfflat.probes={int(m[3:])}" if m[:3]=="ivf" else "")
  if g: e(f"SET LOCAL {g}")
  j = e("EXPLAIN(ANALYZE,BUFFERS,FORMAT JSON) "+sql,(q,)).fetchone()[0][0]
  p, rs = j["Plan"], e(sql,(q,)).fetchall(); h = p.get("Shared Hit Blocks",0)
while "Plans" in p and "Scan" not in p["Node Type"]: p = p["Plans"][0]
ix, rm = p.get("Index Name","none"), p.get("Rows Removed by Filter",0)
t = f"{rs[0][0]} {rs[0][1]:.3f}" if rs else "none"
print(f"{m} v{v} {j['Execution Time']:.2f}ms hits={h} rows={len(rs)}/5\n"
  f"{p['Node Type']} [{ix}] removed={rm} top={t}")
