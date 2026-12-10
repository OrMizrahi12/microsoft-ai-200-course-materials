# Lesson 02-04: Module 2 review and container hosting drill

This lesson kit accompanies **Exam AI-200: Developing AI Cloud Solutions on Azure — Module 2, Lesson 4**. It brings together the complete Coppergate Freight Platform v2 managed container reference (cloud builds, immutable image locks, passwordless Managed Identity `AcrPull`, secret-free runtime application settings, two-stream container logs, and private `SITECONTAINERS` localhost sidecar scoring) alongside the Module 2 solo task.

## Included Files

- `module-2-summary-sheet.md` — Quick-reference architecture diagram for Coppergate Freight Platform v2, core Azure CLI commands across `D1.1.1`–`D1.1.3`, the HTTP `503` two-stream startup log triage table (`default_docker.log` vs `docker.log`), and the Exam AI-200 Domain 1.1 decision rules and common traps.
- `module-2-solo-task.md` — Full Module 2 solo task walkthrough, five-command verification checklist, expected end screen indicators, self-check reasoning answers, and cost-control teardown commands.

## Module 2 Solo Task

In your own `~/coppergate/triage-api` project (using your `rg-coppergate` resource group and private `$ACR_NAME`), build a clean secret-free `triage-api:v2.1` main image and a companion `tariff-scorer:v1.1` sidecar image with `MODEL_VERSION="tariff-risk-v1.1"`, apply an image lock (`--write-enabled false --delete-enabled false`) to both tags in Azure Container Registry, deploy the two-container pair in `SITECONTAINERS` mode onto your own Linux `B1` Azure App Service instance using a system-assigned Managed Identity granted registry-scoped `AcrPull` (with `adminUserEnabled: false`) and runtime application settings (`WEBSITES_PORT=8000`, `CUSTOMS_RULE_KEY`, `SCORER_URL=http://127.0.0.1:8001/score`), and verify live HTTPS `/triage` on manifest `CG-4821` alongside public `/score` isolation; you are done when your terminal shows live `/triage` JSON containing `"model_version": "tariff-risk-v1.1"` and single-digit `"sidecar_ms"`, `public_score_status: 404`, and `write: false` on both locked tags (`triage-api:v2.1` and `tariff-scorer:v1.1`), followed by tearing down the App Service web app and plan while keeping your private ACR intact.
