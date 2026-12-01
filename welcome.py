"""Opening page: QR code to this app, agenda and logistics."""

import io
from urllib.parse import urlsplit

import segno
import streamlit as st

# (time MT, title, detail, icon)
AGENDA = [
    ("9:00", "Welcome and setup", "Accounts, roles, Git workspace", ":material/waving_hand:"),
    ("9:15", "Part 1 · Explore and model", "Notebook: payments data, Isolation Forest", ":material/science:"),
    ("10:15", "Break", "Coffee", ":material/coffee:"),
    ("10:25", "Part 1 · Data to production", "Stored procedures, task graph, Git, CI/CD", ":material/rocket_launch:"),
    ("11:30", "Part 2 · AI on the pipeline", "Cortex Search, Analyst and Agent, built with prompts", ":material/auto_awesome:"),
    ("12:15", "Lunch and open Q&A", "Bring your own use cases", ":material/restaurant:"),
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
    st.caption("Hands-on workshop · Tue Dec 1, 2026 · 9:00 MT · Calgary")

    left, right = st.columns([3, 2], gap="large")

    with left:
        st.subheader("Today", icon=":material/schedule:")
        for time, title, detail, icon in AGENDA:
            with st.container(border=True):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.badge(time, icon=icon, color="orange" if "Lunch" in title or "Break" in title else "blue", width=78)
                    st.markdown(f"**{title}**  \n:gray[{detail}]")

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
            st.caption("We are bringing lunch.")
        with b.container(border=True, height="stretch"):
            st.markdown(":material/forum: **Open Q&A**")
            st.caption("Ask anything, anytime. Over lunch too.")
        with st.container(border=True):
            st.markdown(":material/laptop_mac: **Bring**")
            st.caption("A laptop, your Snowflake login, and a GitHub account.")
