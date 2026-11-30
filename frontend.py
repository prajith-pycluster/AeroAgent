"""
Tevelo • Intelligent Travel, Effortlessly Planned
Main application entry point. Handles global page configuration,
styling, session state initialization, top-level navigation, and modular routing.
"""
import uuid
import streamlit as st

# Reusable components
from components.constants import IMAGES
from components.styles import apply_custom_styles, SUITCASE_B64, load_suitcase_b64
from components.parser import (
    parse_full_dossier,
    get_trip_metadata,
    _clean_md,
    _format_card_text,
    split_title_desc,
    resolve_contextual_suggestions,
    _extract_activity_cost,
    _get_activity_icon,
    _parse_activities_from_block,
)
from components.summary_table import render_quick_summary_table
from components.journey_map import render_candy_crush_map
from components.navbar import render_top_nav
from components.footer import render_tevelo_footer

# Modular page controllers
from pages.plan_trip import render_plan_trip_page, _handle_trip_approval, _handle_trip_decline
from pages.my_trips import render_my_trips_page


def main():
    # ============================================================
    # 1. PAGE CONFIGURATION
    # ============================================================

    st.set_page_config(
        page_title="Tevelo • Intelligent Travel, Effortlessly Planned",
        page_icon="✈️",
        layout="wide",
        initial_sidebar_state="collapsed",
        menu_items={
            "Get Help": "https://github.com/prajith-pycluster/AeroAgent",
            "Report a bug": "https://github.com/prajith-pycluster/AeroAgent/issues",
            "About": "Tevelo — Autonomous Multi-Agent AI Travel Intelligence Platform",
        },
    )

    # ============================================================
    # 2. DESIGN SYSTEM & COMIC SANS MS STYLING
    # ============================================================

    apply_custom_styles()

    # ============================================================
    # 3. SESSION STATE INITIALIZATION (PRESERVING BACKEND VALUES)
    # ============================================================

    if "user_id" not in st.session_state:
        st.session_state.user_id = "traveler_001"

    if "thread_id" not in st.session_state:
        st.session_state.thread_id = f"{st.session_state.user_id}_{uuid.uuid4().hex[:8]}"

    if "active_view" not in st.session_state:
        st.session_state.active_view = "planner"

    if "active_trip_id" not in st.session_state:
        st.session_state.active_trip_id = None

    if "pending_plan" not in st.session_state:
        st.session_state.pending_plan = None

    if "approval_notice" not in st.session_state:
        st.session_state.approval_notice = None

    if "decline_notice" not in st.session_state:
        st.session_state.decline_notice = False

    if "pending_modification" not in st.session_state:
        st.session_state.pending_modification = None

    if "latest_result" not in st.session_state:
        st.session_state.latest_result = None

    if "waiting_for_approval" not in st.session_state:
        st.session_state.waiting_for_approval = False

    if "agent_progress" not in st.session_state:
        st.session_state.agent_progress = {}

    if "query_input" not in st.session_state:
        st.session_state.query_input = ""

    if "text_area_version" not in st.session_state:
        st.session_state.text_area_version = 0

    user_id = st.session_state.user_id
    progress_storage_key = f"tevelo_journey_progress_{st.session_state.thread_id}"
    if progress_storage_key not in st.session_state:
        st.session_state[progress_storage_key] = {}

    config = {
        "configurable": {
            "thread_id": st.session_state.thread_id
        }
    }

    # ============================================================
    # 4. TOP NAVIGATION BAR
    # ============================================================

    render_top_nav(user_id)

    # ============================================================
    # 5. MODULAR ROUTING
    # ============================================================

    active_view = st.session_state.get("active_view", "planner")

    if active_view == "planner":
        render_plan_trip_page(user_id=user_id, config=config)
    elif active_view in ("my_trips", "trip_detail"):
        render_my_trips_page(user_id=user_id)
    else:
        render_plan_trip_page(user_id=user_id, config=config)

    # ============================================================
    # 6. GLOBAL FOOTER
    # ============================================================

    render_tevelo_footer(user_id)


if __name__ == "__main__":
    main()


# ============================================================
# 7. BACKWARD COMPATIBILITY RE-EXPORTS
# ============================================================

__all__ = [
    "main",
    "parse_full_dossier",
    "get_trip_metadata",
    "render_quick_summary_table",
    "render_candy_crush_map",
    "render_tevelo_footer",
    "_handle_trip_approval",
    "_handle_trip_decline",
    "_format_card_text",
    "_clean_md",
    "split_title_desc",
    "resolve_contextual_suggestions",
    "_extract_activity_cost",
    "_get_activity_icon",
    "_parse_activities_from_block",
    "IMAGES",
    "SUITCASE_B64",
    "render_plan_trip_page",
    "render_my_trips_page",
]
