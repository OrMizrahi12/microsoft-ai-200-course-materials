import os, time
from azure.cosmos import CosmosClient, exceptions as ex
from azure.identity import DefaultAzureCredential
t = int(time.time())
doc = {"id":"CG-4830","portCode":"RTM","hsCode":"3002.41","valueUsd":36000,
  "rawNotes": f"log {t} " * 45,
  "sensorLog": [{"h":i,"c":4.2,"t":t+i} for i in range(60)]}
c = CosmosClient(os.getenv("COSMOS_ENDPOINT"), DefaultAzureCredential())
ctr = c.get_database_client("coppergate").get_container_client("shipments")
h = lambda r: r.get_response_headers()
ru = lambda r: float(h(r)["x-ms-request-charge"])
p = h(ctr.read(populate_quota_info=True)).get(
  "x-ms-documentdb-collection-index-transformation-progress", "100")
print(f"index_progress: {p}%\nupsert CG-4830: {ru(ctr.upsert_item(doc)):.2f} RU")
sql = "SELECT c.id FROM c ORDER BY c.hsCode ASC, c.valueUsd DESC"
try:
  pg = ctr.query_items(sql, partition_key="RTM")
  ids = ", ".join(r["id"] for r in pg)
  print(f"composite_sort: {ru(pg):.2f} RU -> {ids}")
except ex.CosmosHttpResponseError as e:
  print(f"composite_sort: BLOCKED ({e.status_code} no composite index)")
