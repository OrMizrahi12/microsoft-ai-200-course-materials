import json
import azure.durable_functions as df
import azure.functions as func
from clearance_activities import bp as act_bp
from clearance_http import bp as http_bp
from durable_clearance import bp as orch_bp
from mcp_tariff_server import bp as mcp_bp

app = df.DFApp(http_auth_level=func.AuthLevel.FUNCTION)
for bp in (mcp_bp, orch_bp, act_bp, http_bp):
    app.register_functions(bp)

@app.route(route="status/{iid}", methods=["GET"])
@app.durable_client_input(client_name="client")
async def get_clearance(req: func.HttpRequest, client):
    st = await client.get_status(req.route_params["iid"])
    out = st.output if isinstance(st.output, dict) else {}
    res = {"state": st.runtime_status.name, **out}
    return func.HttpResponse(json.dumps(res), mimetype="application/json")
