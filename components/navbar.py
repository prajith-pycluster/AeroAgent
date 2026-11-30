"""
Top Navigation and Brand Identity Bar for Tevelo.
Controls top-level application routing between 'planner' and 'my_trips'.
"""
import streamlit as st
import trip_storage


def render_top_nav(user_id: str = "traveler_001"):
    nav_brand, nav_menu = st.columns([1.6, 1.4], gap="medium")

    with nav_brand:
        st.markdown(
            """
            <div style="display: flex; align-items: center; gap: 12px; padding: 4px 0;">
                <div style="
                    background: var(--primary);
                    color: white;
                    width: 38px;
                    height: 38px;
                    border-radius: 10px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 1.25rem;
                    box-shadow: 0 4px 10px rgba(37,99,235,0.22);
                ">✈️</div>
                <div>
                    <div style="font-size: 1.35rem; font-weight: 800; color: var(--text-primary); line-height: 1.1; letter-spacing: -0.02em; font-family: var(--font-heading);">Tevelo</div>
                    <div style="font-size: 0.875rem; color: var(--text-secondary); font-weight: 500; letter-spacing: 0.02em;">Intelligent Travel, Effortlessly Planned</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with nav_menu:
        active_view = st.session_state.get("active_view", "planner")
        n_col1, n_col2 = st.columns(2, gap="small")

        with n_col1:
            is_plan = (active_view == "planner")
            if st.button("✈️ Plan a Trip", use_container_width=True, type="primary" if is_plan else "secondary", key="nav_btn_plan"):
                st.session_state.active_view = "planner"
                st.rerun()

        with n_col2:
            is_my_trips = (active_view in ("my_trips", "trip_detail"))
            trips_count = len(trip_storage.list_trips(user_id))
            trips_label = f"My Trips ({trips_count})" if trips_count > 0 else "My Trips"
            if st.button(trips_label, use_container_width=True, type="primary" if is_my_trips else "secondary", key="nav_btn_mytrips"):
                st.session_state.active_view = "my_trips"
                st.rerun()

    st.divider()
