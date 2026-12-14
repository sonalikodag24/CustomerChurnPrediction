-- Customer and value quality checks for a loaded customers table.
-- The same concepts apply to the original CSV before database import.

SELECT
  COUNT(*) AS total_rows,
  SUM(CASE WHEN customer_id IS NULL OR TRIM(customer_id) = '' THEN 1 ELSE 0 END) AS missing_customer_ids,
  SUM(CASE WHEN tenure < 0 THEN 1 ELSE 0 END) AS invalid_tenures,
  SUM(CASE WHEN monthly_charges < 0 THEN 1 ELSE 0 END) AS invalid_monthly_charges,
  SUM(CASE WHEN total_charges < 0 THEN 1 ELSE 0 END) AS invalid_total_charges
FROM customers;

SELECT customer_id, COUNT(*) AS duplicate_count
FROM customers
GROUP BY customer_id
HAVING COUNT(*) > 1;
