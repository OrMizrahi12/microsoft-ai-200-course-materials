import json, fastapi
from azure.servicebus import ServiceBusMessage
from opentelemetry.trace import StatusCode
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)
from otel_setup import init_telemetry

sb, tracer = init_telemetry("coppergate-api")
app, prop = fastapi.FastAPI(), TraceContextTextMapPropagator()

@app.post("/triage")
def triage(item: dict):
    with tracer.start_as_current_span("coppergate.triage.intake") as sp:
        sp.set_attributes({f"shipment.{k}": v for k, v in item.items()})
        hdr: dict[str, str] = {}; prop.inject(hdr)
        msg = ServiceBusMessage(json.dumps(item), application_properties=hdr)
        with sb.get_queue_sender("manifests") as q: q.send_messages(msg)
        sp.set_status(StatusCode.OK)
        tid = f"{sp.get_span_context().trace_id:032x}"[:12]
        return {"queued": item["id"], "trace12": tid}
