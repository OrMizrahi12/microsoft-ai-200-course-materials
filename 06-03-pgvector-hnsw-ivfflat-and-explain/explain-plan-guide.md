# EXPLAIN ANALYZE & pgvector Index Tuning Guide

Use this reference sheet whenever you diagnose vector query latency, missing rows under selective `WHERE` filters, or index trade-offs in Azure Database for PostgreSQL (`pgvector`).

---

## 1. Reading `EXPLAIN (ANALYZE, BUFFERS)` on vector queries

Always run `EXPLAIN (ANALYZE, BUFFERS)` — plain `EXPLAIN` only shows planner estimates and never executes the query or reveals dropped rows.

| Plan field | What it tells you | Healthy vs warning sign |
|---|---|---|
| `Seq Scan on <table>` | PostgreSQL scanned every row in the table and ran a `Top-N Heap Sort` | Expected with no index or on tiny tables; warning on large tables if a vector index exists |
| `Index Scan using <idx>` | PostgreSQL walked your HNSW or IVFFlat vector index in distance order | Confirm the index name matches your expected full or partial vector index |
| `Bitmap Index Scan` / `Bitmap Heap Scan` | PostgreSQL used a B-tree index on metadata columns first, then sorted matching rows by vector distance | Ideal when a rare ad-hoc filter leaves only a few dozen matching rows |
| `Rows Removed by Filter` | Number of candidate rows fetched from the scan and then discarded by your `WHERE` clause | On HNSW with `ef_search = 40` and `iterative_scan = off`, `Rows Removed by Filter: 40` with `actual rows=0` proves **post-filter starvation** |
| `Buffers: shared hit=... read=...` | 8 KB pages served from PostgreSQL RAM (`hit`) versus disk (`read`) | High `read` counts mean your index or table no longer fits comfortably in RAM |
| `Execution Time: ... ms` | Real wall-clock query execution duration inside PostgreSQL | Compare warm runs (second execution) against your p95 latency target |

---

## 2. Why filtered HNSW queries can return fewer than `k` rows

1. By default (`hnsw.ef_search = 40`, `hnsw.iterative_scan = off`), `pgvector` traverses the HNSW graph **globally** without evaluating your SQL `WHERE` predicate inside the graph.
2. It hands at most `ef_search` (40) nearest neighbors back to PostgreSQL.
3. PostgreSQL applies `WHERE port_code = 'RTM' AND cold_chain AND effective_to >= CURRENT_DATE` **after** the graph fetch (post-filtering).
4. If 40+ non-matching rows sit closer to the query vector than your valid matches, PostgreSQL discards all 40 and **silently returns 0 rows instead of `LIMIT 5` — with zero error**.

### Three production fixes

1. **Iterative index scans (`pgvector 0.8+`, recommended for dynamic filters):**
   - `SET LOCAL hnsw.iterative_scan = 'strict_order';` (exact distance order) or `'relaxed_order'` (faster, slightly relaxed ordering; optionally re-sort in an outer query).
   - `pgvector` automatically walks deeper into the graph until `LIMIT k` survives the `WHERE` filter (bounded by `hnsw.max_scan_tuples`, default `20000`).
   - On older `pgvector 0.7.x` servers without iterative scans, raise `SET LOCAL hnsw.ef_search = ...` per transaction to cover the decoy neighborhood.
2. **Partial HNSW index (fastest & smallest RAM for fixed hot filters):**
   - `CREATE INDEX idx_clauses_rtm_cold_hnsw ON tariff_clauses USING hnsw (embedding vector_cosine_ops) WHERE port_code = 'RTM' AND cold_chain = true;`
   - Uses only **IMMUTABLE** predicates (PostgreSQL rejects `CURRENT_DATE` inside a partial index `WHERE` clause).
   - Shrinks the graph to only matching rows, cutting index memory dramatically and keeping `Rows Removed by Filter` near zero.
3. **Composite B-tree pre-filter (best for ultra-selective ad-hoc filters):**
   - `CREATE INDEX idx_clauses_meta ON tariff_clauses (port_code, cold_chain, effective_to);`
   - When a filter isolates a tiny slice (for example, tens of rows out of millions), PostgreSQL can use a `Bitmap Index Scan` on the B-tree and compute exact cosine distance only on those surviving rows.

---

## 3. HNSW vs IVFFlat parameter & trade-off matrix

| Dimension | HNSW (`USING hnsw`) | IVFFlat (`USING ivfflat`) |
|---|---|---|
| Structure | Multi-layer navigable small-world graph | Inverted file of k-means Voronoi clusters (`lists`) |
| Build time | Slower (raise `maintenance_work_mem` on large loads) | Faster |
| Memory footprint | Higher (needs enough RAM to avoid disk thrashing) | Lower |
| Query speed & recall | Fastest queries and high recall out of the box | Good when `lists` and `probes` are tuned together |
| Incremental inserts / updates | Handles live inserts cleanly; can be created on an empty table | **Must build AFTER loading data**; rebuild if vector distribution shifts |
| Build parameters | `m` (default `16`, links per node), `ef_construction` (default `64`, build search width) | `lists` (rule of thumb: `rows / 1000` up to 1M rows, or `sqrt(rows)` for smaller tables) |
| Query-time tuning | `hnsw.ef_search` (default `40`), `hnsw.iterative_scan` (`off` / `relaxed_order` / `strict_order`), `hnsw.max_scan_tuples` | `ivfflat.probes` (default `1`; start near `sqrt(lists)`), `ivfflat.iterative_scan`, `ivfflat.max_probes` |
| Operator classes | `vector_cosine_ops` (`<=>`), `vector_l2_ops` (`<->`), `vector_ip_ops` (`<#>`) | `vector_cosine_ops` (`<=>`), `vector_l2_ops` (`<->`), `vector_ip_ops` (`<#>`) |

> **Operator class rule:** An index created with `vector_cosine_ops` only accelerates `<=>` (cosine distance) queries. Always match the index operator class to the distance operator in your `ORDER BY` clause.
