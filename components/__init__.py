"""
Reusable UI and presentation components for Tevelo.
"""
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
from components.execution_dashboard import (
    AgentExecutionTracker,
    register_tracker,
    get_tracker,
    unregister_tracker,
    render_execution_dashboard,
)
from components.smart_scheduler import render_smart_scheduler_section
from components.serpapi_flight_recommendation import render_serpapi_flight_section
from components.serpapi_hotel_recommendation import render_serpapi_hotel_section

__all__ = [
    "IMAGES",
    "apply_custom_styles",
    "SUITCASE_B64",
    "load_suitcase_b64",
    "parse_full_dossier",
    "get_trip_metadata",
    "_clean_md",
    "_format_card_text",
    "split_title_desc",
    "resolve_contextual_suggestions",
    "_extract_activity_cost",
    "_get_activity_icon",
    "_parse_activities_from_block",
    "render_quick_summary_table",
    "render_candy_crush_map",
    "render_top_nav",
    "render_tevelo_footer",
    "AgentExecutionTracker",
    "register_tracker",
    "get_tracker",
    "unregister_tracker",
    "render_execution_dashboard",
    "render_smart_scheduler_section",
    "render_serpapi_flight_section",
    "render_serpapi_hotel_section",
]
