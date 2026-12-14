-- Expect zero rows in each result.
SELECT application_id,COUNT(*) n FROM REVIEW.FACT_APPLICATION GROUP BY application_id HAVING COUNT(*)>1;
SELECT * FROM REVIEW.FACT_APPLICATION WHERE bureau_report_date>=CAST(application_ts AS date);
SELECT * FROM REVIEW.FACT_APPLICATION WHERE requested_amount<=0 OR (review_required=1 AND review_reason IS NULL);
