import json, logging
from datetime import datetime, timedelta, timezone
import azure.durable_functions as df
bp = df.Blueprint()
@bp.orchestration_trigger(context_name="context")
def clearance_orchestrator(context: df.DurableOrchestrationContext):
    m, fmt = context.get_input(), "%H:%M:%S.%f"
    bad = datetime.now(timezone.utc).strftime(fmt)[:12]
    safe = context.current_utc_datetime.strftime(fmt)[:12]
    logging.info("[orch] %s replay=%-5s bad=%s safe=%s",
                 m["id"], context.is_replaying, bad, safe)
    acts = ("check_tariff", "check_coldchain")
    checks = yield context.task_all([context.call_activity(a, m) for a in acts])
    if m["value"] <= 25000:
        return {"decision": "AutoApproved", "tariff": checks[0]["surcharge"]}
    ev = context.wait_for_external_event("OfficerApproval")
    tm = context.create_timer(context.current_utc_datetime + timedelta(minutes=5))
    win = yield context.task_any([ev, tm])
    if win == ev: tm.cancel()
    dec = json.loads(ev.result)["decision"] if win == ev else "TimedOut"
    return {"decision": dec, "tariff": checks[0]["surcharge"], "safe": safe}
