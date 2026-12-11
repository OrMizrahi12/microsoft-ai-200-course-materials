import logging, os, time
from opentelemetry import _logs, trace as T
from otel_setup import init_telemetry
os.environ["OTEL_TRACES_SAMPLER"] = "microsoft.fixed_percentage"
span = init_telemetry("coppergate-api")[1].start_as_current_span
WAVE = [f"CG-51{i:02d}" for i in range(22)]+["CG-4821","CG-4822","CG-9904"]
def send(m):
  err = m=="CG-9904"; dep = "tariff.partner" if err else "pgvector.tariff"
  a = {"manifest.id": m, "wave": "kql3"}
  h = {**a, "http.method": "POST", "http.status_code": 500 if err else 200}
  with span("POST /triage", kind=T.SpanKind.SERVER, attributes=h) as r:
    with span(dep, kind=T.SpanKind.CLIENT, attributes=a) as d:
      time.sleep(2.15 if err else 2.35 if "CG-48" in m else .035)
      if not err: return
      for s in (d, r): s.set_status(T.StatusCode.ERROR)
      r.record_exception(TimeoutError("tariff_partner_timeout"))
      logging.warning("CG-9904 timeout")
for m in WAVE: send(m)
T.get_tracer_provider().force_flush()
_logs.get_logger_provider().force_flush()
print("[kql] sent=25 fast=22 slow=2 fail=1")
