# Reach × Snowflake: from data to a deployed pipeline

Hands-on lab, **Tue Dec 1, 2026, 9:00–11:30 MT** at Reach.
Everyone leaves with a working, scheduled, Git-versioned ML pipeline in their account, plus a CI/CD workflow that promotes it from DEV to PROD.

**Use case:** score cross-border payments for anomalies (unusual amounts, card-country mismatch, velocity bursts, decline storms).

## Agenda

| Time | Block | You build |
|---|---|---|
| 9:00 | Setup check | Role, warehouse and Git workspace working |
| 9:15 | **1. Explore** | Notebook in Workspaces: profile payments, FX, risk signals |
| 9:45 | **2. Experiment** | Features in SQL plus an Isolation Forest in Python; tune precision vs recall |
| 10:20 | Break | |
| 10:30 | **3. Productionize** | Notebook code becomes stored procedures, chained in a task graph and scheduled |
| 11:00 | **4. Version & deploy** | Branch, commit and push from Workspaces; PR validates in DEV; merge deploys to PROD |
| 11:25 | Wrap-up | What maps to your Dataiku projects; next: admin, security and cost sessions |

## Dataiku → Snowflake mapping

| Dataiku | Snowflake | Docs |
|---|---|---|
| Project | Schema per project in `DS_DEV` / `DS_PROD` | [Access control best practices](https://docs.snowflake.com/en/user-guide/security-access-control-considerations) |
| Notebook | Notebook in Workspaces | [Workspaces](https://docs.snowflake.com/en/user-guide/ui-snowsight/workspaces) |
| Python recipe | Python stored procedure | [Python stored procedures](https://docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-overview) |
| Flow + scenario | Task graph with a schedule | [Task graphs](https://docs.snowflake.com/en/user-guide/tasks-graphs) |
| Bundles / deployer | Git + GitHub Actions | [CI/CD](https://docs.snowflake.com/en/developer-guide/cicd), [GitHub Actions](https://docs.snowflake.com/en/developer-guide/cicd/github-action) |

## Repo layout

```
setup/00_account_setup.sql        warehouse, databases, managed-access schemas, roles   (admin, once)
setup/01_generate_data.sql        ~1M synthetic payments with injected anomalies         (admin, once)
setup/02_cicd_service_users.sql   OIDC service users for GitHub Actions                  (admin, once)
notebooks/01_explore_and_experiment.ipynb   Parts 1-2
pipeline/deploy.sql               Part 3: procedures + task graph, same file for DEV and PROD
.github/workflows/deploy.yml      Part 4: PR -> validate in DEV, merge -> deploy PROD
```

Environment layout (same layout in each environment, so promotion only changes the target database):

```
REACH_RAW.PAYMENTS                         source (read-only for DS)
REACH_DS_DEV.PAYMENTS_ANOMALY              developers build here
REACH_DS_PROD.PAYMENTS_ANOMALY             only the CI/CD deployer writes here
```

---

## Part 0: Setup (before the session)

1. An admin runs `setup/00_account_setup.sql`, then `setup/01_generate_data.sql`.
   Grant each attendee `REACH_DS_DEVELOPER`.
2. Each attendee forks this repo into their GitHub account (or one shared Reach repo).
3. In Snowsight: **Projects » Workspaces » From Git repository**, paste the repo URL, and pick the API integration and auth.
   ([Workspaces + Git](https://docs.snowflake.com/en/user-guide/ui-snowsight/workspaces-git))
4. For CI/CD, the repo owner:
   - Creates GitHub environments `dev` and `prod` (Settings » Environments). Optionally add a required reviewer on `prod`.
   - Adds the secret `SNOWFLAKE_ACCOUNT` = `<org>-<account>`.
   - Gets the repo IDs with `gh api repos/<org>/<repo> --jq '.owner.id, .id'`, fills them into `setup/02_cicd_service_users.sql`, and has an admin run it.

## Part 1: Explore (notebook)

Open `notebooks/01_explore_and_experiment.ipynb` and run the first cells:
- Daily volume by status
- Volume and median basket by currency (converted to USD with daily FX)
- How often the card country differs from the shopper's country

## Part 2: Experiment (notebook)

- Build 4 features in SQL (amount vs merchant norm, card-country mismatch, 30-minute velocity, daily declines).
- Fit an Isolation Forest and compare contamination rates. Expected results on the synthetic data:

| contamination | flagged | precision | recall |
|---|---|---|---|
| 0.005 | ~1.7k | 0.98 | 0.50 |
| 0.01 | ~3.3k | 0.67 | 0.69 |
| 0.02 | ~6.7k | 0.35 | 0.73 |

**Discussion:** what does a false positive cost Reach compared with a missed fraud? That decides the threshold, not the model.

## Part 3: Productionize

`pipeline/deploy.sql` moves the notebook logic into Snowflake objects:

```
T_BUILD_FEATURES (daily 06:00 MT)  ->  T_SCORE_PAYMENTS  ->  T_MERCHANT_RISK_SUMMARY
  CALL BUILD_FEATURES(30)              CALL SCORE_PAYMENTS(0.01)   MERCHANT_DAILY_RISK table
```

Deploy and run it in DEV from your workspace. Open `pipeline/deploy.sql`, replace `<% db %>` with `REACH_DS_DEV` and `<% wh %>` with `REACH_WORKSHOP_WH` (or run it with the CLI, see below), then:

```sql
EXECUTE TASK REACH_DS_DEV.PAYMENTS_ANOMALY.T_BUILD_FEATURES AWAIT;   -- run the whole graph now
SELECT * FROM REACH_DS_DEV.PAYMENTS_ANOMALY.MERCHANT_DAILY_RISK
ORDER BY FLAGGED_AMOUNT_USD DESC LIMIT 20;
```

See the graph and run history in Snowsight under **Transformation » Tasks**.
([View task graphs in Snowsight](https://docs.snowflake.com/en/user-guide/ui-snowsight-tasks))

With Snowflake CLI:

```bash
snow sql -f pipeline/deploy.sql -D "db=REACH_DS_DEV" -D "wh=REACH_WORKSHOP_WH"
```

([SQL templates with `snow sql`](https://docs.snowflake.com/en/developer-guide/snowflake-cli/sql/execute-sql))

## Part 4: Version and deploy

1. In the workspace's **Changes** tab, create a branch (for example `tune-contamination`).
2. Make a change, for example `CALL SCORE_PAYMENTS(0.005)` in `T_SCORE_PAYMENTS`.
3. Commit and push, then open a PR on GitHub.
4. GitHub Actions (`validate-in-dev`) deploys to DEV, runs the whole graph and checks the outputs. A broken change fails the PR.
5. Merge. `deploy-prod` deploys the same file to `REACH_DS_PROD` as `REACH_DS_DEPLOYER`. That's the only path into PROD.

Auth is OIDC (workload identity federation): no passwords or keys are stored in GitHub.
([Workload identity federation](https://docs.snowflake.com/en/user-guide/workload-identity-federation))

## Where to go next

- **Declarative deployments:** [DCM Projects](https://docs.snowflake.com/en/developer-guide/builders/devops-with-snowflake) define schemas, tasks and grants as code, with a plan/deploy step across environments.
- **dbt alongside this:** [dbt Projects on Snowflake CI/CD](https://docs.snowflake.com/en/user-guide/data-engineering/dbt-projects-on-snowflake-ci-cd), the same GitHub Actions pattern for Parker's team.
- **Failure alerts:** [task error notifications](https://docs.snowflake.com/en/user-guide/tasks-errors).

## Cleanup

```sql
ALTER TASK REACH_DS_DEV.PAYMENTS_ANOMALY.T_BUILD_FEATURES SUSPEND;
ALTER TASK REACH_DS_PROD.PAYMENTS_ANOMALY.T_BUILD_FEATURES SUSPEND;
-- DROP DATABASE REACH_DS_DEV; DROP DATABASE REACH_DS_PROD; DROP DATABASE REACH_RAW;
```
