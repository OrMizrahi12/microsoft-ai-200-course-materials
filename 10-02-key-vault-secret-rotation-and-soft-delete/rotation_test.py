import os, sys, time
from azure.core.exceptions import HttpResponseError
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
kv = SecretClient(os.environ["KEY_VAULT_URL"], DefaultAzureCredential())
NAME, mask = "customs-api-token", lambda v: f"{v[:5]}***{v[-3:]} len={len(v)}"
api = lambda t: 200 if t.endswith("-v2") else 401
if sys.argv[1] == "pinned":
    try:
        s = kv.get_secret(NAME, version=sys.argv[2])
        print(f"[pinned] ver8={s.properties.version[:8]} {mask(s.value)}")
    except HttpResponseError as e:
        err = (getattr(e.error, "innererror", None) or {}).get("code")
        print(f"[pinned] FAIL ({err or e.status_code}) CG-4821 blocked")
else:
    tok, exp = "demo-tariff-rule-v1", time.monotonic() + 300
    print(f"[cache]  stale {mask(tok)} -> HTTP {api(tok)}")
    if api(tok) == 401 or time.monotonic() >= exp:
        s = kv.get_secret(NAME)  # versionless -> always latest
        print(f"[reload] ver8={s.properties.version[:8]} {mask(s.value)}")
        print(f"[retry]  CG-4821 -> HTTP {api(s.value)} (zero downtime)")
