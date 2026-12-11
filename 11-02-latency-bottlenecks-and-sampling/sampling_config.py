import sys; from random import Random
from azure.identity import AzureCliCredential as Cred
from azure.monitor.opentelemetry import configure_azure_monitor as cfg
from azure.monitor.opentelemetry.exporter import ApplicationInsightsSampler as S
from opentelemetry import trace as T
if sys.argv[1:] == ["live"]:
  cfg(sampling_ratio=0.25, credential=Cred())
  sp, K, n = T.get_tracer("cg").start_as_current_span, T.SpanKind, 0
  for _ in range(40):
    with sp("POST /triage", kind=K.SERVER, attributes={"batch":"s25"}) as r:
      n += int(r.is_recording())
      with sp("pgvector.tariff", kind=K.CLIENT): pass
  T.get_tracer_provider().force_flush()
  print(f"[live 25%] kept={n}/40  itemCount=4")
else:
  r, s1, s2 = Random(200), S(.25), S(.25)
  ok = lambda s, t: s.should_sample(None, t, "op").decision.is_sampled()
  na = [(r.random() < .25, r.random() < .25) for _ in range(400)]
  co = [(ok(s1, t), ok(s2, t)) for t in (r.getrandbits(128) for _ in na)]
  for k, p in [("naive   ", na), ("coherent", co)]:
    print(f"[{k}] full={p.count((1,1)):3d} orphans={sum(a^b for a,b in p)}")
