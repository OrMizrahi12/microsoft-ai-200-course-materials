import json, os
from azure.identity import DefaultAzureCredential
from azure.servicebus import (ServiceBusClient, ServiceBusMessage as Msg,
    ServiceBusReceiveMode as Mode)
FQDN, Q, crashed = os.environ["SERVICE_BUS_FQDN"], "manifests", False
JOBS = [("CG-4821", "RTM", "3002.41"), ("CG-4822", "HAM", "3004.90"),
    ("CG-9904", "RTM", "")]
msgs = [Msg(json.dumps({"id": i, "port": p, "hs_code": h})) for i, p, h in JOBS]
with ServiceBusClient(FQDN, DefaultAzureCredential()) as sb:
    with sb.get_queue_sender(Q) as tx: tx.send_messages(msgs)
    with sb.get_queue_receiver(
            Q, receive_mode=Mode.PEEK_LOCK, max_wait_time=3) as rx:
        for m in rx:
            d, n = json.loads(str(m)), (m.delivery_count or 0) + 1
            if (d["id"] == "CG-4822" and not crashed) or not d["hs_code"]:
                crashed |= d["id"] == "CG-4822"; rx.abandon_message(m)
                why = "crash" if d["hs_code"] else "missing hs_code"
                print(f"abandoned {d['id']} attempt={n} ({why})")
            else:
                rx.complete_message(m); s = "recovered" if n > 1 else "completed"
                print(f"{s:<9} {d['id']} attempt={n} (hs={d['hs_code']})")
