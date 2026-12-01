"""Part 2: build Cortex Search, Cortex Analyst and a Cortex Agent on top of the pipeline, using prompts only."""

import hashlib
import html

import streamlit as st

# Banner. Click the moon: northern lights over the Rockies (pure CSS, no JavaScript).
HERO = """
<style>
.ai-hero { position: relative; overflow: hidden; border-radius: 12px; padding: 34px 32px 120px;
  background: linear-gradient(180deg, #06121F 0%, #0B2540 60%, #11567F 100%); color: #E6F4FB; }
.ai-hero h1 { margin: 10px 0 6px; font-size: 2.1rem; line-height: 1.15; color: #FFFFFF; }
.ai-hero p { margin: 0; max-width: 640px; color: #B9DDF0; font-size: 1.02rem; }
.ai-chip { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: .8rem;
  border: 1px solid rgba(185,221,240,.35); color: #B9DDF0; }
.ai-stars { position: absolute; inset: 0; pointer-events: none;
  background-image: radial-gradient(1.5px 1.5px at 12% 22%, #fff, transparent),
    radial-gradient(1px 1px at 28% 12%, #fff, transparent), radial-gradient(1px 1px at 47% 30%, #fff, transparent),
    radial-gradient(1.5px 1.5px at 63% 16%, #fff, transparent), radial-gradient(1px 1px at 78% 34%, #fff, transparent),
    radial-gradient(1px 1px at 91% 10%, #fff, transparent), radial-gradient(1px 1px at 36% 44%, #fff, transparent);
  opacity: .7; }
.ai-range { position: absolute; left: 0; right: 0; bottom: 0; height: 120px; pointer-events: none; }
.ai-range.back { background: #0E2E4A; opacity: .9;
  clip-path: polygon(0 100%, 0 65%, 10% 25%, 17.5% 58%, 27.5% 10%, 37.5% 55%, 46.5% 23%, 57.5% 62%, 67.5% 17%, 77.5% 52%, 86.5% 28%, 100% 67%, 100% 100%); }
.ai-range.front { background: #07131F;
  clip-path: polygon(0 100%, 0 80%, 12.5% 55%, 25% 78%, 35% 50%, 46.5% 77%, 58.5% 48%, 71.5% 80%, 83.5% 55%, 100% 82%, 100% 100%); }
#ai-aurora-toggle { position: absolute; opacity: 0; pointer-events: none; }
.ai-moon { position: absolute; top: 22px; right: 30px; width: 30px; height: 30px; border-radius: 50%;
  background: #F4F1DE; box-shadow: 0 0 18px rgba(244,241,222,.55); cursor: pointer; z-index: 3;
  transition: transform .3s; }
.ai-moon:hover { transform: scale(1.15); }
.ai-moon::after { content: ""; position: absolute; top: 4px; left: 9px; width: 26px; height: 26px;
  border-radius: 50%; background: #0A1E33; }
.ai-aurora { position: absolute; inset: -20% -10% 30% -10%; opacity: 0; transition: opacity 1.2s;
  pointer-events: none; filter: blur(28px); mix-blend-mode: screen; z-index: 1; }
.ai-aurora span { position: absolute; top: 0; height: 100%; width: 45%; border-radius: 50%;
  animation: ai-sway 7s ease-in-out infinite alternate; }
.ai-aurora span:nth-child(1) { left: 0; background: radial-gradient(ellipse at center, rgba(57,255,160,.75), transparent 65%); }
.ai-aurora span:nth-child(2) { left: 30%; background: radial-gradient(ellipse at center, rgba(41,181,232,.7), transparent 65%); animation-duration: 9s; }
.ai-aurora span:nth-child(3) { left: 58%; background: radial-gradient(ellipse at center, rgba(178,102,255,.6), transparent 65%); animation-duration: 11s; }
@keyframes ai-sway { from { transform: translateX(-8%) skewX(-12deg) scaleY(.9); }
  to { transform: translateX(10%) skewX(12deg) scaleY(1.15); } }
.ai-hint { position: absolute; top: 60px; right: 22px; font-size: .72rem; color: #B9DDF0; opacity: 0;
  transition: opacity .8s; z-index: 3; }
#ai-aurora-toggle:checked ~ .ai-aurora { opacity: 1; }
#ai-aurora-toggle:checked ~ .ai-hint { opacity: .9; }
#ai-aurora-toggle:checked ~ .ai-moon { box-shadow: 0 0 30px rgba(57,255,160,.8); }
.ai-content { position: relative; z-index: 2; }
</style>
<div class="ai-hero">
  <input type="checkbox" id="ai-aurora-toggle" />
  <div class="ai-stars"></div>
  <div class="ai-aurora"><span></span><span></span><span></span></div>
  <label for="ai-aurora-toggle" class="ai-moon" title="Hmm, what does this do?"></label>
  <div class="ai-hint">Aurora over the Rockies</div>
  <div class="ai-content">
    <span class="ai-chip">Part 2 · Built with prompts only</span>
    <h1>Ask your pipeline anything</h1>
    <p>Turn this morning's anomaly scores into an assistant your risk team can question in plain English.</p>
  </div>
  <div class="ai-range back"></div>
  <div class="ai-range front"></div>
</div>
"""

ARCHITECTURE = """
flowchart LR
    P[("Part 1 pipeline<br/>anomaly scores")] --> V["FLAGGED_PAYMENTS<br/>view"]
    V --> SV["Semantic view"] --> A["Cortex Analyst<br/>numbers"]
    V --> N["Case notes +<br/>playbook"] --> S["Cortex Search<br/>context"]
    A --> G{{"Cortex Agent"}}
    S --> G
    G --> Q(["Risk team asks<br/>in plain English"])
    classDef data fill:#E8F6FD,stroke:#29B5E8,color:#0F2A3D
    classDef tool fill:#11567F,stroke:#11567F,color:#FFFFFF
    classDef agent fill:#F5A623,stroke:#F5A623,color:#0F2A3D
    class P,V,SV,N data
    class A,S tool
    class G,Q agent
"""

ADMIN_PROMPT = """\
Using role ACCOUNTADMIN, set up the AI part of the Reach workshop:
1. Create a database REACH_AI owned by SYSADMIN.
2. Give role REACH_DS_DEVELOPER USAGE and CREATE SCHEMA on REACH_AI.
3. Grant role REACH_DS_DEVELOPER to these workshop users and make it their default role:
   <USER_1>, <USER_2>, <USER_3>
4. Make sure REACH_DS_DEVELOPER can use Cortex AI functions: grant it the
   database role SNOWFLAKE.CORTEX_USER if PUBLIC does not already have it.
5. If this account's region does not host the Claude and Llama models,
   enable cross-region inference (CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION').
6. Show me who holds REACH_DS_DEVELOPER and its grants at the end so I can check them."""

# (title, icon, badge color, minutes, creates, prompt)
STEPS = [
    ("Your own schema", ":material/person_pin:", "gray", 2, "REACH_AI.<your user>", """\
Use role REACH_DS_DEVELOPER and warehouse REACH_WORKSHOP_WH.
Create a schema in REACH_AI named after my Snowflake user name and make it my current schema.
Every object I ask for from now on goes in this schema."""),
    ("Structured data", ":material/table_chart:", "blue", 3, "FLAGGED_PAYMENTS", """\
Look at REACH_DS_PROD.PAYMENTS_ANOMALY.PAYMENT_ANOMALY_SCORES, REACH_DS_PROD.PAYMENTS_ANOMALY.MERCHANT_DAILY_RISK
and REACH_RAW.PAYMENTS.MERCHANTS.
Create a view FLAGGED_PAYMENTS in my schema with one row per scored payment: payment id, payment date,
merchant id and merchant name, merchant vertical and home country, shopper country, currency,
amount in USD, anomaly score, and whether it was flagged.
Show me 5 rows and the total number of flagged payments."""),
    ("Unstructured data", ":material/description:", "violet", 5, "FRAUD_CASE_NOTES · FRAUD_PLAYBOOK", """\
Create two tables in my schema with synthetic but realistic text.
1. FRAUD_CASE_NOTES: about 200 investigation notes written by risk analysts for the highest-scored
   flagged payments in FLAGGED_PAYMENTS. Columns: NOTE_ID, PAYMENT_ID, MERCHANT_ID, CREATED_AT,
   ANALYST, OUTCOME (confirmed fraud, false positive, needs more info), NOTE_TEXT (3-5 sentences).
   Mention patterns like card testing, amount spikes, unusual shopper country and decline bursts.
   Use AI_COMPLETE to write the note text from each payment's details.
2. FRAUD_PLAYBOOK: about 10 short policy sections (SECTION_TITLE, SECTION_TEXT) on how Reach
   handles each pattern: when to hold payouts, when to contact the merchant, when to escalate.
Show me 3 notes and the playbook titles."""),
    ("Cortex Search", ":material/search:", "green", 4, "FRAUD_NOTES_SEARCH", """\
Create a Cortex Search service FRAUD_NOTES_SEARCH in my schema that searches the note text in
FRAUD_CASE_NOTES and the section text in FRAUD_PLAYBOOK together (union them into one source).
Return the merchant id, payment id, outcome and title as attributes so results can be filtered.
Use warehouse REACH_WORKSHOP_WH and a target lag of 1 day.
When it is ready, search for "shopper testing many small cards" and show me the top 3 results."""),
    ("Cortex Analyst", ":material/query_stats:", "orange", 6, "PAYMENTS_RISK_SV", """\
Create a semantic view PAYMENTS_RISK_SV in my schema on FLAGGED_PAYMENTS and
REACH_DS_PROD.PAYMENTS_ANOMALY.MERCHANT_DAILY_RISK.
Dimensions: merchant, vertical, home country, shopper country, currency, payment date.
Metrics: number of payments, number of flagged payments, flag rate, flagged amount in USD,
average and maximum anomaly score.
Add synonyms (for example "suspicious" for flagged, "seller" for merchant) and 3 verified queries.
Then ask Cortex Analyst: "Which 5 merchants had the highest flagged amount in the last 7 days?"
and show me the SQL it generated and the answer."""),
    ("Cortex Agent", ":material/smart_toy:", "red", 5, "PAYMENTS_RISK_AGENT", """\
Create a Cortex Agent PAYMENTS_RISK_AGENT in my schema with two tools:
- a Cortex Analyst tool using semantic view PAYMENTS_RISK_SV, for numbers, trends and rankings
- a Cortex Search tool using FRAUD_NOTES_SEARCH, for case notes and playbook guidance
Instructions: you help Reach's risk team review flagged payments. Use the Analyst tool for any
question about counts, amounts or scores, and the Search tool for why something was flagged or what
to do about it. Cite the note or playbook section you used. Keep answers short.
Use warehouse REACH_WORKSHOP_WH, then test it with one numbers question and one "why" question."""),
    ("Ask the agent", ":material/forum:", "primary", 5, "Answers with sources", """\
Ask PAYMENTS_RISK_AGENT these questions one at a time and show each answer with the tools it used:
1. Which merchant had the most flagged payments this week, and what do the analyst notes say about it?
2. How many flagged payments were confirmed fraud versus false positives?
3. A merchant shows a burst of declined payments from a new country. What does our playbook say to do?"""),
]
BUILT_OBJECTS = [
    "FLAGGED_PAYMENTS (view)",
    "FRAUD_CASE_NOTES (table)",
    "FRAUD_PLAYBOOK (table)",
    "FRAUD_NOTES_SEARCH (Cortex Search)",
    "PAYMENTS_RISK_SV (semantic view)",
    "PAYMENTS_RISK_AGENT (Cortex Agent)",
]

# Prints a per-user code only when all six objects exist in the current schema.
# unlock_code() below recomputes the same value to verify it.
CLAIM_PROMPT = """\
Make my workshop schema in REACH_AI my current schema, then run this exactly as written and show me the result:

EXECUTE IMMEDIATE $$
DECLARE
  missing STRING DEFAULT '';
  n INTEGER;
BEGIN
  SHOW VIEWS LIKE 'FLAGGED_PAYMENTS';
  SELECT COUNT(*) INTO :n FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));
  IF (n = 0) THEN missing := missing || 'FLAGGED_PAYMENTS '; END IF;
  SHOW TABLES LIKE 'FRAUD_CASE_NOTES';
  SELECT COUNT(*) INTO :n FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));
  IF (n = 0) THEN missing := missing || 'FRAUD_CASE_NOTES '; END IF;
  SHOW TABLES LIKE 'FRAUD_PLAYBOOK';
  SELECT COUNT(*) INTO :n FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));
  IF (n = 0) THEN missing := missing || 'FRAUD_PLAYBOOK '; END IF;
  SHOW CORTEX SEARCH SERVICES LIKE 'FRAUD_NOTES_SEARCH';
  SELECT COUNT(*) INTO :n FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));
  IF (n = 0) THEN missing := missing || 'FRAUD_NOTES_SEARCH '; END IF;
  SHOW SEMANTIC VIEWS LIKE 'PAYMENTS_RISK_SV';
  SELECT COUNT(*) INTO :n FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));
  IF (n = 0) THEN missing := missing || 'PAYMENTS_RISK_SV '; END IF;
  SHOW AGENTS LIKE 'PAYMENTS_RISK_AGENT';
  SELECT COUNT(*) INTO :n FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));
  IF (n = 0) THEN missing := missing || 'PAYMENTS_RISK_AGENT '; END IF;
  IF (missing = '') THEN
    RETURN 'UNLOCK CODE: ' || UPPER(LEFT(SHA2('reach-aurora-' || CURRENT_USER()), 6)) || ' for ' || CURRENT_USER();
  END IF;
  RETURN 'Not yet. Missing: ' || missing;
END;
$$"""


def ai_overview():
    st.html(HERO)

    with st.container(horizontal=True):
        for label, value, icon in [
            ("Prompts", "7", ":material/terminal:"),
            ("Lines of SQL you write", "0", ":material/code_off:"),
            ("Cortex services", "3", ":material/hub:"),
            ("Hands-on", "50 min", ":material/timer:"),
        ]:
            st.metric(f"{icon} {label}", value, border=True)

    st.subheader("What you build", icon=":material/account_tree:")
    st.mermaid_chart(ARCHITECTURE, alt="Pipeline output feeds a semantic view for Cortex Analyst and case notes for Cortex Search; a Cortex Agent uses both.")

    a, b, c = st.columns(3)
    for col, icon, name, color, what in [
        (a, ":material/search:", "Cortex Search", "green", "Finds the right note or policy by meaning, not keywords."),
        (b, ":material/query_stats:", "Cortex Analyst", "orange", "Turns a plain question into correct SQL through a semantic view."),
        (c, ":material/smart_toy:", "Cortex Agent", "red", "Plans, calls the right tool, answers with sources."),
    ]:
        with col.container(border=True, height="stretch"):
            st.badge(name, icon=icon, color=color)
            st.caption(what)

    st.subheader("Where you end up", icon=":material/flag:")
    with st.container(border=True):
        with st.chat_message("user", avatar=":material/person:"):
            st.markdown("Which merchant had the most flagged payments this week, and why?")
        with st.chat_message("assistant", avatar=":material/smart_toy:"):
            with st.status("Cortex Analyst · counted flagged payments by merchant", type="step", state="complete"):
                st.code("SELECT merchant_name, COUNT_IF(is_flagged) ... GROUP BY 1 ORDER BY 2 DESC LIMIT 1", language="sql")
            with st.status("Cortex Search · 3 case notes, 1 playbook section", type="step", state="complete"):
                st.caption("Notes mention card testing: many sub-$5 payments from new shopper countries.")
            st.markdown(
                "**Merchant M-0412** had the most flagged payments this week. Analysts tied most of them to "
                "**card testing**. The playbook says: hold payouts for 24h and contact the merchant. "
                ":gray-badge[Note N-118] :gray-badge[Playbook 3.2]"
            )
        st.caption("Illustrative answer. Yours will use your own data.")

    st.subheader("Before you start", icon=":material/admin_panel_settings:")
    st.caption("Reach's admin does this in Reach's account. Attendees start at prompt 1.")
    a, b, c = st.columns(3)
    for col, n, title, what in [
        (a, "1", "Build the data", "Run setup 00 and 01: roles, databases, ~1M synthetic payments."),
        (b, "2", "Run the pipeline", "Deploy pipeline/deploy.sql to REACH_DS_PROD and run it once."),
        (c, "3", "Add attendees", "Paste the prompt below into Cortex Code with your users' names."),
    ]:
        with col.container(border=True, height="stretch"):
            st.badge(f"Step {n} · {title}", color="blue")
            st.caption(what)
    st.code(ADMIN_PROMPT, language=None, wrap_lines=True)
    st.link_button(
        "Full admin runbook",
        "https://github.com/sfc-gh-anigupta/reach-workshop-dec-2026/blob/main/setup/ADMIN_RUNBOOK.md",
        icon=":material/checklist:",
    )

    with st.container(horizontal=True):
        for label, url in [
            ("Cortex Search", "https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview"),
            ("Cortex Analyst", "https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst"),
            ("Semantic views", "https://docs.snowflake.com/en/user-guide/views-semantic/overview"),
            ("Cortex Agents", "https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents"),
            ("Cortex Code", "https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-snowsight"),
            ("Cross-region inference", "https://docs.snowflake.com/en/user-guide/snowflake-cortex/cross-region-inference"),
        ]:
            st.link_button(label, url, icon=":material/menu_book:")


def unlock_code(user: str) -> str:
    """Same formula as the check in CLAIM_PROMPT: first 6 hex chars of SHA-256, upper case."""
    return hashlib.sha256(f"reach-aurora-{user.strip().upper()}".encode()).hexdigest()[:6].upper()


def certificate_svg(user: str) -> str:
    rows = "".join(
        f'<text x="84" y="{318 + i * 30}" font-size="18" fill="#E6F4FB">&#10003;  {html.escape(obj)}</text>'
        for i, obj in enumerate(BUILT_OBJECTS)
    )
    name = html.escape(user.strip().upper())
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 560" font-family="Inter, Helvetica, Arial, sans-serif">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#06121F"/><stop offset=".65" stop-color="#0B2540"/><stop offset="1" stop-color="#11567F"/></linearGradient>
    <radialGradient id="g1" cx=".25" cy=".2" r=".45"><stop offset="0" stop-color="#39FFA0" stop-opacity=".55"/><stop offset="1" stop-color="#39FFA0" stop-opacity="0"/></radialGradient>
    <radialGradient id="g2" cx=".6" cy=".15" r=".45"><stop offset="0" stop-color="#29B5E8" stop-opacity=".5"/><stop offset="1" stop-color="#29B5E8" stop-opacity="0"/></radialGradient>
    <radialGradient id="g3" cx=".85" cy=".25" r=".4"><stop offset="0" stop-color="#B266FF" stop-opacity=".45"/><stop offset="1" stop-color="#B266FF" stop-opacity="0"/></radialGradient>
  </defs>
  <rect width="900" height="560" rx="22" fill="url(#sky)"/>
  <rect width="900" height="560" rx="22" fill="url(#g1)"/><rect width="900" height="560" rx="22" fill="url(#g2)"/><rect width="900" height="560" rx="22" fill="url(#g3)"/>
  <path d="M0 560 L0 470 L110 410 L200 455 L320 380 L440 450 L560 400 L690 460 L810 395 L900 440 L900 560 Z" fill="#0E2E4A"/>
  <path d="M0 560 L0 505 L150 470 L300 500 L420 465 L560 498 L700 462 L860 502 L900 490 L900 560 Z" fill="#07131F"/>
  <circle cx="820" cy="78" r="22" fill="#F4F1DE"/><circle cx="829" cy="72" r="20" fill="#0A1E33"/>
  <text x="64" y="86" font-size="16" letter-spacing="4" fill="#B9DDF0">REACH × SNOWFLAKE · DEC 1, 2026</text>
  <text x="64" y="150" font-size="54" font-weight="700" fill="#FFFFFF">Agent builder</text>
  <text x="64" y="200" font-size="22" fill="#B9DDF0">awarded to</text>
  <text x="64" y="250" font-size="40" font-weight="700" fill="#F5A623">{name}</text>
  <text x="64" y="292" font-size="16" fill="#B9DDF0">for building an AI agent on a production ML pipeline, using prompts only:</text>
  {rows}
</svg>"""


def reveal(user: str) -> None:
    st.html(
        """<style>
        @keyframes ai-full-sway { from { transform: translateX(-12%) skewX(-14deg); } to { transform: translateX(12%) skewX(14deg); } }
        @keyframes ai-full-fade { 0% { opacity: 0; } 15% { opacity: .85; } 80% { opacity: .85; } 100% { opacity: 0; } }
        .ai-sky { position: fixed; inset: 0; pointer-events: none; z-index: 999999; mix-blend-mode: screen;
          filter: blur(40px); animation: ai-full-fade 9s ease-in-out forwards; }
        .ai-sky span { position: absolute; top: -10%; height: 70%; width: 50%; border-radius: 50%;
          animation: ai-full-sway 5s ease-in-out infinite alternate; }
        .ai-sky span:nth-child(1) { left: -5%; background: radial-gradient(ellipse, rgba(57,255,160,.8), transparent 65%); }
        .ai-sky span:nth-child(2) { left: 28%; background: radial-gradient(ellipse, rgba(41,181,232,.75), transparent 65%); animation-duration: 7s; }
        .ai-sky span:nth-child(3) { left: 58%; background: radial-gradient(ellipse, rgba(178,102,255,.65), transparent 65%); animation-duration: 9s; }
        </style><div class="ai-sky"><span></span><span></span><span></span></div>"""
    )
    svg = certificate_svg(user)
    with st.container(border=True):
        st.subheader("You did it", icon=":material/military_tech:")
        st.caption("Six objects, three Cortex services, one agent, zero lines of SQL typed by hand.")
        st.image(svg, width="stretch", alt=f"Agent builder certificate for {user}")
        st.download_button(
            "Download certificate",
            svg,
            file_name=f"agent-builder-{user.strip().lower()}.svg",
            mime="image/svg+xml",
            icon=":material/download:",
        )


def ai_prompts():
    st.title("Build with prompts", icon=":material/terminal:")
    st.caption("Open Cortex Code in Snowsight (bottom right). Paste each prompt in order, check the result, tick it off.")

    done = sum(st.session_state.get(f"done_{i}", False) for i in range(len(STEPS)))
    st.progress(done / len(STEPS), text=f"{done} of {len(STEPS)} done")

    for i, (title, icon, color, minutes, creates, prompt) in enumerate(STEPS):
        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.badge(f"{i + 1} · {title}", icon=icon, color=color)
                st.badge(f"~{minutes} min", icon=":material/timer:", color="gray")
                st.space("stretch")
                st.checkbox("Done", key=f"done_{i}")
            st.caption(f"Creates **{creates}**")
            st.code(prompt, language=None, wrap_lines=True)

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.badge("8 · Claim your reward", icon=":material/lock:", color="yellow")
            st.badge("~1 min", icon=":material/timer:", color="gray")
        st.caption("Something is waiting at the end. It only opens for people who built all six objects.")
        st.code(CLAIM_PROMPT, language=None, wrap_lines=True)

        with st.form("unlock", border=False):
            user_col, code_col, button_col = st.columns([2, 1, 1], vertical_alignment="bottom")
            user = user_col.text_input("Your Snowflake user name", placeholder="e.g. JSMITH", key="unlock_user_input")
            code = code_col.text_input("Unlock code", placeholder="6 characters", max_chars=6, key="unlock_code_input")
            submitted = button_col.form_submit_button("Unlock", icon=":material/key:", width="stretch", key="unlock_submit")

        if submitted:
            if user.strip() and code.strip().upper() == unlock_code(user):
                st.session_state.unlocked_user = user.strip().upper()
            else:
                st.session_state.pop("unlocked_user", None)
                st.error("That code doesn't match this user name. Run prompt 8 again and copy the code exactly.", icon=":material/lock:")

    if "unlocked_user" in st.session_state:
        reveal(st.session_state.unlocked_user)
