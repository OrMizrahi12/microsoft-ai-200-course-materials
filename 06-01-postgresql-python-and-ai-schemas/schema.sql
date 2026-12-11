CREATE TABLE IF NOT EXISTS tariffs (
  tariff_code    TEXT PRIMARY KEY,
  hs_code        TEXT NOT NULL,
  surcharge_pct  NUMERIC(5,2) NOT NULL CHECK (surcharge_pct >= 0),
  cold_chain_req BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS shipments (
  manifest_id     TEXT PRIMARY KEY,
  port_code       CHAR(3) NOT NULL CHECK (port_code IN ('RTM', 'HAM', 'ANR')),
  tariff_code     TEXT NOT NULL CONSTRAINT fk_tariff
                  REFERENCES tariffs(tariff_code),
  cargo_value_usd INTEGER NOT NULL CHECK (cargo_value_usd > 0),
  metadata        JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_shipments_meta_gin
  ON shipments USING GIN (metadata);
