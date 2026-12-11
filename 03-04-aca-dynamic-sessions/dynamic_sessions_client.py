import json, secrets, subprocess as sp, requests
from pathlib import Path as P
SID, F = f"cg-duty-{secrets.token_hex(6)}", "sample-tariffs.csv"
U = P(".pool-endpoint").read_text().strip().rstrip("/")
TOK = sp.check_output("az account get-access-token --only-show-errors "
  "--scope https://dynamicsessions.io/.default --query accessToken -o tsv"
  .split(), text=True).strip()
s = requests.Session()
s.headers = {"Authorization": f"Bearer {TOK}"}
s.params = {"api-version": "2025-10-02-preview", "identifier": SID}
s.post(f"{U}/files", files={"file": (F, P(F).read_bytes())})
ex = s.post(f"{U}/executions", json={
  "codeInputType": "Inline", "executionType": "Synchronous",
  "code": P("duty_payload.py").read_text()}).json()
assert ex["status"] == "Succeeded", ex["result"]["stderr"]
fl = ", ".join(sorted(x["name"] for x in s.get(f"{U}/files").json()["value"]))
r = {"session": SID} | json.loads(ex["result"]["stdout"])
r |= {"files": fl, "deleted": s.delete(f"{U}/session").status_code}
for k, v in r.items(): print(f"{k}: {v}")
