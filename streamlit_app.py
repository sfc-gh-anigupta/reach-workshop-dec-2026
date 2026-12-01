import re
from pathlib import Path

import streamlit as st

from ai_part import ai_overview, ai_prompts
from welcome import welcome

st.set_page_config(page_title="Reach × Snowflake workshop", page_icon=":material/ac_unit:", layout="wide")

GUIDE = Path(__file__).parent / "guide.html"

# (section id in guide.html, sidebar title, icon). Order = sidebar order.
SECTIONS = [
    ("journey", "End-to-end flow", ":material/route:"),
    ("architecture", "Architecture", ":material/account_tree:"),
    ("objects", "Objects", ":material/database:"),
    ("roles", "Roles", ":material/badge:"),
    ("lift", "Task graph", ":material/schedule:"),
    ("samples", "Data samples", ":material/table_view:"),
    ("model", "Model results", ":material/insights:"),
    ("cicd", "CI/CD", ":material/merge:"),
    ("docs", "Documentation", ":material/menu_book:"),
]


@st.cache_data
def load_guide(mtime: float) -> tuple[str, str, str, dict[str, str]]:
    """Split guide.html into shared head, hero, shared tail and one block per section."""
    html = GUIDE.read_text()
    main_start = html.index('<main class="wrap">')
    main_end = html.index("</main>")
    hero_start = html.index("<!-- ======================================================== HERO -->")
    head = html[:hero_start]
    hero = html[hero_start:main_start]
    tail = html[main_end:]
    body = html[main_start:main_end]
    sections = {
        m.group(1): m.group(0)
        for m in re.finditer(r'<section id="([a-z]+)">.*?</section>', body, flags=re.S)
    }
    return head, hero, tail, sections


def render(section_id: str, with_hero: bool) -> None:
    head, hero, tail, sections = load_guide(GUIDE.stat().st_mtime)
    page = head + (hero if with_hero else "") + '<main class="wrap">' + sections[section_id] + tail
    st.iframe(page, height="content", alt=f"Workshop guide: {section_id}")


def make_page(section_id: str, title: str, icon: str, first: bool) -> st.Page:
    def page() -> None:
        render(section_id, with_hero=first)

    return st.Page(page, title=title, icon=icon, url_path=section_id)


nav = st.navigation(
    {
        "Start here": [
            st.Page(welcome, title="Welcome", icon=":material/waving_hand:", url_path="welcome", default=True),
        ],
        "Part 1 · Data to production": [
            make_page(sid, title, icon, i == 0) for i, (sid, title, icon) in enumerate(SECTIONS)
        ],
        "Part 2 · AI on the pipeline": [
            st.Page(ai_overview, title="Overview", icon=":material/auto_awesome:", url_path="ai"),
            st.Page(ai_prompts, title="Build with prompts", icon=":material/terminal:", url_path="ai-prompts"),
        ],
    },
    position="sidebar",
)
nav.run()
