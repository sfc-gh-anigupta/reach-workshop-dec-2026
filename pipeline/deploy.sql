-- =============================================================================
-- pipeline/deploy.sql
-- Deploys the PAYMENTS_ANOMALY project into one environment.
-- The same file deploys to DEV and PROD; only the variables change:
--
--   snow sql -f pipeline/deploy.sql -D "db=REACH_DS_DEV"  -D "wh=REACH_WORKSHOP_WH"
--   snow sql -f pipeline/deploy.sql -D "db=REACH_DS_PROD" -D "wh=REACH_WORKSHOP_WH"
--
-- Pipeline (task graph):
--   T_BUILD_FEATURES  (root, daily 06:00 MT) -> T_SCORE_PAYMENTS -> T_MERCHANT_RISK_SUMMARY
-- =============================================================================
USE DATABASE <% db %>;
USE SCHEMA PAYMENTS_ANOMALY;
USE WAREHOUSE <% wh %>;

-- Suspend the root before changing the graph (required to alter tasks in a graph)
ALTER TASK IF EXISTS T_BUILD_FEATURES SUSPEND;

-- ---------------------------------------------------------------- step 1: features (SQL)
CREATE OR REPLACE PROCEDURE BUILD_FEATURES(LOOKBACK_DAYS INT DEFAULT 30)
RETURNS STRING
LANGUAGE SQL
AS
$$
BEGIN
  CREATE OR REPLACE TABLE PAYMENT_FEATURES AS
  WITH p AS (
    SELECT p.*, p.AMOUNT_LOCAL * fx.RATE_TO_USD AS AMOUNT_USD
    FROM REACH_RAW.PAYMENTS.PAYMENTS p
    JOIN REACH_RAW.PAYMENTS.FX_RATES fx
      ON fx.CURRENCY = p.CURRENCY AND fx.RATE_DATE = p.CREATED_AT::DATE
    WHERE p.CREATED_AT >= DATEADD(day, -:LOOKBACK_DAYS, CURRENT_TIMESTAMP())
  ),
  merchant_baseline AS (
    SELECT MERCHANT_ID, MEDIAN(AMOUNT_USD) AS MEDIAN_AMOUNT_USD
    FROM p WHERE STATUS = 'CAPTURED' GROUP BY MERCHANT_ID
  )
  SELECT p.PAYMENT_ID, p.MERCHANT_ID, p.SHOPPER_ID, p.CREATED_AT,
         ROUND(p.AMOUNT_USD, 2)                                              AS AMOUNT_USD,
         LN(GREATEST(p.AMOUNT_USD, 0.01) / NULLIF(b.MEDIAN_AMOUNT_USD, 0))   AS LOG_AMOUNT_VS_MERCHANT,
         IFF(p.CARD_COUNTRY <> p.SHOPPER_COUNTRY, 1, 0)                      AS CARD_COUNTRY_MISMATCH,
         COUNT(*) OVER (PARTITION BY p.SHOPPER_ID ORDER BY p.CREATED_AT
                        RANGE BETWEEN INTERVAL '30 MINUTES' PRECEDING AND CURRENT ROW) AS SHOPPER_TXN_30MIN,
         SUM(IFF(p.STATUS = 'DECLINED', 1, 0)) OVER (PARTITION BY p.SHOPPER_ID, p.CREATED_AT::DATE) AS SHOPPER_DECLINES_DAY,
         HOUR(p.CREATED_AT)                                                  AS HOUR_OF_DAY,
         p.IS_INJECTED_ANOMALY  -- ground truth for the lab; NOT used as a model feature
  FROM p JOIN merchant_baseline b ON b.MERCHANT_ID = p.MERCHANT_ID;
  RETURN 'PAYMENT_FEATURES rebuilt: ' || (SELECT COUNT(*) FROM PAYMENT_FEATURES) || ' rows';
END;
$$;

-- ---------------------------------------------------------------- step 2: model + scoring (Python)
CREATE OR REPLACE PROCEDURE SCORE_PAYMENTS(CONTAMINATION FLOAT DEFAULT 0.01)
RETURNS STRING
LANGUAGE PYTHON
RUNTIME_VERSION = '3.11'
PACKAGES = ('snowflake-snowpark-python', 'pandas', 'pyarrow', 'scikit-learn')
HANDLER = 'run'
AS
$$
import pandas as pd
from sklearn.ensemble import IsolationForest

FEATURES = ["LOG_AMOUNT_VS_MERCHANT", "CARD_COUNTRY_MISMATCH",
            "SHOPPER_TXN_30MIN", "SHOPPER_DECLINES_DAY"]

def run(session, contamination: float) -> str:
    # Sort so the seeded sample picks the same rows in every environment
    df = session.table("PAYMENT_FEATURES").to_pandas().sort_values("PAYMENT_ID").reset_index(drop=True)
    X = df[FEATURES].fillna(0)

    # Unsupervised: fit on a sample, score everything
    model = IsolationForest(n_estimators=200, contamination=contamination, random_state=42)
    model.fit(X.sample(n=min(200_000, len(X)), random_state=42))

    df["ANOMALY_SCORE"] = -model.score_samples(X)          # higher = more anomalous
    df["IS_FLAGGED"] = model.predict(X) == -1
    df["SCORED_AT"] = pd.Timestamp.utcnow().tz_localize(None)

    out = df[["PAYMENT_ID", "MERCHANT_ID", "SHOPPER_ID", "CREATED_AT", "AMOUNT_USD",
              *FEATURES, "ANOMALY_SCORE", "IS_FLAGGED", "IS_INJECTED_ANOMALY", "SCORED_AT"]]
    session.write_pandas(out, "PAYMENT_ANOMALY_SCORES", auto_create_table=True, overwrite=True,
                         use_logical_type=True)  # keep timestamps as TIMESTAMP, not epoch NUMBER

    flagged = int(out["IS_FLAGGED"].sum())
    caught = int((out["IS_FLAGGED"] & out["IS_INJECTED_ANOMALY"]).sum())
    injected = int(out["IS_INJECTED_ANOMALY"].sum())
    return f"scored={len(out)} flagged={flagged} recall_on_injected={caught}/{injected}"
$$;

-- ---------------------------------------------------------------- task graph
CREATE OR REPLACE TASK T_BUILD_FEATURES
  WAREHOUSE = <% wh %>
  SCHEDULE = 'USING CRON 0 6 * * * America/Edmonton'
  SUSPEND_TASK_AFTER_NUM_FAILURES = 3
  COMMENT = 'Root: rebuild payment features daily (06:00 MT) - workshop live change - Robyn'
AS
  CALL BUILD_FEATURES(30);

CREATE OR REPLACE TASK T_SCORE_PAYMENTS
  WAREHOUSE = <% wh %>
  AFTER T_BUILD_FEATURES
AS
  CALL SCORE_PAYMENTS(0.01);

CREATE OR REPLACE TASK T_MERCHANT_RISK_SUMMARY
  WAREHOUSE = <% wh %>
  AFTER T_SCORE_PAYMENTS
AS
  CREATE OR REPLACE TABLE MERCHANT_DAILY_RISK AS
  SELECT MERCHANT_ID, CREATED_AT::DATE AS PAYMENT_DATE,
         COUNT(*)                         AS PAYMENTS,
         SUM(IFF(IS_FLAGGED, 1, 0))       AS FLAGGED_PAYMENTS,
         ROUND(SUM(IFF(IS_FLAGGED, AMOUNT_USD, 0)), 2) AS FLAGGED_AMOUNT_USD,
         ROUND(AVG(ANOMALY_SCORE), 4)     AS AVG_ANOMALY_SCORE
  FROM PAYMENT_ANOMALY_SCORES
  GROUP BY 1, 2;

-- Resume children first, then the root
SELECT SYSTEM$TASK_DEPENDENTS_ENABLE('T_BUILD_FEATURES');
