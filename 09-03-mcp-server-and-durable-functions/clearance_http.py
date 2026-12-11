import json
import azure.durable_functions as df
import azure.functions as func
bp = df.Blueprint()

@bp.route(route="clearance", methods=["POST"])
@bp.durable_client_input(client_name="client")
async def start_clearance(req: func.HttpRequest, client):
    b = req.get_json()
    iid = b.get("instanceId", "wf-" + b["id"].lower())
    await client.start_new("clearance_orchestrator", iid, b)
    body = json.dumps({"id": iid, "state": "Started"})
    return func.HttpResponse(body, status_code=202, mimetype="application/json")

@bp.route(route="approve/{iid}", methods=["POST"])
@bp.durable_client_input(client_name="client")
async def approve_clearance(req: func.HttpRequest, client):
    iid = req.route_params["iid"]
    await client.raise_event(iid, "OfficerApproval", req.get_json())
    body = json.dumps({"id": iid, "event": "OfficerApproval"})
    return func.HttpResponse(body, status_code=202, mimetype="application/json")
