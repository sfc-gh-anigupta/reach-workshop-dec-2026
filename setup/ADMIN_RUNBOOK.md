# Admin setup runbook

## Part 2 (hands-on): the only setup needed

Part 2 is self-contained: attendees create their own synthetic data, search service, semantic view and agent with prompts. It needs nothing from Part 1.

**Who:** an ACCOUNTADMIN in Reach's account. **When:** before 10:10. **Time:** about 3 minutes.

### Prerequisites

- **Cortex Code** is available in Snowsight (bottom-right icon). [Docs](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-snowsight)
- The Snowflake **user names** of everyone attending.

### Option A: one prompt in Cortex Code

Copy the admin prompt from the app (**Part 2 › Overview › Before you start**), replace `<USER_1>, <USER_2>, …` with your attendees' user names, and paste it into Cortex Code.

### Option B: the same thing in SQL

Run in a Snowsight SQL file (**Projects » Workspaces » + » SQL file**):

```sql
USE ROLE ACCOUNTADMIN;

-- Role for attendees
CREATE ROLE IF NOT EXISTS REACH_AI_BUILDER;
GRANT ROLE REACH_AI_BUILDER TO ROLE SYSADMIN;

-- Compute
CREATE WAREHOUSE IF NOT EXISTS REACH_AI_WH
  WAREHOUSE_SIZE = XSMALL AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE;
GRANT USAGE ON WAREHOUSE REACH_AI_WH TO ROLE REACH_AI_BUILDER;

-- Space: each attendee creates their own schema here
CREATE DATABASE IF NOT EXISTS REACH_AI;
GRANT OWNERSHIP ON DATABASE REACH_AI TO ROLE SYSADMIN COPY CURRENT GRANTS;
GRANT USAGE, CREATE SCHEMA ON DATABASE REACH_AI TO ROLE REACH_AI_BUILDER;

-- Cortex AI functions (often already granted to PUBLIC)
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE REACH_AI_BUILDER;

-- Attendees: one pair of lines each
GRANT ROLE REACH_AI_BUILDER TO USER <USER_1>;
ALTER USER <USER_1> SET DEFAULT_ROLE = REACH_AI_BUILDER;

-- Only if this region does not host the Claude and Llama models:
-- ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';
```

If the team already shares a role (for example `DATA_SCIENCE`), one line covers everyone instead of per-user grants:
```sql
GRANT ROLE REACH_AI_BUILDER TO ROLE DATA_SCIENCE;
```

### Check

```sql
SHOW GRANTS OF ROLE REACH_AI_BUILDER;   -- every attendee (or the team role)
SHOW GRANTS TO ROLE REACH_AI_BUILDER;   -- warehouse, database, Cortex
```

### What attendees do at 10:10

1. Sign in to Snowsight. Check the role (bottom left » your name) shows `REACH_AI_BUILDER`; switch to it if not.
2. Open **Cortex Code** and paste the prompts from **Part 2 › Build with prompts**, one at a time.

### Cleanup

```sql
DROP DATABASE REACH_AI;
DROP WAREHOUSE REACH_AI_WH;
DROP ROLE REACH_AI_BUILDER;
```

---

## Optional: Part 1 in Reach's account

Part 1 is a live demo in the presenter's account. To rebuild it in Reach's account later:

1. [`setup/00_account_setup.sql`](00_account_setup.sql): roles `REACH_DS_DEVELOPER` / `REACH_DS_DEPLOYER`, databases `REACH_RAW`, `REACH_DS_DEV`, `REACH_DS_PROD`, warehouse `REACH_WORKSHOP_WH`. Needs Anaconda terms accepted by an `ORGADMIN` (**Admin » Billing & Terms**).
2. [`setup/01_generate_data.sql`](01_generate_data.sql): about 1M synthetic payments.
3. [`pipeline/deploy.sql`](../pipeline/deploy.sql): in Snowsight, replace `<% db %>` with `REACH_DS_DEV` and `<% wh %>` with `REACH_WORKSHOP_WH`, add `USE ROLE REACH_DS_DEVELOPER;` at the top, run, then `EXECUTE TASK REACH_DS_DEV.PAYMENTS_ANOMALY.T_BUILD_FEATURES;`.
4. For Git and CI/CD: [`setup/02_cicd_service_users.sql`](02_cicd_service_users.sql) and [`setup/03_git_integration.sql`](03_git_integration.sql); see the README, Part 0.
