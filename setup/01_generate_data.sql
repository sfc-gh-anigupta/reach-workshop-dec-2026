-- =============================================================================
-- 01_generate_data.sql  (run once, as SYSADMIN)
-- Synthetic cross-border payments for a merchant-of-record business.
-- ~1M payments over 90 days, 2,000 merchants, 150k shoppers, 12 currencies.
-- About 0.9% of payments are injected anomalies (IS_INJECTED_ANOMALY = TRUE)
-- so attendees can check how well the model finds them. The flag is ground
-- truth for the lab only; the model never sees it.
-- =============================================================================
USE ROLE SYSADMIN;
USE WAREHOUSE REACH_WORKSHOP_WH;
USE SCHEMA REACH_RAW.PAYMENTS;

-- ---------------------------------------------------------------- currencies
CREATE OR REPLACE TABLE CURRENCIES (CURRENCY STRING, COUNTRY STRING, BASE_RATE_TO_USD FLOAT) AS
SELECT * FROM VALUES
  ('USD','US',1.00),('CAD','CA',0.73),('EUR','DE',1.08),('GBP','GB',1.27),
  ('AUD','AU',0.66),('JPY','JP',0.0067),('MXN','MX',0.058),('BRL','BR',0.20),
  ('INR','IN',0.012),('SGD','SG',0.74),('CHF','CH',1.13),('SEK','SE',0.095);

-- ---------------------------------------------------------------- daily FX rates (random walk)
CREATE OR REPLACE TABLE FX_RATES AS
WITH days AS (
  SELECT DATEADD(day, -SEQ4(), CURRENT_DATE()) AS RATE_DATE
  FROM TABLE(GENERATOR(ROWCOUNT => 120))
)
SELECT d.RATE_DATE, c.CURRENCY,
       ROUND(c.BASE_RATE_TO_USD * (1 + 0.04 * SIN(DATEDIFF(day, '2026-01-01', d.RATE_DATE) / 9.0 + HASH(c.CURRENCY) % 7)
                                     + UNIFORM(-0.005::FLOAT, 0.005::FLOAT, RANDOM())), 6) AS RATE_TO_USD
FROM days d CROSS JOIN CURRENCIES c;

-- ---------------------------------------------------------------- merchants
CREATE OR REPLACE TABLE MERCHANTS AS
SELECT SEQ4() + 1                                                    AS MERCHANT_ID,
       'MERCH_' || LPAD(SEQ4() + 1, 5, '0')                          AS MERCHANT_NAME,
       ARRAY_CONSTRUCT('Apparel','Electronics','Gaming','Travel','Subscriptions',
                       'Home','Beauty','Sporting Goods')[UNIFORM(0, 7, RANDOM())]::STRING AS VERTICAL,
       ARRAY_CONSTRUCT('US','CA','GB','DE','AU')[UNIFORM(0, 4, RANDOM())]::STRING         AS HOME_COUNTRY,
       ROUND(EXP(UNIFORM(2.5::FLOAT, 5.5::FLOAT, RANDOM())), 2)      AS TYPICAL_ORDER_USD,
       DATEADD(day, -UNIFORM(100, 1500, RANDOM()), CURRENT_DATE())   AS ONBOARDED_ON
FROM TABLE(GENERATOR(ROWCOUNT => 2000));

-- ---------------------------------------------------------------- shoppers
CREATE OR REPLACE TABLE SHOPPERS AS
SELECT s.SHOPPER_ID, c.CURRENCY AS HOME_CURRENCY, c.COUNTRY AS HOME_COUNTRY
FROM (SELECT SEQ4() + 1 AS SHOPPER_ID, UNIFORM(1, 12, RANDOM()) AS CUR_IDX
      FROM TABLE(GENERATOR(ROWCOUNT => 150000))) s
JOIN (SELECT CURRENCY, COUNTRY, ROW_NUMBER() OVER (ORDER BY CURRENCY) AS IDX FROM CURRENCIES) c
  ON c.IDX = s.CUR_IDX;

-- ---------------------------------------------------------------- payments
CREATE OR REPLACE TABLE PAYMENTS AS
WITH base AS (
  SELECT SEQ8() + 1                                                         AS PAYMENT_ID,
         UNIFORM(1, 2000, RANDOM())                                         AS MERCHANT_ID,
         UNIFORM(1, 150000, RANDOM())                                       AS SHOPPER_ID,
         DATEADD(second, -UNIFORM(0, 90 * 86400, RANDOM()), CURRENT_TIMESTAMP())::TIMESTAMP_NTZ AS CREATED_AT,
         UNIFORM(1, 1000, RANDOM())                                         AS ANOMALY_ROLL,
         UNIFORM(1, 100, RANDOM())                                          AS STATUS_ROLL,
         UNIFORM(1, 100, RANDOM())                                          AS METHOD_ROLL,
         NORMAL(0::FLOAT, 0.35::FLOAT, RANDOM())                            AS AMOUNT_NOISE
  FROM TABLE(GENERATOR(ROWCOUNT => 1000000))
)
SELECT b.PAYMENT_ID, b.MERCHANT_ID, b.SHOPPER_ID, b.CREATED_AT,
       s.HOME_CURRENCY                                                      AS CURRENCY,
       s.HOME_COUNTRY                                                       AS SHOPPER_COUNTRY,
       -- card issued in shopper's country, except for injected geo anomalies
       IFF(b.ANOMALY_ROLL BETWEEN 3 AND 4,
           ARRAY_CONSTRUCT('NG','RU','VN','UA','PK')[UNIFORM(0, 4, RANDOM())]::STRING,
           s.HOME_COUNTRY)                                                  AS CARD_COUNTRY,
       ROUND(m.TYPICAL_ORDER_USD * EXP(b.AMOUNT_NOISE)
             -- injected amount anomalies: 15-40x the merchant's typical basket
             * IFF(b.ANOMALY_ROLL <= 2, UNIFORM(15::FLOAT, 40::FLOAT, RANDOM()), 1)
             / fx.RATE_TO_USD, 2)                                           AS AMOUNT_LOCAL,
       CASE WHEN b.METHOD_ROLL <= 70 THEN 'CARD'
            WHEN b.METHOD_ROLL <= 85 THEN 'WALLET'
            WHEN b.METHOD_ROLL <= 95 THEN 'BANK_TRANSFER'
            ELSE 'BNPL' END                                                 AS PAYMENT_METHOD,
       CASE WHEN b.ANOMALY_ROLL = 5            THEN 'DECLINED'   -- injected: decline storm
            WHEN b.STATUS_ROLL <= 92           THEN 'CAPTURED'
            WHEN b.STATUS_ROLL <= 97           THEN 'DECLINED'
            ELSE 'REFUNDED' END                                             AS STATUS,
       b.ANOMALY_ROLL <= 5                                                  AS IS_INJECTED_ANOMALY
FROM base b
JOIN MERCHANTS m ON m.MERCHANT_ID = b.MERCHANT_ID
JOIN SHOPPERS  s ON s.SHOPPER_ID  = b.SHOPPER_ID
JOIN FX_RATES fx ON fx.CURRENCY = s.HOME_CURRENCY AND fx.RATE_DATE = b.CREATED_AT::DATE;

-- Velocity anomalies: 300 shoppers each make a burst of 15 payments within ~20 minutes
INSERT INTO PAYMENTS
SELECT (SELECT MAX(PAYMENT_ID) FROM PAYMENTS) + ROW_NUMBER() OVER (ORDER BY v.SHOPPER_ID, g.I),
       v.MERCHANT_ID, v.SHOPPER_ID,
       DATEADD(second, g.I * UNIFORM(30, 90, RANDOM()), v.BURST_START),
       s.HOME_CURRENCY, s.HOME_COUNTRY, s.HOME_COUNTRY,
       ROUND(m.TYPICAL_ORDER_USD * UNIFORM(0.8::FLOAT, 1.5::FLOAT, RANDOM()) / fx.RATE_TO_USD, 2),
       'CARD', IFF(UNIFORM(1, 3, RANDOM()) = 1, 'DECLINED', 'CAPTURED'), TRUE
FROM (SELECT UNIFORM(1, 150000, RANDOM()) AS SHOPPER_ID, UNIFORM(1, 2000, RANDOM()) AS MERCHANT_ID,
             DATEADD(second, -UNIFORM(3600, 89 * 86400, RANDOM()), CURRENT_TIMESTAMP())::TIMESTAMP_NTZ AS BURST_START
      FROM TABLE(GENERATOR(ROWCOUNT => 300))) v
CROSS JOIN (SELECT SEQ4() AS I FROM TABLE(GENERATOR(ROWCOUNT => 15))) g
JOIN SHOPPERS  s ON s.SHOPPER_ID  = v.SHOPPER_ID
JOIN MERCHANTS m ON m.MERCHANT_ID = v.MERCHANT_ID
JOIN FX_RATES fx ON fx.CURRENCY = s.HOME_CURRENCY AND fx.RATE_DATE = v.BURST_START::DATE;

-- Quick sanity check
SELECT COUNT(*) AS PAYMENTS, SUM(IFF(IS_INJECTED_ANOMALY, 1, 0)) AS INJECTED,
       MIN(CREATED_AT) AS FIRST_TS, MAX(CREATED_AT) AS LAST_TS
FROM PAYMENTS;
