import json, logging
import azure.functions as func
from triggers_bp import bp

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)
app.register_functions(bp)
JSON = "application/json"

@app.route(route="triage", methods=["POST"])
@app.service_bus_queue_output(
    arg_name="msg", queue_name="manifests", connection="ServiceBus"
)
def triage_http(req: func.HttpRequest, msg: func.Out[str]) -> func.HttpResponse:
    body = req.get_json()
    if not body.get("hsCode"):
        err = json.dumps({"error": "missing hsCode"})
        return func.HttpResponse(err, status_code=400, mimetype=JSON)
    msg.set(json.dumps(body))
    logging.info("[http-trigger] queued %s port=%s", body["id"], body["portCode"])
    ok = json.dumps({"queued": body["id"]})
    return func.HttpResponse(ok, status_code=202, mimetype=JSON)
