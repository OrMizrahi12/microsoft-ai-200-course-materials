# Exam AI-200: Developing AI Cloud Solutions on Azure — Practice exam 2 (50 Questions)

Complete offline study bank with all 50 disjoint Associate-level scenario questions, answers, objective mappings, and option-by-option explanations.

## Exam Blueprint Coverage

| Domain | Weight | Questions |
|---|---:|---:|
| Domain 1: Develop containerized solutions on Azure (20-25%) | 24% | 12 |
| Domain 2: Develop AI solutions by using Azure data management services (25-30%) | 30% | 15 |
| Domain 3: Connect to and consume Azure services (20-25%) | 24% | 12 |
| Domain 4: Secure, monitor, and troubleshoot Azure solutions (20-25%) | 22% | 11 |
| **Total (All 27 Official Objectives Covered)** | **100%** | **50** |

---

## Question 1 (`D1.1.1`)

**Objective:** D1.1.1 — Build, store, version, and manage container images by using Azure Container Registry

Briarwood Logistics runs inference clusters in Europe and North America that must pull container images locally over private endpoints from one Azure Container Registry.

**Which Azure Container Registry tier supports both geo-replication and private network links?**

- **A.** Basic tier with anonymous pull enabled
- **B.** Standard tier with one registry webhook per region
- **C.** Premium tier with geo-replication and Private Link
- **D.** Basic tier paired with an Azure Storage account

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Basic tier lacks both geo-replication and Private Link, so it cannot meet either requirement while anonymous pull exposes private images.
- **Option B (Incorrect):** Standard tier increases storage and throughput over Basic, yet it leaves out geo-replication and Private Link, so multi-region private pulls still fail.
- **Option C (Correct):** Premium tier provides multi-region geo-replication and Private Link, which means both clusters pull images locally over private endpoints.
- **Option D (Incorrect):** Basic tier cannot replicate images across regions, and raw storage accounts do not serve container pulls because they lack a registry interface.

---

## Question 2 (`D2.1.1`)

**Objective:** D2.1.1 — Connect to Azure Cosmos DB for NoSQL by using the SDK and run queries

Cobalt Photonics partitions its Azure Cosmos DB for NoSQL inspection container by a boolean isActive property. Peak writes trigger HTTP 429 throttling even though total container throughput sits mostly idle.

**Why is throttling occurring, and how should Cobalt fix the partition design?**

- **A.** The boolean key creates a hot partition, so recreate the container with a high-cardinality partition key like waferBatchId
- **B.** Eventual consistency throttles writes, so raise the account consistency level to Strong
- **C.** Cosmos DB limits containers to two documents per second unless vector indexing is enabled
- **D.** Point reads caused the write spikes, so replace them with cross-partition SQL queries

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** A two-value partition key funnels nearly every write onto one physical partition, so switching to a high-cardinality key spreads throughput evenly.
- **Option B (Incorrect):** Strong consistency increases read costs and replication latency without relieving a hot physical partition.
- **Option C (Incorrect):** Cosmos DB scales far beyond two writes per second when keys distribute cleanly, and vector indexing does not solve partition skew.
- **Option D (Incorrect):** Point reads minimize Request Unit usage, whereas cross-partition SQL queries fan out across partitions and cost more.

---

## Question 3 (`D3.1.1`)

**Objective:** D3.1.1 — Queue and process back-end operations by using Azure Service Bus, including dead-letter queue handling, messages, topics, and subscriptions

Ironbark Forestry must queue 15-megabyte thermal drone batches through Azure Service Bus inside a private virtual network. Its current Standard namespace rejects messages over 256 kilobytes.

**Which Azure Service Bus tier supports both large payloads and private virtual network isolation?**

- **A.** Service Bus Basic tier with duplicate detection enabled
- **B.** Service Bus Standard tier with extra topic subscriptions
- **C.** Azure Event Grid custom topics with subject filtering
- **D.** Service Bus Premium tier supporting payloads up to 100 megabytes and virtual networks

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Basic tier supports queues only with a 256-kilobyte cap and no virtual network isolation, so large batches are rejected immediately.
- **Option B (Incorrect):** Standard tier stays capped at 256 kilobytes per message, which means adding extra subscriptions never lifts the payload limit.
- **Option C (Incorrect):** Event Grid routes lightweight notifications for small payloads, so it is the wrong choice for 15-megabyte queued work batches.
- **Option D (Correct):** Service Bus Premium allocates dedicated messaging resources with virtual network isolation, which means it handles 15-megabyte payloads cleanly up to 100 megabytes.

---

## Question 4 (`D4.1.1`)

**Objective:** D4.1.1 — Secure secrets by using Azure Key Vault, including rotation and retrieval

Larkspur Diagnostics enabled soft-delete protection on its production Azure Key Vault. Compliance also requires blocking even privileged administrators from permanently purging a deleted vault during the ninety-day retention window.

**Which Azure Key Vault setting enforces that mandatory retention guard?**

- **A.** Switch the vault from RBAC to legacy vault access policies
- **B.** Enable purge protection on the Azure Key Vault
- **C.** Store a backup copy of every secret in Azure App Configuration
- **D.** Pin every application to a versioned secret link

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Legacy access policies govern data permissions and still allow an authorized administrator to purge a soft-deleted vault.
- **Option B (Correct):** Purge protection enforces the full retention period on a soft-deleted vault, so nobody can permanently destroy secrets before the window expires.
- **Option C (Incorrect):** Copying secrets into App Configuration breaks secret isolation because App Configuration is designed for non-secret settings.
- **Option D (Incorrect):** Versioned secret links freeze secret retrieval to one revision and do nothing to prevent vault purging.

---

## Question 5 (`D1.1.3`)

**Objective:** D1.1.3 — Deploy containers to Azure App Service, including configuring App Service to supply environment variables and secrets

Redstone Transit deploys a FastAPI container listening on port 8000 to Linux Azure App Service. Container logs show Uvicorn booted cleanly, yet requests return HTTP 502 after App Service probes port 80.

**Which Azure App Service application setting routes incoming HTTP traffic to the container?**

- **A.** Set WEBSITES_PORT to 8000 in App Service application settings
- **B.** Set acrUseManagedIdentityCreds to false on the web app
- **C.** Add a Kubernetes Service pod selector to the Dockerfile
- **D.** Enable Multiple revision mode on the App Service Plan

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Setting WEBSITES_PORT to 8000 tells Linux App Service where your container listens, so incoming requests stop failing with HTTP 502.
- **Option B (Incorrect):** Managed Identity registry pulls only govern downloading the image from ACR, so changing that setting cannot fix port routing after boot.
- **Option C (Incorrect):** Kubernetes pod selectors belong strictly to AKS manifests, which means adding one to a Dockerfile has zero effect on App Service.
- **Option D (Incorrect):** Multiple revision mode belongs to Azure Container Apps, so that setting does not exist on Azure App Service.

---

## Question 6 (`D2.2.5`)

**Objective:** D2.2.5 — Run vector similarity search, including storing embeddings, semantic retrieval, and implementing retrieval-augmented generation (RAG) patterns by using metadata filter

Silverleaf Insurance created a pgvector HNSW index using vector_cosine_ops on its claims table in Azure Database for PostgreSQL. When a developer sorts with order by embedding <-> query_vector, EXPLAIN ANALYZE shows a sequential scan.

**Why did PostgreSQL ignore the HNSW index on this query?**

- **A.** HNSW indexes only work when the table has fewer than ten thousand rows
- **B.** PostgreSQL requires PgBouncer before any pgvector index can be scanned
- **C.** Cosine indexes require converting the embedding column to JSONB first
- **D.** The query used the L2 distance operator instead of the cosine distance operator matching the index

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** HNSW indexes are specifically built for large vector tables and remain active well past ten thousand rows.
- **Option B (Incorrect):** PgBouncer pools client connections and has no bearing on whether the PostgreSQL planner chooses an index scan.
- **Option C (Incorrect):** pgvector indexes operate on native vector columns, so converting embeddings to JSONB breaks vector indexing completely.
- **Option D (Correct):** The angle-bracket dash operator computes L2 distance, so PostgreSQL skips a cosine operator-class index until the query uses the cosine operator.

---

## Question 7 (`D3.1.2`)

**Objective:** D3.1.2 — Implement event-driven workflows by using Azure Event Grid, including filters, custom events, and retries

Crestview Avionics publishes maintenance CloudEvents through Azure Event Grid. When a partner webhook stays down past the twenty-four-hour retry window, undelivered events must be saved for later replay.

**What should Crestview configure on the Event Grid event subscription?**

- **A.** Switch the topic from CloudEvents to an Azure Service Bus Basic queue
- **B.** Lower the Event Grid retry count to one attempt
- **C.** Configure Event Grid dead-lettering targeting an Azure Blob Storage container
- **D.** Enable peek-lock mode on the partner HTTP webhook

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Replacing the topic breaks Event Grid push subscriptions, and Basic queues are never a valid Event Grid dead-letter destination.
- **Option B (Incorrect):** Reducing retry attempts drops events faster during brief outages because fewer retries run, without saving expired deliveries anywhere.
- **Option C (Correct):** Event Grid writes expired deliveries to a configured Azure Blob Storage dead-letter container, so teams preserve and replay them safely later.
- **Option D (Incorrect):** Peek-lock is a pull-based Service Bus receive mode, which means it does not apply to Event Grid webhook pushes.

---

## Question 8 (`D4.2.1`)

**Objective:** D4.2.1 — Trace distributed systems by using OpenTelemetry SDKs

Thornhill Retail enabled azure-monitor-opentelemetry on its FastAPI pricing service, capturing HTTP calls automatically. Engineers now need exact timing for a local discount-rules helper tagged with store_tier.

**How should Thornhill instrument that internal Python helper in OpenTelemetry?**

- **A.** Print store_tier and timestamps to standard output inside the helper
- **B.** Wrap the helper in a custom OpenTelemetry trace span and set store_tier as a span attribute
- **C.** Lower telemetry sampling to five percent across the FastAPI app
- **D.** Add a second Application Insights resource group for the helper

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Plain standard output lines stay isolated in text logs, so they never attach child timings or attributes to the distributed trace.
- **Option B (Correct):** Creating a custom trace span records exact start and end timings inside the parent trace, which means KQL can filter directly by store_tier.
- **Option C (Incorrect):** Telemetry sampling only trims how many traces get ingested, so lowering it never measures an uninstrumented Python helper.
- **Option D (Incorrect):** Resource groups only organize Azure billing and lifecycle, which means creating another one adds zero spans to OpenTelemetry.

---

## Question 9 (`D1.2.1`)

**Objective:** D1.2.1 — Deploy applications to Azure Container Apps, including environment configuration and revision management

Briarwood Logistics hosts a public gateway and a private embedding scorer in the same Azure Container Apps environment. The scorer must accept HTTP calls from the gateway while blocking all public internet traffic.

**How should Briarwood configure ingress on the embedding scorer Container App?**

- **A.** Enable external ingress and hide the address in a ConfigMap
- **B.** Disable ingress completely so no HTTP traffic reaches the container
- **C.** Move the scorer to an Azure App Service public slot
- **D.** Enable ingress limited to the Container Apps environment as internal only

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** External ingress exposes a public endpoint on the internet, so hiding its hostname in a ConfigMap gives zero network protection.
- **Option B (Incorrect):** Disabling ingress stops all HTTP routing, which means even the sibling gateway in the same environment cannot reach the scorer.
- **Option C (Incorrect):** An App Service slot exposes a public hostname by default, so it violates the rule blocking public internet reachability.
- **Option D (Correct):** Internal ingress restricts HTTP routing to sibling apps inside the same Container Apps environment, so the gateway connects while public callers stay blocked.

---

## Question 10 (`D2.1.2`)

**Objective:** D2.1.2 — Optimize query performance and Request Units (RUs) consumption by using indexing policies and consistency levels

Cobalt Photonics queries Azure Cosmos DB for NoSQL defects sorted by severity descending and loggedAt ascending. Cosmos DB rejects the query because the required multi-field index is missing.

**What must Cobalt add to the container indexing policy?**

- **A.** A DiskANN vector index over both severity and loggedAt
- **B.** A composite index matching severity descending followed by loggedAt ascending
- **C.** Strong consistency on the Cosmos DB account
- **D.** A soft-delete flag with a short time to live

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** DiskANN accelerates approximate vector similarity searches on embeddings, so it cannot satisfy scalar multi-property sorting.
- **Option B (Correct):** Cosmos DB requires a composite index declaring both properties and their sort directions, which means adding it lets the multi-field sort run cleanly.
- **Option C (Incorrect):** Consistency levels control read freshness across replicas, so switching to Strong never fixes a missing multi-field sort index error.
- **Option D (Incorrect):** Soft-delete flags and time to live manage Change Feed removals, so they have nothing to do with query sorting.

---

## Question 11 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Ironbark Forestry needs a serverless Python workflow on Azure Functions that scores 120 satellite map sectors concurrently and writes one combined wildfire report only after every sector completes.

**Which Durable Functions pattern coordinates those parallel tasks cleanly?**

- **A.** Fan-out and fan-in using an orchestrator function scheduling parallel activity functions
- **B.** A single HTTP trigger sleeping inside a serial Python loop
- **C.** An Event Grid subscription pushing 120 duplicate webhooks to a storage table
- **D.** A Redis Pub/Sub channel broadcasting sector numbers without acknowledgments

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Durable Functions fan-out and fan-in lets an orchestrator launch all 120 activities in parallel, so aggregation runs right after every sector completes.
- **Option B (Incorrect):** Running 120 heavy sectors serially inside one HTTP trigger adds huge latency, which means the call risks hitting serverless timeouts.
- **Option C (Incorrect):** Event Grid delivers independent events with no built-in join barrier, so it cannot wait until all 120 jobs complete before summarizing.
- **Option D (Incorrect):** Redis Pub/Sub is fire-and-forget, which means it cannot track completion across 120 distributed worker executions.

---

## Question 12 (`D4.1.2`)

**Objective:** D4.1.2 — Store and retrieve app configuration information by using Azure App Configuration

Larkspur Diagnostics updates ten linked model thresholds in Azure App Configuration. Running Python services must reload all ten settings together cleanly rather than reading a half-updated mix.

**Which Azure App Configuration pattern guarantees an atomic configuration refresh?**

- **A.** Poll every individual key on a different timer interval
- **B.** Move all ten thresholds into ten separate Key Vault secrets
- **C.** Update the ten keys first, then change one watched sentinel key to trigger a full reload
- **D.** Restart every container manually after each key edit

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Polling each key on separate timers increases the chance that an app reads five new values alongside five old ones.
- **Option B (Incorrect):** Non-secret thresholds belong in App Configuration, and splitting them across Key Vault secrets still lacks atomic reload.
- **Option C (Correct):** Watching a single sentinel key lets the App Configuration client library refresh every setting together only after all edits are in place.
- **Option D (Incorrect):** Manual container restarts cause operational toil and interrupt traffic where dynamic sentinel refresh handles updates smoothly.

---

## Question 13 (`D1.1.2`)

**Objective:** D1.1.2 — Build and run images by using Azure Container Registry Tasks

Redstone Transit maintains a hardened Python base image in Azure Container Registry. Whenever security patches update that base image, twelve downstream transit microservices must rebuild automatically.

**Which Azure Container Registry Tasks capability automates those downstream rebuilds?**

- **A.** Running az acr build manually from a developer laptop after every patch
- **B.** An ACR Task configured with a base-image update trigger
- **C.** Setting an image lock on every downstream tag
- **D.** Deploying all twelve services as App Service sidecar containers

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Manual quick builds depend on human follow-through across twelve repositories, so urgent security patches can easily miss downstream services.
- **Option B (Correct):** ACR Tasks watch the base image in the registry, which means every dependent microservice rebuilds automatically whenever a patch lands.
- **Option C (Incorrect):** Image locks stop accidental overwrites or deletes, so they never trigger rebuilds when a base layer changes.
- **Option D (Incorrect):** Sidecar containers co-locate runtime processes on App Service, which means they do not automate container registry builds.

---

## Question 14 (`D2.2.2`)

**Objective:** D2.2.2 — Model schemas and implement indexing strategies, including designing tables and choosing appropriate data types

Silverleaf Insurance stores 1536-dimensional embeddings from text-embedding-3-small in Azure Database for PostgreSQL. The schema must enforce exact vector dimensions and join cleanly via foreign keys to a policies table.

**How should Silverleaf define the embedding column in the PostgreSQL table?**

- **A.** Store the numbers as a comma-separated plain text column
- **B.** Store the numbers inside an untyped JSONB document with no relational keys
- **C.** Define a native vector(1536) column alongside typed relational foreign-key columns
- **D.** Create 1536 separate numeric columns on the claims table

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Plain text columns cannot enforce vector length, so they block pgvector distance operators and vector indexes completely.
- **Option B (Incorrect):** JSONB fits flexible metadata attributes, yet pgvector similarity operators require a native vector column, so JSONB cannot be indexed by HNSW.
- **Option C (Correct):** A typed vector(1536) column enforces exact dimensions for pgvector indexing, while relational foreign keys keep strict links to the policies table.
- **Option D (Incorrect):** Splitting one embedding across 1536 scalar columns breaks pgvector indexing, which means every similarity query becomes unmanageable.

---

## Question 15 (`D3.2.2`)

**Objective:** D3.2.2 — Configure and deploy function apps

Crestview Avionics runs heavy Python flight-telemetry analysis on Azure Functions that requires pre-warmed dedicated virtual machines, unlimited run duration, and virtual network integration with predictable capacity.

**Which Azure Functions hosting plan meets all three requirements?**

- **A.** Azure Functions Premium plan
- **B.** Legacy Consumption plan
- **C.** Azure Container Registry Basic tier
- **D.** Azure Managed Redis Balanced tier

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** The Azure Functions Premium plan provides pre-warmed dedicated instances, virtual network integration, and unbounded runtime, so all three requirements are met.
- **Option B (Incorrect):** The legacy Consumption plan enforces timeouts and lacks virtual network integration, which means heavy private workloads fail on it.
- **Option C (Incorrect):** Azure Container Registry stores container images rather than running code, so it cannot host live Azure Functions.
- **Option D (Incorrect):** Azure Managed Redis is an in-memory data store, which means it cannot execute serverless Python functions.

---

## Question 16 (`D4.2.2`)

**Objective:** D4.2.2 — Write KQL queries to analyze logs and metrics

Thornhill Retail's checkout service began returning HTTP 500 errors after a morning release. Engineers want an Application Insights KQL query counting failed requests over the last hour by endpoint and status code.

**Which Kusto Query Language query returns that exact breakdown?**

- **A.** traces | where severityLevel == 1 | summarize avg(itemCount) by cloud_RoleName
- **B.** dependencies | where timestamp > ago(7d) | summarize min(duration) by target
- **C.** requests | where success == true | summarize percentile(duration, 50) by name
- **D.** requests | where timestamp > ago(1h) and success == false | summarize count() by name, resultCode

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** The traces table stores application log lines rather than HTTP outcomes, so filtering severity level 1 misses failed requests.
- **Option B (Incorrect):** The dependencies table tracks outbound calls over seven days, which means it never counts incoming HTTP 500 errors.
- **Option C (Incorrect):** Filtering for success equals true keeps only healthy calls, so every HTTP 500 error disappears from the output.
- **Option D (Correct):** Filtering requests to the last hour with success set to false isolates failures, and grouping by name and resultCode pinpoints each broken endpoint.

---

## Question 17 (`D1.2.4`)

**Objective:** D1.2.4 — Monitor and troubleshoot solutions on AKS and Container Apps by inspecting logs, events, and end-to-end connectivity

Briarwood Logistics pushes a new warehouse-routing container to Azure Kubernetes Service. Running kubectl get pods shows the image pulled cleanly, yet the pod cycles in CrashLoopBackOff with five restarts.

**Which diagnostic command reveals the Python traceback from the container run that just exited?**

- **A.** Run kubectl get endpoints to check Service routing rules
- **B.** Run az acr task list to inspect cloud build history
- **C.** Run kubectl logs --previous on the failing pod
- **D.** Run kubectl delete pvc to reset persistent storage

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Service endpoints show network routing for ready pods, so they never reveal a container runtime traceback.
- **Option B (Incorrect):** ACR Task history only shows how the image was built, whereas this image already pulled cleanly and crashed at runtime.
- **Option C (Correct):** Running kubectl logs with the previous flag reads the last terminated container instance, which means you see the exact Python traceback immediately.
- **Option D (Incorrect):** Deleting a PersistentVolumeClaim wipes durable data without explaining why the Python container exited.

---

## Question 18 (`D2.3.1`)

**Objective:** D2.3.1 — Implement Azure Managed Redis data operations, including caching, expiration, and invalidation

Cobalt Photonics deploys a Python vision-cache client talking to Azure Managed Redis. Corporate security disables shared Redis access keys completely across every environment.

**How should the Python service authenticate to Azure Managed Redis?**

- **A.** Use Microsoft Entra ID with Managed Identity, a Redis access policy assignment, and redis-entraid
- **B.** Connect without authentication over an unencrypted network port
- **C.** Embed the primary Redis access key inside a Kubernetes ConfigMap
- **D.** Reuse an Azure Container Registry AcrPull token for Redis commands

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Azure Managed Redis supports passwordless Microsoft Entra ID tokens via Managed Identity, access policies, and redis-entraid, so no shared keys exist.
- **Option B (Incorrect):** Azure Managed Redis enforces TLS and identity checks, which means unauthenticated network connections are rejected outright.
- **Option C (Incorrect):** Shared access keys are disabled by policy, and ConfigMaps store plain text, so embedding a key fails both security and runtime login.
- **Option D (Incorrect):** AcrPull tokens only authorize container registry downloads, which means Azure Managed Redis rejects them.

---

## Question 19 (`D3.1.1`)

**Objective:** D3.1.1 — Queue and process back-end operations by using Azure Service Bus, including dead-letter queue handling, messages, topics, and subscriptions

Ironbark Forestry processes sequential timber-sensor updates on an Azure Service Bus queue with ten parallel workers. Every update for the same forestBlockId must be processed strictly in arrival order.

**Which Azure Service Bus feature guarantees per-block ordered delivery across concurrent workers?**

- **A.** Increase the queue maximum delivery count to fifty
- **B.** Enable message sessions on the queue and set session_id to forestBlockId
- **C.** Switch workers from peek-lock mode to receive-and-delete mode
- **D.** Replace the Service Bus queue with Azure Event Grid webhooks

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Maximum delivery count only controls retries before dead-lettering, so raising it never enforces ordered message delivery.
- **Option B (Correct):** Message sessions lock all messages sharing a session_id to one worker at a time, which means every forest block processes strictly in order.
- **Option C (Incorrect):** Receive-and-delete removes messages before completion, so worker crashes drop updates without preserving arrival order.
- **Option D (Incorrect):** Event Grid delivers push notifications without per-key worker locks, which means parallel handlers can still process updates out of order.

---

## Question 20 (`D4.1.1`)

**Objective:** D4.1.1 — Secure secrets by using Azure Key Vault, including rotation and retrieval

Larkspur Diagnostics provisions a new Azure Key Vault shared by three microservices. Each service must read only its own named secret under unified Azure audit and governance rules.

**Which Azure Key Vault permission model supports individual secret scoping and unified governance?**

- **A.** Legacy vault access policies scoped across the whole vault
- **B.** Storing each service secret in an App Configuration label instead
- **C.** Disabling authentication inside a shared resource group
- **D.** Azure role-based access control assigned at the individual secret scope

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Legacy vault access policies apply across the entire vault, so they cannot restrict a service to one single secret.
- **Option B (Incorrect):** App Configuration stores non-secret settings without Key Vault hardware protection, so moving secrets there breaks security.
- **Option C (Incorrect):** Azure Key Vault enforces identity checks on every call, which means anonymous data-plane access inside a resource group is impossible.
- **Option D (Correct):** Azure RBAC supports fine-grained role assignments down to an individual secret, so each service reads only its own secret under unified auditing.

---

## Question 21 (`D1.2.2`)

**Objective:** D1.2.2 — Implement event-driven scaling by using Kubernetes Event-driven Autoscaling (KEDA) in Container Apps

Redstone Transit runs a synchronous route-scoring web service on Azure Container Apps. Traffic spikes to 400 concurrent requests during rush hour, drops to zero overnight, and each replica handles twenty concurrent requests smoothly.

**Which scaling setup keeps latency steady during rush hour and cuts overnight compute to zero?**

- **A.** A KEDA HTTP concurrency scale rule set to twenty concurrent requests with minimum replicas at zero
- **B.** A fixed minimum of twenty replicas running twenty-four hours a day
- **C.** Moving the web service to an App Service Basic tier with manual scaling
- **D.** Disabling ingress whenever concurrency passes twenty requests

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** An HTTP concurrency scale rule adds replicas once requests cross twenty per container, and setting minimum replicas to zero cuts overnight compute.
- **Option B (Incorrect):** Pinning twenty replicas around the clock wastes budget during quiet nights, so it fails the zero-overnight requirement.
- **Option C (Incorrect):** App Service Basic plans cannot scale to zero overnight, which means they keep billing when commuter traffic disappears.
- **Option D (Incorrect):** Disabling ingress blocks live commuter traffic altogether instead of scaling replicas to handle the burst.

---

## Question 22 (`D2.1.4`)

**Objective:** D2.1.4 — Implement a change feed processor to detect and handle new or updated items

Silverleaf Insurance runs a Python Change Feed worker on Azure Cosmos DB for NoSQL to refresh claim embeddings. After the container restarted, the worker reprocessed every document from day one and duplicated alerts.

**What did the worker fail to persist between Change Feed polls?**

- **A.** The container's DiskANN vector index definition
- **B.** The account's Session consistency token
- **C.** The Change Feed continuation token returned after each batch
- **D.** The document's soft-delete time to live property

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Vector index definitions govern similarity queries on the container, so they never track a worker's Change Feed read offset.
- **Option B (Incorrect):** Session consistency tokens preserve read-your-own-writes for one client, which means they do not bookmark Change Feed batches.
- **Option C (Correct):** Persisting the continuation token bookmarks your exact Change Feed position, so a restarted worker resumes cleanly without replaying old documents.
- **Option D (Incorrect):** Soft-delete time to live controls automatic item expiry, so it never records where a Change Feed poll stopped.

---

## Question 23 (`D3.1.2`)

**Objective:** D3.1.2 — Implement event-driven workflows by using Azure Event Grid, including filters, custom events, and retries

Crestview Avionics sends flight-status alerts from Azure Event Grid to partner Linux services that expect an open, vendor-neutral JSON envelope carrying source, type, subject, and data fields.

**Which event schema should Crestview select when creating the Event Grid custom topic?**

- **A.** Legacy proprietary Event Grid schema
- **B.** Raw comma-separated text rows
- **C.** Kubernetes YAML manifest format
- **D.** CloudEvents 1.0 schema

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** The legacy Event Grid schema uses Azure-specific field names, so external partners expecting the open envelope must write custom parsers.
- **Option B (Incorrect):** Event Grid delivers structured JSON event envelopes, which means raw comma-separated rows are not a supported topic schema.
- **Option C (Incorrect):** Kubernetes manifests declare cluster workloads, so YAML manifests are never used as an Event Grid event schema.
- **Option D (Correct):** CloudEvents 1.0 is the open cross-platform envelope supported natively by Event Grid, which means partner webhooks receive standard source, type, subject, and data fields.

---

## Question 24 (`D4.2.1`)

**Objective:** D4.2.1 — Trace distributed systems by using OpenTelemetry SDKs

Thornhill Retail wants a 24-hour Application Insights chart tracking the live number of pending order jobs per minute without storing millions of individual request span records.

**Which OpenTelemetry telemetry signal fits aggregated numeric time-series health best?**

- **A.** OpenTelemetry metrics
- **B.** OpenTelemetry distributed traces only
- **C.** Unstructured plain text standard output logs
- **D.** Kubernetes Pod startup probe events

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** OpenTelemetry metrics aggregate numeric measurements across time intervals cheaply, so a 24-hour queue chart avoids storing millions of span records.
- **Option B (Incorrect):** Distributed traces capture detailed per-request hop timelines, which means emitting full traces just for one counter inflates ingestion cost.
- **Option C (Incorrect):** Unstructured standard output logs require heavy text parsing because they lack lightweight numeric aggregation.
- **Option D (Incorrect):** Startup probe events only fire during container boot, so they cannot track application queue depth across twenty-four hours.

---

## Question 25 (`D1.1.1`)

**Objective:** D1.1.1 — Build, store, version, and manage container images by using Azure Container Registry

Briarwood Logistics deploys a container referenced only by a mutable v2 tag. After a teammate pushed a hotfix over v2, newly scaled replicas pulled different code than older running replicas.

**How can Briarwood guarantee every replica runs the exact same bit-for-bit image build?**

- **A.** Switch the registry from Standard tier to Basic tier
- **B.** Pin the deployment manifest to the immutable image digest or a locked semantic tag
- **C.** Increase container memory limits in the deployment manifest
- **D.** Disable image caching on every cluster node

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Registry tiers govern storage, throughput, and geo-replication, so downgrading to Basic never stops a mutable tag from drifting.
- **Option B (Correct):** Pinning an immutable image digest or locking a semantic tag guarantees identical layers, so every autoscaled replica runs the exact same build.
- **Option C (Incorrect):** Memory limits govern runtime container resources, which means they never control which image layers the cluster pulls.
- **Option D (Incorrect):** Disabling node caching forces fresh pulls from the registry, so it actually spreads an overwritten mutable tag faster.

---

## Question 26 (`D2.2.3`)

**Objective:** D2.2.3 — Implement indexing strategies, including optimizing query latency and reducing pgvector compute overhead

Cobalt Photonics searches two million wafer-defect embeddings with a pgvector HNSW index in Azure Database for PostgreSQL. Latency is 4 milliseconds, yet engineers notice relevant matches occasionally drop out of the top ten.

**Which query-time setting improves vector search recall without rebuilding the HNSW index?**

- **A.** Lower shared buffers so PostgreSQL reads more pages from disk
- **B.** Switch the query from cosine distance to exact text matching
- **C.** Drop the HNSW index and convert the column to JSONB
- **D.** Increase hnsw.ef_search for the query session or transaction

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Shrinking shared buffers forces slow disk reads, which hurts query latency without improving approximate graph recall.
- **Option B (Incorrect):** Exact text matching compares raw characters, so it cannot rank geometric similarity between wafer-defect embeddings.
- **Option C (Incorrect):** Dropping the HNSW index forces full sequential scans, and converting vectors to JSONB breaks pgvector operators completely.
- **Option D (Correct):** Raising hnsw.ef_search expands the candidate pool searched during HNSW traversal, which means recall climbs immediately without rebuilding the index.

---

## Question 27 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Ironbark Forestry wants a serverless Python Azure Function to fire automatically whenever a new sensor report is inserted or updated in Azure Cosmos DB for NoSQL, without writing custom polling loops.

**Which Azure Functions trigger binds directly to the Cosmos DB Change Feed?**

- **A.** An HTTP trigger running a scheduled while loop
- **B.** A Service Bus topic trigger listening on a storage table
- **C.** A Cosmos DB trigger configured with a lease container
- **D.** A Redis Pub/Sub trigger pointing at the Cosmos DB endpoint

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** An HTTP trigger needs an incoming web call, and polling in a loop wastes executions while risking function timeouts.
- **Option B (Incorrect):** Service Bus triggers react to Service Bus messages, so they cannot listen to Cosmos DB document mutations.
- **Option C (Correct):** The Cosmos DB trigger listens to the Change Feed natively and checkpoints progress in a lease container, so no custom polling loop is needed.
- **Option D (Incorrect):** Redis Pub/Sub is an ephemeral Redis broadcast feature, which means it cannot trigger on Cosmos DB inserts or updates.

---

## Question 28 (`D4.1.2`)

**Objective:** D4.1.2 — Store and retrieve app configuration information by using Azure App Configuration

Larkspur Diagnostics linked an Azure Key Vault reference inside Azure App Configuration and granted the app's Managed Identity App Configuration Data Reader. Plain settings load fine, yet the secret fails with HTTP 403.

**Which missing permission resolves the HTTP 403 error?**

- **A.** Grant the app's Managed Identity Key Vault Secrets User on the target Azure Key Vault
- **B.** Upgrade the app's role to App Configuration Data Owner
- **C.** Copy the raw secret text directly into an App Configuration key
- **D.** Add a prod configuration label to the Key Vault reference

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** App Configuration only returns the Key Vault pointer, so the app's own Managed Identity needs Key Vault Secrets User to fetch the secret value.
- **Option B (Incorrect):** App Configuration Data Owner grants write rights in App Configuration and still provides zero permission inside Key Vault.
- **Option C (Incorrect):** Copying raw secrets into App Configuration violates secret isolation and removes Key Vault auditing and rotation.
- **Option D (Incorrect):** Configuration labels separate environments like dev and prod, yet they never grant Key Vault read authorization.

---

## Question 29 (`D1.1.3`)

**Objective:** D1.1.3 — Deploy containers to Azure App Service, including configuring App Service to supply environment variables and secrets

A security audit of Redstone Transit's private Azure Container Registry finds a local .env file holding database passwords baked inside the App Service container image layers.

**How should Redstone fix the leak and supply credentials safely on Azure App Service?**

- **A.** Keep the .env file in the image because the Azure Container Registry is private
- **B.** Base64-encode the .env file before running the next cloud build
- **C.** Exclude .env via .dockerignore, rotate the leaked passwords, and inject them via App Service settings referencing Key Vault
- **D.** Rename the .env file to config.txt inside the Dockerfile

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Anyone with AcrPull access can inspect container layers, so leaving a secret file inside a private registry image still fails audits.
- **Option B (Incorrect):** Base64 encoding is instantly reversible, which means it offers zero encryption inside container layers.
- **Option C (Correct):** Excluding .env via .dockerignore stops future leaks, rotating invalidates exposed passwords, and Key Vault references inject secrets cleanly at runtime.
- **Option D (Incorrect):** Renaming a credential file leaves the raw passwords inside the image layer, so the security leak remains intact.

---

## Question 30 (`D2.1.1`)

**Objective:** D2.1.1 — Connect to Azure Cosmos DB for NoSQL by using the SDK and run queries

Silverleaf Insurance assigns its automation identity the Cosmos DB Built-in Data Contributor RBAC role and runs Python client code to create a brand-new database and container. The call fails with a forbidden error.

**Why did the creation call fail, and how should Silverleaf provision the database and container?**

- **A.** Data Contributor only works when Strong consistency is enabled on the account
- **B.** Cosmos DB data-plane RBAC authorizes item operations only, so create databases and containers via control-plane permissions or Azure CLI first
- **C.** Python client code cannot read or write Cosmos DB without an account master key
- **D.** Serverless Cosmos DB accounts forbid creating more than one container

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Consistency levels govern read freshness and never change RBAC permissions for creating databases or containers.
- **Option B (Correct):** Cosmos DB data-plane roles authorize item reads and writes, whereas creating databases and containers is a control-plane operation handled via Azure CLI or management roles.
- **Option C (Incorrect):** The Cosmos DB Python client supports passwordless DefaultAzureCredential cleanly for data operations once containers exist.
- **Option D (Incorrect):** Serverless accounts support multiple containers cleanly when created through control-plane management commands.

---

## Question 31 (`D3.2.2`)

**Objective:** D3.2.2 — Configure and deploy function apps

Crestview Avionics engineers want to run and debug a Python v2 Azure Function triggered by a queue locally on their laptops without connecting to a cloud storage account or incurring cloud charges.

**Which local tool pair supports running Azure Functions offline?**

- **A.** kubectl paired with an AKS PersistentVolumeClaim
- **B.** psql paired with built-in PgBouncer
- **C.** Azure CLI az acr build paired with Key Vault
- **D.** Azure Functions Core Tools paired with the Azurite local storage emulator

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** kubectl and PersistentVolumeClaims manage remote Kubernetes clusters, so they cannot run local serverless function triggers offline.
- **Option B (Incorrect):** psql and PgBouncer work with PostgreSQL servers, which means they do not emulate Azure Functions triggers or storage queues.
- **Option C (Incorrect):** az acr build builds container images remotely in Azure, so it neither runs offline nor hosts local Azure Functions.
- **Option D (Correct):** Azure Functions Core Tools runs the Python v2 runtime locally, and Azurite emulates storage queues offline, so developers debug with zero cloud charges.

---

## Question 32 (`D4.2.2`)

**Objective:** D4.2.2 — Write KQL queries to analyze logs and metrics

Thornhill Retail's web service slowed down, and engineers suspect an outbound call to PostgreSQL, Redis, or an external model endpoint. They need median and p95 durations per downstream service over six hours.

**Which Application Insights KQL query surfaces the slowest external dependency?**

- **A.** requests | where timestamp > ago(6h) | summarize count() by client_City
- **B.** exceptions | where timestamp > ago(6h) | summarize count() by type
- **C.** dependencies | where timestamp > ago(6h) | summarize p50=percentile(duration, 50), p95=percentile(duration, 95) by target, type
- **D.** customMetrics | where timestamp > ago(6h) | summarize max(value) by name

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** The requests table records incoming HTTP calls by city, so it cannot separate outbound PostgreSQL, Redis, or HTTP latencies.
- **Option B (Incorrect):** The exceptions table counts thrown errors, which means slow successful calls to external dependencies never appear there.
- **Option C (Correct):** Querying dependencies with fiftieth and ninety-fifth duration percentiles by target and type pinpoints the exact slow downstream service immediately.
- **Option D (Incorrect):** Custom metrics hold application-defined counters, so they lack automatic outbound dependency duration tracking.

---

## Question 33 (`D1.2.3`)

**Objective:** D1.2.3 — Deploy and manage applications to Azure Kubernetes Service (AKS) by using manifest files

Briarwood Logistics runs a warehouse-vision Deployment on Azure Kubernetes Service and changes non-sensitive threshold values weekly across dev and prod without wanting to rebuild container images.

**Which Kubernetes object externalizes those plain settings cleanly in YAML manifests?**

- **A.** A Kubernetes ConfigMap mounted as files or injected as environment variables
- **B.** A Kubernetes Service exposing a cluster load balancer
- **C.** A PersistentVolumeClaim attached to each node disk
- **D.** An ACR image lock applied to the latest tag

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** ConfigMaps keep non-sensitive settings separate from container images, so teams adjust weekly thresholds per environment without rebuilding images.
- **Option B (Incorrect):** A Kubernetes Service routes network traffic to matching pods, which means it never supplies application threshold files.
- **Option C (Incorrect):** PersistentVolumeClaims bind durable Azure disks for stateful storage, so they are overkill for lightweight text configuration.
- **Option D (Incorrect):** ACR image locks prevent tag overwrites in the registry and never inject runtime configuration into AKS pods.

---

## Question 34 (`D2.2.6`)

**Objective:** D2.2.6 — Implement connection optimization to improve throughput and minimize latency

Cobalt Photonics runs 400 bursty Python serverless workers against Azure Database for PostgreSQL through built-in PgBouncer. Workers hold connections idle between short queries, exhausting server connection slots.

**Which PgBouncer pooling mode frees each backend connection right after a transaction finishes?**

- **A.** Session pooling mode keeping each client bound until disconnect
- **B.** Direct unpooled TLS connections bypassing PgBouncer
- **C.** Transaction pooling mode returning the server connection after every commit or rollback
- **D.** Burstable tier pooling with shared buffers disabled

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Session pooling ties a backend connection to one client until disconnect, so idle workers still exhaust server connection slots.
- **Option B (Incorrect):** Bypassing PgBouncer forces every worker to open a dedicated PostgreSQL process, which makes connection exhaustion even worse.
- **Option C (Correct):** Transaction pooling returns each server connection right after a transaction commits or rolls back, so 400 bursty workers share far fewer backends.
- **Option D (Incorrect):** Built-in PgBouncer is unsupported on the Burstable tier, and disabling shared buffers starves PostgreSQL memory.

---

## Question 35 (`D3.1.1`)

**Objective:** D3.1.1 — Queue and process back-end operations by using Azure Service Bus, including dead-letter queue handling, messages, topics, and subscriptions

Ironbark Forestry's wildfire worker reads Azure Service Bus queue messages in peek-lock mode. Each job takes three minutes, while the queue lock expires after sixty seconds, causing a second worker to duplicate work.

**How should Ironbark prevent duplicate processing during three-minute jobs?**

- **A.** Switch the worker to receive-and-delete mode so locks never expire
- **B.** Lower the queue maximum delivery count to one
- **C.** Move the queue to Azure Event Grid with a sixty-second retry
- **D.** Renew the message lock periodically during work or raise the queue lock duration up to five minutes

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Receive-and-delete removes messages on pickup, so a mid-job worker crash drops wildfire payloads permanently.
- **Option B (Incorrect):** Lowering maximum delivery count sends timed-out messages to the dead-letter queue sooner, so it never helps three-minute jobs finish.
- **Option C (Incorrect):** Event Grid is a push event router, which means it lacks durable pull-based worker locks for long-running jobs.
- **Option D (Correct):** Renewing the lock with the Python client or raising lock duration up to five minutes keeps the message hidden, so duplicate workers stay out.

---

## Question 36 (`D4.1.1`)

**Objective:** D4.1.1 — Secure secrets by using Azure Key Vault, including rotation and retrieval

Larkspur Diagnostics wants an automated Azure Function to run thirty days before a lab-partner service secret expires in Azure Key Vault so secret rotation completes without manual calendar reminders.

**Which Azure integration notifies the Azure Function automatically before secret expiry?**

- **A.** A Cosmos DB Change Feed trigger polling Key Vault every minute
- **B.** An Azure Event Grid subscription listening for Key Vault SecretNearExpiry events
- **C.** A Kubernetes liveness probe checking the Key Vault endpoint
- **D.** An App Configuration feature flag toggled thirty days in advance

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** The Cosmos DB Change Feed emits container document changes only, so it never monitors Key Vault secret lifecycles.
- **Option B (Correct):** Key Vault publishes SecretNearExpiry events natively to Event Grid, which means an Azure Function triggers automatically thirty days before expiry.
- **Option C (Incorrect):** Liveness probes restart unhealthy containers and never track Key Vault secret expiration timestamps.
- **Option D (Incorrect):** Feature flags toggle runtime code paths, so they still depend on manual changes rather than automatic expiry alerts.

---

## Question 37 (`D1.2.1`)

**Objective:** D1.2.1 — Deploy applications to Azure Container Apps, including environment configuration and revision management

Redstone Transit wants to deploy a containerized fare-prediction service that scales to zero overnight, splits live traffic across canary revisions, and avoids managing Kubernetes cluster nodes or upgrades.

**Which Azure container hosting service matches all three requirements?**

- **A.** Azure Kubernetes Service with manual node upgrades
- **B.** Azure App Service Basic Linux plan
- **C.** Azure Container Apps
- **D.** Azure Container Registry Tasks

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** AKS gives full Kubernetes cluster control, yet it requires managing node pools and cluster upgrades that Redstone wants to avoid.
- **Option B (Incorrect):** App Service Basic plans cannot scale to zero overnight and lack Container Apps revision traffic splitting, so two requirements fail.
- **Option C (Correct):** Azure Container Apps combines scale-to-zero, built-in canary revision splitting, and zero node management, so it fits all three goals.
- **Option D (Incorrect):** ACR Tasks build and test container images in the cloud, which means they do not serve live production web services.

---

## Question 38 (`D2.1.2`)

**Objective:** D2.1.2 — Optimize query performance and Request Units (RUs) consumption by using indexing policies and consistency levels

Silverleaf Insurance replicates its Azure Cosmos DB for NoSQL claims catalog across regions. Regional dashboards can accept reads lagging writes by at most five seconds or one hundred updates while keeping updates strictly ordered.

**Which Cosmos DB consistency level enforces that bounded lag window without Strong consistency's global write penalty?**

- **A.** Bounded Staleness consistency
- **B.** Eventual consistency
- **C.** Strong consistency
- **D.** Consistent Prefix consistency

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Bounded Staleness keeps reads ordered within a fixed time or update lag window, so Silverleaf avoids Strong consistency's global write penalty.
- **Option B (Incorrect):** Eventual consistency gives no ordering guarantee and sets no maximum lag bound, so stale out-of-order reads can occur.
- **Option C (Incorrect):** Strong consistency enforces zero lag, which adds cross-region write latency and roughly doubles read Request Units.
- **Option D (Incorrect):** Consistent Prefix preserves write order, yet it sets no five-second or hundred-update lag ceiling.

---

## Question 39 (`D3.1.2`)

**Objective:** D3.1.2 — Implement event-driven workflows by using Azure Event Grid, including filters, custom events, and retries

Crestview Avionics publishes turbine-inspection CloudEvents to Azure Event Grid. An alert handler must receive events only when the nested numeric field data.vibrationScore exceeds 0.85.

**Which Event Grid event subscription feature evaluates numeric thresholds inside event data?**

- **A.** Subject begins-with and ends-with string filters alone
- **B.** Advanced filters using numeric comparison operators on payload fields
- **C.** Increasing the Event Grid exponential retry window to twenty-four hours
- **D.** Switching the topic from CloudEvents to Service Bus queues

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Subject prefix and suffix filters only check text on the subject string, so they cannot evaluate numeric payload fields.
- **Option B (Correct):** Event Grid advanced filters run numeric greater-than checks on nested payload fields, which means only events above 0.85 reach the handler.
- **Option C (Incorrect):** Retry windows govern failed delivery backoff, so lengthening them never filters events by vibration score.
- **Option D (Incorrect):** Switching to a Service Bus queue drops Event Grid push delivery and still lacks native JSON payload filters.

---

## Question 40 (`D4.2.1`)

**Objective:** D4.2.1 — Trace distributed systems by using OpenTelemetry SDKs

Thornhill Retail wants its Python FastAPI microservice to send vendor-neutral OpenTelemetry traces, metrics, and logs straight into Application Insights with minimal setup and automatic HTTP instrumentation.

**Which official Python package and configuration should Thornhill use?**

- **A.** Print JSON lines to stdout and parse them with psql
- **B.** Configure an Azure Container Registry Task to upload log files hourly
- **C.** Embed a Cosmos DB Change Feed worker inside FastAPI middleware
- **D.** Install azure-monitor-opentelemetry and pass the Application Insights connection string

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** psql queries PostgreSQL databases, so it neither ingests stdout logs nor emits distributed OpenTelemetry traces.
- **Option B (Incorrect):** ACR Tasks build container images in the registry, which means they never stream live telemetry to Application Insights.
- **Option C (Incorrect):** Cosmos DB Change Feed monitors document changes rather than instrumenting FastAPI requests and metrics.
- **Option D (Correct):** Installing azure-monitor-opentelemetry with the Application Insights connection string enables automatic instrumentation, so traces, metrics, and logs flow cleanly.

---

## Question 41 (`D1.1.2`)

**Objective:** D1.1.2 — Build and run images by using Azure Container Registry Tasks

A Briarwood Logistics developer edits a Dockerfile on a laptop with no local container engine installed and wants to run a quick one-off cloud image build with live logs streamed to the terminal.

**Which Azure CLI command executes that immediate cloud build in Azure Container Registry?**

- **A.** az acr build
- **B.** kubectl apply -f Dockerfile
- **C.** func start --build
- **D.** az webapp restart

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** az acr build uploads your local context to Azure Container Registry and streams logs live, so you build cloud images with no local engine.
- **Option B (Incorrect):** kubectl apply deploys Kubernetes YAML manifests, which means it cannot parse or build a Dockerfile.
- **Option C (Incorrect):** func start executes Azure Functions locally via Core Tools rather than building container images in ACR.
- **Option D (Incorrect):** az webapp restart simply reboots an existing App Service app, so no new image is built or pushed.

---

## Question 42 (`D2.2.1`)

**Objective:** D2.2.1 — Connect and query Azure Database for PostgreSQL by using SDKs

Cobalt Photonics queries Azure Database for PostgreSQL from Python using psycopg. A developer builds SQL filters by string-concatenating user-supplied lot names directly into the query string.

**How should Cobalt fix the SQL injection vulnerability and keep query execution clean?**

- **A.** Base64-encode the user input before concatenating it into the SQL string
- **B.** Pass user values through parameterized query placeholders in psycopg over TLS
- **C.** Disable TLS encryption so PostgreSQL parses strings faster
- **D.** Move the query into a Kubernetes ConfigMap

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Base64 encoding alters the lot name so lookups miss, and string concatenation still fails to separate SQL syntax from input.
- **Option B (Correct):** Parameterized placeholders in psycopg keep user values separate from SQL syntax over TLS, which means SQL injection is blocked cleanly.
- **Option C (Incorrect):** Disabling TLS strips transport encryption and does nothing to stop SQL injection.
- **Option D (Incorrect):** ConfigMaps store static cluster configuration, so they cannot sanitize dynamic runtime user queries.

---

## Question 43 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Ironbark Forestry streams live wildfire alerts to browser maps via Azure Web PubSub. Security forbids placing the Web PubSub access key inside client-side browser code.

**How should browser clients obtain a secure WebSocket connection address?**

- **A.** Store the Web PubSub connection string inside a public browser script
- **B.** Have browsers connect directly to an Azure Service Bus queue over HTTP
- **C.** Grant anonymous users Key Vault Secrets Officer permissions
- **D.** Expose an authenticated Azure Function negotiate endpoint returning a short-lived client access link

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Placing a connection string in frontend code exposes full hub keys, so anyone inspecting the browser can abuse the service.
- **Option B (Incorrect):** Service Bus queues decouple backend workers and never manage persistent browser WebSocket streams.
- **Option C (Incorrect):** Granting anonymous users Key Vault Secrets Officer gives public visitors administrative secret write access, which breaks security.
- **Option D (Correct):** An authenticated negotiate endpoint issues a short-lived, scoped client access link, so browsers connect securely while keys stay on the backend.

---

## Question 44 (`D2.2.4`)

**Objective:** D2.2.4 — Configure compute, memory, and storage resources to support vector workloads

Larkspur Diagnostics bulk-loads five million genomic embeddings into Azure Database for PostgreSQL and builds a large HNSW index. Index creation stalls on maxed-out disk writes while processor usage stays under forty percent.

**Which resource configuration unblocks the slow bulk load and HNSW index build?**

- **A.** Scale provisioned storage throughput and increase maintenance work memory for the index build
- **B.** Switch the Cosmos DB account from Session to Eventual consistency
- **C.** Lower shared buffers so PostgreSQL writes to disk more frequently
- **D.** Replace PostgreSQL with Redis Pub/Sub broadcast channels

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Raising provisioned storage throughput clears the disk-write ceiling, and larger maintenance work memory lets PostgreSQL build the HNSW graph cleanly.
- **Option B (Incorrect):** Cosmos DB consistency settings apply only to Cosmos DB, so they have zero effect on PostgreSQL Flexible Server.
- **Option C (Incorrect):** Lowering shared buffers forces even heavier disk paging, which makes index builds even slower.
- **Option D (Incorrect):** Redis Pub/Sub broadcasts ephemeral messages without persisting or indexing five million relational rows.

---

## Question 45 (`D1.2.4`)

**Objective:** D1.2.4 — Monitor and troubleshoot solutions on AKS and Container Apps by inspecting logs, events, and end-to-end connectivity

Redstone Transit's routing worker on Azure Container Apps occasionally deadlocks inside a native library. The container process never exits, so requests keep timing out until an engineer restarts it manually.

**Which health probe automatically detects and restarts a deadlocked container?**

- **A.** A startup probe running only once at container boot
- **B.** A liveness probe checking an HTTP health endpoint so Container Apps restarts unresponsive replicas
- **C.** A readiness probe alone, which terminates and recreates containers on failure
- **D.** An image lock enabled inside Azure Container Registry

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** A startup probe stops once initial boot succeeds, so it never detects a deadlock hours later.
- **Option B (Correct):** A liveness probe tests container health periodically, which means Container Apps restarts a deadlocked replica automatically after consecutive failures.
- **Option C (Incorrect):** A readiness probe only removes the replica from incoming traffic, so the frozen process never restarts on its own.
- **Option D (Incorrect):** ACR image locks protect registry tags against overwrite and never monitor running container health.

---

## Question 46 (`D2.1.3`)

**Objective:** D2.1.3 — Store and retrieve embeddings and execute vector similarity search for semantic retrieval

Silverleaf Insurance maintains a small reference container of 700 statutory clause embeddings in Azure Cosmos DB for NoSQL and requires exact 100-percent nearest-neighbor recall on every query.

**Which Cosmos DB vector index type fits exact search on a small embedding collection?**

- **A.** A DiskANN approximate graph index built for multi-million vector collections
- **B.** A composite index on the document identifier
- **C.** The flat vector index designed for exact vector similarity search on small sets
- **D.** A wildcard range index with vector search disabled

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** DiskANN trades slight approximation for speed across millions of vectors, so a 700-item set needing exact recall fits flat better.
- **Option B (Incorrect):** Composite indexes sort scalar fields, which means they cannot evaluate VectorDistance similarity queries.
- **Option C (Correct):** The flat vector index computes exact distances across small collections in Cosmos DB, so every query returns 100-percent recall.
- **Option D (Incorrect):** Range indexes cannot compute cosine distance, and disabling vector search blocks VectorDistance queries completely.

---

## Question 47 (`D3.2.2`)

**Objective:** D3.2.2 — Configure and deploy function apps

Crestview Avionics validates new Python Azure Functions builds in a staging deployment slot before swapping to production. After a swap, production briefly connected to the staging Cosmos DB endpoint.

**How should Crestview keep environment-specific endpoints pinned to each deployment slot?**

- **A.** Hardcode the production Cosmos DB address inside function_app.py
- **B.** Delete the staging slot before deploying each release
- **C.** Move the staging endpoint into a Kubernetes ConfigMap
- **D.** Mark the Cosmos DB endpoint application setting as a deployment slot setting

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Hardcoding endpoints inside function_app.py blocks staging tests against staging data and forces code edits per environment.
- **Option B (Incorrect):** Deleting the staging slot eliminates pre-production validation, so bad releases would hit production directly.
- **Option C (Incorrect):** Kubernetes ConfigMaps belong to AKS clusters rather than Azure Functions deployment slots.
- **Option D (Correct):** Marking the endpoint as a deployment slot setting pins it to its slot, which means staging settings never leak into production during swaps.

---

## Question 48 (`D2.3.2`)

**Objective:** D2.3.2 — Implement vector indexing to enable similarity search

Thornhill Retail's semantic cache in Azure Managed Redis uses a RediSearch vector index, yet loosely related shopper questions keep receiving wrong cached answers meant for different product categories.

**Which tuning adjustment eliminates false semantic cache hits cleanly?**

- **A.** Extend the cache time to live from ten minutes to twenty-four hours
- **B.** Tighten the cosine distance threshold and combine the vector query with a category metadata filter
- **C.** Switch from RediSearch vector queries to Redis Pub/Sub broadcasts
- **D.** Disable Entra ID authentication on the Redis database

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Extending the time to live keeps wrong cached answers in memory longer without fixing loose vector matches.
- **Option B (Correct):** Tightening the cosine distance threshold requires near-identical prompt meaning, and a category metadata filter blocks cross-category collisions.
- **Option C (Incorrect):** Redis Pub/Sub broadcasts ephemeral messages, so it cannot evaluate semantic vector similarity.
- **Option D (Incorrect):** Disabling Entra ID weakens security and has zero effect on RediSearch similarity thresholds.

---

## Question 49 (`D4.2.2`)

**Objective:** D4.2.2 — Write KQL queries to analyze logs and metrics

Briarwood Logistics wrote a Log Analytics KQL query summarizing service failures in five-minute bins. Operations wants a live line graph inside an Azure Workbook plus automated paging when any bucket passes twenty failures.

**Which KQL visualization operator and Azure Monitor feature complete this setup?**

- **A.** Append render timechart in the Azure Workbook and create a scheduled query alert linked to an Action Group
- **B.** Append sort by resultCode and mount a Kubernetes Secret
- **C.** Replace KQL with a Cosmos DB composite index and enable soft delete
- **D.** Lower OpenTelemetry sampling to zero percent and email stdout logs

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Appending render timechart plots the five-minute failure bins live in the Workbook, and a scheduled query alert pages engineers through an Action Group.
- **Option B (Incorrect):** Sorting by resultCode outputs a plain table rather than a line chart, and Kubernetes Secrets provide no alerting.
- **Option C (Incorrect):** Cosmos DB indexes and Key Vault soft delete manage data and vault recovery rather than Azure Monitor charts or alerts.
- **Option D (Incorrect):** Zero-percent sampling drops every trace, which leaves operations completely blind during an outage.

---

## Question 50 (`D2.2.5`)

**Objective:** D2.2.5 — Run vector similarity search, including storing embeddings, semantic retrieval, and implementing retrieval-augmented generation (RAG) patterns by using metadata filter

Cobalt Photonics must run strict multi-table SQL joins across wafers, tools, and compliance_rules alongside metadata-filtered RAG similarity search inside a single transactional query.

**Which Azure data service fits both strict relational joins and filtered vector RAG natively?**

- **A.** Azure Managed Redis using cache-aside string keys
- **B.** Azure Event Grid custom topics with CloudEvents
- **C.** Azure Database for PostgreSQL with the pgvector extension
- **D.** Azure Service Bus topics with SQL subscription filters

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Azure Managed Redis excels at sub-five-millisecond caching and vector search, yet it lacks multi-table relational SQL joins.
- **Option B (Incorrect):** Azure Event Grid routes reactive event notifications, so it neither stores relational tables nor runs RAG queries.
- **Option C (Correct):** Azure Database for PostgreSQL combines transactional multi-table SQL joins with native pgvector search and strict SQL metadata filters in one query.
- **Option D (Incorrect):** Service Bus topics filter queued messages between microservices rather than storing relational tables or embeddings.

---
