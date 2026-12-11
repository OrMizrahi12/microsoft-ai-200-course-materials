# Cosmos DB Consistency Level Trade-Off Matrix

Reference sheet for Exam AI-200 and Coppergate Freight architecture decisions.
Levels are listed in exact order from strongest freshness to lowest cost and latency.

| Consistency Level | Freshness Guarantee | 1 KB Point Read Cost | Write & Region Constraints | Best Fit Workload |
|---|---|---|---|---|
| **Strong** | Linearizable: every read sees the latest committed write globally | **2.00 RU** (2-replica quorum) | Single write region only; highest write latency across geo-replicas | Financial balances, strict inventory locks, compliance ledgers |
| **Bounded Staleness** | Reads lag behind writes by at most *K* versions or *T* seconds; global order preserved | **2.00 RU** (2-replica quorum) | Supports multi-region reads with bounded lag | Collaborative dashboards, global leaderboards, stock tickers |
| **Session** *(Default)* | Read-your-own-writes, monotonic reads, and monotonic writes per client session token | **1.00 RU** (1 replica) | Multi-region friendly; low latency | User-facing APIs, interactive customs triage (`CG-4821`), AI agent chat sessions |
| **Consistent Prefix** | Reads never see out-of-order writes, though they may lag slightly behind the latest write | **1.00 RU** (1 replica) | Multi-region friendly; low latency | Ordered activity feeds, shipment status timelines, comment threads |
| **Eventual** | No ordering guarantee; replicas converge over time if no new writes occur | **1.00 RU** (1 replica) | Lowest latency and highest availability | Aggregate counters, non-critical telemetry rollups, view counts |

## Two Rules to Remember

1. **Account default sets the ceiling:** A client (`CosmosClient(..., consistency_level=...)`) can **relax** consistency to a weaker level than the account default to cut read RUs in half, but Azure Cosmos DB rejects any request asking for a *stronger* level than the account default (HTTP 400).
2. **Start with `Session` unless a hard requirement demands otherwise:** Turning on `Strong` "just to be safe" immediately doubles every read RU charge (`1.00 RU` -> `2.00 RU`) and blocks multi-region writes.
