#!/usr/bin/env bash
set -euo pipefail
A=(--only-show-errors -g "$RG_NAME" -n "$APP_NAME")
case "${1:-logs}" in
enable) az webapp log config "${A[@]}" --docker-container-logging filesystem \
  --query httpLogs.fileSystem.enabled -o tsv ;;
logs) az webapp log download "${A[@]}" --log-file /tmp/l.zip >/dev/null
  python3 -c 'import re,zipfile; z=zipfile.ZipFile("/tmp/l.zip")
p=re.compile(r"FATAL:|Uvicorn|respond to startup probe|exit code 1")
r=re.compile(r"^.*LastErrorDetails:\s*|^\S+Z\s+|\s*\(Press.*|\s+within.*")
f=lambda k:[f"{k}: "+r.sub("",l).split(". ")[0] for n in sorted(z.namelist())
 if "docker.log" in n and ("def" in n)==(k=="app")
 for l in z.read(n).decode("u8","ignore").splitlines() if p.search(l)][-1:]
print("\n".join(f("app")+f("host")) or "no logs")' ;;
fix) az webapp config appsettings set "${A[@]}" -o none --settings \
  WEBSITES_PORT=8000 APP_VERSION=v1.1-web CUSTOMS_RULE_KEY=DEMO-ONLY-PLACEHOLDER-4821
  B='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
  B+='"cold_chain":true}'
  curl -fs --retry 12 --retry-delay 5 "https://$APP_HOST/health"; echo
  curl -fs "https://$APP_HOST/triage" -Hcontent-type:application/json -d "$B";echo ;;
esac
