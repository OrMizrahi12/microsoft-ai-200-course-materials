# Coppergate Freight: Four-Layer AI Cloud Platform & 11-Version Roadmap

Throughout this course, you build, break, diagnose, and operate **Coppergate Freight's Customs & Cold-Chain AI Clearance Platform** on your own Azure subscription.

## The Production Scenario

- **Workload:** 600 refrigerated vaccine and cold-chain manifests arrive every Monday morning in a 15-minute port wave (for example, manifest `CG-4821` landing at the Port of Rotterdam with HS code `3002.41` and $42,000 declared value).
- **Business stake:** Missing a four-hour ferry cutoff risks spoiling $42,000 of cargo per container.
- **Engineering targets:**
  - Cold end-to-end tariff triage in under **2 seconds** (p95)
  - Repeated semantic tariff queries answered from memory in under **5 milliseconds**
  - High-value cargo (over **$25,000**) routed for human customs-officer approval
  - Malformed payloads (such as `CG-9904`, missing an HS code) isolated cleanly to a quarantine dead-letter queue with **zero dropped healthy shipments**
  - Idle baseline kept lean by scaling workers down overnight and tearing down lab clusters between modules

## The Four Connected Layers

```text
Incoming Broker / Manifest Request (HTTP)
  │
  ▼
[Layer 1: Cloud App Hosting — Domain 1 (20–25%)]
  Azure Container Registry (ACR Tasks + immutable image locks)
  ├── Azure App Service (+ local model-serving sidecar, Managed Identity)
  ├── Azure Container Apps (revisions, probes, KEDA autoscaling, Dynamic Sessions)
  └── Azure Kubernetes Service (YAML manifests, ConfigMaps, Secrets, PVCs)
  │
  ▼
[Layer 2: Three AI Data Stores — Domain 2 (25–30%)]
  ├── Azure Managed Redis             -> sub-5 ms semantic cache & live worker streams
  ├── Azure Database for PostgreSQL   -> relational tariff rules + pgvector HNSW + PgBouncer
  └── Azure Cosmos DB for NoSQL       -> past port incidents, agent memory & Change Feed
  │
  ▼
[Layer 3: Messaging & On-Demand Workers — Domain 3 (20–25%)]
  ├── Azure Service Bus               -> reliable job queues, topics, dead-letter quarantine
  ├── Azure Event Grid                -> reactive tariff-schedule update events
  ├── Azure Functions (Python v2)     -> serverless APIs, MCP tool server, Durable approvals
  └── Azure Web PubSub                -> live customs operations status stream
  │
  ▼
[Layer 4: Security & Unified Monitoring — Domain 4 (20–25%)]
  ├── Azure Key Vault + App Config    -> Managed Identity, zero-secret config & feature flags
  └── OpenTelemetry + Log Analytics   -> one shared trace ID, KQL p95 queries & alerts
```

## The 11 Working Project Versions

| Version | Module | What You Build and Verify |
|---|---|---|
| **v1** | Module 1 | Clean developer workstation (VS Code, Python venv, Azure CLI) and versioned, locked triage API container image built in Azure Container Registry with ACR Tasks |
| **v2** | Module 2 | Triage API deployed to Azure App Service with Managed Identity `AcrPull`, runtime app settings, log diagnostics, and a local model-serving sidecar |
| **v3** | Module 3 | Triage API on Azure Container Apps with canary revision traffic splitting, startup/readiness/liveness probes, KEDA event-driven autoscaling, and Dynamic Sessions sandboxing |
| **v4** | Module 4 | Inference API deployed to Azure Kubernetes Service (AKS) with Deployment/Service YAML manifests, ConfigMaps, Secrets, PersistentVolumeClaims, and pod troubleshooting |
| **v5** | Module 5 | Azure Cosmos DB for NoSQL holding port incident precedents, RU-tuned point reads, indexing/consistency policies, vector similarity search, persistent agent memory, and Change Feed refresh |
| **v6** | Module 6 | Azure Database for PostgreSQL Flexible Server storing relational tariff rules (`T-302`) with tuned `pgvector` HNSW indexes, metadata-filtered RAG, and PgBouncer connection pooling |
| **v7** | Module 7 | Azure Managed Redis cutting repeated tariff checks under 5 ms with semantic vector caching, TTL/invalidation controls, and Redis Streams worker coordination |
| **v8** | Module 8 | Azure Service Bus queues, topic subscriptions, dead-letter quarantine replay (`CG-9904`), and Azure Event Grid reactive workflows for tariff schedule updates |
| **v9** | Module 9 | Python v2 Azure Functions API, serverless MCP tool server, Durable Functions human-approval workflow for shipments over $25,000, and Web PubSub live board |
| **v10** | Module 10 | Zero-secret runtime using Azure Key Vault RBAC with rotation-safe caching alongside Azure App Configuration environment labels and feature flags |
| **v11** | Module 11 | End-to-end OpenTelemetry distributed tracing across every service, KQL p95 latency diagnostics, operational Workbooks, and scheduled alert rules |

Every module closes with a solo hands-on task, and the course concludes with two full 50-question Extra timed Exam AI-200 simulations.
