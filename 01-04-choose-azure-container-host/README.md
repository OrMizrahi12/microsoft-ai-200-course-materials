# Lesson 01-04: Where containers run on Azure: App Service, Container Apps, or AKS?

This lesson kit accompanies **Exam AI-200: Developing AI Cloud Solutions on Azure — Module 1, Lesson 4**. It contains the side-by-side deployment comparison, Kubernetes manifest example, container hosting decision matrix, and the Module 1 solo task.

## Included Files

- `deploy-compare.sh` — Side-by-side Azure CLI deployment commands contrasting an always-on Azure App Service plan (`--plan asp-coppergate-web`) against an Azure Container Apps burst worker (`--min-replicas 0`, `--max-replicas 10`, `--revisions-mode multiple`).
- `aks-inference.yaml` — Compact 20-line Kubernetes `Deployment` manifest showing `replicas: 2`, a GPU `nodeSelector` (`accelerator: nvidia-gpu`), and durable storage (`volumeMounts` at `/models`). Substitute your own `$ACR_NAME` registry host before applying to a cluster.
- `container-host-decision-matrix.md` — The 19-word decision rule, side-by-side comparison across Azure App Service, Azure Container Apps, and Azure Kubernetes Service (AKS), Coppergate Freight reference mapping, and the two flip boundaries.
- `module-1-solo-task.md` — The Module 1 solo task instructions, three starter workloads to classify, and self-check answers.

## Module 1 Solo Task

In your own `~/coppergate/triage-api` project, update `APP_VERSION` in `app.py` to `"v1.2"`, run your multi-step `acr-task.yaml` pipeline with `az acr run --registry "$ACR_NAME" --file acr-task.yaml --set tag=v1.2 .`, lock `triage-api:v1.2` with `--write-enabled false --delete-enabled false`, confirm the lock with `az acr repository show --name "$ACR_NAME" --image triage-api:v1.2 --query "{tag:name, digest:digest, write:changeableAttributes.writeEnabled}" -o yaml`, and then use `container-host-decision-matrix.md` to classify the three starter workloads in `module-1-solo-task.md` with a one-sentence reason for each; you are done when your terminal shows `tag: v1.2` with `write: false` beside your three host choices.
