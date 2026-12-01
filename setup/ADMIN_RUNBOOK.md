# Admin setup runbook

What Reach's admin does in Reach's Snowflake account so attendees can build Part 2 (Cortex Search, Analyst and an Agent) on real pipeline output. Part 1 is a live demo in the presenter's account, so GitHub and CI/CD are **not** needed here.

| Step | When | Who | What | Time |
|---|---|---|---|---|
| 1 | Before the session | ACCOUNTADMIN | Roles, databases, warehouse | 2 min |
| 2 | Before the session | ACCOUNTADMIN | Synthetic payments data | 2–5 min |
| 3 | Before the session | ACCOUNTADMIN | Deploy and run the anomaly pipeline in PROD | 5 min |
| 4 | Before 10:10 | ACCOUNTADMIN | Add attendees and Cortex access (one prompt) | 3 min |
| 5 | Before 10:10 | ACCOUNTADMIN | Check | 1 min |

Run SQL in Snowsight: **Projects » Workspaces » + » SQL file**, paste, then **Run all**. Every step is safe to run again.

---

## Prerequisites

- An `ORGADMIN` has accepted the **Anaconda terms** (the scoring procedure uses `scikit-learn`): **Admin » Billing & Terms » Anaconda**. [Docs](https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages#getting-started)
- **Cortex Code** is available in Snowsight (bottom-right icon). [Docs](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-snowsight)
- The Snowflake **user names** of everyone attending.

## 1. Roles, databases, warehouse

Run [`setup/00_account_setup.sql`](00_account_setup.sql) as ACCOUNTADMIN. It creates:
- warehouse `REACH_WORKSHOP_WH` (X-Small, suspends after 60 s)
- databases `REACH_RAW`, `REACH_DS_DEV`, `REACH_DS_PROD`
- roles `REACH_DS_DEVELOPER` (attendees) and `REACH_DS_DEPLOYER` (builds PROD), with all grants

The role exists after this step, but **nobody is in it yet** (except you). Step 4 adds attendees.

## 2. Synthetic data

Run [`setup/01_generate_data.sql`](01_generate_data.sql). It creates about 1M synthetic cross-border payments in `REACH_RAW.PAYMENTS`. Dates are relative to today, so run it on the day or the day before.

## 3. Deploy and run the pipeline in PROD

1. Open [`pipeline/deploy.sql`](../pipeline/deploy.sql), copy it into a new SQL file.
2. Find and replace (Cmd/Ctrl + H):
   - `<% db %>` → `REACH_DS_PROD`
   - `<% wh %>` → `REACH_WORKSHOP_WH`
3. Add this line at the very top, then **Run all**:
   ```sql
   USE ROLE REACH_DS_DEPLOYER;
   ```
4. Run the pipeline once now (takes about 20 seconds):
   ```sql
   EXECUTE TASK REACH_DS_PROD.PAYMENTS_ANOMALY.T_BUILD_FEATURES;
   ```
5. After a minute, check the output exists:
   ```sql
   SELECT COUNT(*) FROM REACH_DS_PROD.PAYMENTS_ANOMALY.PAYMENT_ANOMALY_SCORES;   -- about 270,000
   ```

This creates the stored procedures, the 3-task graph (daily 06:00 MT) and the tables attendees query in Part 2: `PAYMENT_ANOMALY_SCORES` and `MERCHANT_DAILY_RISK`.

## 4. Add attendees and Cortex access

Open **Cortex Code** in Snowsight and paste the admin prompt from the app's **Part 2 › Overview** page, with your attendees' user names in place of `<USER_1>, <USER_2>, …`.

Or run the SQL directly:
```sql
USE ROLE ACCOUNTADMIN;
CREATE DATABASE IF NOT EXISTS REACH_AI;
GRANT OWNERSHIP ON DATABASE REACH_AI TO ROLE SYSADMIN COPY CURRENT GRANTS;
GRANT USAGE, CREATE SCHEMA ON DATABASE REACH_AI TO ROLE REACH_DS_DEVELOPER;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE REACH_DS_DEVELOPER;

-- one pair of lines per attendee
GRANT ROLE REACH_DS_DEVELOPER TO USER <USER_1>;
ALTER USER <USER_1> SET DEFAULT_ROLE = REACH_DS_DEVELOPER;

-- only if this region does not host the models:
-- ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';
```

If the team already shares a role (for example `DATA_SCIENCE`), one line covers everyone instead:
```sql
GRANT ROLE REACH_DS_DEVELOPER TO ROLE DATA_SCIENCE;
```

## 5. Check

```sql
SHOW GRANTS OF ROLE REACH_DS_DEVELOPER;                                     -- every attendee (or the team role)
SELECT COUNT(*) FROM REACH_DS_PROD.PAYMENTS_ANOMALY.PAYMENT_ANOMALY_SCORES;  -- about 270,000
SHOW DATABASES LIKE 'REACH_AI';                                              -- 1 row
```

## What attendees do at 10:10

1. Sign in to Snowsight. Check the role (bottom left » your name) shows `REACH_DS_DEVELOPER`; switch to it if not.
2. Open **Cortex Code** and paste the prompts from **Part 2 › Build with prompts**, one at a time.

---

## Optional: CI/CD in Reach's account later

To run the full Git + GitHub Actions flow from Part 1 in this account, add:
- [`setup/02_cicd_service_users.sql`](02_cicd_service_users.sql): OIDC service users for GitHub Actions (needs the repo's OIDC subject; see the README, Part 0)
- [`setup/03_git_integration.sql`](03_git_integration.sql): Git integration for Snowsight workspaces

## Cleanup

```sql
ALTER TASK REACH_DS_PROD.PAYMENTS_ANOMALY.T_BUILD_FEATURES SUSPEND;   -- stop the daily run
-- To remove everything:
-- DROP DATABASE REACH_AI; DROP DATABASE REACH_DS_DEV; DROP DATABASE REACH_DS_PROD; DROP DATABASE REACH_RAW;
-- DROP WAREHOUSE REACH_WORKSHOP_WH;
-- DROP ROLE REACH_DS_DEVELOPER; DROP ROLE REACH_DS_DEPLOYER;
```
