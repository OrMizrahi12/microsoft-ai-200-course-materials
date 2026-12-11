import os
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
TURNS = [
    ("t1", "sess-CG-4821", 1, "user", "Check cold hold rules for CG-4821."),
    ("t2", "sess-CG-4821", 2, "assistant", "Matched INC-401: verify +2 to +8C."),
    ("t3", "sess-CG-4821", 3, "user", "Flag priority before 4h ferry cutoff."),
    ("t1", "sess-CG-4822", 1, "user", "Hamburg manifest CG-4822 tariff check.")]
cli = CosmosClient(os.environ["COSMOS_ENDPOINT"], DefaultAzureCredential())
ctr = cli.get_database_client("coppergate").get_container_client("agent_memory")
for tid, sid, num, role, text in TURNS:
    ctr.upsert_item({"id": tid, "sessionId": sid, "turn": num,
                     "role": role, "content": text})
sql = ("SELECT c.turn, c.role, c.content FROM c "
       "WHERE c.sessionId = @sid ORDER BY c.turn ASC")
pg = ctr.query_items(sql, [{"name": "@sid", "value": "sess-CG-4821"}],
                     partition_key="sess-CG-4821")
for r in pg:
    print(f"turn {r['turn']} [{r['role']:<9}] {r['content']}")
ru = float(pg.get_response_headers()["x-ms-request-charge"])
print(f"session_read_ru: {ru:.2f} RU (single partition)")
