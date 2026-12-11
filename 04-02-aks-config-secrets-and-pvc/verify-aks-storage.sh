#!/bin/bash
set -e
A=triage-api; W=/models/tariff-weights-v4.txt; T=/tmp/ephemeral.txt
kubectl apply -f configmap.yaml -f secret-example.yaml
kubectl get secret api-sec -o jsonpath='{.data.CUSTOMS_RULE_KEY}'|base64 -d
echo; kubectl apply -f pvc-deployment.yaml && kubectl rollout status deploy/$A
C='NAME:.metadata.name,STATUS:.status.phase,SIZE:.status.capacity.storage,'
kubectl get pvc triage-pvc -o custom-columns="${C}CLASS:.spec.storageClassName"
P1=$(kubectl get pod -l app=$A -o name)
kubectl exec $P1 -- sh -c "echo 'v4.1;T-302'>$W; touch $T"
kubectl delete $P1 && sleep 2
kubectl wait --for=condition=Ready pod -l app=$A --timeout=120s
P2=$(kubectl get pod -l app=$A -o name); echo "$P1 -> $P2"
kubectl exec $P2 -- sh -c "cat $W; ls $T 2>&1 || true"
IP=$(kubectl get svc $A -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
B='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
B+='"cold_chain":true,"value_usd":42000}'; curl -fsS http://$IP/health
echo; curl -fsS -H Content-Type:application/json -d "$B" http://$IP/triage
