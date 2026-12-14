# Original implementation review

The original source files are preserved under `reference/`. They are supplied for study, not safe deployment.

| Source issue | Consequence / proposed improvement |
|---|---|
| Hardcoded placeholder for Event Hubs primary key | Use environment/secret store and least privilege; no actual key is required for local tests |
| Generator emits CUST1 while bureau source CUST_1 | Explicit mapping, validated against source contract |
| IDs restart at EVT1/APP1 | Use stable unique run/event IDs; persist event IDs for retries |
| `Upper.py` uppercases the whole Python file | Breaks case-sensitive syntax and identifiers; do not execute |
| Original test script uses utcnow on a date object instance and limited date ranges | Incorrect date simulation; replacement uses UTC ISO timestamps |
| 149,999 sends at one second per iteration | Long-running workload, not a throughput benchmark |
| STAGE DDL starts with prose and queries a table before creating it | Fixed in optional staging script |
| Stage coordinate DECIMAL(5,2) loses precision | DECIMAL(10,6) in optional staging script |
| Bureau file repeated header and misspelled CUST_OMER_ID | Validate and normalize before loading |
| DIM_DATE has DDL but no population routine supplied | Populate full date spine prior to loading original fact |
| Customer MERGE overwrites attributes and clears current flag | Correct SCD2 requires closing old version and inserting new version atomically, with nonoverlapping intervals; optional serving example avoids this incomplete dimension |
| DATEDIFF(YEAR) uses current date rather than completed years at application date | Age can be inaccurate; use application date and birthday adjustment, only for authorized reporting |
| Device MERGE keys on device_id though table stores application_id | Reused device may lose application observations; use application/device observation grain |
| Credit join ignores report date | Select one authorized as-of report; distinguish missing/stale data, do not use later observations |
| Fact INSERT lacks unique application business key | Rerun duplicates; validate input and enforce uniqueness / idempotent loading |
| Original reason CASE omits one flag condition | Flag and reason may disagree |
| Generator requested amount max 1,000,000 and device types never UNKNOWN | Two original flag conditions will never trigger in generated data |
| Low credit score labelled fraud | Credit risk is not fraud. Do not use original flag as a fraud verdict or lending action |
| Gold views not schema-qualified and mixed with other statements | Define each view in correct schema and separate batches |
| Original KQL only samples/projects/counts | Add monitoring signals and configure alert workflow separately |
| Diagram omits credit_key and suggests dimension-to-dimension links | Logical star joins documented in README; original image preserved |

## Original bureau file audit
400 parseable records, one repeated header; 400 distinct customer IDs among parseable records. Scores range 389–980; eight exceed the illustrative 300–900 range (verify bureau-specific score contracts rather than assume universal range). Report dates span 2025-12-02 to 2027-01-05; 22 records have dates after 2026-12-14. Do not assume the entire file is available at application time. File provenance/synthetic status is not verified. The public-upload ZIP uses independently generated fictional bureau and event fixtures instead.

## Security and reporting
The original PBIX is a valid ZIP-format container with a report layout and embedded DataModel; opening the report and auditing the underlying embedded data was not performed. Dashboard screenshots contain names and loan counts. Keep them private until reviewed; do not force-add ignored private_assets to Git. Original screenshots of Fabric pipeline controls are preserved in assets. No real customer identity is used in the added sample fixtures. No fraud accuracy, SLA or business savings are claimed.
