-- CommerceFlow on Snowflake: one-time setup.
-- Run in a Snowsight SQL worksheet as ACCOUNTADMIN. Replace the RSA public key
-- placeholder on the ALTER USER line first (see docs/snowflake.md).

USE ROLE ACCOUNTADMIN;

-- Compute: smallest warehouse, suspends after 60 s idle, resumes on demand
CREATE WAREHOUSE IF NOT EXISTS COMMERCEFLOW_WH WITH WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE;

-- Spend guardrail: suspend the warehouse if it ever uses 20 credits in a month
CREATE RESOURCE MONITOR IF NOT EXISTS COMMERCEFLOW_MONITOR
  WITH CREDIT_QUOTA = 20 FREQUENCY = MONTHLY START_TIMESTAMP = IMMEDIATELY
  TRIGGERS ON 80 PERCENT DO NOTIFY ON 100 PERCENT DO SUSPEND;
ALTER WAREHOUSE COMMERCEFLOW_WH SET RESOURCE_MONITOR = COMMERCEFLOW_MONITOR;

-- Least-privilege role that owns the project database (dbt creates schemas in it)
CREATE ROLE IF NOT EXISTS COMMERCEFLOW_ROLE;
CREATE DATABASE IF NOT EXISTS COMMERCEFLOW;
GRANT OWNERSHIP ON DATABASE COMMERCEFLOW TO ROLE COMMERCEFLOW_ROLE COPY CURRENT GRANTS;
GRANT USAGE ON WAREHOUSE COMMERCEFLOW_WH TO ROLE COMMERCEFLOW_ROLE;
-- Under SYSADMIN (and so ACCOUNTADMIN), so the account admin can use it directly
GRANT ROLE COMMERCEFLOW_ROLE TO ROLE SYSADMIN;

-- Key-pair authentication for dbt and the loader (paste the key body, one line,
-- without the BEGIN/END lines). No user name: this sets the key on the logged-in
-- user, which also works on trial accounts where the user is owned by an org role.
ALTER USER SET RSA_PUBLIC_KEY = 'PASTE_PUBLIC_KEY_HERE';

-- Checks: RSA_PUBLIC_KEY_FP should start with SHA256:, and the role should be usable
DESC USER;
USE ROLE COMMERCEFLOW_ROLE;
-- SNOWFLAKE_USER for dbt and the loader is the login_name column of: SHOW USERS;
