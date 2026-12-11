import json, math, os, pathlib
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
TOK = pathlib.Path(".cf-token.json")
AX = ("reefer", "t-302", "6.2%", "tariff", "hold", "rtm", "ham", "dry")
def embed(t):
    v = [1.05 if k in t.lower() else 0.05 for k in AX]
    return [round(x / math.hypot(*v), 4) for x in v]
c = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential()
    ).get_database_client("coppergate").get_container_client("incidents")
def poll(start=None):
    tok = None if start else json.loads(TOK.read_text())["token"]
    ev = list(c.query_items_change_feed(start_time=start, continuation=tok))
    etag = c.client_connection.last_response_headers["etag"]
    TOK.write_text(json.dumps({"token": etag}))
    return ev
print(f"poll 1 (Beginning): events={len(poll('Beginning'))} token_saved=True")
c.upsert_item({"id": "INC-401", "portCode": "RTM", "text": "T-302 reefer 6.2%"})
for d in (ev := poll()):
    vec = embed(d["text"])
    print(f"poll 2: events={len(ev)} re-embed {d['id']} dims=8 v0={vec[0]:.2f}")
