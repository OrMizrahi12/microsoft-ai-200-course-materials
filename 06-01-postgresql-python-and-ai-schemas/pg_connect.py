import os, psycopg
from psycopg.types.json import Jsonb
from azure.identity import DefaultAzureCredential
tok = DefaultAzureCredential().get_token(
    "https://ossrdbms-aad.database.windows.net/.default").token
cfg = dict(host=os.environ["PGHOST"], dbname="coppergate",
    user=os.environ["PGUSER"], password=tok, sslmode="require")
t_sql = "INSERT INTO tariffs VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING"
s_sql = "INSERT INTO shipments VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING"
q_sql = ("SELECT s.manifest_id,s.port_code,t.tariff_code,t.surcharge_pct,"
    "s.metadata->>'temp' FROM shipments s JOIN tariffs t"
    " USING (tariff_code) WHERE s.metadata @> '{\"cold_chain\":true}'")
m1 = Jsonb({"cold_chain": True, "temp": "+2 to +8 C"})
m2 = Jsonb({"cold_chain": False, "temp": "ambient"})
with psycopg.connect(**cfg) as conn, conn.cursor() as cur:
    cur.executemany(t_sql, [("T-302","3002.41",6.20,True),
        ("T-303","8471.30",2.10,False)])
    cur.executemany(s_sql, [("CG-4821","RTM","T-302",42000,m1),
        ("CG-4822","HAM","T-303",18500,m2)])
    for m, p, tc, r, tmp in cur.execute(q_sql):
        print(f"cold_chain: {m} port={p} tariff={tc} rate={r}% temp={tmp}")
