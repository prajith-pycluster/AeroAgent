"""
Plan a Trip page module for Tevelo.
Handles trip creation UI, curated destinations, custom travel requests,
multi-agent workflow orchestration via LangGraph, draft itinerary preview,
and human-in-the-loop trip approval/decline gates.
"""
import os
import re
import time
import uuid
from datetime import datetime
import streamlit as st

from langchain_core.messages import HumanMessage
from langgraph.types import Command
from graph import app
import trip_storage

from components.constants import IMAGES
from components.parser import parse_full_dossier, get_trip_metadata
from components.summary_table import render_quick_summary_table
from components.journey_map import render_candy_crush_map
from components.execution_dashboard import (
    AgentExecutionTracker,
    register_tracker,
    unregister_tracker,
    render_execution_dashboard,
)
from components.smart_scheduler import render_smart_scheduler_section


def _handle_trip_approval(pending_plan: dict, traveler_id: str, cfg: dict = None):
    if not pending_plan or not pending_plan.get("raw_dossier"):
        st.error("No pending itinerary found to approve.")
        return

    if cfg:
        try:
            state_snap = app.get_state(cfg)
            if state_snap.tasks and any(t.interrupts for t in state_snap.tasks):
                app.invoke(Command(resume={"approved": True, "feedback": ""}), config=cfg)
        except Exception as e:
            print(f"[Approval]: graph resume notice: {e}")

    raw_dossier = pending_plan["raw_dossier"]
    user_query = pending_plan.get("user_query", "")
    res = pending_plan.get("result", {})
    constraints = res.get("trip_constraints", {}) if res else {}

    parsed = parse_full_dossier(raw_dossier)
    meta = get_trip_metadata(parsed, constraints, user_query, trip_data=pending_plan)

    dest = meta["destination"]
    slug = re.sub(r'[^a-zA-Z0-9]', '', dest.lower())[:8] if dest else "trip"
    timestamp_slug = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    rand_suffix = uuid.uuid4().hex[:4]
    trip_id = f"trip_{slug}_{timestamp_slug}_{rand_suffix}"

    all_acts = []
    for d in parsed["days"]:
        all_acts.extend(d.get("activities", []))

    trip_record = {
        "trip_id": trip_id,
        "title": meta["title"],
        "origin": meta["origin"],
        "destination": meta["destination"],
        "duration": meta["duration_display"],
        "budget": meta["budget_display"],
        "raw_dossier": raw_dossier,
        "summary": parsed.get("summary", {}),
        "days": parsed["days"],
        "total_activities": len(all_acts),
        "current_version": 1,
        "user_query": user_query,
    }

    saved_id = trip_storage.save_trip(traveler_id, trip_record)
    trip_storage.save_trip_progress(traveler_id, saved_id, {}, len(all_acts))

    st.session_state.pending_plan = None
    st.session_state.latest_result = None
    st.session_state.waiting_for_approval = False
    st.session_state.execution_dashboard_data = None
    st.session_state.query_input = ""
    st.session_state.text_area_version = st.session_state.get("text_area_version", 0) + 1
    st.session_state.approval_notice = "Your trip has been approved and saved successfully! View and manage it in My Trips."
    st.session_state.reset_calendar_after_approval = True

    st.rerun()


def _handle_trip_decline(cfg: dict = None):
    if cfg:
        try:
            state_snap = app.get_state(cfg)
            if state_snap.tasks and any(t.interrupts for t in state_snap.tasks):
                app.invoke(Command(resume={"approved": False, "feedback": "Declined by user."}), config=cfg)
        except Exception as e:
            print(f"[Decline]: graph resume notice: {e}")

    st.session_state.pending_plan = None
    st.session_state.latest_result = None
    st.session_state.waiting_for_approval = False
    st.session_state.execution_dashboard_data = None
    st.session_state.decline_notice = True
    st.rerun()


def render_plan_trip_page(user_id: str = "traveler_001", config: dict = None):
    """Renders the complete trip planning interface."""
    if config is None:
        thread_id = st.session_state.get("thread_id", f"{user_id}_{uuid.uuid4().hex[:8]}")
        config = {"configurable": {"thread_id": thread_id}}

    # 1. Post-approval or post-decline notifications
    approval_notice = st.session_state.pop("approval_notice", None)
    if approval_notice:
        st.toast(approval_notice, icon="🎉", duration="short")

    if st.session_state.get("decline_notice"):
        st.info("ℹ️ Trip proposal was declined. You can submit a new travel request below.")
        st.session_state.decline_notice = False

    # 2. Hero Section
    hero_left, hero_right = st.columns([1.5, 1.1], gap="large")

    with hero_left:
        st.markdown(
            """
            <div class="brand-pill">
                <span class="status-dot"></span> Autonomous Multi-Agent Travel Platform
            </div>
            <h1 style="margin-bottom: 0.6rem;">
                Where would you like to travel?
            </h1>
            <h3 class="hero-tagline">
                Your Journey. Intelligently Planned.
            </h3>
            <p style="margin-bottom: 0;">
                Tell us where you want to go, how long, and your budget. Tevelo plans your flights, stays, weather and budget, then builds a day-by-day itinerary. You review it and approve or change it before it's final.
            </p>
            """,
            unsafe_allow_html=True,
        )

    with hero_right:
        st.markdown(
            """
            <div class="hero-image-wrapper">
                <img src="https://images.unsplash.com/photo-1436491865332-7a61a109cc05?auto=format&fit=crop&w=1200&q=85" alt="Aviation Flight" class="hero-image" />
            </div>
            <div class="hero-caption">
                Tevelo • Flights, stays and itinerary, planned together
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()

    # 3. Destination Showcase (Explore)
    st.markdown("## 🌍 Explore")
    st.caption("Select a curated destination to pre-fill mission parameters, or craft your own below:")

    dest_cols = st.columns(4)

    destinations = [
        ("Tokyo", "Japan", "🇯🇵", "tokyo", "Plan a 7-day trip to Tokyo, Japan with a budget of Rs. 2,50,000. I prefer 3 to 4-star hotels near transit stations, direct flights, and a mix of cultural temples, local food markets, and evening walks."),
        ("Paris", "France", "🇫🇷", "paris", "Plan a 5-day romantic getaway to Paris, France with a budget of Rs. 1,80,000. Focus on art museums, river cruises, and sidewalk cafés."),
        ("London", "United Kingdom", "🇬🇧", "london", "Plan a 6-day cultural tour of London, UK with a budget of Rs. 2,20,000. Include historic landmarks, West End theater, and walking tours."),
        ("Istanbul", "Turkey", "🇹🇷", "istanbul", "Plan a 5-day cultural trip to Istanbul, Turkey with a budget of Rs. 1,50,000. Focus on Ottoman architecture, bazaars, and Bosphorus cruises."),
    ]

    for idx, (name, country, flag, img_key, prompt_text) in enumerate(destinations):
        with dest_cols[idx]:
            with st.container(border=True):
                st.image(IMAGES[img_key], use_container_width=True)
                st.markdown(
                    f"""
                    <div style="text-align: center; padding: 4px 0 8px 0;">
                        <h3 style="margin: 0; font-size: 1.05rem;">{flag} {name}</h3>
                        <span style="font-size: 0.875rem; color: var(--text-muted);">{country}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.divider()

    # 4. Smart Trip Suggestions (Google Calendar Integration)
    render_smart_scheduler_section(user_id=user_id)

    # 5. Custom Travel Request
    st.markdown("## 🎯 Custom Travel Request")
    st.markdown(
        """
        <p style="margin-bottom: 0.75rem;">
            Specify your destination, duration, currency budget, and preferences:
        </p>
        """,
        unsafe_allow_html=True,
    )

    query_val = st.session_state.get("query_input", "")
    ta_version = st.session_state.get("text_area_version", 0)

    query = st.text_area(
        "Travel Request",
        value=query_val,
        placeholder=(
            "Describe your trip: destination, duration, budget, and preferences. "
            "Select optional travel dates in Smart Trip Suggestions.\n\n"
            "Example:\n"
            "Plan a 7-day trip to Tokyo, Japan with a budget of Rs. 2,50,000. "
            "I prefer 3 to 4-star hotels near transit stations, direct flights, "
            "and a mix of cultural temples, local food markets, and evening walks."
        ),
        height=140,
        label_visibility="collapsed",
        key=f"custom_travel_query_{ta_version}",
    )

    btn_col1, btn_col2 = st.columns([3, 1], gap="medium")

    with btn_col1:
        launch_button = st.button(
            "🚀 Launch Multi-Agent Workflow",
            type="primary",
            use_container_width=True,
            key="launch_mission",
        )

    with btn_col2:
        if st.button("🧹 Clear Input", use_container_width=True, key="btn_clear_input"):
            st.session_state.query_input = ""
            st.session_state.text_area_version = ta_version + 1
            st.rerun()

    # 5. Execution Interface
    if launch_button:
        if not query.strip():
            st.warning("✋ Please describe your travel destination and request to get started.")
        else:
            dashboard_placeholder = st.empty()

            thread_id = st.session_state.get("thread_id", f"{user_id}_{uuid.uuid4().hex[:8]}")
            config = {"configurable": {"thread_id": thread_id}}

            def on_tracker_update():
                summary = tracker.get_summary()
                with dashboard_placeholder.container():
                    render_execution_dashboard(summary, is_live=True)

            tracker = AgentExecutionTracker(thread_id=thread_id, on_update=on_tracker_update)
            register_tracker(thread_id, tracker)
            register_tracker(user_id, tracker)

            # Initial live render
            on_tracker_update()

            try:
                result = app.invoke(
                    {
                        "messages": [HumanMessage(content=query)],
                        "user_id": user_id,
                        "user_query": query,
                        "thread_id": thread_id,
                        "flight_results": "",
                        "hotel_results": "",
                        "weather_results": "",
                        "budget_results": "",
                        "itinerary": "",
                        "final_response": "",
                        "llm_calls": 0,
                    },
                    config=config,
                )

                tracker.finish_workflow(status="completed")
                final_summary = tracker.get_summary()
                st.session_state.execution_dashboard_data = final_summary

                raw_dossier = result.get("final_response") or result.get("itinerary") or ""
                st.session_state.pending_plan = {
                    "raw_dossier": raw_dossier,
                    "user_query": query,
                    "result": result,
                }
                st.session_state.latest_result = result
                st.session_state.waiting_for_approval = ("__interrupt__" in result)
                st.session_state.active_view = "planner"
                st.rerun()

            except Exception as e:
                tracker.finish_workflow(status="failed")
                st.session_state.execution_dashboard_data = tracker.get_summary()
                with dashboard_placeholder.container():
                    render_execution_dashboard(tracker.get_summary(), is_live=False)
                st.error(f"⚠️ Workflow Exception: {str(e)}")
            finally:
                unregister_tracker(thread_id)
                unregister_tracker(user_id)

    # 6. Pending Approval Review Section
    pending_plan = st.session_state.get("pending_plan")
    if pending_plan:
        st.divider()

        # Display completed execution dashboard above the review section
        if st.session_state.get("execution_dashboard_data"):
            render_execution_dashboard(st.session_state["execution_dashboard_data"], is_live=False)

        st.markdown(
            """
            <div class="approval-review-notice">
                <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem;">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <span style="font-size: 1.6rem;">🛡️</span>
                        <div>
                            <strong class="approval-review-title">Itinerary Generated — Traveler Review & Approval Required</strong>
                            <p class="approval-review-description" style="margin: 2px 0 0 0;">
                                Review the proposed day-by-day itinerary below. Approve to save this journey to My Trips, or Decline to reject and submit a new request.
                            </p>
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        raw_dossier = pending_plan.get("raw_dossier", "")
        parsed_pending = parse_full_dossier(raw_dossier)
        res_constraints = pending_plan.get("result", {}).get("trip_constraints", {}) if pending_plan.get("result") else {}
        pending_meta = get_trip_metadata(parsed_pending, res_constraints, pending_plan.get("user_query", ""), trip_data=pending_plan)

        render_quick_summary_table(pending_meta)
        render_candy_crush_map(parsed_pending["days"], {}, is_pending=True)

        st.divider()
        st.markdown("### 📋 Final Decision on Proposed Itinerary")
        st.caption("Confirm your decision to finalize this journey:")
        bot_app_col1, bot_app_col2, _ = st.columns([1.5, 1.2, 3])
        with bot_app_col1:
            if st.button("✅ Approve Trip", type="primary", use_container_width=True, key="btn_pending_approve_bot"):
                _handle_trip_approval(pending_plan, user_id, config)
        with bot_app_col2:
            if st.button("❌ Decline", type="secondary", use_container_width=True, key="btn_pending_decline_bot"):
                _handle_trip_decline(config)


if __name__ == "__main__":
    st.set_page_config(
        page_title="Tevelo • Plan a Trip",
        page_icon="✈️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    from components.styles import apply_custom_styles
    from components.navbar import render_top_nav
    from components.footer import render_tevelo_footer

    apply_custom_styles()
    u_id = st.session_state.get("user_id", "traveler_001")
    render_top_nav(u_id)
    render_plan_trip_page(u_id)
    render_tevelo_footer(u_id)
