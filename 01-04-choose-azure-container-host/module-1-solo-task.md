# Module 1 Solo Task: Lock a Custom Release and Classify Three Workloads

In your own `~/coppergate/triage-api` project, update `APP_VERSION` in `app.py` to `"v1.2"`, run your multi-step `acr-task.yaml` pipeline with `az acr run --registry "$ACR_NAME" --file acr-task.yaml --set tag=v1.2 .`, lock `triage-api:v1.2` with `--write-enabled false --delete-enabled false`, confirm the lock with `az acr repository show --name "$ACR_NAME" --image triage-api:v1.2 --query "{tag:name, digest:digest, write:changeableAttributes.writeEnabled}" -o yaml`, and then use `container-host-decision-matrix.md` to classify the three workloads below with a one-sentence reason for each; you are done when your terminal shows `tag: v1.2` with `write: false` and your notes match each workload to its Azure container host.

## Workloads to Classify

1. **Internal Customs Policy Portal**: used steadily Monday through Friday by 40 brokers, exposes a single FastAPI web interface with a small local lookup sidecar, and must require minimal operations overhead.
2. **Overnight Invoice OCR Worker**: sits completely idle 20 hours a day, receives sudden waves of 500 PDFs from a queue twice a day, and must scale back to zero to stay under budget without managing cluster nodes.
3. **Custom Vision Grading Model**: requires dedicated GPU worker nodes, custom Kubernetes network policies, and durable shared disk volumes mounted across pod restarts.

## Self-Check Answers (verify after writing your own)

1. **Azure App Service** — steady web API plus a local sidecar with minimal operations overhead.
2. **Azure Container Apps** — bursts on queue load and scales to zero during idle hours with zero cluster management.
3. **Azure Kubernetes Service (AKS)** — requires explicit GPU node control, custom network policies, and persistent storage mounts in Kubernetes YAML.
