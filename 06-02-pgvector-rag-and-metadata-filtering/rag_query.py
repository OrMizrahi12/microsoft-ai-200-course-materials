import os, sys, psycopg
from azure.identity import DefaultAzureCredential
mode = sys.argv[1] if len(sys.argv) > 1 else "filtered"
tok = DefaultAzureCredential().get_token(
    "https://ossrdbms-aad.database.windows.net/.default").token
cfg = dict(host=os.environ["PGHOST"], dbname="coppergate",
    user=os.environ["PGUSER"], password=tok, sslmode="require")
q_vec = "[0.64,0.56,0.40,0.34,0,0,0,0]"
flt = (" WHERE c.port_code=%s AND c.cold_chain=%s AND CURRENT_DATE"
    " BETWEEN c.effective_from AND c.effective_to" if mode=="filtered" else "")
sql = ("SELECT c.clause_id,c.tariff_code,c.port_code,c.effective_to,"
    "t.surcharge_pct,c.embedding <=> %s::vector AS dist,c.clause_text"
    " FROM tariff_clauses c JOIN tariffs t USING (tariff_code)"
    + flt + " ORDER BY dist LIMIT 2")
args = (q_vec, "RTM", True) if mode == "filtered" else (q_vec,)
with psycopg.connect(**cfg) as conn, conn.cursor() as cur:
    rows = cur.execute(sql, args).fetchall()
print(f"mode: {mode}")
for cid, tc, p, end, r, d, txt in rows:
    print(f"{cid} port={p} to={end} dist={d:.3f} sim={1-d:.3f}")
    if mode == "filtered": print(f"context: [{cid} {tc} {r}%] {txt}")
