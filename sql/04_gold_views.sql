-- Each CREATE VIEW must be the first statement in its batch.
CREATE OR ALTER VIEW REVIEW.VW_DAILY_APPLICATIONS AS
SELECT CAST(application_ts AS date) application_date, COUNT_BIG(*) applications,
 SUM(CAST(review_required AS bigint)) review_candidates,
 SUM(CASE WHEN bureau_report_date IS NULL THEN CAST(1 AS bigint) ELSE 0 END) missing_bureau,
 SUM(requested_amount) requested_amount
FROM REVIEW.FACT_APPLICATION GROUP BY CAST(application_ts AS date);
GO
CREATE OR ALTER VIEW REVIEW.VW_APPLICATIONS_BY_DEVICE AS
SELECT COALESCE(device_type,'UNKNOWN') device_type, COUNT_BIG(*) applications,
 SUM(CAST(review_required AS bigint)) review_candidates
FROM REVIEW.FACT_APPLICATION GROUP BY COALESCE(device_type,'UNKNOWN');
GO
-- These counts are review candidates, not fraud outcomes or recognized financial revenue.
