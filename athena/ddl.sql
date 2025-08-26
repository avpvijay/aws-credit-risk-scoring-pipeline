-- Point your Athena query result location first (Settings).
CREATE DATABASE IF NOT EXISTS creditrisk_db;

-- External table over curated Parquet
CREATE EXTERNAL TABLE IF NOT EXISTS creditrisk_db.risk_scores (
  applicant_id string,
  loan_amount double,
  late_payments int,
  debt_to_income double,
  age int,
  income double,
  credit_history_years double,
  risk_score double
)
PARTITIONED BY (part_date string)
STORED AS PARQUET
LOCATION 's3://crp-curated-<acct>-<region>/creditrisk/'
TBLPROPERTIES ('parquet.compression'='SNAPPY');

MSCK REPAIR TABLE creditrisk_db.risk_scores;  -- or use Glue Crawler
