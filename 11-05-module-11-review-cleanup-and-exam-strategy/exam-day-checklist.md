# Exam AI-200: Exam-Day Pacing & Open-Book Strategy Checklist

## Exam Snapshot (Official Microsoft Study Guide, 2026-10-30)
- Questions : 40-60 items (mixed choice, build list, case studies)
- Time      : 100 minutes without labs (120 minutes if labs appear)
- Passing   : 700 / 1000 (zero penalty for guessing - answer every item!)
- Open-book : Microsoft Learn split-screen (timer keeps running)

## Three-Pass 100-Minute Budget (~1.5 min / question)
- Pass 1 (Min  0-65): Answer confident items; eliminate distractors; flag
- Pass 2 (Min 65-90): Open Microsoft Learn ONLY for flagged exact lookups
- Pass 3 (Min 90-100): Lock every flagged item; verify zero blanks remain

## Four-Step Question Triage Loop
1. Read the LAST sentence first (exact requirement & constraint).
2. Spot the deciding feature (tier, RBAC role, push vs pull, SLA).
3. Cross out 2 wrong options by their misconception (B1-B20).
4. Flag & verify via Learn Ctrl+F ONLY if two options hinge on a flag/limit.

---


## 1. Official Exam Domain Weights & Study Priority

| Domain | Weight | Where Exam Traps Concentrate |
|---|---|---|
| **D2: Azure Data Management Services** *(heaviest!)* | **25–30%** | Cosmos DB point reads vs SQL, consistency RUs, Change Feed soft deletes, pgvector `<=>` vs `<->`, HNSW vs IVFFlat, `EXPLAIN ANALYZE`, PgBouncer, Redis TTL vs active invalidation, Pub/Sub vs Streams, RediSearch semantic cache. |
| **D1: Containerized Solutions on Azure** | **20–25%** | ACR immutable tags & locks, App Service `WEBSITES_PORT` & sidecars, ACA revisions/probes/KEDA/Dynamic Sessions, AKS manifests, Secret base64 vs Key Vault, PVC `Recreate`, 4-step `kubectl` ladder. |
| **D3: Connect to & Consume Azure Services** | **20–25%** | Service Bus queues/topics/filters/DLQ vs Event Grid CloudEvents/retries/blob DLQ, Flex Consumption (`FC1`) vs Classic Consumption (`Y1`), identity-based connections, MCP triggers, Durable deterministic replay, Web PubSub scoped groups. |
| **D4: Secure, Monitor & Troubleshoot** | **20–25%** | Key Vault RBAC & in-memory caching, versionless rotation & soft-delete/purge, App Config labels/flags/`keyvaultref+json` dual RBAC, OpenTelemetry `traceparent`, coherent sampling (`itemCount`), KQL `percentiles` & `join kind=inner`/`leftouter`, Workbooks vs Alerts (`5m`/`15m`, no `ago()`). |

---

## 2. Microsoft Learn Split-Screen Rules (Use Smart, Never Overuse!)

1. **What works inside the exam UI:**
   - Everything under `learn.microsoft.com` EXCEPT Q&A, Practice Assessments, and your personal profile (sign-in is disabled).
   - Multiple tabs are supported, and **`Ctrl+F` (Windows) / `Cmd+F` (Mac)** searches the active Learn page (not the exam question).
   - Closing the Learn pane resets your search history; external links (GitHub, blogs) are blocked.
2. **When to open Learn (GOOD uses — 45–90 seconds max):**
   - Verifying an exact **RBAC built-in role name** (`Monitoring Metrics Publisher` vs `Log Analytics Contributor`, `Key Vault Secrets User` vs `Officer`).
   - Confirming a **CLI flag or SKU limit** (Service Bus Standard 256 KB vs Premium 100 MB, Event Grid 30 attempts / 24 h, Flex Consumption memory tiers).
   - Checking an exact **KQL operator / table column** (`AppRequests` vs `requests`, `percentiles()`, `join kind=leftouter`).
3. **When NOT to open Learn (TIME TRAPS):**
   - Never search broad architecture questions before eliminating distractors — reading full docs on 20 questions will burn your 100-minute clock!
   - Always pick your best answer FIRST, click **Mark for Review**, and batch your Learn lookups in **Pass 2 (minutes 65–90)**.

---

## 3. Case Studies, Problem-Solution Sets & Unscheduled Breaks

- **Case studies:** Once you leave a case study section, you **cannot** return to its questions — complete all questions in the case study and review them before clicking Finish Case Study. Read the question first, then scan only the relevant case-study tab (Requirements / Technical Environment).
- **Problem-solution ("Does this meet the goal? Yes/No") sets:** You **cannot** go back once you advance. Answer carefully using the exact constraint in the prompt, and ignore whether previous items in the set were Yes or No.
- **Unscheduled breaks:**
  - 5 minutes of break buffer is built into the exam time, **but the exam clock keeps running** during your break.
  - **CRITICAL:** Once you start a break via the **Take a break** button, **every question you have already seen locks permanently** — even unanswered or marked-for-review questions! Finish and review all seen questions BEFORE starting any break.
- **Non-native English accommodation:** If English is not your primary language and the exam is not localized in your language, request the official **+30-minute ESL accommodation** before booking.
- **Practice the UI first:** Run Microsoft's official Exam Sandbox (`https://aka.ms/examdemo`) once before exam day so the timer, Mark for Review, and Learn split-screen feel second nature.

---

## 4. Final Self-Paced Readiness Roadmap (After Cloud Teardown!)

1. **Verify `$0.00/hr` cloud spend first:** Run `bash cleanup-coppergate.sh destroy` and confirm `rg_exists: false`, `deleted_kv: 0`, `deleted_appconfig: 0`, and `monthly_ongoing_spend: $0.00/hr`.
2. **Review `full-course-reference-sheet.md`:** Scan the 6 Coppergate models, look-alike rules, and all 20 broken beliefs (`B1`–`B20`) once end to end.
3. **Sit Extra Practice Exam Simulation 1 (`12-01`, 50 questions):** Treat it like real exam day (60-second turns, zero peeking). Score your weak domains and review every wrong-option rejection.
4. **Targeted 48-hour patch:** Re-read the exact sections of `full-course-reference-sheet.md` for any missed objectives (`D1`–`D4`).
5. **Sit Extra Practice Exam Simulation 2 (`12-02`, 50 disjoint edge-case questions):** Target **>= 80%** (comfortably above the 700/1000 passing mark) before scheduling your real Exam AI-200 seat!
6. **Optional Microsoft Learn Practice Assessment:** Run Microsoft's free official Practice Assessment (`aka.ms/AI200-PA`) as a final warm-up the day before your exam.
