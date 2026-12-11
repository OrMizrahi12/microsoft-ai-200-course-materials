import sys; from time import perf_counter as pc, sleep
from concurrent.futures import ThreadPoolExecutor
from azure.identity import AzureCliCredential as Cred
from azure.monitor.opentelemetry import configure_azure_monitor as cfg
from opentelemetry import trace as T
MODE, WAVE = sys.argv[1], [f"CG-48{n}" for n in range(19, 24)]
if MODE == "trace": cfg(sampling_ratio=1.0, credential=Cred())
span, K = T.get_tracer("cg").start_as_current_span, T.SpanKind
def run(mid):
  t0, s = pc(), 1.45 if mid == "CG-4821" else 0.035
  if MODE == "logs":
    print("[api]  recv triage"); sleep(s); return print("[work] done")
  a = {"manifest.id": mid}
  with span("POST /triage", kind=K.SERVER, attributes=a) as r:
    for n,d in [("redis",.005),("pgvector.tariff",s),("worker",.03)]:
      with span(n, kind=K.CLIENT, attributes=a): sleep(d)
    op8 = f"{r.get_span_context().trace_id:032x}"[:8]
  print(f"[trace] {mid} op8={op8} {int((pc()-t0)*1e3)}ms")
with ThreadPoolExecutor(5) as e: list(e.map(run, WAVE))
if MODE == "trace": T.get_tracer_provider().force_flush()
