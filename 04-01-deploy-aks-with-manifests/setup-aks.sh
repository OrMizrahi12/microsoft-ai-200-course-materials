#!/bin/bash
set -e
RG=rg-coppergate LOC=swedencentral AKS=aks-coppergate
ACR=${ACR_NAME:-acrcoppergate26}
which kubectl || sudo az aks install-cli --only-show-errors
kubectl version --client
Q="{cluster:name,loc:location,vm:agentPoolProfiles[0].vmSize,"
Q+="tier:sku.tier,state:provisioningState}"
az aks create -g $RG -n $AKS -l $LOC --node-count 1 \
  --node-vm-size Standard_D2alds_v6 --tier free --attach-acr $ACR \
  --generate-ssh-keys --only-show-errors --query "$Q" -o yaml
az aks get-credentials -g $RG -n $AKS --overwrite-existing && kubectl get nodes
kubectl apply -f deployment.yaml -f service.yaml
kubectl rollout status deploy/triage-api
P='{.status.loadBalancer.ingress[0].ip}'; IP=""
while [ -z "$IP" ]; do sleep 5
  IP=$(kubectl get svc triage-api -o jsonpath="$P"); done
kubectl get pods,svc
B='{"manifest_id":"CG-4821","port":"Rotterdam","hs_code":"3002.41",'
B+='"cold_chain":true,"value_usd":42000}'; curl -fsS http://$IP/health
echo; curl -fsS -H "Content-Type: application/json" -d "$B" http://$IP/triage
