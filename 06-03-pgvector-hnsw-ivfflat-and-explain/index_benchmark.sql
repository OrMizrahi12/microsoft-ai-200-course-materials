SET client_min_messages = warning;
CREATE INDEX IF NOT EXISTS idx_clauses_hnsw
  ON tariff_clauses USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_clauses_rtm_cold_hnsw
  ON tariff_clauses USING hnsw (embedding vector_cosine_ops)
  WITH (m = 8, ef_construction = 32)
  WHERE port_code = 'RTM' AND cold_chain = true;

CREATE INDEX IF NOT EXISTS idx_clauses_ivf
  ON tariff_clauses USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);

ANALYZE tariff_clauses;

SELECT indexname, pg_size_pretty(pg_relation_size(indexname::regclass))
FROM pg_indexes
WHERE tablename = 'tariff_clauses' AND indexname LIKE 'idx_clauses_%'
ORDER BY pg_relation_size(indexname::regclass) DESC;
