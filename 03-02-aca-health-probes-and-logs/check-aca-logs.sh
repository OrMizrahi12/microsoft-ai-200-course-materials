#!/usr/bin/env bash
set -euo pipefail; : "${RG_NAME:=rg-coppergate}" "${ACA_APP:=ca-triage-api}"
CA=(-g "$RG_NAME" -n "$ACA_APP" --only-show-errors)
case "${1:-revs}" in
revs)
  Q="[].{rev:name,weight:properties.trafficWeight,"
  Q+="health:properties.healthState,state:properties.runningState}"
  az containerapp revision list "${CA[@]}" --query "$Q" -o yaml ;;
system)
  az containerapp logs show "${CA[@]}" --type system --follow false \
    --tail 30 | python3 -c 'import json,re,sys; out=[]
for l in sys.stdin:
  if l.strip().startswith("{"):
    d=json.loads(l); r=d.get("Reason") or d.get("reason") or "Event"
    m=re.sub(r"[0-9a-fA-F-]{36}","<id>",d.get("Msg") or d.get("Log") or "")
    if m: out.append(f"{r}: {m}"[:82])
print("\n".join(out[-6:]) or "no events")' ;;
console)
  az containerapp logs show "${CA[@]}" --type console --revision "${2:?}" \
    --follow false --tail 20 --format text | sed -nE "s/^.* [FP] //p" | tail -11 ;;
esac
