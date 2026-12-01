"""Opening page: QR code to this app, agenda and logistics."""

import io
from urllib.parse import urlsplit

import segno
import streamlit as st

# (time MT, title, detail, icon, mode)
AGENDA = [
    ("9:00", "Welcome", "Goals for today, sign in to Snowflake", ":material/waving_hand:", None),
    ("9:10", "Part 1 · Explore and model", "Notebook: payments data, Isolation Forest", ":material/science:", "Demo"),
    ("9:40", "Part 1 · Data to production", "Stored procedures, task graph, Git, CI/CD", ":material/rocket_launch:", "Demo"),
    ("10:10", "Part 2 · AI on the pipeline", "Cortex Search, Analyst and Agent, built with prompts", ":material/auto_awesome:", "Hands-on"),
    ("11:00", "Lunch and open Q&A", "Until 12:00. Bring your own use cases", ":material/restaurant:", None),
]


@st.cache_data
def qr_png(url: str) -> bytes:
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="png", scale=10, border=2, dark="#11567F")
    return buf.getvalue()


def app_url() -> str:
    parts = urlsplit(st.context.url or "")
    return f"{parts.scheme}://{parts.netloc}/" if parts.netloc else ""


def welcome():
    st.title("Reach × Snowflake", icon=":material/ac_unit:")
    st.caption("Hands-on workshop · Tue Dec 1, 2026 · 9:00–11:00 MT, lunch until 12:00 · Calgary")

    left, right = st.columns([3, 2], gap="large")

    with left:
        st.subheader("Today", icon=":material/schedule:")
        for time, title, detail, icon, mode in AGENDA:
            with st.container(border=True):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.badge(time, icon=icon, color="orange" if "Lunch" in title else "blue", width=78)
                    st.markdown(f"**{title}**  \n:gray[{detail}]")
                    if mode:
                        st.space("stretch")
                        if mode == "Demo":
                            st.badge("Demo · watch", icon=":material/visibility:", color="gray")
                        else:
                            st.badge("Hands-on", icon=":material/keyboard:", color="green")

    with right:
        url = app_url()
        with st.container(border=True, horizontal_alignment="center"):
            st.markdown("**Scan to follow along**", text_alignment="center")
            if url:
                st.image(qr_png(url), width=260, alt=f"QR code linking to {url}")
                st.caption(url, text_alignment="center")
            else:
                st.caption("Open this app in a browser to see its QR code.", text_alignment="center")

        a, b = st.columns(2)
        with a.container(border=True, height="stretch"):
            st.markdown(":material/restaurant: **Lunch is on us**")
            st.caption("11:00–12:00. We are bringing lunch.")
        with b.container(border=True, height="stretch"):
            st.markdown(":material/forum: **Open Q&A**")
            st.caption("Ask anything, anytime. Over lunch too.")
        with st.container(border=True):
            st.markdown(":material/laptop_mac: **Bring**")
            st.caption("A laptop and your Snowflake login. Part 2 runs in Snowsight, nothing to install.")
