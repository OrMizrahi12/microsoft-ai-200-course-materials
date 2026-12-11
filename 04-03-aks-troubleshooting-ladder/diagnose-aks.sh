#!/usr/bin/env bash
set -euo pipefail
# Lesson 04-03: Four-step kubectl diagnostic ladder (zero GUIDs, <=88 cols)
CMD="${1:-pods}"
ARG="${2:-tier=diag}"
UID_RE='[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'
pod_of() { kubectl get pod -l "$1" -o jsonpath='{.items[0].metadata.name}'; }
case "$CMD" in
  pods) kubectl get pods -l "$ARG" ;;
  events)
    P=$(pod_of "$ARG")
    kubectl describe pod "$P" | sed -n '/^Events:/,$p' | tail -n +4 \
  | sed -E "s/$UID_RE/<id>/g; s/spec[.]containers[{][^}]+[}]: //g" \
  | awk 'NF{r=$2; sub(/^.*(kubelet|scheduler) +/,""); print r": "substr($0,1,74)}' ;;
  logs)
    P=$(pod_of "$ARG")
    (kubectl logs "$P" --previous 2>&1 || true) | sed -E "s/$UID_RE/<id>/g" \
  | sed 's/^.*pod "[^"]*" /pod /' | cut -c1-88 | tail -n 10 ;;
  endpoints)
    kubectl get endpoints "$ARG" 2>&1 | grep -v 'deprecated' | cut -c1-88 ;;
esac
