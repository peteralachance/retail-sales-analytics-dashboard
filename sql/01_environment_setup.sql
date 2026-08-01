/*
===============================================================================
Retail Sales Analytics Dashboard
Snowflake Environment Setup and Raw Data Ingestion

Author:
    Peter Lachance

Purpose:
    Create the Snowflake infrastructure required to ingest retail sales data
    securely from Amazon S3.

Pipeline:
    Amazon S3
        -> Snowflake Storage Integration
        -> External Stage
        -> RAW_SALES

Important:
    This script intentionally avoids CREATE OR REPLACE for the database,
    schema, warehouse, storage integration, file format, and stage.

    The RAW_SALES table is truncated and reloaded so that repeated executions
    produce the same 100-row source table without duplicates.

Prerequisites:
    1. sales.csv has been uploaded to:
       s3://retail-sales-performance-analysis-bucket/raw/sales.csv

    2. The AWS IAM role and trust relationship have been configured.

    3. Run this script using ACCOUNTADMIN, or another role with the necessary
       privileges.
===============================================================================
*/


-- =============================================================================
-- 1. Session role
-- =============================================================================

USE ROLE ACCOUNTADMIN;


-- =============================================================================
-- 2. Virtual warehouse
-- =============================================================================

CREATE WAREHOUSE IF NOT EXISTS RETAIL_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = 'Compute warehouse for the Retail Sales Analytics project';

-- Ensure cost-control settings remain correct if the warehouse already exists.
ALTER WAREHOUSE RETAIL_WH SET
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;

USE WAREHOUSE RETAIL_WH;


-- =============================================================================
-- 3. Database and schema
-- =============================================================================

CREATE DATABASE IF NOT EXISTS RETAIL_SALES_DB
    COMMENT = 'Snowflake database for the Retail Sales Analytics project';

CREATE SCHEMA IF NOT EXISTS RETAIL_SALES_DB.RETAIL_ANALYTICS
    COMMENT = 'Raw, enriched, and aggregated retail sales data';

USE DATABASE RETAIL_SALES_DB;
USE SCHEMA RETAIL_ANALYTICS;


-- =============================================================================
-- 4. Secure Amazon S3 storage integration
-- =============================================================================

/*
For a public GitHub repository, replace the actual AWS account number below
with a placeholder such as:

    STORAGE_AWS_ROLE_ARN =
        'arn:aws:iam::<YOUR_AWS_ACCOUNT_ID>:role/SnowflakeRetailSalesRole'

The role ARN is not a password, but there is no reason to publish the AWS
account identifier unnecessarily.
*/

CREATE STORAGE INTEGRATION IF NOT EXISTS RETAIL_S3_INTEGRATION
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = 'S3'
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN =
        'arn:aws:iam::<YOUR_AWS_ACCOUNT_ID>:role/SnowflakeRetailSalesRole'
    STORAGE_ALLOWED_LOCATIONS =
        ('s3://retail-sales-performance-analysis-bucket/raw/')
    COMMENT =
        'Read-only Snowflake integration for the retail sales S3 raw path';


/*
FIRST-TIME SETUP ONLY

After initially creating the integration, run:

    DESC INTEGRATION RETAIL_S3_INTEGRATION;

Use the returned values for:

    STORAGE_AWS_IAM_USER_ARN
    STORAGE_AWS_EXTERNAL_ID

to configure the AWS IAM role trust policy.

Do not recreate the integration after the AWS trust relationship is working.
*/


-- =============================================================================
-- 5. CSV file format
-- =============================================================================

CREATE FILE FORMAT IF NOT EXISTS RETAIL_CSV_FORMAT
    TYPE = CSV
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    SKIP_HEADER = 1
    NULL_IF = ('', 'NULL')
    ERROR_ON_COLUMN_COUNT_MISMATCH = TRUE
    COMMENT = 'CSV format for the retail sales source file';


-- =============================================================================
-- 6. External S3 stage
-- =============================================================================

CREATE STAGE IF NOT EXISTS RETAIL_S3_STAGE
    URL = 's3://retail-sales-performance-analysis-bucket/raw/'
    STORAGE_INTEGRATION = RETAIL_S3_INTEGRATION
    FILE_FORMAT = RETAIL_CSV_FORMAT
    COMMENT = 'External stage for raw retail sales data stored in Amazon S3';


-- Confirm that the expected source file is visible.
LIST @RETAIL_S3_STAGE
    PATTERN = '.*sales[.]csv';


-- =============================================================================
-- 7. Raw source table
-- =============================================================================

CREATE TABLE IF NOT EXISTS RAW_SALES (
    SALE_DATE      DATE,
    PRODUCT        STRING,
    REGION         STRING,
    UNITS_SOLD     INTEGER,
    UNIT_PRICE     NUMBER(10, 2),
    SALES          NUMBER(10, 2)
)
COMMENT = 'Raw retail sales records loaded unchanged from Amazon S3';


-- =============================================================================
-- 8. Deterministic source reload
-- =============================================================================

/*
TRUNCATE removes the rows and the table's prior COPY load metadata. This allows
the same source file to be loaded again without creating duplicate records.
*/

TRUNCATE TABLE RAW_SALES;

COPY INTO RAW_SALES
FROM @RETAIL_S3_STAGE
PATTERN = '.*sales[.]csv'
FILE_FORMAT = (FORMAT_NAME = RETAIL_CSV_FORMAT)
ON_ERROR = 'ABORT_STATEMENT';


-- =============================================================================
-- 9. Post-load validation
-- =============================================================================

-- Expected: 100 rows.
SELECT
    COUNT(*) AS ROW_COUNT
FROM RAW_SALES;


-- Expected:
--   MIN_SALE_DATE = 2023-01-01
--   MAX_SALE_DATE = 2023-04-10
--   TOTAL_UNITS   = 1010
--   TOTAL_SALES   = 52725.07
SELECT
    MIN(SALE_DATE)  AS MIN_SALE_DATE,
    MAX(SALE_DATE)  AS MAX_SALE_DATE,
    SUM(UNITS_SOLD) AS TOTAL_UNITS,
    SUM(SALES)      AS TOTAL_SALES
FROM RAW_SALES;


-- Expected: 0 rows containing required null values.
SELECT
    COUNT(*) AS RECORDS_WITH_REQUIRED_NULLS
FROM RAW_SALES
WHERE SALE_DATE IS NULL
   OR PRODUCT IS NULL
   OR REGION IS NULL
   OR UNITS_SOLD IS NULL
   OR UNIT_PRICE IS NULL
   OR SALES IS NULL;


-- Expected: 0 rows containing invalid numeric values.
SELECT
    COUNT(*) AS RECORDS_WITH_INVALID_VALUES
FROM RAW_SALES
WHERE UNITS_SOLD <= 0
   OR UNIT_PRICE <= 0
   OR SALES < 0;


-- Expected: 0 sales-calculation discrepancies.
SELECT
    COUNT(*) AS SALES_CALCULATION_DISCREPANCIES
FROM RAW_SALES
WHERE ROUND(SALES - (UNITS_SOLD * UNIT_PRICE), 2) <> 0;


-- Optional source preview.
SELECT *
FROM RAW_SALES
ORDER BY SALE_DATE
LIMIT 10;


-- =============================================================================
-- 10. Cost-control verification
-- =============================================================================

SHOW WAREHOUSES LIKE 'RETAIL_WH';

/*
The warehouse should automatically suspend after 60 seconds of inactivity.

Next step:
    Run snowpark/retail_sales_transformations.py to create:

        SALES_ENRICHED
        PRODUCT_SUMMARY
        REGIONAL_SUMMARY
        MONTHLY_SUMMARY
*/
