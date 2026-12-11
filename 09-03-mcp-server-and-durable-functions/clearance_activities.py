import logging, time
import azure.durable_functions as df

bp = df.Blueprint()

@bp.activity_trigger(input_name="m")
def check_tariff(m: dict) -> dict:
    time.sleep(1.2)
    logging.info("[activity] %s check_tariff -> T-302 6.2%%", m["id"])
    return {"tariff": "T-302", "surcharge": "6.2%"}

@bp.activity_trigger(input_name="m")
def check_coldchain(m: dict) -> dict:
    time.sleep(0.6)
    logging.info("[activity] %s check_coldchain -> +2..+8C OK", m["id"])
    return {"coldchain": "OK"}
