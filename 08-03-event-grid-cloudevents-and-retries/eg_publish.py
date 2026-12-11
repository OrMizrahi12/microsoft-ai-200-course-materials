import json, os; from time import sleep; U = "Coppergate.Tariff.Updated"
from azure.core.messaging import CloudEvent as CE
from azure.eventgrid import EventGridPublisherClient as EG
from azure.identity import DefaultAzureCredential as C
from azure.servicebus import ServiceBusClient as SB
g = os.getenv; EP, NS = g("EVENTGRID_ENDPOINT"), g("SERVICE_BUS_FQDN")
SPEC = [("evt-t302-001", U, "/tariffs/RTM/T-302",
  {"tariff":"T-302","port":"RTM","rate":0.075}),
 ("evt-t401-002", U, "/tariffs/HAM/T-401",
  {"tariff":"T-401","port":"HAM","rate":0.041}),
 ("evt-cg4821-003", "Coppergate.Manifest.Archived", "/tariffs/RTM/CG-4821",
  {"manifest":"CG-4821"})]
ev = [CE(id=i, source="/coppergate/tariffs", type=t, subject=s,
  data={"cold_chain":True,**d}) for i,t,s,d in SPEC]
with EG(EP, c := C()) as p: p.send(ev); print(f"sent={len(ev)}"); sleep(5)
with SB(NS, c) as s, s.get_queue_receiver("tariff-alerts", max_wait_time=5) as r:
  ms = list(r); print(f"delivered={len(ms)}")
  for m in ms:
    e = json.loads(str(m)); d = e["data"]; r.complete_message(m)
    print(f"id={e['id']} spec={e['specversion']} type={e['type']}\n"
      f"subject={e['subject']} rate={d['rate']} key=tariff:{d['tariff']}")
