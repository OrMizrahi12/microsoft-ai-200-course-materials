import json, os, sys
from azure.identity import DefaultAzureCredential as Cred
from azure.servicebus import ServiceBusClient as SB, ServiceBusMessage as Msg
NS, TOP = os.environ["SERVICE_BUS_FQDN"], "shipment-events"
SUBS = ("sub-cold-priority", "sub-rotterdam-ops", "sub-compliance-audit")
WAVE = [("CG-4821", "RTM", True, 0.92, 42000),
  ("CG-4823", "RTM", False, 0.25, 14000), ("CG-4824", "HAM", True, 0.88, 31000)]
msgs = [Msg(json.dumps({"id": i, "port": p, "usd": u}), subject=p,
    application_properties={"port_code": p, "cold_chain": c, "risk_score": r})
    for i, p, c, r, u in WAVE if not sys.argv[1:] or i == sys.argv[1]]
with SB(NS, Cred()) as sb:
    with sb.get_topic_sender(TOP) as tx: tx.send_messages(msgs)
    for s in SUBS:
        with sb.get_subscription_receiver(TOP, s, max_wait_time=3) as rx:
            seen = []
            for m in rx:
                d, p = json.loads(str(m)), m.application_properties or {}
                t = p.get(b"tier", b"-").decode(); rx.complete_message(m)
                seen.append(f"{d['id']}({d['port']},{t})")
            print(f"{s:<20} count={len(seen)}: {' '.join(seen)}")
