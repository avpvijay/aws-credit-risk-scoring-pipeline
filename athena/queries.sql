-- Top risky applicants (toy score)
SELECT applicant_id, risk_score, loan_amount, late_payments, debt_to_income, part_date
FROM creditrisk_db.risk_scores
ORDER BY risk_score DESC
LIMIT 20;

-- Daily volume
SELECT part_date, count(*) AS records
FROM creditrisk_db.risk_scores
GROUP BY part_date
ORDER BY part_date DESC;

-- Simple DQ: null counts per column
SELECT
  SUM(CASE WHEN applicant_id IS NULL THEN 1 ELSE 0 END) AS null_applicant_id,
  SUM(CASE WHEN loan_amount IS NULL THEN 1 ELSE 0 END) AS null_loan_amount,
  SUM(CASE WHEN risk_score IS NULL THEN 1 ELSE 0 END) AS null_risk_score
FROM creditrisk_db.risk_scores
WHERE part_date = date_format(current_date, '%Y-%m-%d');
