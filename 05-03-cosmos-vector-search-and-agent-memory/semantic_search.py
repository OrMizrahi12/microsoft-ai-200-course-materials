import math, os
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
AXES = ("cold chilled reefer vaccine", "customs tariff", "hold delay ferry",
    "sensor", "rtm", "ham", "invoice", "dry")
def embed(t):
    v = [sum(k in t.lower().split() for k in a.split()) + 0.05 for a in AXES]
    return [round(x / math.hypot(*v), 4) for x in v]
c = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential()
    ).get_database_client("coppergate").get_container_client("incidents")
for i, p, t in [("INC-401", "RTM", "vaccine reefer customs hold rtm"),
    ("INC-402", "HAM", "vaccine reefer customs hold ferry"),
    ("INC-403", "RTM", "dry invoice tariff")]:
    c.upsert_item({"id": i, "portCode": p, "text": t, "embedding": embed(t)})
q = [{"name": "@q", "value": embed("cold chilled tariff delay")}]
vd = "VectorDistance(c.embedding,@q)"
for p, wh in [(None, ""), ("RTM", "WHERE c.portCode=@port ")]:
    s = f"SELECT TOP 3 c.id,c.portCode AS p,{vd} AS s FROM c {wh}ORDER BY {vd}"
    ps = q + ([{"name": "@port", "value": p}] if p else [])
    pg = c.query_items(s, ps, p, not p)
    print(p or "ALL", *(f"{r['id']}[{r['p']}]={r['s']:.2f}" for r in pg))
