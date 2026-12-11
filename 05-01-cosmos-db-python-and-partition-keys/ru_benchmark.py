import os
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential

client = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential())
db = client.get_database_client("coppergate")
container = db.get_container_client("shipments")

pager = container.query_items(
    query="SELECT * FROM c WHERE c.id = @id",
    parameters=[{"name": "@id", "value": "CG-4821"}],
    enable_cross_partition_query=True)
rows, query_ru = [], 0.0
for page in pager.by_page():
    rows.extend(page)
    query_ru += float(pager.get_response_headers()["x-ms-request-charge"])
item = container.read_item(item="CG-4821", partition_key="RTM")
point_ru = float(item.get_response_headers()["x-ms-request-charge"])
print(f"sql_query  {rows[0]['id']}: {query_ru:.2f} RU (cross-partition)")
print(f"point_read {item['id']}: {point_ru:.2f} RU (id + pk=RTM)")
print(f"ru_ratio:  {query_ru / point_ru:.2f}x higher for SQL query")
