-- Optional independent serving example for Fabric SQL database. Execute once.
-- Load validated application records from Dataflow/ETL into REVIEW_STAGE before running 03.
CREATE SCHEMA REVIEW_STAGE;
GO
CREATE SCHEMA REVIEW;
GO
CREATE TABLE REVIEW_STAGE.APPLICATIONS (
 application_id varchar(100) NOT NULL PRIMARY KEY,
 event_id varchar(100) NOT NULL UNIQUE,
 customer_id varchar(100) NOT NULL,
 application_ts datetime2(6) NOT NULL,
 device_id varchar(100) NOT NULL,
 device_type varchar(100) NULL,
 requested_amount decimal(18,2) NOT NULL CHECK(requested_amount > 0)
);
CREATE TABLE REVIEW_STAGE.BUREAU (
 customer_id varchar(100) NOT NULL,
 report_date date NOT NULL,
 credit_score int NOT NULL,
 active_loans int NOT NULL,
 PRIMARY KEY(customer_id, report_date)
);
CREATE TABLE REVIEW.FACT_APPLICATION (
 application_id varchar(100) NOT NULL PRIMARY KEY,
 event_id varchar(100) NOT NULL UNIQUE,
 customer_id varchar(100) NOT NULL,
 application_ts datetime2(6) NOT NULL,
 device_id varchar(100) NOT NULL,
 device_type varchar(100) NULL,
 requested_amount decimal(18,2) NOT NULL,
 bureau_report_date date NULL,
 credit_score int NULL,
 active_loans int NULL,
 review_required bit NOT NULL,
 review_reason varchar(100) NULL
);
