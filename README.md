# Real-Time Loan Fraud Detection Pipeline on Microsoft Fabric

> Azure Event Hubs · Fabric Eventstream · Eventhouse / KQL · Data Factory · SQL database · Lakehouse · Power BI

A portfolio case study in streaming loan application ingestion, credit bureau enrichment, dimensional modeling and risk-team monitoring. Based on the supplied Data Vidhya **Loan Fraud Monitoring on Azure** walkthrough and project resources. This repository contains original reference code and images plus independently added safer examples and a locally tested Python prototype. It does not demonstrate a validated fraud classifier or automatic lending decisions.

## Architecture

![Loan fraud monitoring architecture](assets/architecture.png)

The upper path represents event ingestion and near-real-time KQL analysis; the downstream SQL/Power BI path uses Dataflow Gen2 and scheduled Fabric Data Factory pipelines. Eventhouse hosts the KQL database rather than representing an additional processing service in series. The lower path in the diagram depicts a conceptual Lakehouse medallion architecture. In the supplied implementation, the Lakehouse stores the credit bureau CSV, while the SQL database contains STAGE (raw), BUSINESS (dimensional silver), and analytical views (gold). A separate fully implemented Delta medallion pipeline was not supplied.

```mermaid
flowchart LR
    A[Python synthetic producer / app sources] --> B[Azure Event Hubs]
    B --> C[Fabric Eventstream]
    C --> D[Eventhouse: KQL database]
    D --> E[KQL monitoring queries]
    D --> F[Dataflow Gen2: customer, application, device]
    L[Lakehouse: bureau CSV] --> M[Copy data activity]
    F --> S[SQL staging]
    M --> S
    S --> T[Business transformation scripts]
    T --> W[Dimensional tables / review fact]
    W --> G[Gold SQL views]
    G --> P[Power BI]
    E -. optional configured alert .-> R[Human risk review]
```

### Why each service exists

| Service | Role |
|---|---|
| Python | Generate synthetic loan events with nested customer, application and device records |
| Azure Event Hubs | Durable, partitioned ingestion; consumer-group offsets allow recovery within retention |
| Eventstream | Connect the event source and route JSON to Eventhouse |
| Eventhouse / KQL | Store and query high-volume events, inspect and monitor recent activity |
| Fabric Dataflow Gen2 | Flatten nested JSON and load relational staging tables |
| Fabric Lakehouse / OneLake | Store credit bureau file for enrichment |
| Fabric Data Factory | Coordinate Dataflows, Copy and SQL Script activities |
| Fabric SQL database | Stage data and serve business transformations using T-SQL |
| Power BI | Present monitoring metrics to authorized analysts |

The tutorial includes real-time ingestion, not measured end-to-end real-time dashboard freshness. SQL/Power BI freshness also depends on scheduled dataflows, copy, transformations and dataset refresh or query mode.

## Data model

![Reference data model](assets/data-model-reference.png)

The reference DDL is the source of truth where the image differs. In particular, the fact has `CREDIT_KEY`; the customer has effective dates and a current flag; the date table contains `MONTH_NAME`; the device includes `APPLICATION_ID`. The correct logical relationships are from each dimension's key (one) to the fact's foreign key (many); no dimension-to-dimension link is necessary. The original DDL does not declare these foreign keys. The original customer load does not correctly implement SCD Type 2.

| Table | Intended grain / purpose |
|---|---|
| STAGE.STG_CUSTOMER | Incoming customer attributes |
| STAGE.STG_LOAN_APPLICATION | Incoming application records |
| STAGE.STG_APPLICATION_DEVICE | Device observation per application |
| STAGE.STG_CREDIT_BUREAU | Bureau report per customer/date (resolve multiple sources explicitly) |
| BUSINESS.DIM_DATE | Calendar date |
| BUSINESS.DIM_CUSTOMER | Historical customer version (intended SCD2, incomplete in original) |
| BUSINESS.DIM_DEVICE | Device observation surrogate, application context |
| BUSINESS.DIM_CREDIT_PROFILE | Customer credit report |
| BUSINESS.FACT_LOAN_APPLICATION | One row per loan application (intended, not enforced by original) |

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_LOAN_APPLICATION : date_key
    DIM_CUSTOMER ||--o{ FACT_LOAN_APPLICATION : customer_key
    DIM_DEVICE ||--o{ FACT_LOAN_APPLICATION : device_key
    DIM_CREDIT_PROFILE ||--o{ FACT_LOAN_APPLICATION : credit_key
```

## Pipeline orchestration

1. Eventstream loads nested JSON into `Ingestion_table` in the KQL database.
2. Customer, application and device Dataflows flatten events into SQL STAGE tables. The source screenshot shows sequential dependencies; schedule and watermark configuration must be supplied in the workspace.
3. Copy the credit bureau CSV from Lakehouse to STAGE, normalize the customer ID and validate the date and score fields.
4. Execute the business transformation script after all input loads succeed; build gold views for reporting.
5. Refresh the Power BI semantic model or query the live serving database according to the configured connection mode.

![Dataflow dependencies](assets/dataflow-orchestration.png)

![Credit bureau copy](assets/credit-bureau-copy.png)

![Silver SQL activity](assets/silver-loading.png)

![Gold SQL view](assets/gold-view.png)

## Monitoring and business metrics

- Application count (distinct application ID at the intended fact grain).
- Application count by device type and date; requested loan amount is not recognized revenue.
- Bureau match coverage and report freshness.
- Review candidate counts by reason. A rule match is not a confirmed fraud case.
- Active loans per customer from an explicitly selected report date, not a sum of historical reports.
- The reference dashboard includes age groups and customer names. Keep these behind access controls and do not use age, gender, income, geography or credit score as fraud labels.

The original KQL contains sample, field projection and total-count queries. The new `kql/02_monitoring.kql` is an illustrative review-query extension. Shared-device activity may be legitimate; the threshold is a fictional demo policy, not a calibrated predictor. The local prototype uses a 10-minute rolling window; the KQL example uses fixed 10-minute bins. Neither includes a configured alert destination. A real alert pipeline requires a monitored query, an alerting/notification configuration, event deduplication, case workflow, and human review. The revised SQL example uses only a device metadata review signal, independently of the Python and KQL shared-device examples.

## Run locally (Python 3.10+)

```bash
python src/generate_events.py --count 20 --output data/events_demo.jsonl
python src/monitor.py data/events_demo.jsonl data/bureau_demo.csv --output local_output/monitor.json
python -m unittest discover -s tests -v
```

The generator and monitor need no third-party libraries for local execution. `data/` contains fictional data only. The monitor is an offline deterministic batch illustration, not a continuously running Fabric service or durable streaming deduplication state store.

Local sample: 20 applications, 8 matched bureau profiles, 0 review candidates; nine unit tests also exercise shared-device review, duplicate delivery, conflicting IDs, invalid amounts and missing/future bureau information. The simple date-only as-of join conservatively uses reports from strictly earlier days. Actual source availability timestamps, timezone cutoffs, freshness and report provenance are required in production.

## Deploy to Fabric

See [deployment guide](docs/deployment.md). Start with a new workspace/database and a restricted identity. The optional revised SQL scripts use the writable **SQL database in Microsoft Fabric**, not the read-only Lakehouse SQL analytics endpoint. The original reference SQL and Python are provided for inspection and are not the recommended execution path.

## Repository layout

```text
assets/          Architecture, reference model and non-customer pipeline screenshots
src/             Safer synthetic producer and offline monitoring prototype
kql/             Ingestion and monitoring templates
sql/             Staging and optional corrected review serving examples
data/            Fictional event and bureau fixtures, sample output
tests/           Local unit tests
docs/            Deployment, original code review and validation
reference/       Supplied original source code and notes (links in original notes may be historical)
private_assets/  Original PBIX, bureau CSV and dashboard images (complete private bundle only)
```

## Reliability, privacy and production readiness

Use immutable event IDs across retries, restricted credentials, checkpointed ingestion, explicit schema mappings, point-in-time bureau joins, transaction-safe loading, and unique application constraints. Design for late arrivals, replay, retention limits and schema evolution. Monitor backlog, source-to-KQL latency, stage row counts, unmatched bureau records, duplicate applications, query failures and end-to-end freshness. Keep only authorized personal and credit data, encrypt it, restrict access, and apply approved retention/deletion policies. Separate financial risk, operational data quality and confirmed fraud outcomes. No automatic rejection based on the demo flags.

Read [technical review](docs/technical-review.md) before running the original scripts. The original PBIX, dashboard screenshots and bureau CSV are excluded from the GitHub upload ZIP and provided in the complete private bundle. Review embedded data, report connections, permissions and redistribution rights before publication. Original notes are preserved verbatim; their relative image references are replaced by working links in this README, not edited in the reference folder.

## Sources and attribution

- Supplied Data Vidhya walkthrough **Loan Fraud Monitoring on Azure** and associated project resources (walkthrough credits shown: Venkatesan R K and Kevin Lin; additional attribution as applicable).
- [Microsoft Learn: Eventstreams overview](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/event-streams/overview)
- [Microsoft Learn: Eventhouse destination](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/event-streams/add-destination-kql-database)
- [Microsoft Learn: Dataflow Gen2 destinations](https://learn.microsoft.com/en-us/fabric/data-factory/dataflow-gen2-data-destinations-and-managed-settings)
- [Microsoft Learn: SQL database keys](https://learn.microsoft.com/en-us/sql/relational-databases/tables/primary-and-foreign-key-constraints)

No license is assigned to supplied third-party assets or code. Confirm permission before public redistribution. The screenshots are supplied reference evidence, not proof of a fresh deployment by the repository author. Cloud deployment, KQL/T-SQL execution, Power BI refresh and alert delivery have not been tested here.
