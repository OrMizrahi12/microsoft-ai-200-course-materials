#!/bin/bash
set -eu; export AZURE_CORE_ONLY_SHOW_ERRORS=1 AZURE_CORE_OUTPUT=none
RG=rg-coppergate; SB=sb-coppergate26; EG=egt-coppergate26; S=cloudeventschemav1_0
Q=$(az servicebus queue create -g $RG --namespace-name $SB -n tariff-alerts \
  --query id -o tsv)
read T P < <(az eventgrid topic create -g $RG -n $EG -l swedencentral \
  --input-schema $S --identity systemassigned \
  --query "join(' ',[id,identity.principalId])" -o tsv)
az rest -m patch -u "$T?api-version=2025-02-15" \
  --body '{"properties":{"disableLocalAuth":true}}'
U=$(az ad signed-in-user show --query id -o tsv)
r() { az role assignment create --role "$1" --scope $2 --assignee-object-id $3 \
  --assignee-principal-type $4; }
r "EventGrid Data Sender" $T $U User
r "Azure Service Bus Data Sender" $Q $P ServicePrincipal; sleep 25
az eventgrid event-subscription create -n tariff-rtm --source-resource-id $T \
  --event-delivery-schema $S --delivery-identity systemassigned \
  --delivery-identity-endpoint $Q --delivery-identity-endpoint-type \
  servicebusqueue --event-ttl 1440 --max-delivery-attempts 30 \
  --included-event-types Coppergate.Tariff.Updated --subject-begins-with \
  /tariffs/RTM/ --advanced-filter data.cold_chain BoolEquals true
