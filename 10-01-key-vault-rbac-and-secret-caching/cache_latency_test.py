import time
from kv_client import CachedSecret, mask

SECRET, N = "customs-api-token", 20
store = CachedSecret(ttl_sec=300)
store.client.get_secret(SECRET)  # Warm Entra token and TLS

def bench(fn):
    times = []
    for _ in range(N):
        t0 = time.perf_counter(); res = fn()
        times.append((time.perf_counter() - t0) * 1000)
    return times, res

u_ms, _ = bench(lambda: store.client.get_secret(SECRET))
c_ms, (val, v8, _) = bench(lambda: store.get(SECRET))
u_tot, c_tot, vc = sum(u_ms), sum(c_ms), store.vault_calls
u_avg, h_avg = u_tot / N, sum(c_ms[1:]) / (N - 1)
print(f"secret:   {mask(val)}  ver8={v8}  ttl={store.ttl_sec}s")
print(f"uncached: calls={N:2d}  total={u_tot:6.1f} ms  avg={u_avg:5.1f} ms")
print(f"cached:   calls={vc:2d}  total={c_tot:6.1f} ms  hit={h_avg:.4f} ms")
