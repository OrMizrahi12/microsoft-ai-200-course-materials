import json, os, pathlib, sys
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
TOK = pathlib.Path(".cf-token.json")
c = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential()
    ).get_database_client("coppergate").get_container_client("incidents")
def poll():
    tok = json.loads(TOK.read_text())["token"]
    ev = list(c.query_items_change_feed(continuation=tok))
    etag = c.client_connection.last_response_headers["etag"]
    TOK.write_text(json.dumps({"token": etag}))
    return ev
if sys.argv[1] == "hard":
    c.upsert_item({"id": "INC-499", "portCode": "RTM", "text": "temp hold"})
    print(f"insert INC-499      -> events: {len(poll())}")
    c.delete_item("INC-499", partition_key="RTM")
    print(f"hard_delete INC-499 -> events: {len(poll())}")
else:
    c.upsert_item({"id":"INC-498","portCode":"RTM","deleted":True,"ttl":120})
    for d in poll():
        print(f"soft_delete {d['id']} (deleted={d['deleted']}, ttl={d['ttl']})")
