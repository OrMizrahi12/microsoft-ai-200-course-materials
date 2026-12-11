import os
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential

SHIPMENTS = [
    {"id": "CG-4821", "portCode": "RTM", "hsCode": "3002.41", "valueUsd": 42000},
    {"id": "CG-4822", "portCode": "HAM", "hsCode": "3002.41", "valueUsd": 28000},
    {"id": "CG-4825", "portCode": "RTM", "hsCode": "3004.90", "valueUsd": 19500},
]
client = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential())
db = client.get_database_client("coppergate")
container = db.get_container_client("shipments")

for doc in SHIPMENTS:
    res = container.upsert_item(body=doc)
    ru = float(res.get_response_headers()["x-ms-request-charge"])
    print(f"upsert {doc['id']} [{doc['portCode']}]: {ru:.2f} RU")

rtm = list(container.query_items(
    query="SELECT c.id, c.hsCode FROM c", partition_key="RTM"))
print("port RTM items:", ", ".join(f"{r['id']} ({r['hsCode']})" for r in rtm))
