USE churnshield_db;

SELECT COUNT(*) AS total_customers FROM customers;

SELECT
  COUNT(*) AS historical_churned_customers,
  ROUND(COALESCE(SUM(monthly_charges), 0), 2) AS historical_churn_monthly_revenue
FROM customers
WHERE historical_churn = 'Yes';

SELECT
  ROUND(AVG(monthly_charges), 2) AS average_monthly_charges
FROM customers;

SELECT
  risk_category,
  COUNT(*) AS customers
FROM (
  SELECT
    customer_id,
    risk_category,
    ROW_NUMBER() OVER (
      PARTITION BY customer_id
      ORDER BY created_at DESC
    ) AS row_number
  FROM predictions
) latest
WHERE row_number = 1
GROUP BY risk_category;
