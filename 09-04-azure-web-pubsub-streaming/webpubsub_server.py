import os
from azure.identity import DefaultAzureCredential
from azure.messaging.webpubsubservice import WebPubSubServiceClient
from flask import jsonify, request
from board_app import app, record_event, serve
wps = WebPubSubServiceClient(
    os.environ["WEBPUBSUB_ENDPOINT"], "clearance", DefaultAzureCredential())
@app.post("/negotiate")
def negotiate():
    grp = request.args.get("group", "port-RTM")
    tok = wps.get_client_access_token(user_id="maya-rtm", groups=[grp],
        roles=[f"webpubsub.joinLeaveGroup.{grp}"], minutes_to_expire=15)
    print(f"[negotiate] user=maya-rtm group={grp} token=issued")
    return jsonify(url=tok["url"], group=grp)
@app.post("/api/push")
def push():
    grp, ev = record_event(request.get_json())
    wps.send_to_group(grp, ev, content_type="application/json")
    print(f"[push] {grp} seq={ev['seq']} {ev['manifest']} {ev['status']}")
    return jsonify(ev), 202
if __name__ == "__main__": serve()
