import json, sys, time
from opentelemetry import trace
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)
from otel_setup import init_telemetry
mode = sys.argv[1] if len(sys.argv) > 1 else "linked"
sb, tr = init_telemetry("coppergate-worker")
prop = TraceContextTextMapPropagator()
with sb.get_queue_receiver("manifests", max_wait_time=10) as rx:
    msg = next(iter(rx)); rx.complete_message(msg)
tp = (msg.application_properties or {}).get(b"traceparent", b"").decode()
ctx = prop.extract({"traceparent": tp}) if mode == "linked" else None
item = json.loads(str(msg))
with tr.start_as_current_span("coppergate.triage.classify",
                              context=ctx, kind=trace.SpanKind.CONSUMER) as sp:
    sp.set_attributes({f"shipment.{k}": v for k, v in item.items()})
    with tr.start_as_current_span("coppergate.tariff.check"): time.sleep(0.08)
    a, w = tp.split("-")[1][:12], f"{sp.get_span_context().trace_id:032x}"[:12]
trace.get_tracer_provider().force_flush(15000)
print(f"worker [{mode}] {item['id']}  api={a}  worker={w}  linked={a == w}")
