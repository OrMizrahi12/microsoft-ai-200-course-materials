import os, sys
from azure.appconfiguration.provider import (
    AzureAppConfigurationKeyVaultOptions, SettingSelector, load)
from azure.identity import DefaultAzureCredential

EP = os.getenv("APPCONFIG_ENDPOINT", "https://appcs-coppergate26.azconfig.io")
env = sys.argv[1] if len(sys.argv) > 1 else "prod"
def mask(v): return f"{v[:5]}***{v[-3:]} (len={len(v)})"
cred = DefaultAzureCredential()
cfg = load(
    endpoint=EP, credential=cred, trim_prefixes=["triage:"],
    selects=[SettingSelector(key_filter="triage:*"),
             SettingSelector(key_filter="triage:*", label_filter=env)],
    key_vault_options=AzureAppConfigurationKeyVaultOptions(credential=cred),
    feature_flag_enabled=True,
    feature_flag_selectors=[SettingSelector(key_filter="*", label_filter=env)],
)
ff = {f["id"]: f["enabled"] for f in cfg["feature_management"]["feature_flags"]}
tok = mask(cfg["partner_token"]) if "partner_token" in cfg else "none"
print(f"[{env:4}] port={cfg['port']}  surcharge={cfg['surcharge_pct']}")
print(f"[{env:4}] SemanticCache={ff.get('SemanticCache', False)}  token={tok}")
