"""
SerpAPI Hotel Search and Best-Hotel Recommendation UI Component for Tevelo.
Collects guest count and hotel class preferences first, followed by destination
and check-in/check-out dates extracted from the user's trip prompt/metadata.
Queries SerpAPI Google Hotels, compares candidate properties, and renders ONLY the single
best-matching hotel with full LLM justification and direct Google Hotels booking links.
"""
import re
from datetime import date, timedelta
from typing import Dict, Any, Optional
import streamlit as st

from services.serpapi_hotel_service import (
    is_serpapi_configured,
    fetch_serpapi_hotels,
    compare_and_select_best_hotel,
    clean_destination_query,
)


def _parse_extracted_hotel_dates(meta: Optional[Dict[str, Any]] = None):
    """Extracts check-in and check-out dates from trip metadata if available."""
    today = date.today()
    default_in = today + timedelta(days=21)
    default_out = default_in + timedelta(days=2)

    if not meta:
        return default_in, default_out

    dates_str = meta.get("trip_length", "") or meta.get("dates", "")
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
            cand_in = date(year, d1_mon, d1_day)
            if cand_in < today:
                year += 1
                cand_in = date(year, d1_mon, d1_day)

            cand_out = date(year, d2_mon, d2_day)
            if cand_out <= cand_in:
                cand_out = cand_in + timedelta(days=2)

            return cand_in, cand_out
        except Exception:
            pass

    return default_in, default_out


def render_serpapi_hotel_section(meta: Optional[Dict[str, Any]] = None, user_id: str = "traveler_001", trip_id: str = "default_trip"):
    """
    Renders the SerpAPI Hotel Search and Recommendation interface above
    the Live Journey Progress Tracker in My Trips, directly after the flight section.
    Results and form widgets are uniquely scoped per trip ID to prevent cross-trip leakage.
    """
    st.markdown("---")
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <div>
                <h3 style="font-family: 'DM Serif Display', serif; color: #0f172a; margin: 0; font-size: 1.5rem;">
                    🏨 Live Hotel Search & Recommendation
                </h3>
                <p style="color: #475569; font-size: 0.85rem; margin: 2px 0 0 0;">
                    Live hospitality search and rate comparison powered by <strong>SerpAPI Google Hotels</strong> • Curated by Tevelo AI
                </p>
            </div>
            <div>
                <span style="background: rgba(244, 185, 66, 0.15); color: #b45309; border: 1px solid #f4b942; border-radius: 999px; padding: 4px 12px; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.05em;">
                    🏨 HOTELS INTEGRATED
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not is_serpapi_configured():
        st.warning("⚠️ SerpAPI key is not configured. Add `SERPAPI_API_KEY` in `.env` to enable live hotel search.")
        return

    # Clean up any legacy unscoped results to avoid leakage
    if "serp_hotel_result" in st.session_state:
        del st.session_state["serp_hotel_result"]

    res_key = f"serp_hotel_result_{trip_id}"
    key_prefix = f"ht_{trip_id}"

    # Extract defaults from trip metadata
    raw_dest = meta.get("destination", "Guwahati") if meta else "Guwahati"
    extracted_dest = clean_destination_query(raw_dest)
    extracted_budget = meta.get("budget", "") if meta else ""
    extracted_travel_style = meta.get("travel_style", "") or meta.get("preferred_hotel", "") if meta else ""
    user_query = meta.get("user_query", "") if meta else ""

    checkin_default, checkout_default = _parse_extracted_hotel_dates(meta)

    with st.container(border=True):
        st.markdown(
            """
            <div style="font-size: 0.9rem; font-weight: 700; color: #0f9d91; margin-bottom: 12px;">
                1️⃣ Guest & Accommodation Preferences
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 1. Collect details first: guests, hotel style/rating, and room count
        hc1, hc2, hc3 = st.columns([1.5, 2.5, 1.5])
        with hc1:
            adults_count = st.number_input(
                "Guests (Adults)",
                min_value=1,
                max_value=9,
                value=2,
                step=1,
                key=f"serp_hotel_adults_{key_prefix}",
            )
        with hc2:
            hotel_pref = st.selectbox(
                "Accommodation Style",
                ["3-4 Star Comfort (Recommended)", "4-5 Star Luxury", "Boutique / Heritage Resort", "Budget Friendly"],
                index=0,
                key=f"serp_hotel_style_{key_prefix}",
            )
        with hc3:
            rooms_count = st.number_input(
                "Rooms",
                min_value=1,
                max_value=5,
                value=1,
                step=1,
                key=f"serp_hotel_rooms_{key_prefix}",
            )

        st.markdown(
            """
            <div style="font-size: 0.9rem; font-weight: 700; color: #0f9d91; margin: 12px 0;">
                2️⃣ Stay Location & Dates (Pre-filled from trip context)
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 2. Collect itinerary: destination city, check-in date, check-out date
        dc1, dc2, dc3 = st.columns([2.5, 1.5, 1.5])
        with dc1:
            dest_input = st.text_input(
                "Destination / Area",
                value=extracted_dest,
                help="City, town, or national park gateway area for accommodation search",
                key=f"serp_hotel_dest_{key_prefix}",
            )
        with dc2:
            today = date.today()
            check_in = st.date_input(
                "Check-in Date",
                value=checkin_default,
                min_value=today,
                format="DD/MM/YYYY",
                key=f"serp_hotel_checkin_{key_prefix}",
            )
        with dc3:
            check_out = st.date_input(
                "Check-out Date",
                value=checkout_default if checkout_default > check_in else check_in + timedelta(days=2),
                min_value=check_in + timedelta(days=1),
                format="DD/MM/YYYY",
                key=f"serp_hotel_checkout_{key_prefix}",
            )

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        search_hotel_clicked = st.button(
            "🔍 Search & Compare Best Hotel with SerpAPI",
            type="primary",
            use_container_width=True,
            key=f"btn_serp_hotel_search_{key_prefix}",
        )

    # Process Hotel Search & Comparison
    if search_hotel_clicked:
        with st.spinner(f"Querying SerpAPI Google Hotels for accommodations in '{dest_input}' and comparing guest ratings..."):
            cin_str = check_in.strftime("%Y-%m-%d")
            cout_str = check_out.strftime("%Y-%m-%d")

            search_res = fetch_serpapi_hotels(
                destination=dest_input,
                check_in_date=cin_str,
                check_out_date=cout_str,
                adults=int(adults_count),
                hotel_class_pref=hotel_pref,
                currency="INR",
            )

            if not search_res.get("success"):
                st.session_state[res_key] = None
                st.error(f"⚠️ {search_res.get('error', 'No hotels found.')}")
            else:
                candidates = search_res.get("candidates", [])
                google_hotels_url = search_res.get("google_hotels_url", "https://www.google.com/travel/search")

                # Run comparative evaluation via LLM
                best_res = compare_and_select_best_hotel(
                    candidates=candidates,
                    destination=dest_input,
                    check_in_date=cin_str,
                    check_out_date=cout_str,
                    user_query=user_query or f"Hotels in {dest_input}",
                    budget=extracted_budget,
                    travel_style=f"{hotel_pref} | {extracted_travel_style}",
                    google_hotels_url=google_hotels_url,
                )

                if best_res.get("success"):
                    st.session_state[res_key] = best_res.get("best_hotel")
                    st.rerun()
                else:
                    st.error(f"⚠️ Comparison failed: {best_res.get('error')}")

    # Render ONLY the Single Best Hotel Card
    best_ht = st.session_state.get(res_key)
    if best_ht:
        # Cross-trip validation: verify hotel destination matches this trip's destination
        trip_dest_clean = clean_destination_query(extracted_dest).lower()
        ht_dest_clean = best_ht.get("destination", "").lower()
        if trip_dest_clean and ht_dest_clean and trip_dest_clean not in ht_dest_clean and ht_dest_clean not in trip_dest_clean:
            st.session_state[res_key] = None
            best_ht = None

    if best_ht:
        _render_best_hotel_card(best_ht)


def _render_best_hotel_card(hotel: Dict[str, Any]):
    """
    Renders ONLY the single best-matching hotel with full comparative details,
    real thumbnail photo, ratings, amenities, AI selection justification, and booking link.
    """
    st.markdown(
        """
        <div style="margin-top: 18px; margin-bottom: 8px;">
            <span style="font-family: 'DM Serif Display', serif; font-size: 1.25rem; color: #0f172a; font-weight: 700;">
                🏆 Best Recommended Accommodation
            </span>
            <span style="font-size: 0.8rem; color: #64748b; margin-left: 8px;">
                (Evaluated & ranked by AI across {0} live web hotel properties)
            </span>
        </div>
        """.format(hotel.get("total_options_analyzed", 1)),
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        hc1, hc2 = st.columns([4, 2])

        with hc1:
            st.markdown(
                f"""
                <div style="display: flex; align-items: flex-start; gap: 14px;">
                    <div>
                        <div style="font-size: 1.35rem; font-weight: 800; color: #0f172a; line-height: 1.2;">
                            {hotel['hotel_name']}
                        </div>
                        <div style="display: flex; align-items: center; gap: 8px; margin-top: 4px;">
                            <span style="background: rgba(15, 157, 145, 0.15); color: #0f9d91; border: 1px solid #0f9d91; border-radius: 999px; padding: 2px 10px; font-size: 0.75rem; font-weight: 700;">
                                ⭐ {hotel['rating']} / 5.0 ({hotel['reviews_count']:,} reviews)
                            </span>
                            <span style="font-size: 0.85rem; color: #64748b; font-weight: 600;">
                                • {hotel['hotel_class']}
                            </span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with hc2:
            st.markdown(
                f"""
                <div style="text-align: right;">
                    <div style="font-size: 1.6rem; font-weight: 800; color: #0f9d91; line-height: 1;">
                        {hotel['total_rate']}
                    </div>
                    <div style="font-size: 0.75rem; color: #64748b; margin-top: 4px;">
                        Total stay ({hotel['nights_count']} nights) • {hotel['rate_per_night']}/night
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()

        # Details Grid & Thumbnail
        g_col1, g_col2 = st.columns([1.5, 3])
        with g_col1:
            if hotel.get("thumbnail"):
                st.image(hotel["thumbnail"], use_container_width=True)
            else:
                st.markdown("<div style='font-size: 3rem; text-align: center;'>🏨</div>", unsafe_allow_html=True)

        with g_col2:
            st.markdown(f"📍 **Location:** `{hotel['destination']}`")
            st.markdown(f"🗓️ **Stay Period:** `{hotel['check_in']}` to `{hotel['check_out']}` ({hotel['nights_count']} nights)")
            if hotel.get("amenities"):
                amenities_chips = "".join([
                    f'<span style="background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 2px 8px; font-size: 0.75rem; margin-right: 6px; display: inline-block; margin-bottom: 4px; color: #334155;">✓ {a}</span>'
                    for a in hotel["amenities"]
                ])
                st.markdown(f"<div style='margin-top: 6px;'>{amenities_chips}</div>", unsafe_allow_html=True)

        # AI Selection Justification
        st.markdown(
            f"""
            <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 12px 14px; margin: 14px 0 8px 0;">
                <div style="font-size: 0.85rem; font-weight: 700; color: #15803d; margin-bottom: 4px;">
                    💡 Why this hotel was selected:
                </div>
                <div style="font-size: 0.85rem; color: #166534; line-height: 1.4;">
                    {hotel['explanation']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Action Buttons & Verification Note
        b_col1, b_col2 = st.columns([2.5, 4.5])
        with b_col1:
            st.link_button(
                "🔗 View & Book on Google Hotels",
                url=hotel.get("source_url", "https://www.google.com/travel/search"),
                type="primary",
                use_container_width=True,
            )
        with b_col2:
            st.caption(f"ℹ️ {hotel['price_verification_status']}")
