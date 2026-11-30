"""
Quick-look summary table component for Tevelo.
Renders authoritative travel dossier parameters in a clean table card.
"""
import textwrap
import streamlit as st


def render_quick_summary_table(meta: dict):
    header_headline = meta["title"]
    budget_display = meta["budget_display"]
    route_display = meta["route_display"]
    duration_display = meta["duration_display"]
    style_display = meta["style_display"]
    flight_display = meta["flight_display"]
    hotel_display = meta["hotel_display"]
    activities_display = meta["activities_display"]
    weather_display = meta["weather_display"]

    st.markdown("## 🧭 Quick-look Summary & Mission Overview")
    st.caption("Key mission parameters, vetted corridors, stay criteria, and total financial allocation:")

    quick_table_html = textwrap.dedent(f"""
    <div class="quick-summary-container">
        <div class="quick-summary-header">
            <div>
                <span class="brand-pill" style="margin-bottom: 0.35rem;">
                    <span class="status-dot"></span> Authoritative Travel Dossier
                </span>
                <h3 style="margin: 2px 0 0 0; color: var(--text-primary);">{header_headline}</h3>
            </div>
            <div class="summary-budget-badge">
                <span class="budget-badge-title">TOTAL ESTIMATED BUDGET</span>
                <span class="budget-badge-value">{budget_display}</span>
            </div>
        </div>
        <table class="tevelo-quick-table">
            <tbody>
                <tr>
                    <td class="table-key">📍 Origin → Destination</td>
                    <td class="table-val"><strong>{route_display}</strong></td>
                </tr>
                <tr>
                    <td class="table-key">⏳ Trip length</td>
                    <td class="table-val">{duration_display}</td>
                </tr>
                <tr>
                    <td class="table-key">🎒 Travel style</td>
                    <td class="table-val">{style_display}</td>
                </tr>
                <tr>
                    <td class="table-key">✈️ Preferred flight</td>
                    <td class="table-val">{flight_display}</td>
                </tr>
                <tr>
                    <td class="table-key">🏨 Preferred hotel</td>
                    <td class="table-val">{hotel_display}</td>
                </tr>
                <tr>
                    <td class="table-key">🗺️ Key activities</td>
                    <td class="table-val">{activities_display}</td>
                </tr>
                <tr>
                    <td class="table-key">🌤️ Typical weather</td>
                    <td class="table-val">{weather_display}</td>
                </tr>
                <tr>
                    <td class="table-key">💰 Total estimated budget</td>
                    <td class="table-val"><strong>{budget_display}</strong> <span style="font-size: 0.875rem; color: var(--text-muted);">(all figures are planning estimates)</span></td>
                </tr>
            </tbody>
        </table>
        <div style="margin-top: 0.75rem; font-size: 0.875rem; color: var(--text-muted); font-style: italic;">
            * Note: All timings, fares, and accommodation tariffs are verified planning benchmarks. Confirm availability upon booking.
        </div>
    </div>
    """).strip()

    st.markdown(quick_table_html, unsafe_allow_html=True)
