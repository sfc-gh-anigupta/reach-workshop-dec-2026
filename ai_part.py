"""Part 2: build Cortex Search, Cortex Analyst and a Cortex Agent on top of the pipeline, using prompts only."""

import streamlit as st

ADMIN_PROMPT = """\
Using role ACCOUNTADMIN, set up the AI part of the Reach workshop:
1. Create a database REACH_AI owned by SYSADMIN.
2. Give role REACH_DS_DEVELOPER USAGE and CREATE SCHEMA on REACH_AI.
3. Make sure REACH_DS_DEVELOPER can use Cortex AI functions: grant it the
   database role SNOWFLAKE.CORTEX_USER if PUBLIC does not already have it.
4. If this account's region does not host the Claude and Llama models,
   enable cross-region inference (CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION').
5. Show me the grants on REACH_DS_DEVELOPER at the end so I can check them."""

STEPS = [
    {
        "title": "Your own schema",
        "goal": "Everyone builds in their own schema, so nobody overwrites anyone.",
        "creates": "REACH_AI.<your user>",
        "prompt": """\
Use role REACH_DS_DEVELOPER and warehouse REACH_WORKSHOP_WH.
Create a schema in REACH_AI named after my Snowflake user name and make it my current schema.
Every object I ask for from now on goes in this schema.""",
    },
    {
        "title": "Structured data for questions",
        "goal": "One clean view of flagged payments that Cortex Analyst can answer questions about.",
        "creates": "FLAGGED_PAYMENTS (view)",
        "prompt": """\
Look at REACH_DS_PROD.PAYMENTS_ANOMALY.PAYMENT_ANOMALY_SCORES, REACH_DS_PROD.PAYMENTS_ANOMALY.MERCHANT_DAILY_RISK
and REACH_RAW.PAYMENTS.MERCHANTS.
Create a view FLAGGED_PAYMENTS in my schema with one row per scored payment: payment id, payment date,
merchant id and merchant name, merchant vertical and home country, shopper country, currency,
amount in USD, anomaly score, and whether it was flagged.
Show me 5 rows and the total number of flagged payments.""",
    },
    {
        "title": "Unstructured data to search",
        "goal": "Analyst case notes and a playbook, the kind of text Cortex Search is built for.",
        "creates": "FRAUD_CASE_NOTES, FRAUD_PLAYBOOK (tables)",
        "prompt": """\
Create two tables in my schema with synthetic but realistic text.
1. FRAUD_CASE_NOTES: about 200 investigation notes written by risk analysts for the highest-scored
   flagged payments in FLAGGED_PAYMENTS. Columns: NOTE_ID, PAYMENT_ID, MERCHANT_ID, CREATED_AT,
   ANALYST, OUTCOME (confirmed fraud, false positive, needs more info), NOTE_TEXT (3-5 sentences).
   Mention patterns like card testing, amount spikes, unusual shopper country and decline bursts.
   Use AI_COMPLETE to write the note text from each payment's details.
2. FRAUD_PLAYBOOK: about 10 short policy sections (SECTION_TITLE, SECTION_TEXT) on how Reach
   handles each pattern: when to hold payouts, when to contact the merchant, when to escalate.
Show me 3 notes and the playbook titles.""",
    },
    {
        "title": "Cortex Search service",
        "goal": "Search the notes and the playbook by meaning, not keywords.",
        "creates": "FRAUD_NOTES_SEARCH (Cortex Search service)",
        "prompt": """\
Create a Cortex Search service FRAUD_NOTES_SEARCH in my schema that searches the note text in
FRAUD_CASE_NOTES and the section text in FRAUD_PLAYBOOK together (union them into one source).
Return the merchant id, payment id, outcome and title as attributes so results can be filtered.
Use warehouse REACH_WORKSHOP_WH and a target lag of 1 day.
When it is ready, search for "shopper testing many small cards" and show me the top 3 results.""",
    },
    {
        "title": "Semantic view for Cortex Analyst",
        "goal": "Business definitions on top of the pipeline output, so plain questions become correct SQL.",
        "creates": "PAYMENTS_RISK_SV (semantic view)",
        "prompt": """\
Create a semantic view PAYMENTS_RISK_SV in my schema on FLAGGED_PAYMENTS and
REACH_DS_PROD.PAYMENTS_ANOMALY.MERCHANT_DAILY_RISK.
Dimensions: merchant, vertical, home country, shopper country, currency, payment date.
Metrics: number of payments, number of flagged payments, flag rate, flagged amount in USD,
average and maximum anomaly score.
Add synonyms (for example "suspicious" for flagged, "seller" for merchant) and 3 verified queries.
Then ask Cortex Analyst: "Which 5 merchants had the highest flagged amount in the last 7 days?"
and show me the SQL it generated and the answer.""",
    },
    {
        "title": "Cortex Agent",
        "goal": "One assistant that picks the right tool: numbers from Analyst, context from Search.",
        "creates": "PAYMENTS_RISK_AGENT (Cortex Agent)",
        "prompt": """\
Create a Cortex Agent PAYMENTS_RISK_AGENT in my schema with two tools:
- a Cortex Analyst tool using semantic view PAYMENTS_RISK_SV, for numbers, trends and rankings
- a Cortex Search tool using FRAUD_NOTES_SEARCH, for case notes and playbook guidance
Instructions: you help Reach's risk team review flagged payments. Use the Analyst tool for any
question about counts, amounts or scores, and the Search tool for why something was flagged or what
to do about it. Cite the note or playbook section you used. Keep answers short.
Use warehouse REACH_WORKSHOP_WH, then test it with one numbers question and one "why" question.""",
    },
    {
        "title": "Ask the agent",
        "goal": "Questions that need both tools at once.",
        "creates": "Nothing new",
        "prompt": """\
Ask PAYMENTS_RISK_AGENT these questions one at a time and show each answer with the tools it used:
1. Which merchant had the most flagged payments this week, and what do the analyst notes say about it?
2. How many flagged payments were confirmed fraud versus false positives?
3. A merchant shows a burst of declined payments from a new country. What does our playbook say to do?""",
    },
]


def ai_overview():
    st.title("Part 2 · AI on the pipeline")
    st.caption("Cortex Search, Cortex Analyst and a Cortex Agent on top of the anomaly scores, built with prompts only.")

    with st.container(border=True):
        st.markdown(
            "**Part 1 pipeline output** → `PAYMENT_ANOMALY_SCORES`, `MERCHANT_DAILY_RISK`  \n"
            "**Structured** → semantic view → **Cortex Analyst** (numbers)  \n"
            "**Unstructured** → case notes and playbook → **Cortex Search** (context)  \n"
            "**Cortex Agent** → picks the right tool for each question"
        )

    a, b, c = st.columns(3)
    with a.container(border=True):
        st.markdown(":material/search: **Cortex Search**")
        st.caption("Meaning-based search over text: analyst notes and the fraud playbook.")
    with b.container(border=True):
        st.markdown(":material/query_stats: **Cortex Analyst**")
        st.caption("Plain-language questions turned into SQL through a semantic view.")
    with c.container(border=True):
        st.markdown(":material/smart_toy: **Cortex Agent**")
        st.caption("Plans, calls Analyst or Search, and answers with sources.")

    st.subheader("How to work")
    st.markdown(
        "1. Open **Cortex Code** in Snowsight (bottom-right).\n"
        "2. Copy each prompt from **Build with prompts** in order. Check the result before the next one.\n"
        "3. Everything you build goes in your own schema, `REACH_AI.<your user>`."
    )

    st.subheader("Before you start (admin, once)")
    st.code(ADMIN_PROMPT, language=None, wrap_lines=True)

    st.subheader("Docs")
    st.markdown(
        "- [Cortex Search](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview)\n"
        "- [Cortex Analyst](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst)\n"
        "- [Semantic views](https://docs.snowflake.com/en/user-guide/views-semantic/overview)\n"
        "- [Cortex Agents](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents)\n"
        "- [Cortex Code in Snowsight](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-snowsight)\n"
        "- [Cross-region inference](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cross-region-inference)"
    )


def ai_prompts():
    st.title("Build with prompts")
    st.caption("Paste each prompt into Cortex Code in order. Use the copy icon on each box.")
    for i, step in enumerate(STEPS, start=1):
        with st.container(border=True):
            left, right = st.columns([3, 2])
            left.markdown(f"**{i}. {step['title']}**  \n{step['goal']}")
            right.markdown(f":material/inventory_2: `{step['creates']}`")
            st.code(step["prompt"], language=None, wrap_lines=True)
