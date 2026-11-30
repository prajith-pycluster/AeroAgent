"""
SerpAPI Flight Search and Best-Flight Recommendation UI Component for Tevelo.
Collects passengers and cabin class first, followed by origin, destination,
and travel dates extracted from the user's trip prompt/metadata.
Queries SerpAPI, compares multi-source flight options, and renders ONLY the single
best-matching flight with full LLM justification and direct Google Flights source links.
"""
import re
from datetime import date, timedelta, datetime
from typing import Dict, Any, Optional
import streamlit as st

from services.serpapi_flight_service import (
    is_serpapi_configured,
    fetch_serpapi_flights,
    compare_and_select_best_flight,
    resolve_iata_code,
)


def _parse_extracted_dates(meta: Optional[Dict[str, Any]] = None):
    """Extracts start and end dates from trip metadata if available."""
    today = date.today()
    default_dep = today + timedelta(days=21)
    default_ret = default_dep + timedelta(days=3)

    if not meta:
        return default_dep, default_ret

    dates_str = meta.get("trip_length", "") or meta.get("dates", "")
    # Try parsing patterns like "27 Dec - 29 Dec" or "27 Dec Sun - 29 Dec Tue"
    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12
    }
    date_matches = re.findall(r"(\d{1,2})\s+([A-Za-z]{3})", dates_str)
    if len(date_matches) >= 2:
        try:
            d1_day = int(date_matches[0][0])
            d1_mon = months.get(date_matches[0][1].lower(), today.month)
            d2_day = int(date_matches[1][0])
            d2_mon = months.get(date_matches[1][1].lower(), today.month)

            year = today.year
            # If date has already passed this year, use next year
            cand_dep = date(year, d1_mon, d1_day)
            if cand_dep < today:
                year += 1
                cand_dep = date(year, d1_mon, d1_day)

            cand_ret = date(year, d2_mon, d2_day)
            if cand_ret < cand_dep:
                cand_ret = cand_dep + timedelta(days=2)

            return cand_dep, cand_ret
        except Exception:
            pass

    return default_dep, default_ret


def render_serpapi_flight_section(meta: Optional[Dict[str, Any]] = None, user_id: str = "traveler_001", trip_id: str = "default_trip"):
    """
    Renders the SerpAPI Flight Search and Recommendation interface above
    the Live Journey Progress Tracker in My Trips.
    Results and form widgets are uniquely scoped per trip ID to prevent cross-trip leakage.
    """
    st.markdown("---")
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <div>
                <h3 style="font-family: 'DM Serif Display', serif; color: #0f172a; margin: 0; font-size: 1.5rem;">
                    ✈️ Live Flight Search & Recommendation
                </h3>
                <p style="color: #475569; font-size: 0.85rem; margin: 2px 0 0 0;">
                    Multi-source flight comparison powered by <strong>SerpAPI Google Flights</strong> • Curated by Tevelo AI
                </p>
            </div>
            <div>
                <span style="background: rgba(15, 157, 145, 0.12); color: #0f9d91; border: 1px solid #0f9d91; border-radius: 999px; padding: 4px 12px; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.05em;">
                    ⚡ SERPAPI INTEGRATED
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not is_serpapi_configured():
        st.warning("⚠️ SerpAPI key is not configured. Add `SERPAPI_API_KEY` in `.env` to enable live flight search.")
        return

    # Clean up any legacy unscoped results to avoid leakage
    if "serp_flight_result" in st.session_state:
        del st.session_state["serp_flight_result"]

    res_key = f"serp_flight_result_{trip_id}"
    key_prefix = f"fl_{trip_id}"

    # Extract defaults from trip metadata
    extracted_origin = meta.get("origin", "Bengaluru (BLR)") if meta else "Bengaluru (BLR)"
    extracted_dest = meta.get("destination", "Guwahati (GAU)") if meta else "Guwahati (GAU)"
    extracted_budget = meta.get("budget", "") if meta else ""
    extracted_travel_style = meta.get("travel_style", "") if meta else ""
    user_query = meta.get("user_query", "") if meta else ""

    dep_default, ret_default = _parse_extracted_dates(meta)

    with st.container(border=True):
        st.markdown(
            """
            <div style="font-size: 0.9rem; font-weight: 700; color: #1d4ed8; margin-bottom: 12px;">
                1️⃣ Passenger & Cabin Preferences
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 1. Collect details first: passengers, cabin class, and trip type
        c1, c2, c3 = st.columns([1.5, 2, 2.5])
        with c1:
            passengers = st.number_input(
                "Passengers (Adults)",
                min_value=1,
                max_value=9,
                value=1,
                step=1,
                key=f"serp_pax_{key_prefix}",
            )
        with c2:
            cabin_class = st.selectbox(
                "Cabin Class",
                ["Economy", "Premium Economy", "Business", "First Class"],
                index=0,
                key=f"serp_cabin_{key_prefix}",
            )
        with c3:
            trip_type = st.radio(
                "Trip Type",
                ["Round trip", "One-way"],
                horizontal=True,
                key=f"serp_type_{key_prefix}",
            )

        st.markdown(
            """
            <div style="font-size: 0.9rem; font-weight: 700; color: #1d4ed8; margin: 12px 0;">
                2️⃣ Itinerary & Schedule (Pre-filled from trip context)
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 2. Collect itinerary: origin, destination, departure, and return dates
        ic1, ic2, ic3, ic4 = st.columns([1.5, 1.5, 1.5, 1.5])
        with ic1:
            origin_val = st.text_input(
                "Origin City / Airport",
                value=extracted_origin,
                help="Enter city name or 3-letter IATA airport code (e.g. BLR, DEL, LHR)",
                key=f"serp_orig_{key_prefix}",
            )
        with ic2:
            dest_val = st.text_input(
                "Destination City / Airport",
                value=extracted_dest,
                help="Enter destination city or 3-letter IATA airport code (e.g. GAU, JFK, DXB)",
                key=f"serp_dest_{key_prefix}",
            )
        with ic3:
            today = date.today()
            dep_date = st.date_input(
                "Departure Date",
                value=dep_default,
                min_value=today,
                format="DD/MM/YYYY",
                key=f"serp_dep_{key_prefix}",
            )
        with ic4:
            if trip_type == "Round trip":
                ret_date = st.date_input(
                    "Return Date",
                    value=ret_default if ret_default >= dep_date else dep_date + timedelta(days=3),
                    min_value=dep_date,
                    format="DD/MM/YYYY",
                    key=f"serp_ret_{key_prefix}",
                )
            else:
                ret_date = None
                st.text_input("Return Date", value="N/A (One-way)", disabled=True)

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        search_clicked = st.button(
            "🔍 Search & Compare Best Flight with SerpAPI",
            type="primary",
            use_container_width=True,
            key=f"btn_serp_search_{key_prefix}",
        )

    # Process Search & Comparison
    if search_clicked:
        with st.spinner(f"Querying SerpAPI for flights ({origin_val} ➔ {dest_val}) and analyzing multi-source options..."):
            ret_str = ret_date.strftime("%Y-%m-%d") if (trip_type == "Round trip" and ret_date) else None
            dep_str = dep_date.strftime("%Y-%m-%d")

            search_res = fetch_serpapi_flights(
                origin=origin_val,
                destination=dest_val,
                departure_date=dep_str,
                return_date=ret_str,
                passengers=int(passengers),
                cabin_class=cabin_class,
                currency="INR",
            )

            if not search_res.get("success"):
                st.session_state[res_key] = None
                st.error(f"⚠️ {search_res.get('error', 'No flights found.')}")
            else:
                candidates = search_res.get("candidates", [])
                google_flights_url = search_res.get("google_flights_url", "https://www.google.com/travel/flights")

                # Run comparative evaluation via LLM
                best_res = compare_and_select_best_flight(
                    candidates=candidates,
                    user_query=user_query or f"{origin_val} to {dest_val}",
                    budget=extracted_budget,
                    preferences=extracted_travel_style,
                    google_flights_url=google_flights_url,
                )

                if best_res.get("success"):
                    st.session_state[res_key] = best_res.get("best_flight")
                    st.rerun()
                else:
                    st.error(f"⚠️ Comparison failed: {best_res.get('error')}")

    # Render ONLY the Single Best Flight Card
    best_fl = st.session_state.get(res_key)
    if best_fl:
        # Cross-trip validation: verify the flight matches this trip's destination
        trip_dest_code = resolve_iata_code(extracted_dest)
        fl_dest_code = best_fl.get("destination_code", "")
        # If flight was from a different destination, clear it
        if trip_dest_code and fl_dest_code and trip_dest_code != fl_dest_code:
            st.session_state[res_key] = None
            best_fl = None

    if best_fl:
        _render_best_flight_card(best_fl)


def _render_best_flight_card(flight: Dict[str, Any]):
    """
    Renders ONLY the single best-matching flight with full comparative details,
    airline logo, schedule, duration, justification, and source link.
    """
    st.markdown(
        """
        <div style="margin-top: 18px; margin-bottom: 8px;">
            <span style="font-family: 'DM Serif Display', serif; font-size: 1.25rem; color: #0f172a; font-weight: 700;">
                🏆 Best Recommended Flight
            </span>
            <span style="font-size: 0.8rem; color: #64748b; margin-left: 8px;">
                (Evaluated & ranked by AI across {0} live web flight candidates)
            </span>
        </div>
        """.format(flight.get("total_options_analyzed", 1)),
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        # Header banner
        h_col1, h_col2 = st.columns([4, 2])
        with h_col1:
            logo_html = f'<img src="{flight["airline_logo"]}" style="height: 28px; vertical-align: middle; margin-right: 10px;" />' if flight.get("airline_logo") else '✈️'
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                    {logo_html}
                    <div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #0f172a; line-height: 1.2;">
                            {flight['airline_name']} <span style="font-size: 0.9rem; color: #64748b; font-weight: 600;">({flight['flight_number']})</span>
                        </div>
                        <div style="font-size: 0.8rem; color: #0f9d91; font-weight: 700;">
                            ✨ TOP MATCH FOR YOUR ITINERARY & BUDGET
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with h_col2:
            st.markdown(
                f"""
                <div style="text-align: right;">
                    <div style="font-size: 1.6rem; font-weight: 800; color: #1d4ed8; line-height: 1;">
                        {flight['price']}
                    </div>
                    <div style="font-size: 0.72rem; color: #64748b; margin-top: 4px;">
                        Total fare (All passengers)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()

        # Itinerary grid
        grid_col1, grid_col2, grid_col3 = st.columns([2.5, 2, 2.5])
        with grid_col1:
            st.markdown(f"🛫 **Origin:** `{flight['origin']}`")
            st.markdown(f"⏰ **Departure:** `{flight['departure_time']}`")
        with grid_col2:
            st.markdown(f"⏳ **Duration:** `{flight['duration']}`")
            st.markdown(f"🛑 **Stops:** `{flight['stops']}`")
        with grid_col3:
            st.markdown(f"🛬 **Destination:** `{flight['destination']}`")
            st.markdown(f"⏰ **Arrival:** `{flight['arrival_time']}`")

        # Justification from LLM
        st.markdown(
            f"""
            <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 12px 14px; margin: 14px 0 8px 0;">
                <div style="font-size: 0.85rem; font-weight: 700; color: #15803d; margin-bottom: 4px;">
                    💡 Why this flight was selected:
                </div>
                <div style="font-size: 0.85rem; color: #166534; line-height: 1.4;">
                    {flight['explanation']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if flight.get("amenities"):
            st.caption(f"✨ **In-Flight Features:** {flight['amenities']}")

        # Action Buttons & Verification Note
        b_col1, b_col2 = st.columns([2.5, 4.5])
        with b_col1:
            st.link_button(
                "🔗 View & Book on Google Flights",
                url=flight.get("source_url", "https://www.google.com/travel/flights"),
                type="primary",
                use_container_width=True,
            )
        with b_col2:
            st.caption(f"ℹ️ {flight['price_verification_status']}")
