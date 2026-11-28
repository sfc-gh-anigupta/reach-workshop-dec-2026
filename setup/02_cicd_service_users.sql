-- =============================================================================
-- 02_cicd_service_users.sql  (run once, as ACCOUNTADMIN, after creating the GitHub repo)
-- One service user per environment, authenticated with workload identity
-- federation (OIDC): GitHub mints a short-lived token per run, so no passwords
-- or keys are stored in GitHub.
-- Docs: https://docs.snowflake.com/en/developer-guide/cicd
--       https://docs.snowflake.com/en/developer-guide/cicd/github-action
--
-- SUBJECT must match the GitHub OIDC token exactly. Get the numeric IDs with:
--   gh api repos/<org>/<repo> --jq '.owner.id, .id'
-- Format: repo:<org>@<owner_id>/<repo>@<repo_id>:environment:<env>
-- (Repos created before July 15, 2026 may use repo:<org>/<repo>:environment:<env>.
--  If auth fails with error 394729, use the subject shown in the error message.)
-- =============================================================================
USE ROLE ACCOUNTADMIN;

-- Values below are for sfc-gh-anigupta/reach-workshop-dec-2026 (prefix confirmed via
--   gh api repos/<org>/<repo>/actions/oidc/customization/sub). Forks: replace with your own.
SET gh_subject_dev  = 'repo:sfc-gh-anigupta@301831545/reach-workshop-dec-2026@1473414977:environment:dev';
SET gh_subject_prod = 'repo:sfc-gh-anigupta@301831545/reach-workshop-dec-2026@1473414977:environment:prod';

-- DEV: validates pull requests by deploying + running the pipeline in REACH_DS_DEV
CREATE USER IF NOT EXISTS GH_REACH_WORKSHOP_DEV
  TYPE = SERVICE
  WORKLOAD_IDENTITY = (TYPE = OIDC ISSUER = 'https://token.actions.githubusercontent.com' SUBJECT = $gh_subject_dev)
  DEFAULT_ROLE = REACH_DS_DEVELOPER
  DEFAULT_WAREHOUSE = REACH_WORKSHOP_WH
  COMMENT = 'GitHub Actions: PR validation into REACH_DS_DEV';
GRANT ROLE REACH_DS_DEVELOPER TO USER GH_REACH_WORKSHOP_DEV;

-- PROD: deploys on merge to main; the only identity that writes REACH_DS_PROD
CREATE USER IF NOT EXISTS GH_REACH_WORKSHOP_PROD
  TYPE = SERVICE
  WORKLOAD_IDENTITY = (TYPE = OIDC ISSUER = 'https://token.actions.githubusercontent.com' SUBJECT = $gh_subject_prod)
  DEFAULT_ROLE = REACH_DS_DEPLOYER
  DEFAULT_WAREHOUSE = REACH_WORKSHOP_WH
  COMMENT = 'GitHub Actions: deploy to REACH_DS_PROD on merge';
GRANT ROLE REACH_DS_DEPLOYER TO USER GH_REACH_WORKSHOP_PROD;

-- Only needed if the account has a restrictive network policy: let GitHub-hosted
-- runners in for these two users only (managed rule tracks GitHub's IP ranges).
-- Docs: https://docs.snowflake.com/en/user-guide/network-policies
CREATE NETWORK POLICY IF NOT EXISTS GH_ACTIONS_POLICY
  ALLOWED_NETWORK_RULE_LIST = ('SNOWFLAKE.NETWORK_SECURITY.GITHUBACTIONS_GLOBAL');
ALTER USER GH_REACH_WORKSHOP_DEV  SET NETWORK_POLICY = GH_ACTIONS_POLICY;
ALTER USER GH_REACH_WORKSHOP_PROD SET NETWORK_POLICY = GH_ACTIONS_POLICY;
