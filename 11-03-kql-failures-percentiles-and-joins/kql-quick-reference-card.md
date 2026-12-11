# KQL Quick-Reference Card: Application Insights & Log Analytics (Exam AI-200)

Concise operator, schema, percentile, and cross-table join reference for **Lesson 11-03: Write KQL queries to investigate failures, latency percentiles, and dependencies** (objective `D4.2.2`).

---

## 1. Core KQL Pipe Order (Filter First, Summarize or Join Next)

Kusto Query Language (KQL) reads top-to-bottom through pipe (`|`) stages. Always put time and selective `where` filters **first** to minimize scanned data and prevent slow joins.

| Operator | Job | Example |
|---|---|---|
| `where` | Filter rows early (always time-filter first) | `\| where timestamp > ago(2h) and success == false` |
| `extend` | Compute derived columns while keeping existing ones | `\| extend mid = tostring(customDimensions["manifest.id"])` |
| `project` | Keep, rename, or compute only needed output columns | `\| project op8 = substring(operation_Id, 0, 8), name, duration` |
| `summarize` | Aggregate rows into counts, averages, or percentiles | `\| summarize total = sum(itemCount), p95 = percentile(duration, 95)` |
| `join` | Correlate rows across two tables on `operation_Id` | `\| join kind=inner (dependencies \| where timestamp > ago(2h)) on operation_Id` |
| `top` / `order by` | Sort and cap output rows | `\| top 5 by req_ms desc` |
| `take` / `limit` | Return an arbitrary cap of `N` rows for quick inspection | `\| take 10` |
| `bin()` | Bucket timestamps for time-series trends | `by bin(timestamp, 5m), cloud_RoleName` |
| `render` | Plot results inside the Azure portal Logs blade | `\| render timechart` or `\| render barchart` |

---

## 2. Application Insights Schema vs Log Analytics Workspace (`App*`) Schema

Workspace-based Application Insights stores telemetry inside Log Analytics, so **the same data appears under two table/column schemas depending on where you query it**:

| Concept | Application Insights Resource (`Logs` / `az monitor app-insights query`) | Log Analytics Workspace (`Logs` / `az monitor log-analytics query`) |
|---|---|---|
| Incoming HTTP / consumer requests | `requests` | `AppRequests` |
| Outbound DB / HTTP / queue calls | `dependencies` | `AppDependencies` |
| Recorded exceptions | `exceptions` | `AppExceptions` |
| Application log messages | `traces` | `AppTraces` |
| Custom metrics | `customMetrics` | `AppMetrics` |
| Availability tests | `availabilityResults` | `AppAvailabilityResults` |
| Event timestamp | `timestamp` | `TimeGenerated` |
| Duration (milliseconds) | `duration` | `DurationMs` |
| Distributed trace join key | `operation_Id` | `OperationId` |
| Service name (`OTEL_SERVICE_NAME`) | `cloud_RoleName` | `AppRoleName` |
| Custom span/log attributes | `customDimensions` | `Properties` |
| HTTP / dependency status | `resultCode`, `success` | `ResultCode`, `Success` |
| Sampling weight | `itemCount` | `ItemCount` |
| Exception type & message | `type`, `outerMessage` | `ExceptionType`, `OuterMessage` |
| Log severity (`0`..`4`) & text | `severityLevel`, `message` | `SeverityLevel`, `Message` |

> **Exam tip:** `severityLevel` values are `0` = Verbose, `1` = Information, `2` = Warning, `3` = Error, `4` = Critical.

---

## 3. Averages vs Latency Percentiles (`avg` vs `percentiles`)

When 88–95% of traffic is fast (`~40 ms`) and a minority of requests stall (`~2,350 ms`), **`avg(duration)` stays deceptively low** while tail percentiles expose the SLA breach immediately:

```kusto
requests
| where timestamp > ago(2h)
| summarize
    total   = sum(itemCount),
    avg_ms  = round(avg(duration), 0),
    (p50, p95, p99) = percentiles(duration, 50, 95, 99),
    failed  = countif(success == false)
    by cloud_RoleName
```

- **`p50` (median):** Half of all requests finish faster than this value.
- **`p95`:** 95% of requests finish within this duration — the standard SLA metric for catching tail latency before users complain.
- **`p99`:** The slowest 1% — exposes rare cold starts, locks, or downstream timeouts.
- **`sum(itemCount)` vs `count()`:** Always use `sum(itemCount)` for total request volume when telemetry sampling is active; `count()` counts only stored rows!

---

## 4. Choosing the Right `join` Kind on `operation_Id`

| Join Kind | Behavior | When to Use on Telemetry |
|---|---|---|
| `join kind=inner` | Keeps **every** matching pair across both tables | Correlating slow/failed `requests` with all matching `dependencies` or `exceptions` on `operation_Id` |
| `join kind=leftouter` | Keeps **all** left-side rows, filling blanks when right side has no match | Adding optional `traces` (warning logs) to failed `requests` without losing failures that emitted no log line |
| `join kind=innerunique` *(KQL default if omitted!)* | Deduplicates the left table on the join key before matching | **Avoid for multi-span traces!** Always write `kind=inner` or `kind=leftouter` explicitly |
| `join kind=leftanti` | Keeps left-side rows that have **zero** matches on the right | Finding failed `requests` that recorded no `exceptions` row |

### Preventing Column Collisions on Joins
Both `requests` and `dependencies` share columns named `name`, `duration`, and `success`. Project and rename the right-side subquery before joining:

```kusto
requests
| where timestamp > ago(2h) and (duration > 1000 or success == false)
| extend mid = tostring(customDimensions["manifest.id"]), req_ms = round(duration, 0)
| join kind=inner (
    dependencies
    | where timestamp > ago(2h)
    | project operation_Id, dep = name, dep_ms = round(duration, 0), ok = success
) on operation_Id
| project op8 = substring(operation_Id, 0, 8), mid, req_ms, dep, dep_ms, ok
| top 5 by req_ms desc
```

---

## 5. Classic Exam AI-200 (`D4.2.2`) Traps

1. **Trusting `avg(duration)` alone:** A green average (`~300 ms`) can hide a `2,300+ ms` `p95` tail failure affecting 5–10% of high-value requests. Always pair `avg()` with `percentiles(duration, 50, 95, 99)`.
2. **Using `count()` under sampling:** When fixed-percentage or rate-limited sampling is enabled, `count()` undercounts traffic; use `sum(itemCount)` (and `sumif(itemCount, success == false)` for sampling-adjusted failures).
3. **Omitting `kind=inner` on a `join`:** KQL defaults to `innerunique`, which silently drops duplicate left-side rows. Specify `kind=inner` for matched spans or `kind=leftouter` when right-side logs are optional.
4. **Joining before filtering:** Always apply `where timestamp > ago(...)` and selective predicates on **both** sides of the join to stay fast and avoid query memory limits.
5. **Mixing classic vs workspace table names:** Querying `requests` inside a Log Analytics workspace fails — use `AppRequests` (`TimeGenerated`, `OperationId`, `DurationMs`) in Log Analytics, and `requests` (`timestamp`, `operation_Id`, `duration`) in Application Insights.
6. **Switching to KQL mode in the Azure portal:** Application Insights **Logs** may open in **Simple mode**; switch the query bar selector to **KQL mode** before pasting multi-stage pipe queries.
