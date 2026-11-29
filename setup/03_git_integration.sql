-- =============================================================================
-- 03_git_integration.sql  (run once, as ACCOUNTADMIN, after the repo exists)
-- Lets attendees create Git-synced workspaces in Snowsight
-- (Projects » Workspaces » From Git repository) and push branches from Snowsight.
-- Auth: the Snowflake GitHub App (OAuth). No tokens are stored in Snowflake;
-- each attendee signs in to GitHub once when creating their workspace.
-- Docs: https://docs.snowflake.com/en/developer-guide/git/git-setting-up-public
--       https://docs.snowflake.com/en/user-guide/ui-snowsight/workspaces-git
--
-- Replace <org> and <repo> with the workshop repo, e.g.
--   'https://github.com/reach-org/reach-workshop'
-- Use the org URL ('https://github.com/<org>') to allow every repo in the org.
-- =============================================================================
USE ROLE ACCOUNTADMIN;

CREATE API INTEGRATION IF NOT EXISTS REACH_GITHUB_INTEGRATION
  API_PROVIDER = git_https_api
  API_ALLOWED_PREFIXES = ('https://github.com/<org>/<repo>')
  API_USER_AUTHENTICATION = (TYPE = SNOWFLAKE_GITHUB_APP)
  ENABLED = TRUE
  COMMENT = 'Git workspaces for the Reach workshop repo';

-- Attendees pick this integration in the "From Git repository" dialog,
-- with REACH_DS_DEVELOPER selected as their current role
GRANT USAGE ON INTEGRATION REACH_GITHUB_INTEGRATION TO ROLE REACH_DS_DEVELOPER;
