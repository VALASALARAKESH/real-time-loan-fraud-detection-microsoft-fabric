-- Serialize pipeline runs. Staging must contain the validated complete input history.
-- Insert-only example for immutable submissions. Conflicting IDs fail, rather than silently update.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF EXISTS (SELECT 1 FROM REVIEW_STAGE.APPLICATIONS s JOIN REVIEW.FACT_APPLICATION f ON s.application_id=f.application_id
 WHERE s.event_id<>f.event_id OR s.customer_id<>f.customer_id OR s.application_ts<>f.application_ts OR s.device_id<>f.device_id OR s.requested_amount<>f.requested_amount OR ISNULL(s.device_type,'')<>ISNULL(f.device_type,''))
BEGIN
 THROW 50001, 'Conflicting previously loaded application', 1;
END;
INSERT INTO REVIEW.FACT_APPLICATION
(application_id,event_id,customer_id,application_ts,device_id,device_type,requested_amount,bureau_report_date,credit_score,active_loans,review_required,review_reason)
SELECT a.application_id,a.event_id,a.customer_id,a.application_ts,a.device_id,a.device_type,a.requested_amount,b.report_date,b.credit_score,b.active_loans,
 CASE WHEN a.device_type IS NULL OR a.device_type NOT IN ('ANDROID','IOS','WEB') THEN 1 ELSE 0 END,
 CASE WHEN a.device_type IS NULL OR a.device_type NOT IN ('ANDROID','IOS','WEB') THEN 'device_metadata_review' ELSE NULL END
FROM REVIEW_STAGE.APPLICATIONS a
OUTER APPLY (SELECT TOP (1) report_date,credit_score,active_loans FROM REVIEW_STAGE.BUREAU b
 WHERE b.customer_id=a.customer_id AND b.report_date<CAST(a.application_ts AS date) ORDER BY b.report_date DESC) b
WHERE NOT EXISTS (SELECT 1 FROM REVIEW.FACT_APPLICATION f WHERE f.application_id=a.application_id);
COMMIT;
-- Bureau corrections and late events require a separate versioned reconciliation process.
