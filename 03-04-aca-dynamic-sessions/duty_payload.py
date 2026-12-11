import csv, json, os, urllib.request
from pathlib import Path

env = os.environ.get("DEMO_API_ENV", "NOT_FOUND")
try:
    urllib.request.urlopen("https://example.com", timeout=3)
    egress = "OPEN"
except Exception:
    egress = "BLOCKED"
rows = list(csv.DictReader(Path("/mnt/data/sample-tariffs.csv").open()))
cg = [r for r in rows if r["manifest_id"] == "CG-4821"][0]
duty = float(cg["cargo_usd"]) * float(cg["surcharge_rate"])
m = f"{cg['manifest_id']} ({cg['tariff_code']}, HS {cg['hs_code']})"
out = {"host_env": env, "egress": egress, "manifest": m,
       "duty_usd": f"{duty:.2f}"}
Path("/mnt/data/duty-report.json").write_text(json.dumps(out))
print(json.dumps(out))
