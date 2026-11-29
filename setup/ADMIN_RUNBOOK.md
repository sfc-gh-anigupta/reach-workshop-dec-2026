# Admin setup runbook

Who does what, in order. Total admin time: about 30 minutes, most of it before attendees arrive.

| Step | Who | When | Where | Time |
|---|---|---|---|---|
| 1. Create the workshop repo | GitHub org admin | Before the session | GitHub | 5 min |
| 2. Account objects and roles | ACCOUNTADMIN | Before attendees arrive | Snowsight SQL file | 2 min |
| 3. Synthetic data | SYSADMIN | Right after step 2 | Snowsight SQL file | a few minutes |
| 4. CI/CD service users | ACCOUNTADMIN | After step 1 | Snowsight SQL file | 5 min |
| 5. Git integration | ACCOUNTADMIN | After step 1 | Snowsight SQL file | 1 min |
| 6. Grant attendees | ACCOUNTADMIN | Before attendees arrive | Snowsight SQL file | 2 min |
| 7. Check | ACCOUNTADMIN | Last | Snowsight SQL file | 2 min |

Run each script in Snowsight: **Projects » Workspaces » + » SQL file**, paste the script, then **Run all**. Every script is safe to run again.

---

## Prerequisites (check before the session)

- **Anaconda terms** accepted by an `ORGADMIN` (needed for `scikit-learn` in the Python procedure): **Admin » Billing & Terms » Anaconda**. [Docs](https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages#getting-started)
- **GitHub Actions allowed** in the GitHub org, including `snowflakedb/snowflake-actions`.
- **Snowflake GitHub App** allowed in the GitHub org (an org owner may need to approve it the first time someone signs in).
- Every attendee has a Snowflake user and a GitHub account with write access to the workshop repo.

## 1. Create the workshop repo (GitHub org admin)

1. Open https://github.com/sfc-gh-anigupta/reach-workshop-dec-2026 » **Use this template » Create a new repository** in Reach's org. Name it, for example, `reach-workshop`.
2. In the new repo: **Settings » Environments** » create `dev` and `prod`.
   Optional: add a required reviewer on `prod` (approval gate before PROD).
3. **Settings » Secrets and variables » Actions » Variables** » add `SNOWFLAKE_ACCOUNT` = `<org>-<account>` (run `SELECT CURRENT_ORGANIZATION_NAME() || '-' || CURRENT_ACCOUNT_NAME();` to get it).
4. Get the OIDC subject prefix for step 4:
   - With the GitHub CLI: `gh api repos/<org>/<repo>/actions/oidc/customization/sub`
   - It looks like `repo:<org>@<owner_id>/<repo>@<repo_id>`

## 2. Account objects and roles (ACCOUNTADMIN)

Run `setup/00_account_setup.sql`. It creates:
- warehouse `REACH_WORKSHOP_WH` (X-Small, suspends after 60 s)
- databases `REACH_RAW`, `REACH_DS_DEV`, `REACH_DS_PROD` with managed-access schemas
- roles `REACH_DS_DEVELOPER` (attendees) and `REACH_DS_DEPLOYER` (CI/CD only), and all grants

The script switches roles itself (SYSADMIN, SECURITYADMIN, ACCOUNTADMIN), so start as ACCOUNTADMIN.

## 3. Synthetic data (SYSADMIN)

Run `setup/01_generate_data.sql`. It creates about 1M synthetic payments in `REACH_RAW.PAYMENTS` (2,000 merchants, 150k shoppers, 12 currencies, daily FX rates, ~0.9% planted anomalies). Dates are relative to today, so run it on the day or the day before.

Everyone with `REACH_DS_DEVELOPER` can read this data. Nobody needs their own copy.

## 4. CI/CD service users (ACCOUNTADMIN)

Edit `setup/02_cicd_service_users.sql`:
- Replace the two `SET gh_subject_…` values with the prefix from step 1.4, keeping `:environment:dev` and `:environment:prod` at the end.
- If the account has **no** network policy, delete the `GH_ACTIONS_POLICY` block at the end. If it has one, keep it, so GitHub's runners can connect.

Then run it. It creates `GH_REACH_WORKSHOP_DEV` and `GH_REACH_WORKSHOP_PROD`: service users with no password that only this repo's `dev` and `prod` environments can log in as.

## 5. Git integration (ACCOUNTADMIN)

Edit `setup/03_git_integration.sql`: replace `<org>/<repo>` with the repo from step 1. Run it.

This lets attendees create a Git-synced workspace in Snowsight and push branches.

## 6. Grant attendees (ACCOUNTADMIN)

```sql
GRANT ROLE REACH_DS_DEVELOPER TO USER <attendee_1>;
GRANT ROLE REACH_DS_DEVELOPER TO USER <attendee_2>;
-- one line per attendee
```

## 7. Check (ACCOUNTADMIN)

```sql
SELECT COUNT(*) AS payments FROM REACH_RAW.PAYMENTS.PAYMENTS;          -- ~1,004,500
SHOW GRANTS OF ROLE REACH_DS_DEVELOPER;                                -- every attendee listed
SHOW USERS LIKE 'GH_REACH_WORKSHOP%';                                  -- 2 service users
SHOW API INTEGRATIONS LIKE 'REACH_GITHUB_INTEGRATION';                 -- 1 integration
```

---

## What attendees do (once the admin is done)

1. Switch role to `REACH_DS_DEVELOPER` (bottom left » your name » **Switch role**).
2. **Projects » Workspaces » From Git repository**: paste the repo URL, pick `REACH_GITHUB_INTEGRATION`, **OAuth2 » Sign in** with GitHub, then **Create**.
3. Open `notebooks/01_explore_and_experiment.ipynb` and follow along (Parts 1–2).

For Parts 3–4 (deploy and CI/CD), one person drives on the projector: deploys to DEV, opens a pull request, and merges. Everyone else follows in their own workspace and reviews the pull request on GitHub. DEV is a single shared schema, so parallel deploys would overwrite each other.

## Cleanup (after the workshop)

```sql
ALTER TASK REACH_DS_DEV.PAYMENTS_ANOMALY.T_BUILD_FEATURES SUSPEND;
ALTER TASK REACH_DS_PROD.PAYMENTS_ANOMALY.T_BUILD_FEATURES SUSPEND;
-- To remove everything:
-- DROP DATABASE REACH_DS_DEV; DROP DATABASE REACH_DS_PROD; DROP DATABASE REACH_RAW;
-- DROP WAREHOUSE REACH_WORKSHOP_WH;
-- DROP USER GH_REACH_WORKSHOP_DEV; DROP USER GH_REACH_WORKSHOP_PROD;
-- DROP NETWORK POLICY GH_ACTIONS_POLICY; DROP INTEGRATION REACH_GITHUB_INTEGRATION;
-- DROP ROLE REACH_DS_DEVELOPER; DROP ROLE REACH_DS_DEPLOYER;
```
