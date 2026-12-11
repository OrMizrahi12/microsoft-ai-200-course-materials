#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-coppergate}"
ACCT="${COSMOS_ACCOUNT:-cosmos-coppergate26}"

az cosmosdb sql container create -g "$RG" -a "$ACCT" -d coppergate \
  -n incidents -p /portCode --vector-embeddings @vector-policy.json \
  --idx @vector-index-policy.json --only-show-errors -o none

az cosmosdb sql container create -g "$RG" -a "$ACCT" -d coppergate \
  -n agent_memory -p /sessionId --ttl 2592000 --only-show-errors -o none

Q1="{container:resource.id,pk:resource.partitionKey.paths[0],"
Q1+="vecIndex:resource.indexingPolicy.vectorIndexes[0].type,"
Q1+="dims:resource.vectorEmbeddingPolicy.vectorEmbeddings[0].dimensions}"
Q2="{container:resource.id,pk:resource.partitionKey.paths[0],"
Q2+="defaultTtl:resource.defaultTtl}"
az cosmosdb sql container show -g "$RG" -a "$ACCT" -d coppergate \
  -n incidents --query "$Q1" --only-show-errors -o yaml
az cosmosdb sql container show -g "$RG" -a "$ACCT" -d coppergate \
  -n agent_memory --query "$Q2" --only-show-errors -o yaml
