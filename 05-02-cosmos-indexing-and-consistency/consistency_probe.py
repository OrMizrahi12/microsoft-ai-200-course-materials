import os, sys
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential

levels = sys.argv[1:] or ["Strong", "Session", "Eventual"]
endpoint = os.environ["COSMOS_ENDPOINT"]
cred = DefaultAzureCredential()
charges = {}

for level in levels:
    client = CosmosClient(endpoint, credential=cred, consistency_level=level)
    db = client.get_database_client("coppergate")
    ctr = db.get_container_client("shipments")
    item = ctr.read_item(item="CG-4821", partition_key="RTM")
    ru = float(item.get_response_headers()["x-ms-request-charge"])
    charges[level] = ru
    print(f"{level:<9} CG-4821: {ru:.2f} RU")

if "Strong" in charges and "Session" in charges:
    ratio = charges["Strong"] / charges["Session"]
    print(f"strong_vs_session: {ratio:.2f}x read RU cost")
