import json, logging
import azure.functions as func
bp, DB, CONT = func.Blueprint(), "coppergate", "shipments"

@bp.service_bus_queue_trigger(arg_name="msg", queue_name="manifests",
                              connection="ServiceBus")
@bp.cosmos_db_output(arg_name="doc", database_name=DB, container_name=CONT,
                     connection="Cosmos", create_if_not_exists=False)
def process_manifest(msg: func.ServiceBusMessage, doc: func.Out[func.Document]):
    d = json.loads(msg.get_body().decode())
    d["priority"] = "HIGH" if d.get("coldChain") else "STD"
    doc.set(func.Document.from_dict(d))
    logging.info("[sb-trigger] saved %s priority=%s", d["id"], d["priority"])

@bp.cosmos_db_trigger(arg_name="docs", database_name=DB, container_name=CONT,
                      lease_container_name="leases", connection="Cosmos",
                      create_lease_container_if_not_exists=False)
def on_shipment_change(docs: func.DocumentList):
    for d in docs:
        logging.info("[cosmos-trigger] synced %s port=%s priority=%s",
                     d["id"], d["portCode"], d.get("priority", "STD"))
