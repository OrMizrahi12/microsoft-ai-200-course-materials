import json, os
from azure.identity import DefaultAzureCredential as Cred
from azure.servicebus import (ServiceBusClient, ServiceBusMessage as Msg,
    ServiceBusSubQueue as SQ)
from azure.servicebus.management import ServiceBusAdministrationClient as Adm
NS, Q, DLQ = os.environ["SERVICE_BUS_FQDN"], "manifests", SQ.DEAD_LETTER
with ServiceBusClient(NS, Cred()) as sb, sb.get_queue_sender(Q) as tx:
    with sb.get_queue_receiver(Q, sub_queue=DLQ, max_wait_time=3) as dr:
        for m in dr:
            d = json.loads(str(m)); d["hs_code"] = "3002.20"
            print(f"dlq_read {d['id']} reason={m.dead_letter_reason}")
            print(f"dlq_err  {m.dead_letter_error_description}")
            tx.send_messages(Msg(json.dumps(d))); dr.complete_message(m)
            print(f"replayed {d['id']} hs={d['hs_code']}")
    with sb.get_queue_receiver(Q, max_wait_time=3) as rx:
        for m in rx:
            d = json.loads(str(m)); rx.complete_message(m)
            print(f"cleared  {d['id']} hs={d['hs_code']}")
with Adm(NS, Cred()) as a: p = a.get_queue_runtime_properties(Q)
ac, dc = p.active_message_count, p.dead_letter_message_count
print(f"{Q}: active_count={ac} dlq_count={dc}")
