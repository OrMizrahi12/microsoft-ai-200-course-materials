INSERT INTO tariff_clauses
SELECT 'CL-RTM-' || lpad(i::text,3,'0'), 'T-302', 'RTM', true,
  '2026-01-01'::date, '2030-12-31'::date, 'Rotterdam cold rule ' || i,
  ARRAY[0.50,0.48,0.36,0.30,0.46+(i%20)*0.012,(i%7)*0.025,0.05,0.05]
  ::real[]::vector FROM generate_series(3,100) i ON CONFLICT DO NOTHING;
INSERT INTO tariff_clauses
SELECT 'CL-DEC-' || lpad(i::text,3,'0'), 'T-302',
  CASE WHEN i%2=0 THEN 'HAM' ELSE 'RTM' END, i%2=0,
  '2026-01-01'::date, '2030-12-31'::date, 'Close non-match ' || i,
  ARRAY[0.64,0.56,0.40-(i%10)*0.004,0.34-(i%8)*0.004,(i%15)*0.012,
  (i%11)*0.015,0.01,0.01]::real[]::vector
FROM generate_series(1,397) i ON CONFLICT DO NOTHING;
INSERT INTO tariff_clauses
SELECT 'CL-ARC-' || lpad(i::text,4,'0'), 'T-303',
  (ARRAY['RTM','HAM','ANR','BRE','LEH'])[1+i%5], i%5<>0 AND i<=1250,
  '2026-01-01'::date, '2030-12-31'::date, 'EU archive clause ' || i,
  ARRAY[-0.2+0.3*sin(i*0.7),-0.2+0.3*cos(i*1.1),0.2*sin(i*1.7),
  0.2*cos(i*2.3),0.6*sin(i*0.31),0.6*cos(i*0.47),0.6*sin(i*0.83),
  0.6*cos(i*1.29)]::real[]::vector
FROM generate_series(1,9500) i ON CONFLICT DO NOTHING;
ANALYZE tariff_clauses;
