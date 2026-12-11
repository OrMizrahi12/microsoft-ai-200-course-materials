from collections import defaultdict
import logging, sys
from flask import Flask, jsonify

sys.stdout.reconfigure(line_buffering=True)
logging.getLogger("werkzeug").setLevel(logging.ERROR)
app = Flask(__name__, static_folder=".", static_url_path="")
STATE = defaultdict(list)

def record_event(data: dict) -> tuple[str, dict]:
    ev = dict(data)
    grp = ev.pop("group", "port-RTM")
    ev["seq"] = len(STATE[grp]) + 1
    STATE[grp].append(ev)
    return grp, ev

@app.get("/")
def home(): return app.send_static_file("live-board.html")
@app.get("/api/state/<grp>")
def state(grp): return jsonify(STATE[grp])
def serve(): app.run(host="127.0.0.1", port=8089, threaded=True)
