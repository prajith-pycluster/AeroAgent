"""
Candy Crush-Style Winding Journey Map component for Tevelo.
Renders serpentine timeline checkpoints, day milestones, activity cards,
and interactive completion checkboxes with persistent state sync.
"""
import streamlit as st
import trip_storage
from components.parser import _format_card_text


def render_candy_crush_map(journey_days: list, user_progress: dict, is_pending: bool = False, trip_id: str = None):
    st.markdown("## 🗺️ Candy Crush-Style Winding Journey Map")
    if is_pending:
        st.caption("Follow the winding path below to review your scheduled stops before approving this journey:")
    else:
        st.caption("Follow the winding path below. Click each activity circle to review full logistics or mark it as completed:")

    rendered_checkbox_keys = set()

    for d_idx, day_info in enumerate(journey_days):
        day_num = day_info["day_num"]
        day_title = day_info["day_title"]
        day_icon = day_info["day_icon"]
        day_acts = day_info.get("activities", [])
        day_estimate = day_info.get("day_estimate", "")

        day_total = len(day_acts)
        day_completed_count = sum(1 for a in day_acts if user_progress.get(a["id"], False))
        is_day_complete = (day_completed_count == day_total and day_total > 0)
        day_pct = int((day_completed_count / day_total) * 100) if day_total > 0 else 0

        is_left = (d_idx % 2 == 0)

        if d_idx > 0:
            road_color = "var(--teal)" if is_day_complete else "var(--primary-border)"
            if is_left:
                svg_path = f"""
                <svg viewBox="0 0 800 60" class="journey-svg-connector">
                    <path d="M 620 5 C 620 50, 180 10, 180 55" stroke="{road_color}" stroke-width="4" stroke-dasharray="8,8" fill="none"/>
                </svg>
                """
            else:
                svg_path = f"""
                <svg viewBox="0 0 800 60" class="journey-svg-connector">
                    <path d="M 180 5 C 180 50, 620 10, 620 55" stroke="{road_color}" stroke-width="4" stroke-dasharray="8,8" fill="none"/>
                </svg>
                """
            st.markdown(svg_path, unsafe_allow_html=True)

        day_status_badge = f"✓ {day_completed_count}/{day_total} (100%) COMPLETED" if is_day_complete else (
            "⏳ PENDING APPROVAL" if is_pending else f"{day_completed_count}/{day_total} Done ({day_pct}%)"
        )
        circle_class = "day-circle completed" if is_day_complete else "day-circle"
        align_class = "day-checkpoint-left" if is_left else "day-checkpoint-right"

        st.markdown(
            f"""
            <div class="{align_class}">
                <div class="{circle_class}">
                    <span class="day-num">DAY</span>
                    <span class="day-icon">{'⭐' if is_day_complete else day_icon}</span>
                    <span class="day-number">{day_num}</span>
                </div>
                <div class="day-meta-card">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                        <span class="brand-pill day-status-pill {'completed' if is_day_complete else 'pending'}" style="margin: 0;">
                            {day_status_badge}
                        </span>
                        <span class="day-stop-count">{day_total} Scheduled Stops</span>
                    </div>
                    <h3>DAY {day_num} — {day_title}</h3>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for act_idx, act in enumerate(day_acts):
            act_id = act["id"]
            is_act_done = user_progress.get(act_id, False)

            unique_key = f"chk_{trip_id or 'pending'}_d{day_num}_act{act_idx}"
            if unique_key in rendered_checkbox_keys:
                unique_key = f"{unique_key}_dup_{len(rendered_checkbox_keys)}"
            rendered_checkbox_keys.add(unique_key)

            with st.container():
                act_col1, act_col2 = st.columns([0.07, 0.93], gap="small")

                with act_col1:
                    if is_pending:
                        st.checkbox(
                            label="Done",
                            value=False,
                            key=unique_key,
                            label_visibility="collapsed",
                            disabled=True,
                            help="Activity checkboxes activate once the trip is approved in My Trips.",
                        )
                    else:
                        check_val = st.checkbox(
                            label="Done",
                            value=is_act_done,
                            key=unique_key,
                            label_visibility="collapsed",
                        )
                        if check_val != is_act_done:
                            user_progress[act_id] = check_val
                            if trip_id:
                                total_count = sum(len(d.get("activities", [])) for d in journey_days)
                                trip_storage.save_trip_progress(
                                    st.session_state.user_id,
                                    trip_id,
                                    user_progress,
                                    total_count,
                                )
                            st.rerun()

                with act_col2:
                    card_status_class = "activity-node-card completed" if is_act_done else "activity-node-card"
                    time_pill_class = "time-pill completed" if is_act_done else "time-pill"

                    title_clean = _format_card_text(act["title"])
                    desc_clean = _format_card_text(act.get("main_description") or "")
                    show_desc = bool(desc_clean and desc_clean.strip().lower() != title_clean.strip().lower())
                    strikethrough_start = "<s>" if is_act_done else ""
                    strikethrough_end = "</s>" if is_act_done else ""

                    card_lines = [
                        f'<div class="{card_status_class}">',
                        f'<div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px;">',
                        f'<div style="display: flex; align-items: center; gap: 8px;">',
                        f'<span class="activity-icon">{act.get("icon", "📍")}</span>',
                        f'<span class="{time_pill_class}">{act.get("time", "")}</span>',
                        f'</div>',
                        f'<span class="card-badge {"badge-budget" if is_act_done else "badge-flight"}">{"✓ COMPLETED" if is_act_done else act.get("cost", "Planning Estimate")}</span>',
                        f'</div>',
                        f'<h4 class="activity-title">{strikethrough_start}{title_clean}{strikethrough_end}</h4>',
                    ]

                    if show_desc:
                        card_lines.append(f'<p class="activity-description">{desc_clean}</p>')

                    for s in act.get("suggestions", []):
                        s_text = _format_card_text(s["text"])
                        card_lines.append(
                            f'<div class="tevelo-suggestion-banner {s["tag_class"]}">'
                            f'<span class="suggestion-badge-title">{s["type"]}</span>'
                            f'<span>{s_text}</span>'
                            f'</div>'
                        )

                    card_lines.append('</div>')
                    card_html = "\n".join(card_lines)
                    st.markdown(card_html, unsafe_allow_html=True)

        if day_estimate:
            st.markdown(
                f"""
                <div class="day-logistics-summary">
                    📊 <strong>Day {day_num} Budget & Logistics Summary:</strong> {day_estimate}
                </div>
                """,
                unsafe_allow_html=True,
            )
