# Azure Lab Cost-Control Guide

Live cloud practice in this course is designed to cost roughly **$10 to $15 total** across all 11 modules on a pay-as-you-go Azure subscription—or **$0** if you are using a new Azure Free Account ($200 30-day credit).

The key is choosing the lowest working tier for every service and deleting hourly resources as soon as you finish each module.

## Core Cost-Control Rules

1. **Keep everything in one dedicated resource group** (for example, `rg-coppergate`) in a single region (`swedencentral`, or another supported region near you). One resource group makes cleanup fast and prevents forgotten resources.
2. **Set a $20 monthly Azure Budget alert** in Cost Management on day one so Azure emails you at 50%, 80%, and 100% of your cap.
3. **Never leave hourly compute or database servers running overnight.** Services like AKS nodes, PostgreSQL Flexible Server, and Azure Managed Redis bill per hour while provisioned.
4. **Always clean up at module boundaries.** Each module's closing step lists the exact CLI teardown command for hourly services used in that module.

## Lowest Working Tiers Used in This Course

| Service | Course Lab Tier | Billing Model | Teardown Rule |
|---|---|---|---|
| **Azure Container Registry (ACR)** | Basic | ~$0.17 / day | Keep across Domain 1 or delete after Module 4 |
| **Azure App Service** | Basic B1 (Linux) | Hourly while plan exists | Delete App Service Plan at end of Module 2 |
| **Azure Container Apps** | Consumption (scale to zero) | Pay per active vCPU-second (free monthly grant) | Scale min replicas to `0`; delete after Module 3 |
| **Azure Kubernetes Service (AKS)** | Free control plane + 1 small VM node | Hourly VM cost while running | **Delete or stop cluster immediately after Module 4** |
| **Azure Cosmos DB for NoSQL** | Serverless | Pay per million RUs (pennies for lab traffic) | Delete after Module 5 |
| **Azure Database for PostgreSQL** | Flexible Server Burstable (`Standard_B1ms`) | Hourly while running | **Stop or delete immediately after Module 6** |
| **Azure Managed Redis** | `Balanced_B0` (lowest vector-capable tier) | Hourly while provisioned | **Delete immediately after Module 7** |
| **Azure Service Bus** | Standard (for topics + DLQ) | ~$0.015 / hour (~$0.35 / day) | Delete after Module 8 |
| **Azure Event Grid** | Pay-per-operation | Free monthly operations grant | Delete topic/subscription after Module 8 |
| **Azure Functions** | Consumption / Flex Consumption | Pay per execution (free monthly grant) | Delete Function App after Module 9 |
| **Azure Web PubSub** | Free tier | $0 / month (up to 20 concurrent connections) | Delete after Module 9 |
| **Azure Key Vault** | Standard | Pay per 10,000 operations (pennies) | Delete (or purge if reusing name) after Module 10 |
| **Azure App Configuration** | Free tier | $0 / month (1,000 requests/day) | Delete after Module 10 |
| **Log Analytics & Application Insights** | Pay-as-you-go | Free 5 GB/month ingestion allowance | Delete entire `rg-coppergate` after Module 11 |

## Fast Cleanup Commands

Inspect everything currently running inside your lab resource group:

```bash
az resource list --resource-group rg-coppergate --output table
```

Stop a PostgreSQL Flexible Server if you are pausing between lessons in Module 6:

```bash
az postgres flexible-server stop --resource-group rg-coppergate --name <your-pg-server>
```

Delete a single hourly resource immediately after finishing its module:

```bash
az aks delete --resource-group rg-coppergate --name <your-aks-cluster> --yes --no-wait
```

Delete the entire lab resource group once you finish the course:

```bash
az group delete --name rg-coppergate --yes --no-wait
```

Always double-check **Resource groups** in the Azure portal after running a teardown command to verify no unexpected hourly resources remain active.
