from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential

EP = "https://cosmos-coppergate26.documents.azure.com/"
db = CosmosClient(EP, DefaultAzureCredential()).get_database_client("coppergate")
cont = db.get_container_client("shipments")
doc = cont.read_item("CG-4821", partition_key="RTM")
ru = float(doc.get_response_headers()["x-ms-request-charge"])
print(f"cosmos_doc: {doc['id']} priority={doc['priority']} env={doc.get('env')}")
print(f"point_read_ru: {ru:.2f}")
