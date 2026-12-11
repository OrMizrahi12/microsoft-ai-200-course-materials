import os, time
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
VAULT = os.getenv("KEY_VAULT_URL", "https://kv-coppergate26.vault.azure.net")
def mask(v): return f"{v[:5]}***{v[-3:]} (len={len(v)})"
class CachedSecret:
    def __init__(self, url=VAULT, ttl_sec=300):
        self.client = SecretClient(url, DefaultAzureCredential())
        self.ttl_sec, self._cache, self.vault_calls = ttl_sec, {}, 0
    def get(self, name):
        if (h := self._cache.get(name)) and time.monotonic() < h[2]:
            return h[0], h[1], "memory"
        s = self.client.get_secret(name); self.vault_calls += 1
        e = (s.value, s.properties.version[:8], time.monotonic() + self.ttl_sec)
        self._cache[name] = e; return e[0], e[1], "vault"
    def invalidate(self, name): self._cache.pop(name, None)
if __name__ == "__main__":
    store = CachedSecret()
    for step in ("first ", "repeat"):
        v, v8, src = store.get("customs-api-token")
        print(f"{step} [{src:6}] {mask(v)}  ver8={v8}  calls={store.vault_calls}")
