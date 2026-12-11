CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS tariff_clauses (
  clause_id TEXT PRIMARY KEY,
  tariff_code TEXT NOT NULL REFERENCES tariffs(tariff_code),
  port_code CHAR(3) NOT NULL, cold_chain BOOLEAN NOT NULL,
  effective_from DATE NOT NULL, effective_to DATE NOT NULL,
  clause_text TEXT NOT NULL, embedding vector(8) NOT NULL
);

INSERT INTO tariff_clauses VALUES
 ('CL-2025-RTM','T-302','RTM',true,'2025-01-01','2025-12-31',
  'Expired 2025 vaccine surcharge 4.5%','[0.64,0.56,0.38,0.32,0.14,0,0.10,0]'),
 ('CL-2026-HAM','T-302','HAM',true,'2026-01-01','2030-12-31',
  'Hamburg cold-chain inspection gate','[0.62,0.54,0.40,0.30,0,0.26,0,0]'),
 ('CL-2026-RTM','T-302','RTM',true,'2026-01-01','2030-12-31',
  'Active Rotterdam vaccine clearance','[0.54,0.50,0.40,0.34,0.42,0,0,0]'),
 ('CL-2026-RTM2','T-302','RTM',true,'2026-01-01','2030-12-31',
  'Rotterdam +2 to +8 C ferry cutoff','[0.40,0.62,0.34,0.20,0.54,0,0,0]'),
 ('CL-2026-DRY','T-303','RTM',false,'2026-01-01','2030-12-31',
  'Rotterdam ambient dry cargo rule','[0,0,0.34,0.32,0.36,0,0,0.80]')
ON CONFLICT (clause_id) DO NOTHING;
