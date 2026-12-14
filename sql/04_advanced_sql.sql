USE churnshield_db;

WITH contract_churn AS (
  SELECT
    contract,
    COUNT(*) AS customers,
    SUM(CASE WHEN historical_churn = 'Yes' THEN 1 ELSE 0 END) AS churned
  FROM customers
  WHERE historical_churn IS NOT NULL
  GROUP BY contract
),
ranked AS (
  SELECT
    contract,
    customers,
    churned,
    RANK() OVER (ORDER BY churned * 1.0 / NULLIF(customers, 0) DESC) AS churn_rank
  FROM contract_churn
)
SELECT * FROM ranked;

SELECT
  customer_id,
  monthly_charges,
  historical_churn,
  NTILE(4) OVER (ORDER BY monthly_charges) AS charge_quartile
FROM customers;

SELECT
  customer_id,
  tenure,
  CASE
    WHEN tenure < 12 THEN '0-11 months'
    WHEN tenure < 24 THEN '12-23 months'
    WHEN tenure < 48 THEN '24-47 months'
    ELSE '48+ months'
  END AS tenure_segment
FROM customers;
