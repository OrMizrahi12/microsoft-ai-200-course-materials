# Microsoft AI-200: Developing AI Cloud Solutions on Azure — Course Materials

Official hands-on companion repository for the **Microsoft AI-200 (Azure AI Cloud Developer Associate)** course.

Every lesson adds its own numbered folder containing Python code, Dockerfiles, Kubernetes YAML manifests, SQL and `pgvector` schemas, KQL queries, setup scripts, and reference sheets for **Coppergate Freight**, the end-to-end AI Customs and Cold-Chain Clearance platform built across the course.

## Domains Covered

1. **Develop containerized solutions on Azure (20–25%)** — Azure Container Registry (ACR & ACR Tasks), Azure App Service for Containers (with local model sidecars), Azure Container Apps (revisions, KEDA autoscaling, Dynamic Sessions), and Azure Kubernetes Service (AKS manifests, ConfigMaps, Secrets, PVCs, troubleshooting).
2. **Develop AI solutions by using Azure data management services (25–30%)** — Azure Cosmos DB for NoSQL (Python SDK, RU optimization, consistency levels, vector search, persistent agent memory, Change Feed), Azure Database for PostgreSQL (`psycopg`, `pgvector`, HNSW vs IVFFlat tuning, RAG with metadata filtering, PgBouncer pooling), and Azure Managed Redis (caching, TTL/invalidation, Pub/Sub & Streams, RediSearch semantic caching).
3. **Connect to and consume Azure services (20–25%)** — Azure Service Bus (queues, peek-lock, dead-letter queues, topics & filters), Azure Event Grid (CloudEvents, filters, retries), Azure Functions (Python v2 triggers & bindings, Flex Consumption, MCP server, Durable Functions), and Azure Web PubSub.
4. **Secure, monitor, and troubleshoot Azure solutions (20–25%)** — Azure Key Vault (RBAC, caching, zero-downtime rotation), Azure App Configuration (labels, feature flags, Key Vault references), OpenTelemetry distributed tracing, and KQL analytics, Workbooks, and alerts.

## Prerequisites

- Python 3.12+, Visual Studio Code, and Git
- An Azure subscription (all exercises use cost-controlled tiers and include cleanup steps)
- CLI tools installed step by step in the course: Azure CLI (`az`), `kubectl`, `psql`, and Azure Functions Core Tools (`func`)
