USE churnshield_db;

SELECT
  COUNT(*) AS total_customers,
  SUM(CASE WHEN historical_churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
  ROUND(100 * AVG(CASE WHEN historical_churn = 'Yes' THEN 1 ELSE 0 END), 2) AS historical_churn_rate
FROM customers
WHERE historical_churn IS NOT NULL;

SELECT
  contract,
  COUNT(*) AS customers,
  SUM(CASE WHEN historical_churn = 'Yes' THEN 1 ELSE 0 END) AS churned,
  ROUND(100 * AVG(CASE WHEN historical_churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_rate
FROM customers
WHERE historical_churn IS NOT NULL
GROUP BY contract
ORDER BY churn_rate DESC;

SELECT
  payment_method,
  COUNT(*) AS customers,
  ROUND(100 * AVG(CASE WHEN historical_churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_rate
FROM customers
WHERE historical_churn IS NOT NULL
GROUP BY payment_method
ORDER BY churn_rate DESC;
