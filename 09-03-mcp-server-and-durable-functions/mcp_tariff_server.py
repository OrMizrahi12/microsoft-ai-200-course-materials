import json, logging
import azure.durable_functions as df
bp = df.Blueprint()
RULES = {"T-302": {
    "port": "RTM", "surcharge": "6.2%", "note": "EU cold-chain"}}
PROPS = json.dumps([
    {"propertyName": "tariff_code", "propertyType": "string",
     "description": "Tariff code"},
    {"propertyName": "port", "propertyType": "string", "description": "Port"}])

@bp.mcp_tool_trigger(
    arg_name="context", tool_name="lookup_tariff",
    description="Look up Coppergate tariff surcharge by code and port",
    tool_properties=PROPS)
def lookup_tariff(context: str) -> str:
    args = json.loads(context).get("arguments", {})
    code = args.get("tariff_code", "T-302")
    rule = RULES.get(code, {"port": args.get("port", "RTM"), "surcharge": "0%"})
    logging.info("[mcp-tool] lookup_tariff %s -> %s", code, rule["surcharge"])
    return json.dumps({"tariff_code": code, **rule})
