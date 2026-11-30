"""
Smart Trip Suggestions UI component for Tevelo.
Integrates Google Calendar availability analysis, OAuth connection status,
interactive date-range selection, and smart recommendation cards with
one-click 'Plan This Trip' transfer to the multi-agent travel request.
"""
from datetime import date, timedelta
import streamlit as st

from services.google_calendar import (
    get_oauth_authorization_url,
    exchange_code_for_tokens,
    get_calendar_status,
    disconnect_calendar,
    analyze_calendar_availability,
    generate_trip_recommendations,
)


def handle_oauth_query_params(user_id: str = "traveler_001"):
    """
    Checks for Google OAuth 2.0 callback parameters (?code=... or ?error=...)
    in Streamlit's URL query params and handles authentication.
    """
    params = st.query_params

    # Handle error / cancellation from Google consent screen
    if "error" in params:
        err = params.get("error", "Access denied")
        st.warning(f"⚠️ Google Calendar sign-in was cancelled or encountered an error: {err}")
        try:
            st.query_params.clear()
        except Exception:
            pass
        return

    # Handle authorization code
    if "code" in params:
        code = params.get("code")
        with st.spinner("Connecting to Google Calendar..."):
            success, msg = exchange_code_for_tokens(code, user_id=user_id)
            if success:
                st.success(f"🎉 {msg}")
                # Clear query parameters to keep URL clean and prevent reuse of auth code
                try:
                    st.query_params.clear()
                except Exception:
                    pass
                st.rerun()
            else:
                st.error(f"⚠️ Google Calendar Connection Error: {msg}")
                try:
                    st.query_params.clear()
                except Exception:
                    pass


def _apply_dates_to_travel_request(start_str: str, end_str: str, duration_days: int):
    """
    Adds the selected travel dates to the custom request prompt.
    """
    text_area_version = st.session_state.get("text_area_version", 0)
    text_area_key = f"custom_travel_query_{text_area_version}"
    query = st.session_state.get(
        text_area_key,
        st.session_state.get("query_input", ""),
    )
    query_lines = [
        line
        for line in query.splitlines()
        if not line.strip().startswith("Preferred travel dates:")
    ]
    query = "\n".join(query_lines).rstrip()
    preferred_dates = (
        f"Preferred travel dates: {start_str} to {end_str} ({duration_days} days)."
    )
    st.session_state.query_input = (
        f"{query}\n\n{preferred_dates}" if query else preferred_dates
    )
    st.session_state.text_area_version = text_area_version + 1
    st.session_state.applied_dates_notice = f"Applied trip dates: {start_str} to {end_str} ({duration_days} days). Review your request below!"


def render_smart_scheduler_section(user_id: str = "traveler_001"):
    """
    Renders the '🗓️ Smart Trip Suggestions' section within the Plan a Trip page.
    """
    if st.session_state.pop("reset_calendar_after_approval", False):
        for key in (
            "calendar_search_start",
            "calendar_search_end",
            "calendar_preferred_duration",
        ):
            st.session_state.pop(key, None)
        st.session_state.calendar_analysis_results = None
        st.session_state.applied_dates_notice = None

    # 1. Process any incoming OAuth callback
    handle_oauth_query_params(user_id)

    st.markdown("## 🗓️ Smart Trip Suggestions")
    st.caption("Connect your Google Calendar to let Tevelo analyze your real-time commitments and recommend optimal travel windows.")

    # Check connection status
    status = get_calendar_status(user_id)
    is_connected = status.get("connected", False)
    is_configured = status.get("configured", False)
    user_email = status.get("email", "")
    user_tz = status.get("timezone", "UTC")

    # Connection Header Card
    with st.container(border=True):
        stat_c1, stat_c2 = st.columns([3, 2])

        with stat_c1:
            if is_connected:
                st.markdown(
                    f"""
                    <div style="display: flex; align-items: center; gap: 10px; padding: 4px 0;">
                        <span style="font-size: 1.5rem;">📅</span>
                        <div>
                            <div style="font-weight: 700; color: var(--text-primary); font-size: 1rem;">
                                🟢 Google Calendar Connected
                            </div>
                            <div style="font-size: 0.875rem; color: var(--text-muted);">
                                Account: <strong>{user_email}</strong> • Timezone: <code>{user_tz}</code>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    """
                    <div style="display: flex; align-items: center; gap: 10px; padding: 4px 0;">
                        <span style="font-size: 1.5rem;">📅</span>
                        <div>
                            <div style="font-weight: 700; color: var(--text-primary); font-size: 1rem;">
                                Google Calendar Integration
                            </div>
                            <div style="font-size: 0.875rem; color: var(--text-muted);">
                                Read-only calendar access. Never requests passwords.
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with stat_c2:
            if is_connected:
                if st.button("🔌 Disconnect Google Calendar", use_container_width=True, key="btn_disconnect_calendar"):
                    disconnect_calendar(user_id)
                    st.info("Google Calendar disconnected.")
                    st.rerun()
            else:
                auth_url, err = get_oauth_authorization_url(state="smart_scheduler")
                if err:
                    st.warning("⚠️ Google OAuth credentials missing. Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to `.env`.")
                else:
                    st.link_button(
                        "🔗 Connect Google Calendar",
                        url=auth_url,
                        type="primary",
                        use_container_width=True,
                    )

    # If not connected, show encouragement banner
    if not is_connected:
        st.info("💡 **How it works:** Once connected, Tevelo securely inspects your Google Calendar Free/Busy schedule to identify 2-day to 5-day open windows and long weekends with zero commitments.")
        st.divider()
        return

    # 2. Availability Analysis Parameters
    st.markdown("### 🔍 Inspect Calendar Availability")

    today = date.today()
    default_start = today + timedelta(days=1)
    default_end = default_start + timedelta(days=30)

    f_col1, f_col2, f_col3 = st.columns([1.5, 1.5, 1.2])

    with f_col1:
        ins_start = st.date_input(
            "Inspection Start Date:",
            value=default_start,
            min_value=today,
            format="DD/MM/YYYY",
            key="calendar_search_start",
        )

    with f_col2:
        ins_end = st.date_input(
            "Inspection End Date:",
            value=default_end,
            min_value=ins_start + timedelta(days=2),
            format="DD/MM/YYYY",
            key="calendar_search_end",
        )

    with f_col3:
        chosen_duration = st.number_input(
            "Preferred Trip Length:",
            min_value=1,
            max_value=365,
            value=3,
            step=1,
            format="%d",
            key="calendar_preferred_duration",
        )
        chosen_duration = int(chosen_duration)

    analyse_btn = st.button("🚀 Analyse Availability", type="primary", use_container_width=True, key="btn_run_calendar_analysis")

    if analyse_btn:
        with st.spinner("Analyzing calendar commitments, busy periods, and weekend windows..."):
            res = analyze_calendar_availability(
                user_id=user_id,
                search_start=ins_start,
                search_end=ins_end,
                preferred_duration=chosen_duration,
            )
            st.session_state.calendar_analysis_results = res
            st.rerun()

    # 3. Display Recommendations
    res_data = st.session_state.get("calendar_analysis_results")

    if res_data:
        if not res_data.get("success"):
            st.error(f"⚠️ {res_data.get('error', 'Calendar analysis failed.')}")
        else:
            cached_free_blocks = res_data.get("free_blocks", [])
            cached_pref = res_data.get("preferred_duration")

            # Check if user updated preferred_duration on the widget after analysis
            # or if we need to regenerate/filter for the chosen_duration
            if chosen_duration and chosen_duration != cached_pref and cached_free_blocks:
                from datetime import datetime as dt
                parsed_blocks = [
                    [dt.strptime(d_str, "%Y-%m-%d").date() for d_str in blk]
                    for blk in cached_free_blocks
                ]
                recs = generate_trip_recommendations(
                    free_blocks=parsed_blocks,
                    preferred_duration=chosen_duration,
                    today=today,
                )[:6]
            else:
                recs = res_data.get("recommendations", [])
                # Extra strict filter: ensure every card strictly matches chosen_duration
                if chosen_duration and chosen_duration > 0:
                    recs = [r for r in recs if r.get("duration_days") == chosen_duration]

            total_days = res_data.get("total_days_inspected", 0)
            free_days = res_data.get("free_days_count", 0)
            busy_days = res_data.get("busy_days_count", 0)
            longest_block = res_data.get("longest_free_block", 0)

            # Metrics bar
            m_col1, m_col2, m_col3 = st.columns(3)
            with m_col1:
                st.metric("Calendar Days Inspected", f"{total_days} Days")
            with m_col2:
                st.metric(
                    "Free Days Identified",
                    f"{free_days} Days",
                    delta=f"{int((free_days/total_days)*100)}% free" if total_days else None,
                )
            with m_col3:
                st.metric("Committed / Busy Days", f"{busy_days} Days")

            if not recs:
                st.markdown("#### 🌟 Recommended Trip Dates")
                if chosen_duration and chosen_duration > 0:
                    st.warning(
                        f"📅 **No dates available** for a **{chosen_duration}-day** trip in the selected range "
                        f"({ins_start.strftime('%d/%m/%Y')} – {ins_end.strftime('%d/%m/%Y')}). "
                        + (f"\n\n*Note: The longest continuous free window on your calendar during this period is **{longest_block} days**.*" if longest_block > 0 else "")
                        + "\n\n💡 *Tip: Try expanding your inspection date range or choosing a shorter trip duration.*"
                    )
                else:
                    st.warning(
                        f"📅 **No dates available** in the selected range ({ins_start.strftime('%d/%m/%Y')} – {ins_end.strftime('%d/%m/%Y')}). Try expanding your date range!"
                    )
            else:
                st.markdown(f"#### 🌟 Recommended Trip Dates ({len(recs)} Windows Found for {chosen_duration} Days)")
                rec_cols = st.columns(2)
                for idx, r in enumerate(recs):
                    with rec_cols[idx % 2]:
                        with st.container(border=True):
                            head_col, tag_col = st.columns([3, 2])
                            with head_col:
                                st.markdown(f"**🗓️ {r['start_display']} ➔ {r['end_display']}**")
                            with tag_col:
                                st.markdown(
                                    f'<div style="text-align: right;"><span class="trip-recommendation-tag">{r["tag"]}</span></div>',
                                    unsafe_allow_html=True,
                                )

                            st.markdown(f"⏳ **Duration:** {r['duration_days']} Days ({r['leave_days_needed']} weekdays, {r['weekend_days']} weekend days)")
                            st.caption(f"💡 {r['explanation']}")

                            if st.button("✈️ Plan This Trip", key=f"btn_plan_rec_{idx}", use_container_width=True, type="secondary"):
                                _apply_dates_to_travel_request(
                                    r["start_display"],
                                    r["end_display"],
                                    r["duration_days"],
                                )
                                st.rerun()

    # Notice if dates were applied
    if st.session_state.get("applied_dates_notice"):
        st.success(f"🎉 {st.session_state.applied_dates_notice}")
        st.session_state.applied_dates_notice = None

    st.divider()
