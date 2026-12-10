# Exam AI-200: Developing AI Cloud Solutions on Azure — Practice exam 1 (50 Questions)

Complete offline study bank with all 50 Associate-level scenario questions, answers, objective mappings, and option-by-option explanations.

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

Aldergrid Energy tags every production grid-forecast container image as latest in Azure Container Registry. A faulty push overwrote the live tag and broke rollback.

**How should Aldergrid prevent released container images from being overwritten?**

- **A.** Enable anonymous pull access on the registry
- **B.** Use immutable version tags and lock released images in Azure Container Registry
- **C.** Downgrade the registry from Standard tier to Basic tier
- **D.** Store container images in a plain storage account instead of a registry

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Anonymous pull lets unauthenticated callers download images, so it reduces security without stopping tag overwrites.
- **Option B (Correct):** Immutable version tags identify exact builds, and an image lock in Azure Container Registry blocks overwrites and deletes on released versions.
- **Option C (Incorrect):** Registry tiers control scale and features like geo-replication, so moving to Basic does not protect tags from being overwritten.
- **Option D (Incorrect):** Container hosts expect an image registry interface to pull layers by digest, so raw blob storage does not solve version locking.

---

## Question 2 (`D2.1.1`)

**Objective:** D2.1.1 — Connect to Azure Cosmos DB for NoSQL by using the SDK and run queries

Kestrel BioLabs fetches one 1-kilobyte lab assay document per request in Azure Cosmos DB for NoSQL using a SQL query on id. Request Unit charges are nearly triple expectations.

**Which change cuts the Request Unit cost for each single-item lookup?**

- **A.** Switch the account consistency level from Session to Strong
- **B.** Add a composite index covering the id property
- **C.** Replace the SQL query with a point read passing id and the partition key
- **D.** Raise container throughput so more queries run in parallel

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Strong consistency roughly doubles read Request Unit costs because reads verify quorum across replicas.
- **Option B (Incorrect):** A composite index helps multi-field sorting and combined filters, so it never beats bypassing the query engine completely.
- **Option C (Correct):** A point read uses id and the partition key to fetch one document directly without the query engine, which costs about one Request Unit.
- **Option D (Incorrect):** Higher throughput increases capacity and cost, while leaving the Request Unit charge per lookup unchanged.

---

## Question 3 (`D3.1.1`)

**Objective:** D3.1.1 — Queue and process back-end operations by using Azure Service Bus, including dead-letter queue handling, messages, topics, and subscriptions

Harborline Rail processes locomotive sensor jobs from an Azure Service Bus queue in peek-lock mode. One malformed payload crashes every worker repeatedly.

**What happens to that malformed message after it exceeds the maximum delivery count?**

- **A.** Service Bus moves it automatically to the dead-letter queue for inspection and replay
- **B.** Service Bus deletes the message permanently so the queue stays empty
- **C.** Service Bus pauses the entire queue until an engineer deletes the payload
- **D.** Service Bus routes the message to Azure Event Grid for custom retries

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Exceeding the maximum delivery count moves the poison message to the dead-letter queue automatically, so healthy jobs keep moving while engineers inspect the failure.
- **Option B (Incorrect):** Service Bus preserves failed messages in the dead-letter sub-queue instead of dropping them silently.
- **Option C (Incorrect):** Isolating poison payloads keeps the main queue flowing, so healthy workers never freeze behind one bad message.
- **Option D (Incorrect):** Service Bus handles dead-lettering internally and does not forward expired messages to Event Grid on its own.

---

## Question 4 (`D4.1.1`)

**Objective:** D4.1.1 — Secure secrets by using Azure Key Vault, including rotation and retrieval

Bramwell Legal's contract search service fetches its model token straight from Azure Key Vault on every HTTP request. Under morning load, responses slow down and hit throttling errors.

**How should Bramwell fix the latency and throttling safely?**

- **A.** Bake the token into the container image during the cloud build
- **B.** Move the token into Azure App Configuration as a plain setting
- **C.** Disable role-based access control on Key Vault to speed up requests
- **D.** Cache the secret in memory for a bounded interval and refresh on expiry or error

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Baking credentials into an image layer exposes the token to anyone who can pull the image, which breaks security.
- **Option B (Incorrect):** Azure App Configuration stores non-secret settings and lacks Key Vault hardware protection and rotation controls.
- **Option C (Incorrect):** Removing role-based access control weakens authorization and does not lift Key Vault request throttling limits.
- **Option D (Correct):** Bounded secret caching eliminates per-request network round-trips and Key Vault throttling while keeping credentials strictly out of code and images.

---

## Question 5 (`D1.1.3`)

**Objective:** D1.1.3 — Deploy containers to Azure App Service, including configuring App Service to supply environment variables and secrets

Solstice Agro deploys a containerized crop-triage web service to Linux Azure App Service from a private Azure Container Registry. Policy bans registry admin usernames and passwords.

**How should App Service authenticate when pulling container images?**

- **A.** Store the registry admin password inside an application setting
- **B.** Enable Managed Identity, grant it AcrPull, and turn on Managed Identity pulls
- **C.** Copy a registry credential file into the Dockerfile during build
- **D.** Switch the registry to Basic tier with public pull enabled

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Storing an admin password in an application setting still violates the policy against shared registry credentials.
- **Option B (Correct):** Managed Identity paired with the AcrPull role lets App Service pull private images cleanly with zero passwords or stored keys.
- **Option C (Incorrect):** Copying credentials into a Dockerfile leaks them inside container layers and violates secret hygiene.
- **Option D (Incorrect):** Basic tier does not remove authentication for private repositories, and anonymous access exposes proprietary images.

---

## Question 6 (`D2.2.5`)

**Objective:** D2.2.5 — Run vector similarity search, including storing embeddings, semantic retrieval, and implementing retrieval-augmented generation (RAG) patterns by using metadata filter

Quarrybank FinTech runs retrieval-augmented generation over merchant compliance clauses in Azure Database for PostgreSQL using pgvector. Results must rank by meaning while returning only active clauses for one country.

**How should Quarrybank structure the retrieval query?**

- **A.** Combine a SQL filter clause on status and country with cosine distance ordering
- **B.** Fetch every clause into Python and compute similarity in application memory
- **C.** Append the country name to the text before embedding and skip SQL filters
- **D.** Store embeddings as plain text and match clauses with exact pattern matching

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Combining a SQL metadata filter with pgvector cosine distance enforces strict business rules before returning top semantic matches.
- **Option B (Incorrect):** Pulling the entire table into Python wastes bandwidth and memory and bypasses database indexes completely.
- **Option C (Incorrect):** Embedding text hints cannot guarantee strict filtering, because nearby vectors from retired or foreign clauses can still slip into results.
- **Option D (Incorrect):** Plain text pattern matching searches exact characters and cannot measure semantic similarity between embeddings.

---

## Question 7 (`D4.2.1`)

**Objective:** D4.2.1 — Trace distributed systems by using OpenTelemetry SDKs

Oakhaven Health's triage web service sends jobs over Azure Service Bus to a Python worker, both instrumented with OpenTelemetry. In Application Insights, the request and worker appear as separate traces.

**What links the web request and the background worker into one distributed trace?**

- **A.** Print the patient record identifier to standard output in both containers
- **B.** Lower telemetry sampling to ten percent on both services
- **C.** Propagate the W3C traceparent context in the Service Bus message properties
- **D.** Move the web service and worker into the same resource group

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Plain text logs on standard output create isolated lines without parent-child timing links across services.
- **Option B (Incorrect):** Sampling decides how many traces are kept, so changing the sampling rate never stitches broken spans together.
- **Option C (Correct):** Context propagation carries the W3C traceparent across the queue boundary so downstream worker spans attach to the same distributed trace.
- **Option D (Incorrect):** Resource groups organize billing and lifecycle in Azure, so co-locating resources has no effect on OpenTelemetry correlation.

---

## Question 8 (`D3.2.2`)

**Objective:** D3.2.2 — Configure and deploy function apps

Tidewater Marine wants to deploy a Python Azure Functions backend that scales to zero overnight, keeps two warm instances ready for morning bursts, and connects to a private virtual network.

**Which Azure Functions hosting plan satisfies all three requirements?**

- **A.** Legacy Consumption plan
- **B.** Dedicated Basic App Service Plan with manual scaling
- **C.** Container Registry Tasks triggered on HTTP calls
- **D.** Flex Consumption plan with always-ready instances and virtual network integration

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** The legacy Consumption plan lacks virtual network integration and cannot reserve always-ready warm instances.
- **Option B (Incorrect):** A Dedicated App Service Plan charges continuously for fixed machines and does not scale to zero overnight.
- **Option C (Incorrect):** ACR Tasks build and run container jobs rather than hosting serverless HTTP Function Apps.
- **Option D (Correct):** The Flex Consumption plan delivers fast serverless scale-to-zero, optional always-ready instances, and built-in virtual network integration.

---

## Question 9 (`D1.2.1`)

**Objective:** D1.2.1 — Deploy applications to Azure Container Apps, including environment configuration and revision management

Aldergrid Energy wants to send ten percent of live dispatch requests to a new model version on Azure Container Apps while keeping ninety percent on the proven version.

**What must Aldergrid configure on the Container App?**

- **A.** Keep Single revision mode and add a second container to the same revision
- **B.** Enable Multiple revision mode and split traffic percentages across the two revisions
- **C.** Switch ingress to internal so only the older revision receives traffic
- **D.** Create a second Container Apps environment for the ten percent canary build

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Single revision mode runs one active revision at a time, so it cannot divide live traffic between two versions.
- **Option B (Correct):** Multiple revision mode keeps both immutable revisions active simultaneously so traffic splitting routes exact shares safely.
- **Option C (Incorrect):** Internal ingress blocks public callers altogether instead of splitting external requests across versions.
- **Option D (Incorrect):** Separate environments isolate networking and require an external router, which throws away Container Apps built-in traffic splitting.

---

## Question 10 (`D2.3.1`)

**Objective:** D2.3.1 — Implement Azure Managed Redis data operations, including caching, expiration, and invalidation

Kestrel BioLabs caches assay safety rules in Azure Managed Redis with cache-aside and a thirty-minute time to live. After an urgent rule change, analysts keep seeing stale values for twenty-five minutes.

**How should Kestrel ensure analysts receive updated rules immediately?**

- **A.** Actively invalidate or overwrite the cached key whenever the source rule updates
- **B.** Extend the time to live to two hours to reduce database queries
- **C.** Upgrade the Redis tier to Compute Optimized for faster reads
- **D.** Enable RediSearch vector indexing on the cached string keys

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Active cache invalidation removes or updates the Redis key the instant source data changes, so stale rules disappear immediately instead of waiting for TTL expiry.
- **Option B (Incorrect):** A longer time to live makes the staleness window even worse because outdated entries linger longer.
- **Option C (Incorrect):** Faster compute speeds up cache hits, yet it still returns the outdated value stored in Redis.
- **Option D (Incorrect):** Vector indexing matches similar embeddings and does not clear stale cached entries when source rules change.

---

## Question 11 (`D1.1.2`)

**Objective:** D1.1.2 — Build and run images by using Azure Container Registry Tasks

Harborline Rail's build workstations have no local Docker engine installed, yet engineers must build, test, and push a multi-step Python inference image in Azure whenever source code changes.

**Which Azure feature runs this build workflow directly in the cloud?**

- **A.** Azure App Service application settings
- **B.** Azure Kubernetes Service PersistentVolumeClaims
- **C.** Azure Container Registry Tasks using a multi-step YAML definition
- **D.** Azure Container Apps dynamic session pools

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Application settings inject runtime environment variables into a deployed web app and cannot build container images.
- **Option B (Incorrect):** PersistentVolumeClaims attach durable disks to running Kubernetes pods rather than running image build pipelines.
- **Option C (Correct):** ACR Tasks execute cloud builds and multi-step YAML pipelines inside Azure Container Registry with no local container engine required.
- **Option D (Incorrect):** Dynamic session pools execute untrusted Python snippets in sandboxes rather than building and publishing registry images.

---

## Question 12 (`D2.1.2`)

**Objective:** D2.1.2 — Optimize query performance and Request Units (RUs) consumption by using indexing policies and consistency levels

Bramwell Legal stores twenty-page contract texts inside Azure Cosmos DB for NoSQL documents. Queries filter only on client and status fields, yet write Request Unit bills are unusually high.

**How should Bramwell cut write Request Unit consumption?**

- **A.** Change consistency from Session to Eventual across the account
- **B.** Choose a random document identifier as the partition key
- **C.** Convert document inserts into point reads before saving
- **D.** Exclude the large contract text path in the container indexing policy

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Consistency levels change read quorum costs and replication guarantees, while write indexing work stays the same.
- **Option B (Incorrect):** A random partition key distributes writes evenly, yet Cosmos DB still indexes every property unless excluded.
- **Option C (Incorrect):** Point reads only fetch existing items and cannot insert or update contract documents.
- **Option D (Correct):** Cosmos DB indexes every path by default, so excluding large unqueried text paths in the indexing policy cuts write Request Unit charges sharply.

---

## Question 13 (`D3.1.2`)

**Objective:** D3.1.2 — Implement event-driven workflows by using Azure Event Grid, including filters, custom events, and retries

Solstice Agro must push lightweight state-change notifications to three independent webhooks the moment a satellite moisture map lands, with subject filtering and exponential retries.

**Which Azure service best fits this reactive event-routing pattern?**

- **A.** An Azure Service Bus Basic queue
- **B.** Azure Event Grid with CloudEvents and filtered event subscriptions
- **C.** Azure Managed Redis Pub/Sub without retry queues
- **D.** A Durable Functions orchestrator polling storage every minute

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Service Bus Basic queues use pull-based competing consumers and lack topics or push-based webhook subscriptions.
- **Option B (Correct):** Azure Event Grid pushes CloudEvents immediately to filtered subscribers with built-in exponential retry delivery.
- **Option C (Incorrect):** Redis Pub/Sub broadcasts only to currently connected clients and drops messages without durable retries.
- **Option D (Incorrect):** Polling inside a Durable orchestrator wastes executions and adds delay where push notifications belong.

---

## Question 14 (`D4.1.2`)

**Objective:** D4.1.2 — Store and retrieve app configuration information by using Azure App Configuration

Quarrybank FinTech centralizes model thresholds, feature flags, and database credentials. Compliance requires secrets to live exclusively in Azure Key Vault while apps read all settings through one client.

**How should Quarrybank connect Azure App Configuration and Azure Key Vault?**

- **A.** Keep non-secret settings in App Configuration and point to secrets with Key Vault references
- **B.** Copy every secret value from Key Vault into App Configuration under a prod label
- **C.** Store feature flags and plain thresholds inside Key Vault alongside passwords
- **D.** Merge both secrets and settings into a Kubernetes ConfigMap

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Key Vault references let App Configuration point to secrets so your client fetches secret values directly from Key Vault without ever copying them out.
- **Option B (Incorrect):** Copying raw secret values into App Configuration violates compliance because App Configuration is built for non-secret settings.
- **Option C (Incorrect):** Key Vault lacks native feature-flag targeting and label hierarchies, so mixing plain settings into it adds cost and throttling risk.
- **Option D (Incorrect):** ConfigMaps store plain unencrypted configuration inside a cluster and offer no secret vaulting or auditing.

---

## Question 15 (`D1.2.3`)

**Objective:** D1.2.3 — Deploy and manage applications to Azure Kubernetes Service (AKS) by using manifest files

A developer at Oakhaven Health commits a Kubernetes Secret YAML manifest holding an external model key to git, claiming Kubernetes Secrets encrypt credentials automatically.

**Why is that unsafe, and how should Oakhaven handle the credential instead?**

- **A.** Kubernetes Secrets only accept integers, so move the key to a ConfigMap
- **B.** Kubernetes Secrets expire daily, so bake the key into the container image
- **C.** Kubernetes Secrets only base64-encode values in YAML, so store the key in Azure Key Vault and authenticate with Managed Identity
- **D.** Kubernetes Secrets broadcast values over public HTTP unless ingress is disabled

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Kubernetes Secrets accept arbitrary byte strings, and moving a credential to a ConfigMap makes it even more exposed in plain text.
- **Option B (Incorrect):** Baking credentials into an image layer exposes the key to anyone with registry pull access.
- **Option C (Correct):** Base64 encoding is trivially reversible and offers zero encryption in git, so production keys belong in Azure Key Vault behind Managed Identity and RBAC.
- **Option D (Incorrect):** Secrets are never broadcast over public HTTP automatically; the real hazard is storing reversible base64 text in source control.

---

## Question 16 (`D2.2.3`)

**Objective:** D2.2.3 — Implement indexing strategies, including optimizing query latency and reducing pgvector compute overhead

Tidewater Marine added a pgvector HNSW index to its vessel maintenance table. When a query filters for a rare engine class covering one percent of rows, it returns too few matches or runs slowly.

**Why does an HNSW index alone fail to guarantee fast, complete filtered results here?**

- **A.** HNSW indexes ignore cosine distance and only accelerate exact string lookups
- **B.** Selective SQL filter clauses discard candidates after HNSW graph traversal or force a sequential scan fallback
- **C.** PostgreSQL drops HNSW indexes automatically once a table grows past ten thousand rows
- **D.** HNSW indexes require Azure Managed Redis to evaluate metadata filters

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** HNSW is specifically built for approximate vector distance search such as cosine distance, so distance support is fine.
- **Option B (Correct):** Highly selective metadata filters can eliminate most HNSW candidates after traversal or push the planner back to a sequential scan, which EXPLAIN ANALYZE reveals.
- **Option C (Incorrect):** PostgreSQL keeps HNSW indexes across millions of rows and never drops them automatically.
- **Option D (Incorrect):** PostgreSQL evaluates SQL metadata filters and pgvector indexes natively inside the database engine without Redis.

---

## Question 17 (`D4.2.2`)

**Objective:** D4.2.2 — Write KQL queries to analyze logs and metrics

Aldergrid Energy's monitor shows an average response time of 320 milliseconds, yet dispatch operators suffer frequent multi-second timeouts during peak switching minutes.

**Which Kusto Query Language summary exposes those hidden slow tail requests?**

- **A.** summarize avg(duration) by bin(timestamp, 5m)
- **B.** summarize min(duration) by operation_Name
- **C.** summarize count() by resultCode
- **D.** summarize percentile(duration, 95) by bin(timestamp, 5m)

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Average duration blends fast responses with slow outliers, so severe tail spikes stay hidden.
- **Option B (Incorrect):** Minimum duration only highlights the single fastest request in each bucket and misses slow failures completely.
- **Option C (Incorrect):** Counting result codes tracks error totals, yet slow successful calls that still breach timeouts remain invisible.
- **Option D (Correct):** Computing the ninety-fifth latency percentile isolates the slowest five percent of requests, exposing the tail delays operators actually feel.

---

## Question 18 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Kestrel BioLabs runs an Azure Durable Functions workflow that pauses for human specialist approval. A developer calls datetime.now() and an external REST API directly inside the orchestrator function, causing replay failures.

**How must Kestrel fix the orchestrator function?**

- **A.** Use the deterministic orchestration clock and move all external HTTP calls into activity functions
- **B.** Wrap the direct HTTP request in a retry loop inside the orchestrator function
- **C.** Migrate the workflow from Flex Consumption to a Basic App Service Plan
- **D.** Disable history replay on the Durable Functions orchestrator

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Durable orchestrators replay their history log after every pause, so they must stay deterministic by using the orchestration clock and delegating network calls to activity functions.
- **Option B (Incorrect):** A retry loop inside the orchestrator still breaks determinism because replay re-runs the non-deterministic call.
- **Option C (Incorrect):** Changing the hosting plan does not alter Durable Functions replay semantics.
- **Option D (Incorrect):** History replay is the core mechanism that makes Durable Functions stateful, so you cannot disable it.

---

## Question 19 (`D2.1.4`)

**Objective:** D2.1.4 — Implement a change feed processor to detect and handle new or updated items

Harborline Rail polls the Azure Cosmos DB Change Feed with continuation tokens to refresh search embeddings when routes update. After an operator hard-deletes a retired route, its stale embedding stays behind.

**Why was the removal missed, and how should Harborline handle deletions?**

- **A.** Change Feed only emits deletions on Strong consistency accounts, so raise consistency
- **B.** Change Feed skips documents over two kilobytes, so shrink the payload
- **C.** The default Change Feed emits inserts and updates only, so mark items with a soft-delete flag and TTL expiry
- **D.** Continuation tokens drop deletions unless you rotate the partition key first

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Consistency levels control read freshness across replicas and do not add hard-delete events to the default Change Feed.
- **Option B (Incorrect):** Document size has nothing to do with missing hard deletes in the Change Feed.
- **Option C (Correct):** Hard deletes never appear in the default Change Feed, so writing a soft-delete flag with a time to live lets downstream workers clean up before Cosmos DB expires the item.
- **Option D (Incorrect):** Continuation tokens simply bookmark your read position and never require changing partition keys.

---

## Question 20 (`D3.1.1`)

**Objective:** D3.1.1 — Queue and process back-end operations by using Azure Service Bus, including dead-letter queue handling, messages, topics, and subscriptions

Bramwell Legal publishes each uploaded contract once. Billing needs every contract, compliance needs only cross-border contracts, and archiving needs high-value contracts independently.

**Which Azure Service Bus design satisfies this selective fan-out requirement?**

- **A.** One Service Bus Basic queue shared by all three services
- **B.** A Service Bus Standard topic with three subscriptions using SQL or correlation filters
- **C.** A single queue where each worker peeks and abandons unrelated messages
- **D.** Three Event Grid webhooks polling one Service Bus queue

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** A single queue delivers each message to one competing consumer, and the Basic tier does not even support topics.
- **Option B (Correct):** A Service Bus Standard topic broadcasts once while independent subscriptions filter matching messages cleanly for each downstream service.
- **Option C (Incorrect):** Peeking and abandoning unrelated messages wastes delivery counts and pushes valid contracts into the dead-letter queue.
- **Option D (Incorrect):** Event Grid pushes events from sources and never polls Service Bus queues on behalf of webhooks.

---

## Question 21 (`D1.2.4`)

**Objective:** D1.2.4 — Monitor and troubleshoot solutions on AKS and Container Apps by inspecting logs, events, and end-to-end connectivity

Solstice Agro's disease-classifier container on Azure Container Apps needs forty seconds to load its ONNX model. Rollouts return HTTP 503 errors, and the platform restarts the container before loading finishes.

**Which health probe setup prevents early restarts and holds back traffic until the model is ready?**

- **A.** Remove every probe so Container Apps waits indefinitely after boot
- **B.** Configure only a liveness probe checking every five seconds from startup
- **C.** Keep the new revision at zero percent traffic permanently
- **D.** Add a startup probe covering the forty-second load plus a readiness probe that passes only after warm-up

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Removing all probes sends live user traffic as soon as the port opens, before the ONNX model finishes loading.
- **Option B (Incorrect):** A fast liveness probe without a startup grace window kills the slow-booting container in a restart loop.
- **Option C (Incorrect):** Leaving traffic at zero prevents any requests from reaching the new release, which blocks deployment.
- **Option D (Correct):** A startup probe delays liveness checks during the forty-second boot, while a readiness probe holds back incoming HTTP requests until the model is loaded.

---

## Question 22 (`D2.2.6`)

**Objective:** D2.2.6 — Implement connection optimization to improve throughput and minimize latency

Quarrybank FinTech's Python scoring service opens a fresh TLS connection to Azure Database for PostgreSQL inside every request handler. Under burst load, connections exhaust and response times spike.

**How should Quarrybank reduce connection overhead and support higher concurrency?**

- **A.** Enable built-in PgBouncer on a General Purpose server and reuse pooled connections in Python
- **B.** Turn on built-in PgBouncer while staying on the Burstable tier to avoid scaling up
- **C.** Raise hnsw.ef_search so every query finishes before sockets close
- **D.** Disable TLS encryption so new connections open faster on each request

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Connection pooling through PgBouncer on a supported General Purpose tier and Python pools eliminates per-request TLS and backend startup overhead.
- **Option B (Incorrect):** Built-in PgBouncer is unsupported on the Burstable tier in Azure Database for PostgreSQL, so trying to enable it there fails.
- **Option C (Incorrect):** Raising hnsw.ef_search inspects more graph neighbors for higher recall, which increases work per query instead of fixing connection churn.
- **Option D (Incorrect):** Disabling TLS weakens security and still leaves the PostgreSQL backend paying per-connection process overhead.

---

## Question 23 (`D3.2.2`)

**Objective:** D3.2.2 — Configure and deploy function apps

Oakhaven Health deploys a Python v2 Azure Function triggered by a Service Bus queue. Security requires zero shared access secret connection strings in Function App settings.

**How should Oakhaven configure the Service Bus trigger?**

- **A.** Base64-encode the Service Bus connection string inside local settings before deploying
- **B.** Store the connection string inside an Azure App Configuration key
- **C.** Configure an identity-based connection with the Service Bus namespace and grant the Function's Managed Identity Data Receiver
- **D.** Replace the queue trigger with a public HTTP trigger so Service Bus pushes without credentials

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Base64 encoding is reversible and still leaves a raw shared secret in application settings.
- **Option B (Incorrect):** Storing a connection string in App Configuration still breaks the passwordless rule and puts a secret in a non-secret store.
- **Option C (Correct):** An identity-based connection points to the fully qualified Service Bus namespace and authenticates via Managed Identity RBAC with zero stored secrets.
- **Option D (Incorrect):** Service Bus queues do not push to anonymous HTTP triggers, and removing authentication weakens security.

---

## Question 24 (`D4.1.1`)

**Objective:** D4.1.1 — Secure secrets by using Azure Key Vault, including rotation and retrieval

Tidewater Marine rotates its routing partner key in Azure Key Vault every ninety days. After rotation, the running service failed authentication until engineers edited settings and redeployed.

**Why did the service miss the new key, and how do you enable zero-downtime rotation?**

- **A.** Key Vault blocks new versions unless soft-delete protection is disabled first
- **B.** The app pinned a specific version link instead of fetching the versionless secret name and refreshing on error
- **C.** Managed Identity tokens freeze secret values inside Azure for ninety days
- **D.** Zero-downtime rotation works only when Key Vault uses legacy access policies

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Soft-delete protection guards against accidental vault deletion and never blocks reading a newly rotated secret version.
- **Option B (Correct):** Pinning a versioned secret link locks the app to the retired value, whereas fetching the versionless name and refreshing on auth errors picks up the new version with zero downtime.
- **Option C (Incorrect):** Managed Identity tokens authenticate the caller for short periods and never cache secret payloads for ninety days.
- **Option D (Incorrect):** Azure recommends RBAC over legacy access policies, and both support reading the latest version cleanly.

---

## Question 25 (`D1.2.2`)

**Objective:** D1.2.2 — Implement event-driven scaling by using Kubernetes Event-driven Autoscaling (KEDA) in Container Apps

Aldergrid Energy runs an asynchronous grid-optimization worker on Azure Container Apps that waits on remote model calls and reads from a Service Bus queue. Processor-based autoscaling leaves idle replicas overnight and reacts slowly to surges.

**How should Aldergrid configure scaling on Container Apps?**

- **A.** Raise the processor utilization threshold from seventy percent to ninety-five percent
- **B.** Move the worker to an App Service Basic plan with manual scaling
- **C.** Keep minimum replicas at five around the clock so bursts never queue
- **D.** Add a KEDA Service Bus queue-depth scale rule with minimum replicas set to zero

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Raising the processor threshold makes an I/O-bound worker scale even later because compute stays low while waiting on remote calls.
- **Option B (Incorrect):** App Service Basic plans cannot scale to zero and do not scale automatically on Service Bus queue depth.
- **Option C (Incorrect):** Pinning five replicas overnight wastes cloud budget during quiet hours.
- **Option D (Correct):** KEDA inspects actual Service Bus queue depth to burst replicas immediately during surges and scales all the way down to zero when the queue drains.

---

## Question 26 (`D2.1.2`)

**Objective:** D2.1.2 — Optimize query performance and Request Units (RUs) consumption by using indexing policies and consistency levels

Kestrel BioLabs switched its multi-region Azure Cosmos DB account from Session to Strong consistency to be extra safe. Read Request Unit charges doubled and cross-region write latency jumped.

**Which consistency level gives each analyst read-your-own-writes without doubling read Request Units?**

- **A.** Session consistency, the Cosmos DB default
- **B.** Eventual consistency with client retry loops
- **C.** Consistent Prefix with indexing disabled
- **D.** Strong consistency paired with a composite index

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Session consistency guarantees every writer immediately reads their own writes at standard Request Unit cost and low latency.
- **Option B (Incorrect):** Eventual consistency costs less than Strong, yet it does not guarantee that a writer immediately sees their own latest update.
- **Option C (Incorrect):** Consistent Prefix preserves write order without promising read-your-own-writes, and disabling indexing does not change consistency guarantees.
- **Option D (Incorrect):** Strong consistency still pays double read Request Units and global write quorum latency regardless of composite indexes.

---

## Question 27 (`D1.2.4`)

**Objective:** D1.2.4 — Monitor and troubleshoot solutions on AKS and Container Apps by inspecting logs, events, and end-to-end connectivity

Harborline Rail deploys a route-optimizer update to Azure Kubernetes Service. Running kubectl get pods shows the new pod stuck in ImagePullBackOff.

**Which diagnostic command and root cause should the engineer check first?**

- **A.** Run kubectl get endpoints because the Kubernetes Service selector is wrong
- **B.** Raise container memory limits because the Python process crashed on startup
- **C.** Run kubectl describe pod to inspect events for a wrong image tag, name, or missing AcrPull role
- **D.** Run kubectl logs --previous to read a Python traceback from the stopped container

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Service endpoints reflect pod routing after containers start, whereas this pod never pulled its image.
- **Option B (Incorrect):** Memory limits only trigger crashes after an image pulls and starts executing.
- **Option C (Correct):** ImagePullBackOff means the node failed to fetch the image, so kubectl describe pod reveals the exact registry error, tag typo, or missing AcrPull permission.
- **Option D (Incorrect):** There are no previous container logs because the container never started running.

---

## Question 28 (`D2.3.2`)

**Objective:** D2.3.2 — Implement vector indexing to enable similarity search

Bramwell Legal's attorneys ask identical compliance questions using slightly different phrasing all day. Exact-string caching misses almost every repeat, keeping PostgreSQL and model costs high.

**How should Bramwell return repeat answers in under five milliseconds with Azure Managed Redis?**

- **A.** Shorten the cache time to live to ten seconds so keys refresh faster
- **B.** Create a RediSearch vector index over prompt embeddings as a semantic cache
- **C.** Broadcast every prompt over Redis Pub/Sub to every web replica
- **D.** Base64-encode every user prompt before doing an exact Redis key lookup

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** A shorter time to live expires cached items sooner and lowers the hit rate even further.
- **Option B (Correct):** A semantic cache backed by a RediSearch vector index matches rephrased questions by cosine similarity and returns cached answers in milliseconds.
- **Option C (Incorrect):** Redis Pub/Sub pushes live messages to subscribers and does not search prior prompts by meaning.
- **Option D (Incorrect):** Base64-encoding two differently phrased strings still produces two completely different cache keys.

---

## Question 29 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Solstice Agro wants a Python v2 Azure Function that starts when a sensor message lands on a Service Bus queue and writes an enriched document to Cosmos DB without manual client setup.

**How should Solstice configure the Python v2 function decorators?**

- **A.** Attach both a Service Bus trigger and a Cosmos DB trigger to the same function
- **B.** Use an HTTP trigger and poll Service Bus inside a background loop
- **C.** Attach only a Cosmos DB output binding with no trigger decorator
- **D.** Attach one Service Bus queue trigger decorator and one Cosmos DB output binding decorator

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Every Azure Function accepts exactly one trigger, so attaching two triggers to one function is invalid.
- **Option B (Incorrect):** Polling a queue from an HTTP trigger defeats event-driven serverless execution and burns timeout budgets.
- **Option C (Incorrect):** A function without a trigger never starts running automatically when messages arrive.
- **Option D (Correct):** Combining one Service Bus queue trigger with a declarative Cosmos DB output binding starts on each message and writes cleanly with minimal boilerplate.

---

## Question 30 (`D4.2.2`)

**Objective:** D4.2.2 — Write KQL queries to analyze logs and metrics

Quarrybank FinTech spots slow checkout calls in the Application Insights requests table and needs to join each slow request to the exact database call in the dependencies table.

**Which column joins matching rows across Application Insights telemetry tables in Kusto Query Language?**

- **A.** operation_Id
- **B.** client_City
- **C.** appVersion
- **D.** resultCode

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Every span emitted under one distributed trace shares the same operation_Id, which joins requests, dependencies, exceptions, and traces accurately.
- **Option B (Incorrect):** Client city groups geographic callers and cannot link one specific request to its downstream database call.
- **Option C (Incorrect):** Application version stays identical across thousands of concurrent requests, so joining on it mixes unrelated traffic.
- **Option D (Incorrect):** Result code only records an HTTP or status outcome and never uniquely identifies a trace.

---

## Question 31 (`D1.1.3`)

**Objective:** D1.1.3 — Deploy containers to Azure App Service, including configuring App Service to supply environment variables and secrets

Oakhaven Health runs its clinical web app on Linux Azure App Service and wants to place a small local embedding container beside it so both talk over localhost with minimal operations.

**Which Azure App Service capability supports this architecture?**

- **A.** Deployment slots sharing an external database
- **B.** Azure Container Registry Tasks on a daily schedule
- **C.** A sidecar container configured alongside the main container on the same App Service instance
- **D.** A second App Service Plan in another region reached over public HTTP

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Deployment slots host separate app versions for traffic swaps rather than co-located companion processes sharing localhost.
- **Option B (Incorrect):** ACR Tasks build container images in the registry and do not host running web containers.
- **Option C (Correct):** App Service sidecar containers run beside your main container on the same host, giving near-zero localhost latency with simple management.
- **Option D (Incorrect):** Calling a separate region over public HTTP adds network latency and external TLS hops.

---

## Question 32 (`D2.1.3`)

**Objective:** D2.1.3 — Store and retrieve embeddings and execute vector similarity search for semantic retrieval

Tidewater Marine stores two million maritime incident embeddings and session agent memory in Azure Cosmos DB for NoSQL and needs low-latency semantic retrieval at scale.

**Which Cosmos DB vector index type is built for large-scale, low-latency vector similarity search?**

- **A.** The flat exact-scan vector index
- **B.** The DiskANN vector index paired with VectorDistance queries
- **C.** A standard composite index on the embedding array
- **D.** A wildcard range index covering the root path

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** A flat index scans vectors exactly and is intended for small collections rather than millions of embeddings.
- **Option B (Correct):** DiskANN accelerates approximate nearest-neighbor search across millions of embeddings in Cosmos DB with low latency and controlled Request Unit cost.
- **Option C (Incorrect):** Composite indexes optimize scalar sorting and multi-property filters, while vector distance needs a dedicated vector index.
- **Option D (Incorrect):** Range indexes cannot evaluate vector cosine distance and add high write overhead if applied to embedding arrays.

---

## Question 33 (`D3.1.2`)

**Objective:** D3.1.2 — Implement event-driven workflows by using Azure Event Grid, including filters, custom events, and retries

Aldergrid Energy publishes substation CloudEvents to an Azure Event Grid custom topic. The thermal-safety webhook should receive only events with type Aldergrid.Battery.Overheat and subject starting with /substations/north/.

**Where should Aldergrid configure these filtering rules?**

- **A.** On the Event Grid event subscription using event type and subject prefix filters
- **B.** Inside the publisher code by deploying a separate Event Grid topic per substation
- **C.** Inside the webhook handler by discarding unwanted alerts after accepting delivery
- **D.** By lowering the Event Grid retry limit to one attempt

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Event subscription filters match event type and subject prefix inside Event Grid before pushing, so unrelated alerts never hit the webhook.
- **Option B (Incorrect):** Creating separate topics per substation adds unnecessary infrastructure when one topic with filtered subscriptions handles routing natively.
- **Option C (Incorrect):** Filtering inside the webhook wastes compute and bandwidth receiving and acknowledging events it immediately ignores.
- **Option D (Incorrect):** Retry limits control failed delivery backoff and never filter which events match a subscriber.

---

## Question 34 (`D4.1.2`)

**Objective:** D4.1.2 — Store and retrieve app configuration information by using Azure App Configuration

Kestrel BioLabs wants to toggle a new semantic-reranking path on or off during live lab hours across staging and production without rebuilding images or redeploying code.

**Which Azure App Configuration features enable this runtime control?**

- **A.** Key Vault soft-delete protection and automated secret rotation
- **B.** Immutable container image tags with registry write locks
- **C.** Application Insights telemetry sampling rules
- **D.** Feature flags paired with environment configuration labels such as staging and prod

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Key Vault protects and rotates sensitive credentials rather than toggling runtime feature behavior across environments.
- **Option B (Incorrect):** Immutable image tags freeze builds so rollouts stay predictable, yet they require a new deployment to change behavior.
- **Option C (Incorrect):** Telemetry sampling adjusts observability volume and does not control application code paths.
- **Option D (Correct):** App Configuration feature flags switch capabilities live at runtime, while configuration labels isolate staging and production values in one store.

---

## Question 35 (`D2.2.4`)

**Objective:** D2.2.4 — Configure compute, memory, and storage resources to support vector workloads

Harborline Rail's PostgreSQL Flexible Server holds a 4-gigabyte pgvector HNSW index, while the instance has only 2 gigabytes of memory. Under traffic, vector queries slow down tenfold due to constant disk reads.

**Which resource change directly resolves the disk-thrashing bottleneck?**

- **A.** Switch the query from cosine distance to inner product
- **B.** Insert extra dummy rows so PostgreSQL enables parallel workers
- **C.** Scale up compute memory and size shared buffers so the active HNSW index fits in memory
- **D.** Convert JSONB metadata columns into plain text columns

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Changing the distance operator does not shrink a 4-gigabyte graph index that overflows 2 gigabytes of memory.
- **Option B (Incorrect):** Adding rows enlarges the index further and worsens disk paging under load.
- **Option C (Correct):** HNSW graph traversal relies on random memory access, so scaling compute memory and sizing shared buffers to hold the index eliminates disk thrashing.
- **Option D (Incorrect):** JSONB is compact binary storage, and converting it to plain text slows metadata lookups without fixing index memory pressure.

---

## Question 36 (`D1.2.1`)

**Objective:** D1.2.1 — Deploy applications to Azure Container Apps, including environment configuration and revision management

Bramwell Legal's contract assistant generates Python code to compute custom penalty schedules from spreadsheets. Running exec() inside the web container risks container escape and secret exposure.

**Which Azure Container Apps capability executes untrusted generated Python safely?**

- **A.** A Kubernetes ConfigMap mounted read-only into the web pod
- **B.** A Container Apps dynamic session pool running isolated micro-containers discarded after use
- **C.** A sidecar container sharing localhost and environment variables with the web app
- **D.** A KEDA HTTP scale rule capped at a single replica

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** A ConfigMap only supplies configuration files and provides zero code-execution sandboxing.
- **Option B (Correct):** Dynamic session pools isolate untrusted Python inside dedicated micro-containers separate from your app host and throw away each sandbox afterward.
- **Option C (Incorrect):** A sidecar shares the host network boundary and does not provide disposable micro-container isolation for untrusted code.
- **Option D (Incorrect):** Capping replicas limits scaling without preventing malicious Python from reading container memory or environment variables.

---

## Question 37 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Solstice Agro wants language models and agent clients to discover and call its serverless Python irrigation-lookup tools through an open, standardized protocol hosted on Azure Functions.

**Which pattern should Solstice implement on Azure Functions?**

- **A.** Expose the Python functions as a serverless Model Context Protocol tool server
- **B.** Broadcast tool schemas through daily Event Grid retry deliveries
- **C.** Store the Python tool handlers inside a Cosmos DB Change Feed container
- **D.** Publish tool endpoints inside an Azure Monitor Workbook

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Model Context Protocol provides the open standard interface for language models to discover and invoke serverless tools cleanly on Azure Functions.
- **Option B (Incorrect):** Event Grid delivers reactive state-change notifications and is not a synchronous tool-discovery protocol.
- **Option C (Incorrect):** The Cosmos DB Change Feed streams document inserts and updates rather than exposing interactive model tools.
- **Option D (Incorrect):** Azure Workbooks render operational KQL dashboards for engineers and do not serve model tool interfaces.

---

## Question 38 (`D2.3.1`)

**Objective:** D2.3.1 — Implement Azure Managed Redis data operations, including caching, expiration, and invalidation

Quarrybank FinTech coordinates fraud-scoring workers through Azure Managed Redis. When a worker restarts during an update, it must resume and acknowledge every scoring event emitted while it was offline.

**Which Redis data structure satisfies this recovery requirement?**

- **A.** Redis Pub/Sub broadcast channels
- **B.** Cache-aside string keys with a sixty-second time to live
- **C.** RediSearch vector similarity queries
- **D.** Redis Streams with consumer groups and message acknowledgments

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Redis Pub/Sub delivers fire-and-forget messages only to online subscribers, so restarting workers lose every event sent while offline.
- **Option B (Incorrect):** Cache-aside strings hold point-in-time values with expiry rather than an ordered, resumable event log.
- **Option C (Incorrect):** RediSearch vector queries match embeddings by distance and do not track worker message acknowledgments.
- **Option D (Correct):** Redis Streams persist an append-only log where consumer groups track pending entries and resume cleanly after a worker restarts.

---

## Question 39 (`D4.2.1`)

**Objective:** D4.2.1 — Trace distributed systems by using OpenTelemetry SDKs

Oakhaven Health's microservices emit millions of OpenTelemetry spans hourly, pushing Application Insights costs over budget. Engineers still need complete, unbroken traces for every sampled request.

**How should Oakhaven cut ingestion volume while keeping distributed traces coherent?**

- **A.** Drop random individual spans independently inside each microservice
- **B.** Configure coherent telemetry sampling so entire traces sharing a trace identifier are kept or dropped together
- **C.** Strip W3C traceparent headers from outbound requests during peak hours
- **D.** Disable Application Insights ingestion during daytime clinic hours

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Dropping spans independently per service breaks parent-child links and leaves engineers with useless half-traces.
- **Option B (Correct):** Coherent telemetry sampling trims ingestion volume while preserving complete end-to-end traces across every service hop.
- **Option C (Incorrect):** Stripping traceparent headers destroys distributed correlation without saving ingestion cost cleanly.
- **Option D (Incorrect):** Turning off monitoring during peak clinic hours blinds on-call engineers exactly when failures hurt patients most.

---

## Question 40 (`D3.2.1`)

**Objective:** D3.2.1 — Build serverless APIs, including implementing triggers and bindings

Tidewater Marine's dispatchers watch live route calculations in their browsers as serverless Python functions finish each leg. Holding thousands of WebSockets directly on serverless functions is impractical.

**Which Azure service offloads persistent WebSocket connections and pushes updates by vessel group?**

- **A.** Azure Service Bus Basic queues
- **B.** Azure Container Registry Tasks
- **C.** Azure Web PubSub with authenticated group broadcasts
- **D.** Azure App Configuration feature flags

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Service Bus queues decouple backend workers and do not maintain persistent browser WebSocket connections.
- **Option B (Incorrect):** ACR Tasks build container images in Azure and provide no real-time browser messaging.
- **Option C (Correct):** Azure Web PubSub manages persistent WebSocket connections at scale so serverless functions push live progress straight to subscribed browser groups.
- **Option D (Incorrect):** App Configuration serves settings and feature flags rather than streaming live WebSocket events.

---

## Question 41 (`D1.2.3`)

**Objective:** D1.2.3 — Deploy and manage applications to Azure Kubernetes Service (AKS) by using manifest files

Aldergrid Energy runs a grid-simulation pod on Azure Kubernetes Service that saves compiled model artifacts on local disk. Whenever the pod restarts or moves nodes, those artifacts vanish.

**Which Kubernetes manifest resource gives the pod durable Azure storage across restarts?**

- **A.** A PersistentVolumeClaim mounted into the pod template
- **B.** A Kubernetes ConfigMap storing the compiled binary files
- **C.** A Kubernetes Service exposing a stable cluster port
- **D.** A startup probe with a longer failure threshold

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** A PersistentVolumeClaim binds durable Azure disk or file storage that survives when pods restart or reschedule across nodes.
- **Option B (Incorrect):** ConfigMaps store small text configuration values rather than mutable binary artifacts.
- **Option C (Incorrect):** A Kubernetes Service provides stable network load balancing and offers no persistent storage.
- **Option D (Incorrect):** A startup probe delays health checks during slow boot and never persists container filesystem data.

---

## Question 42 (`D2.2.1`)

**Objective:** D2.2.1 — Connect and query Azure Database for PostgreSQL by using SDKs

Kestrel BioLabs connects its Python backend to Azure Database for PostgreSQL Flexible Server with password authentication disabled. The same code must use local Azure CLI login during development and Managed Identity in Azure.

**How should the Python service authenticate when opening PostgreSQL connections?**

- **A.** Store the database admin password in an application setting
- **B.** Pass an Azure Container Registry token as the PostgreSQL password
- **C.** Connect over a plain unencrypted TCP port without authentication
- **D.** Acquire a Microsoft Entra ID access token via DefaultAzureCredential and pass it over TLS

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Password authentication is disabled on the server, so a static admin password fails immediately and breaks passwordless security.
- **Option B (Incorrect):** Registry tokens are scoped to container pulls and are rejected by PostgreSQL.
- **Option C (Incorrect):** Azure Database for PostgreSQL enforces TLS and identity checks, so anonymous unencrypted sockets are refused.
- **Option D (Correct):** DefaultAzureCredential picks up Azure CLI locally and Managed Identity in Azure, fetching a short-lived Entra ID token accepted by PostgreSQL over TLS.

---

## Question 43 (`D4.1.1`)

**Objective:** D4.1.1 — Secure secrets by using Azure Key Vault, including rotation and retrieval

Harborline Rail's dispatch service needs read-only access to Azure Key Vault secrets through Managed Identity. An engineer also accidentally deleted a staging vault and must recover its secrets.

**Which RBAC role matches least privilege for the service, and which feature enables vault recovery?**

- **A.** Key Vault Secrets Officer for the service, and configuration labels for recovery
- **B.** Key Vault Secrets User for the service, and soft-delete protection for vault recovery
- **C.** AcrPull for the service, and immutable image locks for recovery
- **D.** App Configuration Data Reader for the service, and telemetry sampling for recovery

**Correct Answer:** Option B

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Key Vault Secrets Officer grants write and delete permissions beyond read-only access, and configuration labels do not recover deleted vaults.
- **Option B (Correct):** Key Vault Secrets User grants least-privilege secret reads, while soft-delete protection retains deleted vaults and secrets so engineers can recover them.
- **Option C (Incorrect):** AcrPull and image locks belong to Azure Container Registry rather than Key Vault.
- **Option D (Incorrect):** App Configuration Data Reader applies to non-secret settings, and telemetry sampling controls observability costs.

---

## Question 44 (`D2.2.2`)

**Objective:** D2.2.2 — Model schemas and implement indexing strategies, including designing tables and choosing appropriate data types

Bramwell Legal models contract clauses in Azure Database for PostgreSQL. Every clause has fixed columns like jurisdiction and effective date, plus varying regulatory tags that need fast indexed lookups.

**Which PostgreSQL table design supports both strict fields and flexible indexed tags?**

- **A.** Store the entire clause as one unindexed text column
- **B.** Create a separate relational table for every combination of regulatory tags
- **C.** Use typed relational columns for fixed fields alongside an indexed JSONB column for flexible tags
- **D.** Pack every regulatory tag into the pgvector embedding column

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Dumping structured fields into one unindexed text column breaks type constraints and forces slow full-table scans.
- **Option B (Incorrect):** Spinning up tables per tag combination causes schema sprawl and complex joins whenever regulations evolve.
- **Option C (Correct):** Typed columns enforce strict constraints on core fields while JSONB stores varying attributes cleanly with fast indexed lookups.
- **Option D (Incorrect):** Embedding vectors capture semantic meaning for distance ranking and cannot replace exact structured attribute filtering.

---

## Question 45 (`D1.2.4`)

**Objective:** D1.2.4 — Monitor and troubleshoot solutions on AKS and Container Apps by inspecting logs, events, and end-to-end connectivity

Solstice Agro deploys a weather-inference Deployment and a Kubernetes Service on AKS. All three pods are running and passing readiness probes, yet requests to the Service fail and kubectl get endpoints returns empty.

**What caused the empty endpoints list?**

- **A.** The Kubernetes Service pod selector labels do not match the pod template labels
- **B.** The container image tag is locked in Azure Container Registry
- **C.** The PersistentVolumeClaim is full on one worker node
- **D.** The pods are missing a liveness probe in the YAML manifest

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** A Kubernetes Service discovers backing pods strictly through its pod selector, so a label mismatch leaves endpoints empty even when pods are healthy.
- **Option B (Incorrect):** Image locks prevent registry overwrites and have no effect on pods that are already running.
- **Option C (Incorrect):** Storage capacity issues affect disk writes inside pods rather than stripping healthy pods from a Service endpoint list.
- **Option D (Incorrect):** Readiness probes control endpoint membership, and all three pods are already passing readiness checks.

---

## Question 46 (`D3.1.1`)

**Objective:** D3.1.1 — Queue and process back-end operations by using Azure Service Bus, including dead-letter queue handling, messages, topics, and subscriptions

Quarrybank FinTech's payment-review worker reads Azure Service Bus queue messages in receive-and-delete mode. Whenever a worker container restarts mid-job, that payment review is lost permanently.

**Which change prevents worker crashes from dropping uncompleted messages?**

- **A.** Lower the queue maximum delivery count to one
- **B.** Replace the Service Bus queue with Redis Pub/Sub
- **C.** Upgrade the namespace to allow 100-megabyte messages
- **D.** Switch to peek-lock mode and complete each message only after processing succeeds

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Lowering maximum delivery count moves failing messages to the dead-letter queue sooner, yet receive-and-delete still drops messages before completion.
- **Option B (Incorrect):** Redis Pub/Sub is fire-and-forget and offers even less durability when workers disconnect.
- **Option C (Incorrect):** Larger message payloads do not change delivery acknowledgments when a worker crashes mid-job.
- **Option D (Correct):** Peek-lock hides the message while a worker processes it and returns it automatically to the queue if the worker crashes before completing it.

---

## Question 47 (`D4.2.2`)

**Objective:** D4.2.2 — Write KQL queries to analyze logs and metrics

Oakhaven Health's operations team needs an interactive dashboard for live Application Insights latency charts plus automated paging whenever p95 triage latency stays over two seconds for ten minutes.

**Which Azure Monitor combination delivers both capabilities?**

- **A.** Container Apps dynamic sessions and Kubernetes ConfigMaps
- **B.** Key Vault soft-delete policies and Cosmos DB composite indexes
- **C.** An Azure Workbook for live KQL views and a scheduled query alert wired to an Action Group
- **D.** Event Grid CloudEvents and Service Bus dead-letter queues

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Dynamic sessions isolate code execution and ConfigMaps store cluster settings, offering neither dashboards nor automated paging.
- **Option B (Incorrect):** Key Vault policies and Cosmos DB indexes govern security and database queries rather than operational alerting.
- **Option C (Correct):** Azure Workbooks turn KQL queries into interactive operational reports, while scheduled query alerts evaluate KQL on a cadence and page engineers via an Action Group.
- **Option D (Incorrect):** Event Grid and Service Bus route application messages rather than evaluating Application Insights KQL thresholds.

---

## Question 48 (`D2.2.3`)

**Objective:** D2.2.3 — Implement indexing strategies, including optimizing query latency and reducing pgvector compute overhead

Tidewater Marine rebuilds a mostly static archive of two million vessel logs weekly on a memory-limited PostgreSQL server where HNSW builds take too long and exhaust memory.

**Which pgvector index lowers build time and memory use, and how should it be tuned?**

- **A.** Drop all vector indexes because sequential scans use less compute at two million rows
- **B.** Create an HNSW index before loading any rows and shrink shared buffers to zero
- **C.** Move the archive to Redis Pub/Sub to avoid PostgreSQL indexing altogether
- **D.** Use an IVFFlat index created after bulk loading data, and tune lists and query-time probes

**Correct Answer:** Option D

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Sequential scans compare every vector on each query and create heavy compute latency across two million rows.
- **Option B (Incorrect):** Shrinking shared buffers starves PostgreSQL memory, and HNSW still requires more memory and build time than IVFFlat.
- **Option C (Incorrect):** Redis Pub/Sub is an ephemeral broadcast channel and cannot store or query a two-million-row archive.
- **Option D (Correct):** IVFFlat clusters vectors using less memory and faster build times on static bulk-loaded datasets, provided you build it after loading and tune lists and probes.

---

## Question 49 (`D3.1.2`)

**Objective:** D3.1.2 — Implement event-driven workflows by using Azure Event Grid, including filters, custom events, and retries

Aldergrid Energy's billing webhook goes offline for forty minutes during maintenance while an Azure Event Grid custom topic keeps publishing CloudEvents.

**How does Azure Event Grid handle event delivery during that forty-minute outage by default?**

- **A.** Event Grid retries delivery with exponential backoff for up to twenty-four hours or thirty attempts
- **B.** Event Grid drops every event permanently after the first failed HTTP post
- **C.** Event Grid blocks the publisher from sending new events until the webhook recovers
- **D.** Event Grid moves failed events into a Service Bus dead-letter queue automatically

**Correct Answer:** Option A

**Option-by-Option Breakdown:**

- **Option A (Correct):** Event Grid handles transient endpoint outages with built-in exponential backoff retries spanning up to twenty-four hours or thirty attempts.
- **Option B (Incorrect):** Event Grid never discards events on a single transient failure because automatic retry delivery is enabled by default.
- **Option C (Incorrect):** Publishers remain decoupled from downstream webhooks and continue emitting events without blocking.
- **Option D (Incorrect):** Event Grid supports optional dead-lettering to Blob Storage when configured, rather than writing automatically into Service Bus.

---

## Question 50 (`D4.1.2`)

**Objective:** D4.1.2 — Store and retrieve app configuration information by using Azure App Configuration

Kestrel BioLabs shares one Azure App Configuration store across development and production. Production overrides only two surcharge thresholds while inheriting thirty shared defaults, and the app needs read-only access.

**How should Kestrel structure labels and RBAC permissions in App Configuration?**

- **A.** Duplicate all thirty-two keys under every environment label and grant App Configuration Data Owner
- **B.** Store production thresholds as separate Key Vault secrets and remove App Configuration
- **C.** Keep shared defaults unlabeled, override only the two keys with a prod label, and grant App Configuration Data Reader
- **D.** Hardcode the thirty defaults in the Dockerfile and keep only feature flags in App Configuration

**Correct Answer:** Option C

**Option-by-Option Breakdown:**

- **Option A (Incorrect):** Duplicating every default invites configuration drift, and Data Owner grants write privileges that a read-only runtime app should not hold.
- **Option B (Incorrect):** Thresholds are non-secret configuration values, so moving them to Key Vault sacrifices centralized label layering.
- **Option C (Correct):** Loading unlabeled defaults first and layering the prod configuration label overrides only changed keys cleanly, while App Configuration Data Reader enforces least privilege.
- **Option D (Incorrect):** Hardcoding defaults inside a Dockerfile forces image rebuilds whenever a shared setting changes.

---
