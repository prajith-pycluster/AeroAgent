"""
My Trips page module for Tevelo.
Manages saved trip listings, detailed trip view, interactive journey maps,
activity progress completion tracking, Tevelo AI Assistant (floating chatbot),
and Human-in-the-Loop itinerary modification review gates.
"""
import re
from datetime import datetime
import streamlit as st

import trip_storage
import modification_engine
from components.styles import SUITCASE_B64
from components.parser import parse_full_dossier, get_trip_metadata
from components.summary_table import render_quick_summary_table
from components.journey_map import render_candy_crush_map
from components.serpapi_flight_recommendation import render_serpapi_flight_section
from components.serpapi_hotel_recommendation import render_serpapi_hotel_section



IATA_CODES = {
    "bengaluru": "BLR",
    "bangalore": "BLR",
    "pune": "PNQ",
    "hyderabad": "HYD",
    "mumbai": "BOM",
    "delhi": "DEL",
    "new delhi": "DEL",
    "chennai": "MAA",
    "kolkata": "CCU",
    "goa": "GOI",
    "dubai": "DXB",
    "hanoi": "HAN",
    "tokyo": "HND",
    "paris": "CDG",
    "london": "LHR",
    "istanbul": "IST",
    "singapore": "SIN",
    "bangkok": "BKK",
    "kuala lumpur": "KUL",
    "kathmandu": "KTM",
    "hong kong": "HKG",
    "seoul": "ICN",
    "new york": "JFK",
    "los angeles": "LAX",
    "sydney": "SYD",
}


def _clean_location(value: object) -> str:
    text = re.sub(r'\s*\([A-Z]{3}\)\s*$', '', str(value or "").strip())
    text = re.sub(r'\s*\[[A-Z]{3}\]\s*$', '', text)
    return re.sub(r'\s+', ' ', text).strip(" -–—➜→")


def _iata_code(location: object, trip: dict) -> str:
    location_text = str(location or "")
    explicit = re.search(r'\(([A-Z]{3})\)', location_text)
    if explicit:
        return explicit.group(1)

    for source in (
        trip.get("summary", {}).get("Origin → Destination", ""),
        trip.get("raw_dossier", ""),
        trip.get("title", ""),
    ):
        clean_location_name = _clean_location(location).lower()
        for city, code in IATA_CODES.items():
            if city in clean_location_name:
                return code

        route_match = re.search(
            rf'{re.escape(_clean_location(location))}\s*\(([A-Z]{{3}})\)',
            str(source),
            re.IGNORECASE,
        )
        if route_match:
            return route_match.group(1)

    clean_name = _clean_location(location).lower()
    return IATA_CODES.get(clean_name, "—")


def _duration_display(trip: dict) -> str:
    raw = str(trip.get("duration", "") or "")
    match = re.search(r'(\d+)', raw)
    if match:
        return f"{int(match.group(1))} Days"

    days = trip.get("days")
    if isinstance(days, list) and days:
        return f"{len(days)} Days"
    return "—"


def _format_rupee_amount(value: str) -> str:
    number = re.sub(r'[^\d.]', '', value)
    if not number:
        return ""
    try:
        amount = int(float(number))
    except (TypeError, ValueError):
        return ""
    return f"₹{amount:,}"


def _budget_display(trip: dict) -> str:
    raw = str(trip.get("budget", "") or "")
    if not raw:
        return "—"

    raw = re.sub(r'<[^>]+>', '', raw)
    raw = re.sub(r'[*_`]', '', raw)
    raw = raw.replace("≈", "").replace("~", "").replace("Rs.", "").replace("Rs", "")
    raw = raw.replace("INR", "").strip()

    rupee_numbers = re.findall(r'₹\s*([\d][\d,\s]*\d|\d)', raw)
    if rupee_numbers:
        amounts = []
        for number in rupee_numbers:
            normalized = re.sub(r'\s+', '', number)
            if normalized not in amounts:
                amounts.append(normalized)

        formatted = [_format_rupee_amount(amount) for amount in amounts]
        formatted = [amount for amount in formatted if amount]
        if len(formatted) >= 2:
            return f"{formatted[0]} – {formatted[1]}"
        if formatted:
            return formatted[0]

    spaced_numbers = re.findall(r'\b\d[\d\s]*\d\b|\b\d+\b', raw)
    amounts = []
    for number in spaced_numbers:
        normalized = re.sub(r'\s+', '', number)
        if normalized.isdigit() and len(normalized) <= 10:
            amounts.append(normalized)
    if len(amounts) >= 2:
        low = _format_rupee_amount(amounts[0])
        high = _format_rupee_amount(amounts[1])
        if low and high:
            return f"{low} – {high}"
    if len(amounts) == 1:
        amount = _format_rupee_amount(amounts[0])
        if amount:
            return amount
    return "—"


def _render_trip_detail(user_id: str, active_trip_id: str):
    """Renders the comprehensive trip detail view with companion chatbot and interactive progress."""
    active_trip = trip_storage.get_trip(user_id, active_trip_id)
    if not active_trip:
        st.warning("Trip not found in persistent storage.")
        st.session_state.active_view = "my_trips"
        st.rerun()

    back_c1, _ = st.columns([1.5, 4.5])
    with back_c1:
        if st.button("← Back to My Trips", key="btn_back_to_mytrips_top", use_container_width=True):
            st.session_state.active_view = "my_trips"
            st.rerun()

    dossier_text = active_trip.get("raw_dossier", "")
    parsed_dossier = parse_full_dossier(dossier_text)
    journey_days = active_trip.get("days") or parsed_dossier["days"]
    if not journey_days and parsed_dossier.get("days"):
        journey_days = parsed_dossier["days"]
    meta = get_trip_metadata(parsed_dossier, {}, active_trip.get("user_query", ""), trip_data=active_trip)

    # 1. Quick-look summary table
    render_quick_summary_table(meta)

    # 1.5. SerpAPI Live Flight Search & Recommendation
    render_serpapi_flight_section(meta, user_id=user_id, trip_id=active_trip_id)

    # 1.6. SerpAPI Live Hotel Search & Recommendation
    render_serpapi_hotel_section(meta, user_id=user_id, trip_id=active_trip_id)

    # 2. Live progress tracker
    all_activities = []
    for d in journey_days:
        for a in d.get("activities", []):
            all_activities.append(a)

    saved_prog_data = trip_storage.get_trip_progress(user_id, active_trip_id)
    user_progress = saved_prog_data.get("completed_activities", {})

    # Auto-repair trip in persistent storage if days were previously empty
    if (not active_trip.get("days") or active_trip.get("total_activities", 0) == 0) and journey_days:
        active_trip["days"] = journey_days
        active_trip["total_activities"] = len(all_activities)
        trip_storage.save_trip(user_id, active_trip)
        trip_storage.save_trip_progress(user_id, active_trip_id, user_progress, len(all_activities))

    total_acts = len(all_activities)
    completed_acts = sum(1 for a in all_activities if user_progress.get(a["id"], False))
    remaining_acts = total_acts - completed_acts
    progress_pct = int((completed_acts / total_acts) * 100) if total_acts > 0 else 0

    st.markdown("### 🏆 Live Journey Progress Tracker")
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)
    with p_col1:
        st.metric("Total Activities", f"{total_acts} Stops")
    with p_col2:
        st.metric("Completed", f"{completed_acts} Done", delta=f"{progress_pct}%")
    with p_col3:
        st.metric("Remaining", f"{remaining_acts} Stops")
    with p_col4:
        st.metric("Expedition Status", f"{progress_pct}% Completed")

    st.progress(progress_pct / 100.0)
    st.divider()

    # 3. Candy Crush Journey Map (Interactive Mode)
    render_candy_crush_map(journey_days, user_progress, is_pending=False, trip_id=active_trip_id)

    # 4. Tevelo AI Assistant (Available inside View Trip)
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="feddy-header">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 1.4rem;">🤖</span>
                    <div>
                        <h4 class="feddy-title">Tevelo AI Assistant</h4>
                        <span class="feddy-subtitle">Live Itinerary Companion • {meta['destination']}</span>
                    </div>
                </div>
                <span class="feddy-badge">🟢 Online</span>
            </div>
            <div class="feddy-greeting">
                👋 <strong>Hello!</strong> Ask questions about your trip or tell me what changes to make (swaps, stops, or timings).
            </div>
            """,
            unsafe_allow_html=True,
        )

        if "feddy_messages" not in st.session_state:
            st.session_state.feddy_messages = []

        for msg in st.session_state.feddy_messages[-4:]:
            is_u = (msg["role"] == "user")
            message_class = "user" if is_u else "assistant"
            tag_label = "👤 You:" if is_u else "🤖 Tevelo AI:"
            st.markdown(
                f"""
                <div class="feddy-message {message_class}">
                    <strong>{tag_label}</strong> {msg['content']}
                </div>
                """,
                unsafe_allow_html=True,
            )

        day_tag_options = ["Entire Trip"] + [f"Day {d['day_num']} — {d['day_title']}" for d in journey_days]
        feddy_day_tags = st.multiselect(
            "🏷️ Target Day Context:",
            options=day_tag_options,
            default=["Entire Trip"],
            key="feddy_day_tags_sel",
        )
        target_day_nums = set()
        for tag in feddy_day_tags:
            m = re.search(r'Day\s*(\d+)', tag)
            if m:
                target_day_nums.add(int(m.group(1)))
        candidate_acts = []
        for d in journey_days:
            if "Entire Trip" in feddy_day_tags or d["day_num"] in target_day_nums:
                for a in d.get("activities", []):
                    candidate_acts.append(f"Day {d['day_num']} • {a['title']}")

        feddy_act_tags = st.multiselect(
            "🎯 Target Activity (Optional):",
            options=candidate_acts,
            default=[],
            key="feddy_act_tags_sel",
        )

        user_feddy_input = st.text_area(
            "Message / Request:",
            placeholder="e.g. Swap Day 2 dinner with local street food, or what is the weather on Day 3?",
            height=70,
            key="feddy_input_text_area",
            label_visibility="collapsed",
        )

        if st.button("🚀 Send to Tevelo AI", type="primary", use_container_width=True, key="feddy_send_request_btn"):
            if not user_feddy_input.strip():
                st.warning("Please enter your question or modification.")
            else:
                req_text = user_feddy_input.strip()
                st.session_state.feddy_messages.append({"role": "user", "content": req_text})
                all_tags = feddy_day_tags + feddy_act_tags
                active_trip_payload = {
                    "trip_id": active_trip_id,
                    "title": meta["title"],
                    "days": journey_days,
                    "raw_dossier": dossier_text,
                    "budget": meta["budget_display"],
                }
                mod_words = ["change", "replace", "swap", "substitute", "modify", "remove", "delete", "add", "cancel", "update"]
                is_mod = any(w in req_text.lower() for w in mod_words) or bool(feddy_act_tags)
                if is_mod:
                    diff_proposal = modification_engine.propose_modification(active_trip_payload, req_text, all_tags)
                    st.session_state.pending_modification = {
                        "diff": diff_proposal,
                        "tags": all_tags,
                        "request": req_text,
                        "trip_id": active_trip_id,
                    }
                    st.session_state.feddy_messages.append({
                        "role": "assistant",
                        "content": f"I've analyzed your request and prepared a proposed adjustment: {diff_proposal.get('proposed_activity')}. Please review the comparison below to approve or decline."
                    })
                else:
                    ans = modification_engine.answer_travel_question(active_trip_payload, req_text)
                    st.session_state.feddy_messages.append({"role": "assistant", "content": ans})
                st.rerun()

    # HITL Review Gate for proposed modification
    if st.session_state.get("pending_modification") and st.session_state["pending_modification"].get("trip_id") == active_trip_id:
        mod = st.session_state["pending_modification"]
        diff = mod["diff"]

        st.markdown(
            """
            <div class="diff-container">
                <div class="diff-header-row">
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span style="font-size: 1.4rem;">⚖️</span>
                        <div>
                            <strong class="diff-title">Human-in-the-Loop Review: Proposed Itinerary Adjustment</strong>
                                    <p class="diff-description" style="margin: 0;">Review the side-by-side comparison before committing this version.</p>
                        </div>
                    </div>
                    <span class="trip-version-pill">Reviewing Change</span>
                </div>
            """,
            unsafe_allow_html=True,
        )

        dc1, dc2 = st.columns(2)
        with dc1:
            st.markdown(
                f"""
                <div class="diff-card original">
                    <span class="diff-header original">ORIGINAL SCHEDULE</span>
                    <h4 class="diff-activity-title">{diff.get('original_activity', '—')}</h4>
                    <p class="diff-timing" style="margin: 0 0 4px;"><strong>Timing:</strong> {diff.get('original_timing', '—')}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with dc2:
            st.markdown(
                f"""
                <div class="diff-card proposed">
                    <span class="diff-header proposed">PROPOSED ADJUSTMENT</span>
                    <h4 class="diff-activity-title">{diff.get('proposed_activity', '—')}</h4>
                    <p class="diff-timing" style="margin: 0 0 4px;"><strong>Proposed Timing:</strong> {diff.get('proposed_timing', '—')}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            f"""
            <div class="diff-impact">
                <p><strong>💰 Net Financial Impact:</strong> <span class="diff-positive">{diff.get('budget_impact', 'Neutral')}</span></p>
                <p style="margin: 0 0 6px 0;"><strong>🔄 Connecting Logistics:</strong> {diff.get('other_affected_activities', 'No connecting conflicts detected.')}</p>
                <p style="font-style: italic;">"{diff.get('explanation', '')}"</p>
            </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        m_btn1, m_btn2 = st.columns([2, 1])
        with m_btn1:
            if st.button("✅ Approve & Apply Modification", type="primary", use_container_width=True, key="btn_approve_diff"):
                curr_trip = trip_storage.get_trip(user_id, active_trip_id) or active_trip
                updated_trip = modification_engine.apply_approved_modification(
                    curr_trip,
                    diff,
                    mod.get("tags", []),
                )
                new_ver = curr_trip.get("current_version", 1) + 1
                updated_trip["current_version"] = new_ver

                trip_storage.save_trip_version(
                    user_id,
                    active_trip_id,
                    new_ver,
                    f"Applied: {diff.get('proposed_activity')}",
                    updated_trip,
                )
                trip_storage.save_trip(user_id, updated_trip)

                trip_storage.record_modification(
                    user_id,
                    active_trip_id,
                    {
                        "request": mod.get("request"),
                        "diff": diff,
                        "applied_at": datetime.utcnow().isoformat() + "Z",
                        "status": "approved",
                        "version": new_ver,
                    },
                )
                st.session_state.pending_modification = None
                st.success(f"🎉 Modification successfully approved and applied! Upgraded to Version v{new_ver}.")
                st.rerun()

        with m_btn2:
            if st.button("❌ Reject Proposal", use_container_width=True, key="btn_reject_diff"):
                trip_storage.record_modification(
                    user_id,
                    active_trip_id,
                    {
                        "request": mod.get("request"),
                        "diff": diff,
                        "applied_at": datetime.utcnow().isoformat() + "Z",
                        "status": "rejected",
                    },
                )
                st.session_state.pending_modification = None
                st.info("Modification rejected. Existing approved itinerary preserved.")
                st.rerun()


def render_my_trips_page(user_id: str = "traveler_001"):
    """
    Renders the My Trips page.
    Automatically switches between saved trip listings and the active trip detail view.
    """
    active_view = st.session_state.get("active_view", "my_trips")
    active_trip_id = st.session_state.get("active_trip_id")

    # If currently in trip_detail view and active_trip_id is selected, render detail
    if active_view == "trip_detail" and active_trip_id:
        _render_trip_detail(user_id, active_trip_id)
        return

    # Otherwise render saved trips listings
    if SUITCASE_B64:
        st.markdown(
            f'## <img src="data:image/png;base64,{SUITCASE_B64}" style="height: 36px; vertical-align: middle; margin-right: 8px; object-fit: contain;"> My Trips — Saved Journeys',
            unsafe_allow_html=True,
        )
    else:
        st.markdown("## 📂 My Trips — Saved Journeys")
    st.caption(f"Persistent itinerary vault for traveler `{user_id}` • Local JSON Storage")

    all_saved_trips = trip_storage.list_trips(user_id)

    if not all_saved_trips:
        st.info("ℹ️ No saved journeys found for this traveler profile yet. Plan an expedition on the Plan a Trip tab to save it!")
        if st.button("🚀 Plan a New Journey", type="primary"):
            st.session_state.active_view = "planner"
            st.rerun()
        return

    for trip in all_saved_trips:
        t_id = trip.get("trip_id")
        origin = _clean_location(trip.get("origin", ""))
        destination = _clean_location(trip.get("destination", ""))
        origin_iata = _iata_code(trip.get("origin", ""), trip)
        destination_iata = _iata_code(trip.get("destination", ""), trip)
        duration = _duration_display(trip)
        budget = _budget_display(trip)

        with st.container(border=True):
            head_col, ver_col = st.columns([4, 1])
            with head_col:
                st.markdown(f"### {origin.upper()} → {destination.upper()}")
            with ver_col:
                st.markdown(f'<div style="text-align: right;"><span class="trip-version-pill">Version v{trip.get("current_version", 1)}</span></div>', unsafe_allow_html=True)

            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.caption("ROUTE")
                st.markdown(f"**{origin_iata} → {destination_iata}**")
            with m2:
                st.caption("DURATION")
                st.markdown(f"**{duration}**")
            with m3:
                st.caption("ESTIMATED BUDGET")
                st.markdown(f"**{budget}**")
            with m4:
                st.caption("ACTIVITIES COMPLETED")
                st.markdown(f"**{trip.get('completed_count', 0)}/{trip.get('total_activities', 0)} Done ({trip.get('completion_pct', 0)}%)**")

            st.progress(trip.get('completion_pct', 0) / 100.0)

            updated_str = trip.get('updated_at', '')[:19].replace('T', ' ')
            st.caption(f"🕒 Last modified: {updated_str} UTC • Storage ID: `{t_id}`")

            b1, b2 = st.columns([3, 1])
            with b1:
                if st.button("👁️ View Trip", key=f"mytrips_view_{t_id}", use_container_width=True, type="primary"):
                    st.session_state.active_trip_id = t_id
                    st.session_state.active_view = "trip_detail"
                    st.rerun()
            with b2:
                if st.button("🗑️ Delete Trip", key=f"mytrips_del_{t_id}", use_container_width=True):
                    trip_storage.delete_trip(user_id, t_id)
                    if st.session_state.get("active_trip_id") == t_id:
                        st.session_state.active_trip_id = None
                    st.success("Trip successfully deleted.")
                    st.rerun()


if __name__ == "__main__":
    st.set_page_config(
        page_title="Tevelo • My Trips",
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
    render_my_trips_page(u_id)
    render_tevelo_footer(u_id)
