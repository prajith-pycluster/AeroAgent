"""Styling and theme definition for Tevelo."""
import os
import base64
import streamlit as st

custom_css = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --font-heading: 'DM Serif Display', Georgia, serif;
    --font-body: 'Inter', Arial, sans-serif;
    --bg-main: #F8FAFC;
    --bg-secondary: #FFFFFF;
    --text-primary: #0f172a;
    --text-secondary: #475569;
    --text-muted: #475569;
    --border-subtle: #e2e8f0;
    --border-strong: #e2e8f0;
    --primary: #1D4ED8;
    --primary-hover: #1D4ED8;
    --primary-light: rgba(29, 78, 216, 0.08);
    --primary-border: rgba(29, 78, 216, 0.22);
    --teal: #0F9D91;
    --teal-light: rgba(15, 157, 145, 0.10);
    --teal-border: rgba(15, 157, 145, 0.28);
    --amber: #F4B942;
    --amber-light: rgba(244, 185, 66, 0.16);
    --danger: #b91c1c;
    --danger-light: rgba(185, 28, 28, 0.08);
}

/* 1. COMPLETELY HIDE STREAMLIT SIDEBAR AND TOGGLE */
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
section[data-testid="stSidebar"] {
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
}

/* 2. BASE APP CONTAINER & TYPOGRAPHY */
html, body, [data-testid="stAppViewContainer"], .stApp {
    background-color: var(--bg-main) !important;
    color: var(--text-primary) !important;
    font-family: var(--font-body) !important;
    font-size: 16px;
    line-height: 1.5;
}

html, body, [data-testid="stAppViewContainer"], .stApp,
p, label, input, textarea, select,
.stButton > button,
.stMarkdown, .stCaption, .day-num, .brand-pill, .card-badge, .time-pill {
    font-family: var(--font-body) !important;
}

h1, h2, h3, h4, h5, h6,
.day-meta-card h3,
.activity-node-card h4,
.quick-summary-header h3 {
    font-family: var(--font-heading) !important;
}

/* PROTECT MATERIAL SYMBOLS AND STREAMLIT ICONS FROM FONT OVERRIDE */
[data-testid="stExpanderToggleIcon"],
[data-testid="stExpanderToggleIcon"] *,
[class*="material-symbols"],
[class*="material-icons"],
.material-icons,
.material-symbols-rounded,
.material-symbols-outlined,
i, svg, svg * {
    font-family: 'Material Symbols Rounded', 'Material Icons', sans-serif !important;
    font-style: normal !important;
    letter-spacing: normal !important;
}

[data-testid="stHeader"] {
    background: var(--bg-main) !important;
    border-bottom: 1px solid var(--border-subtle);
}

.main .block-container {
    max-width: 1200px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

/* 3. HEADINGS HIERARCHY */
h1, h2, h3, h4, h5, h6 {
    color: var(--text-primary) !important;
    font-weight: 400 !important;
    letter-spacing: normal !important;
    line-height: 1.2 !important;
}

h1 {
    font-size: clamp(2.125rem, 3vw, 2.5rem) !important;
}

h2 {
    font-size: clamp(1.5rem, 2.1vw, 1.75rem) !important;
    margin-top: 1.25rem !important;
    margin-bottom: 0.5rem !important;
}

h3 {
    font-size: clamp(1.1875rem, 1.7vw, 1.375rem) !important;
}

h4 {
    font-size: clamp(1.1875rem, 1.4vw, 1.25rem) !important;
}

p, .stMarkdown p {
    color: var(--text-secondary);
    line-height: 1.5;
}

a, [data-testid="stLinkButton"] a {
    color: var(--primary) !important;
}
a:hover, [data-testid="stLinkButton"] a:hover {
    color: var(--teal) !important;
}

/* 4. BUTTONS */
.stButton > button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    padding: 0.55rem 1.25rem !important;
    border: 1px solid var(--border-subtle) !important;
    background: var(--bg-secondary) !important;
    color: var(--text-primary) !important;
    transition: background-color 0.15s ease, border-color 0.15s ease !important;
}

.stButton > button:hover {
    border-color: var(--primary) !important;
    background: var(--primary-light) !important;
    color: var(--primary) !important;
}

/* Primary Button Styling */
[data-testid="stBaseButton-primary"] > button,
button[kind="primary"] {
    background: var(--primary) !important;
    color: #ffffff !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stBaseButton-primary"] > button *,
button[kind="primary"] *,
[data-testid="stLinkButton"] a[kind="primary"],
[data-testid="stLinkButton"] a[kind="primary"] * {
    color: #ffffff !important;
}

[data-testid="stBaseButton-primary"] > button:hover,
button[kind="primary"]:hover {
    background: var(--primary-hover) !important;
    color: #ffffff !important;
}

[data-testid="stBaseButton-secondary"] > button,
button[kind="secondary"] {
    background: var(--bg-secondary) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--teal-border) !important;
    box-shadow: none !important;
}

[data-testid="stBaseButton-secondary"] > button:hover,
button[kind="secondary"]:hover {
    background: var(--teal-light) !important;
    color: var(--text-primary) !important;
    border-color: var(--teal) !important;
}

/* 5. FORM INPUTS & TEXTAREAS */
.stTextInput input,
.stTextArea textarea,
[data-testid="stDateInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] [role="combobox"] {
    background-color: var(--bg-secondary) !important;
    border: 1.5px solid var(--border-subtle) !important;
    border-radius: 14px !important;
    color: var(--text-primary) !important;
    font-family: var(--font-body) !important;
    font-size: 1rem !important;
}

[data-testid="stMultiSelect"] [role="combobox"] {
    background: transparent !important;
    border: 0 !important;
    border-radius: 0 !important;
    box-shadow: none !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus,
[data-testid="stDateInput"] input:focus,
[data-testid="stNumberInput"] input:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 3px var(--primary-light) !important;
    outline: none !important;
}

[data-testid="stProgressBar"] > div > div {
    background-color: var(--teal) !important;
}

[data-testid="stCheckbox"] input:checked + div,
[data-testid="stCheckbox"] [data-checked="true"] {
    background-color: var(--teal) !important;
    border-color: var(--teal) !important;
}

[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
.stCaption,
small {
    font-family: var(--font-body) !important;
    font-size: 0.875rem !important;
}

/* 6. METRIC CARDS */
[data-testid="stMetric"] {
    background: var(--bg-secondary) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 14px !important;
    padding: 0.9rem 1.15rem !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03) !important;
    transition: all 0.2s ease !important;
}

[data-testid="stMetric"]:hover {
    border-color: var(--border-strong) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05) !important;
}

[data-testid="stMetricLabel"] {
    color: var(--text-muted) !important;
    font-size: 0.775rem !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.04em !important;
}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {
    color: var(--text-primary) !important;
    font-size: clamp(1rem, 1.2vw, 1.25rem) !important;
    font-weight: 800 !important;
    letter-spacing: -0.01em !important;
    white-space: nowrap !important;
}

/* 7. CARDS & BORDERED CONTAINERS */
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-secondary) !important;
    border-radius: 16px !important;
    border: 1px solid var(--border-subtle) !important;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.03) !important;
    padding: 1.25rem !important;
    transition: all 0.2s ease !important;
}

div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: var(--border-strong) !important;
}

/* 8. IMAGES */
[data-testid="stImage"] img {
    border-radius: 16px !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.05) !important;
}

/* 9. BADGES & CHIPS */
.brand-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    background: var(--primary-light);
    color: var(--primary);
    border: 1px solid var(--primary-border);
    border-radius: 9999px;
    font-size: 0.825rem;
    font-weight: 600;
    margin-bottom: 0.85rem;
}

.status-dot {
    width: 8px;
    height: 8px;
    background-color: var(--teal);
    border-radius: 50%;
    display: inline-block;
    box-shadow: 0 0 0 3px var(--teal-light);
}

.card-badge {
    display: inline-flex;
    align-items: center;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.775rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    text-transform: uppercase;
}

.badge-flight, .badge-hotel, .badge-agent {
    background: var(--primary-light);
    color: var(--primary);
    border: 1px solid var(--primary-border);
}
.badge-weather {
    background: var(--amber-light);
    color: var(--text-primary);
    border: 1px solid var(--amber);
}
.badge-budget {
    background: var(--teal-light);
    color: var(--text-primary);
    border: 1px solid var(--teal-border);
}

/* 10. POPOVER (SETTINGS & PREFERENCES) */
[data-testid="stPopover"] > button {
    border-radius: 9999px !important;
    padding: 0.4rem 1rem !important;
    font-size: 0.85rem !important;
    border: 1px solid var(--border-subtle) !important;
    background: var(--bg-secondary) !important;
}

/* 11. DIVIDERS */
hr {
    border-color: var(--border-subtle) !important;
    margin: 2rem 0 !important;
    opacity: 0.75 !important;
}

/* ============================================================
   CANDY CRUSH-INSPIRED JOURNEY MAP STYLES
   ============================================================ */

.journey-summary-box {
    background: var(--bg-secondary);
    border: 1.5px solid var(--border-subtle);
    border-radius: 18px;
    padding: 1.5rem;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03);
    margin-bottom: 2rem;
}

.progress-dashboard {
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    padding: 1.25rem 1.5rem;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
    margin-bottom: 2rem;
}

/* Candy Crush Day Checkpoint Nodes */
.day-checkpoint-left,
.day-checkpoint-right {
    display: flex;
    align-items: center;
    gap: 1.25rem;
    margin: 1.5rem 0 1rem 0;
}

.day-checkpoint-right {
    flex-direction: row-reverse;
    text-align: right;
}

.day-circle {
    width: 76px;
    height: 76px;
    border-radius: 50%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    border: 3.5px solid var(--primary);
    background: var(--bg-secondary);
    color: var(--primary);
    box-shadow: none;
    flex-shrink: 0;
}

.day-circle.completed {
    border-color: var(--teal) !important;
    background: var(--teal-light) !important;
    color: var(--text-primary) !important;
    box-shadow: none !important;
}

.day-circle .day-num {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}

.day-circle .day-icon {
    font-size: 1.35rem;
    line-height: 1;
    margin: 2px 0;
}

.day-meta-card {
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 12px 18px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
    flex-grow: 1;
    max-width: 580px;
}

.day-meta-card h3 {
    margin: 0 0 4px 0;
    font-size: 1.15rem;
    color: var(--text-primary);
}
.day-number {
    font-size: 0.875rem;
    font-weight: 700;
}
.day-status-pill {
    font-size: 0.8125rem;
    font-weight: 700;
}
.day-status-pill.completed {
    background: var(--teal-light);
    color: var(--text-primary);
    border-color: var(--teal-border);
}
.day-status-pill.pending {
    background: var(--primary-light);
    color: var(--primary);
    border-color: var(--primary-border);
}
.day-stop-count {
    color: var(--text-muted);
    font-size: 0.875rem;
    font-weight: 500;
}

/* Activity Checkpoint Card */
.activity-node-card {
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.02);
    transition: all 0.2s ease;
}

.activity-node-card:hover {
    border-color: var(--border-strong);
    box-shadow: none;
}

.activity-node-card.completed {
    background: var(--teal-light) !important;
    border-color: var(--teal-border) !important;
}
.activity-title {
    color: var(--text-primary);
    margin: 0 0 6px;
}
.activity-description {
    color: var(--text-secondary);
    font-size: 1rem;
    line-height: 1.5;
    margin: 0 0 6px;
}
.activity-icon { font-size: 1.25rem; }
.day-logistics-summary {
    background: var(--bg-main);
    border: 1px solid var(--border-subtle);
    border-left: 4px solid var(--primary);
    border-radius: 10px;
    padding: 10px 14px;
    margin: 0.25rem 0 1.25rem;
    font-size: 0.9rem;
    color: var(--text-secondary);
}

.time-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    background: var(--primary-light);
    color: var(--primary);
    border-radius: 9999px;
    font-size: 0.785rem;
    font-weight: 700;
}

.time-pill.completed {
    background: var(--teal-light);
    color: var(--text-primary);
}

.tip-banner {
    background: var(--amber-light);
    border: 1px solid var(--amber);
    border-radius: 10px;
    padding: 8px 12px;
    font-size: 0.825rem;
    color: var(--text-primary);
    margin-top: 8px;
    display: flex;
    align-items: flex-start;
    gap: 8px;
}

/* Responsive Curved SVG Connector */
.journey-svg-connector {
    width: 100%;
    height: 48px;
    display: block;
    margin: -4px 0;
    overflow: visible;
}

/* Quick-look Summary Table */
.quick-summary-container {
    background: var(--bg-secondary);
    border: 1.5px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
}
.quick-summary-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
    margin-bottom: 1rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid var(--border-subtle);
}
.summary-budget-badge {
    background: var(--primary-light);
    border: 1.5px solid var(--primary-border);
    border-radius: 10px;
    padding: 8px 16px;
    text-align: right;
}
.summary-budget-badge .budget-badge-title {
    display: block;
    font-size: 0.7rem;
    font-weight: 700;
    color: var(--text-muted);
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.summary-budget-badge .budget-badge-value {
    font-size: 1.25rem;
    font-weight: 800;
    color: var(--primary);
}
.tevelo-quick-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    overflow: hidden;
    font-size: 1rem;
}
.tevelo-quick-table tr:nth-child(even) {
    background-color: var(--bg-main);
}
.tevelo-quick-table tr:nth-child(odd) {
    background-color: var(--bg-secondary);
}
.tevelo-quick-table tr:hover {
    background-color: var(--primary-light);
}
.tevelo-quick-table td {
    padding: 10px 14px;
    border-bottom: 1px solid var(--border-subtle);
    vertical-align: middle;
    line-height: 1.5;
}
.tevelo-quick-table tr:last-child td {
    border-bottom: none;
}
.tevelo-quick-table td.table-key {
    width: 28%;
    font-weight: 700;
    color: var(--text-primary);
    border-right: 1px solid var(--border-subtle);
}
.tevelo-quick-table td.table-val {
    color: var(--text-secondary);
}

/* Tevelo Contextual Suggestion Banners */
.tevelo-suggestion-banner {
    border-radius: 8px;
    padding: 8px 12px;
    margin-top: 8px;
    font-size: 0.875rem;
    line-height: 1.5;
    display: flex;
    flex-direction: column;
    gap: 3px;
}
.tevelo-suggestion-banner.tip-flight {
    background: var(--primary-light);
    border: 1px solid var(--primary-border);
    border-left: 4px solid var(--primary);
    color: var(--text-secondary);
}
.tevelo-suggestion-banner.tip-transit {
    background: var(--bg-main);
    border: 1px solid var(--border-subtle);
    border-left: 4px solid var(--text-muted);
    color: var(--text-secondary);
}
.tevelo-suggestion-banner.tip-hotel {
    background: var(--teal-light);
    border: 1px solid var(--teal-border);
    border-left: 4px solid var(--teal);
    color: var(--text-secondary);
}
.tevelo-suggestion-banner.tip-food {
    background: var(--amber-light);
    border: 1px solid var(--amber);
    border-left: 4px solid var(--amber);
    color: var(--text-primary);
}
.tevelo-suggestion-banner.tip-budget {
    background: var(--teal-light);
    border: 1px solid var(--teal-border);
    border-left: 4px solid var(--teal);
    color: var(--text-secondary);
}
.tevelo-suggestion-banner.tip-safety {
    background: var(--amber-light);
    border: 1px solid var(--amber);
    border-left: 4px solid var(--amber);
    color: var(--text-primary);
}
.tevelo-suggestion-banner.tip-weather {
    background: var(--primary-light);
    border: 1px solid var(--primary-border);
    border-left: 4px solid var(--primary);
    color: var(--text-secondary);
}
.tevelo-suggestion-banner.tip-important {
    background: var(--danger-light);
    border: 1px solid var(--danger);
    border-left: 4px solid var(--danger);
    color: var(--danger);
}
.tevelo-suggestion-banner.tip-general {
    background: var(--amber-light);
    border: 1px solid var(--amber);
    border-left: 4px solid var(--amber);
    color: var(--text-primary);
}
.suggestion-badge-title {
    font-weight: 800;
    font-size: 0.775rem;
    letter-spacing: 0.02em;
    display: inline-block;
    margin-bottom: 2px;
}

/* Continuous progress indicator */
.tevelo-wave-bar-wrapper {
    width: 100%;
    height: 7px;
    background: var(--border-subtle);
    border-radius: 999px;
    overflow: hidden;
    position: relative;
    margin: 14px 0 16px 0;
}
.tevelo-wave-bar {
    width: 100%;
    height: 100%;
    background: var(--teal);
    border-radius: 999px;
}

/* My Trips Cards & Badges (Phase 3) */
.trip-version-pill {
    background: var(--primary-light);
    color: var(--primary);
    border: 1px solid var(--primary-border);
    font-size: 0.775rem;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    display: inline-block;
}

/* HITL Modification Comparison Grid (Phase 6) */
.diff-table-container {
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    overflow: hidden;
    margin: 12px 0 16px 0;
}
.diff-row {
    display: grid;
    grid-template-columns: 140px 1fr 1fr;
    border-bottom: 1px solid var(--border-subtle);
    padding: 10px 14px;
    font-size: 0.875rem;
    align-items: center;
}
.diff-row:last-child {
    border-bottom: none;
}
.diff-label {
    font-weight: 700;
    color: var(--text-secondary);
}
.diff-orig {
    color: var(--danger);
    background: var(--danger-light);
    padding: 5px 10px;
    border-radius: 6px;
    border-left: 3px solid var(--danger);
}
.diff-prop {
    color: var(--text-primary);
    background: var(--teal-light);
    padding: 5px 10px;
    border-radius: 6px;
    border-left: 3px solid var(--teal);
}

/* Chat assistant */
.feddy-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 10px;
    margin-bottom: 12px;
    border-bottom: 1px solid var(--border-subtle);
}
.feddy-title {
    margin: 0;
    color: var(--primary);
    font-family: var(--font-heading);
    font-size: 1.2rem;
}
.feddy-subtitle {
    color: var(--text-muted);
    font-size: 0.875rem;
}
.feddy-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: var(--teal-light);
    color: var(--text-primary);
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 0.8125rem;
    font-weight: 700;
}
.feddy-greeting {
    background: var(--primary-light);
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 12px;
    color: var(--text-secondary);
}
.feddy-message {
    border-radius: 8px;
    padding: 8px 12px;
    margin-bottom: 7px;
    font-size: 0.9rem;
    color: var(--text-primary);
}
.feddy-message.user {
    background: var(--primary-light);
    border-left: 3px solid var(--primary);
}
.feddy-message.assistant {
    background: var(--teal-light);
    border-left: 3px solid var(--teal);
}
.diff-container {
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1rem;
    background: var(--bg-secondary);
}
.diff-card {
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 12px 14px;
}
.diff-card.original { border-left: 3px solid var(--danger); }
.diff-card.proposed { border-left: 3px solid var(--teal); }
.diff-header {
    display: inline-block;
    font-size: 0.8125rem;
    font-weight: 700;
    letter-spacing: 0.04em;
}
.diff-header.original { color: var(--danger); }
.diff-header.proposed { color: var(--text-primary); }
.diff-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 1rem;
}
.diff-title {
    color: var(--primary);
    font-family: var(--font-heading);
    font-size: 1.2rem;
}
.diff-description, .diff-timing {
    color: var(--text-muted);
    font-size: 0.875rem;
}
.diff-activity-title {
    margin: 4px 0 6px;
    font-family: var(--font-heading);
    font-size: 1.15rem;
}
.diff-card.original .diff-activity-title { color: var(--text-primary) !important; }
.diff-card.proposed .diff-activity-title { color: var(--text-primary) !important; }
.diff-impact {
    background: var(--bg-main);
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 12px 16px;
    margin: 12px 0;
    color: var(--text-secondary);
}
.diff-impact p { margin: 0 0 6px; }
.diff-impact p:last-child { margin-bottom: 0; }
.diff-positive { color: var(--text-primary); font-weight: 700; }

/* Agent execution dashboard */
.agent-dashboard {
    --agent-status: var(--text-muted);
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 22px 26px;
    color: var(--text-primary);
    margin: 1.25rem 0;
}
.agent-dashboard-header,
.agent-graph-heading,
.agent-summary {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
}
.agent-dashboard-title {
    color: var(--text-primary);
    font-family: var(--font-heading);
    font-size: 1.4rem;
}
.agent-workflow-status-label,
.agent-summary-label {
    color: var(--text-muted);
    font-size: 0.8125rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.agent-status {
    display: inline-block;
    border-radius: 999px;
    padding: 3px 12px;
    font-size: 0.8125rem;
    font-weight: 700;
}
.agent-status.completed {
    background: var(--teal-light);
    color: var(--text-primary);
    border: 1px solid var(--teal-border);
}
.agent-status.running {
    background: var(--primary-light);
    color: var(--primary);
    border: 1px solid var(--primary-border);
}
.agent-status.failed {
    background: var(--danger-light);
    color: var(--danger);
    border: 1px solid var(--danger);
}
.agent-status.pending {
    background: var(--bg-main);
    color: var(--text-muted);
    border: 1px solid var(--border-subtle);
}
.agent-flow {
    max-width: 720px;
    margin: 0 auto;
}
.agent-flow-endpoint {
    text-align: center;
    margin-bottom: 4px;
}
.agent-flow-name {
    color: var(--text-primary);
    font-size: 1.05rem;
    font-weight: 700;
}
.agent-flow-arrow {
    text-align: center;
    color: var(--teal);
    font-size: 1.35rem;
    line-height: 1;
    margin: 8px 0 10px;
}
.agent-flow-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 10px;
}
.agent-flow-card,
.agent-graph-panel {
    background: var(--bg-secondary);
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 14px 18px;
}
.agent-flow-card {
    text-align: center;
    border-top: 3px solid var(--agent-status);
}
.agent-flow-card.state-completed { --agent-status: var(--teal); }
.agent-flow-card.state-running { --agent-status: var(--primary); }
.agent-flow-card.state-failed { --agent-status: var(--danger); }
.agent-flow-card.state-pending { --agent-status: var(--border-subtle); }
.agent-flow-time { color: var(--text-muted); font-size: 0.875rem; }
.agent-flow-time.state-completed { color: var(--text-primary); }
.agent-flow-time.state-running { color: var(--primary); }
.agent-graph-panel { margin-bottom: 22px; }
.agent-graph-heading {
    color: var(--text-primary);
    font-weight: 700;
    margin-bottom: 12px;
}
.agent-graph-latency { color: var(--text-muted); font-size: 0.875rem; font-weight: 500; }
.agent-bar-row {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 8px;
    font-size: 0.875rem;
}
.agent-bar-name {
    width: 170px;
    color: var(--text-secondary);
    font-weight: 600;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.agent-bar-track {
    flex: 1;
    height: 10px;
    background: var(--bg-main);
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    overflow: hidden;
}
.agent-bar-fill { height: 100%; background: var(--text-muted); }
.agent-bar-fill.state-completed { background: var(--teal); }
.agent-bar-fill.state-running { background: var(--primary); }
.agent-bar-fill.state-failed { background: var(--danger); }
.agent-bar-value { width: 60px; text-align: right; color: var(--text-primary); font-weight: 700; }
.agent-summary {
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 1.5rem;
    border-top: 1px solid var(--border-subtle);
    padding-top: 16px;
}
.agent-summary-item { flex: 1; min-width: 150px; }
.agent-summary-value { color: var(--text-primary); font-size: 1.5rem; font-weight: 700; }
.agent-summary-value.completed { color: var(--text-primary); }
.agent-summary-item.failed .agent-summary-label,
.agent-summary-item.failed .agent-summary-value { color: var(--danger); }
.trip-recommendation-tag {
    display: inline-block;
    background: var(--primary-light);
    color: var(--primary);
    border: 1px solid var(--primary-border);
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 0.8125rem;
    font-weight: 700;
}
.approval-review-notice {
    background: var(--primary-light);
    border: 1px solid var(--primary-border);
    border-radius: 16px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
}
.approval-review-title { color: var(--primary); font-weight: 700; }
.approval-review-description { color: var(--text-secondary); font-size: 0.9rem; }
.hero-tagline {
    color: var(--primary) !important;
    font-family: var(--font-heading) !important;
    font-weight: 400 !important;
    margin: 0 0 1rem !important;
}
.agent-dashboard, .agent-dashboard * {
    font-family: var(--font-body) !important;
}
.agent-dashboard .agent-dashboard-title,
.agent-dashboard .agent-flow-name {
    font-family: var(--font-heading) !important;
}
.agent-summary-item.failed .agent-summary-value span {
    font-size: 0.875rem;
    font-weight: 500;
}

@media (max-width: 640px) {
    .main .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }
    h1 { font-size: 1.875rem !important; }
    h2 { font-size: 1.375rem !important; }
    h3 { font-size: 1.2rem !important; }
    .day-circle { width: 62px; height: 62px; }
    .day-checkpoint-left, .day-checkpoint-right { gap: 0.75rem; }
    .diff-row { grid-template-columns: 1fr; gap: 6px; }
    .agent-dashboard { padding: 16px; }
    .agent-flow-grid { grid-template-columns: 1fr; }
    .agent-bar-name { width: 112px; }
    .agent-bar-row { gap: 8px; }
    .agent-graph-heading { flex-wrap: wrap; }
}
</style>
"""



def load_suitcase_b64() -> str:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base_dir, "assets", "suitcase_logo.png")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return ""

SUITCASE_B64 = load_suitcase_b64()


def apply_custom_styles():
    st.markdown(custom_css, unsafe_allow_html=True)
    if SUITCASE_B64:
        st.markdown(
            f"""
            <style>
            .st-key-nav_btn_mytrips button::before,
            .btn-view-mytrips-wrapper button [data-testid="stMarkdownContainer"] p::before {{
                content: "" !important;
                display: inline-block !important;
                width: 20px !important;
                height: 29px !important;
                background-image: url("data:image/png;base64,{SUITCASE_B64}") !important;
                background-size: contain !important;
                background-repeat: no-repeat !important;
                background-position: center !important;
                vertical-align: middle !important;
                margin-right: 8px !important;
            }}
            .st-key-nav_btn_mytrips button,
            .btn-view-mytrips-wrapper button {{
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
            }}

            </style>
            """,
            unsafe_allow_html=True,
        )
