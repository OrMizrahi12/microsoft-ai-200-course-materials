# Azure Container Host Decision Matrix

Use this reference sheet whenever you have a locked container image in Azure Container Registry and need to pick where it should run on Azure.

## The Decision Rule (19 words)

> **If cluster control matters, then AKS; if scale to zero, Container Apps; else App Service, because lower ops wins.**

## Side-by-Side Comparison

| Dimension | Azure App Service | Azure Container Apps | Azure Kubernetes Service (AKS) |
|---|---|---|---|
| **Best fit** | Steady web APIs, portals, and apps needing a local sidecar container | Event-driven microservices, bursty AI workers, and overnight-idle APIs | Workloads needing full Kubernetes YAML, custom GPU node pools, or complex storage |
| **Operational overhead** | Lowest — Azure manages OS, TLS, and scaling plans | Low — serverless containers with no cluster nodes to patch or upgrade | Highest — you manage node pools, YAML manifests, networking, and cluster upgrades |
| **Scale to zero** | No (runs on an always-on App Service Plan) | Yes (`--min-replicas 0`, pay only when active) | Optional via node autoscaling, but control plane/system nodes stay running |
| **Event-driven scaling** | Metric/schedule autoscale rules on plan instances | Built-in KEDA scalers (HTTP concurrency, Service Bus queues, Event Grid, CPU) | Full Kubernetes HPA / KEDA installed and operated by your team |
| **Traffic splitting & revisions** | Deployment slots on Standard/Premium plans | Built-in immutable revisions with percentage traffic splitting | Custom ingress controllers or service mesh configured in YAML |
| **Sidecar & isolation** | Supports companion sidecar containers sharing `localhost` | Supports multi-container apps and Hyper-V-isolated dynamic session pools | Full multi-container pods, DaemonSets, custom init containers, and CSI drivers |
| **Primary config surface** | Azure CLI / portal app settings | Azure CLI / short revision config | Full Kubernetes YAML manifests (`kubectl`) |

## Coppergate Freight Reference Mapping

- **Maya Lin's steady 24/7 customs portal (+ local helper sidecar)** -> **Azure App Service**: predictable web traffic, minimal ops, and built-in TLS without managing revisions or clusters.
- **Devon Brooks's Monday 06:00 burst worker (600 manifests in 15 minutes, idle overnight under a $350/month budget)** -> **Azure Container Apps**: bursts horizontally on incoming load and drops back to zero replicas overnight.
- **Sofia Reyes's custom GPU inference service (NVIDIA node pool + durable disk cache)** -> **Azure Kubernetes Service (AKS)**: requires direct control over node hardware selectors, persistent storage mounts, and full Kubernetes YAML.

## Where the Rule Flips

1. **App Service -> Container Apps**: flip up when a steady web API turns bursty, needs to scale to zero overnight to protect budget, must autoscale on queue depth, or requires built-in multi-revision canary traffic splits across microservices.
2. **Container Apps -> AKS**: flip up when an AI workload requires custom GPU node pools, direct control over Kubernetes networking or DaemonSets, or custom persistent volume claims that serverless abstractions hide.
