"""
Backend Agent Execution Dashboard component for Tevelo.
Captures live agent execution events, execution times, status transitions,
and renders an interactive, live-updating execution monitor with flowchart
and execution time comparison graph.
"""
import time
from typing import Callable, Dict, Any, Optional
import streamlit as st


AGENT_METADATA = [
    {
        "id": "supervisor",
        "name": "Travel Planner Agent",
        "display_name": "Travel Planner Agent",
        "role": "Supervisor",
        "icon": "🧠",
        "pos": "top",
    },
    {
        "id": "flight_agent",
        "name": "Flight Agent",
        "display_name": "Flight Agent",
        "role": "Aviation Specialist",
        "icon": "✈️",
        "pos": "grid",
    },
    {
        "id": "hotel_agent",
        "name": "Hotel Agent",
        "display_name": "Hotel Agent",
        "role": "Hospitality Specialist",
        "icon": "🏨",
        "pos": "grid",
    },
    {
        "id": "weather_agent",
        "name": "Weather Agent",
        "display_name": "Weather Agent",
        "role": "Climate Specialist",
        "icon": "🌤️",
        "pos": "grid",
    },
    {
        "id": "budget_agent",
        "name": "Budget Agent",
        "display_name": "Budget Agent",
        "role": "Financial Specialist",
        "icon": "💰",
        "pos": "grid",
    },
    {
        "id": "itinerary_agent",
        "name": "Itinerary Agent",
        "display_name": "Itinerary Agent",
        "role": "Synthesizer",
        "icon": "🗺️",
        "pos": "bottom",
    },
]


class AgentExecutionTracker:
    """Tracks real-time execution timing, state transitions, and flow for backend agents."""

    def __init__(self, thread_id: str, on_update: Optional[Callable[[], None]] = None):
        self.thread_id = thread_id
        self.on_update = on_update
        self.workflow_status = "running"  # running, completed, failed
        self.workflow_start_time = time.time()
        self.workflow_end_time = None

        self.agents: Dict[str, Dict[str, Any]] = {}
        for a in AGENT_METADATA:
            self.agents[a["id"]] = {
                "id": a["id"],
                "name": a["display_name"],
                "icon": a["icon"],
                "pos": a["pos"],
                "status": "pending",  # pending, running, completed, failed
                "start_time": None,
                "end_time": None,
                "duration": 0.0,
                "error": None,
            }

    def start_agent(self, agent_id: str):
        if agent_id in self.agents:
            self.agents[agent_id]["status"] = "running"
            self.agents[agent_id]["start_time"] = time.time()
            if self.on_update:
                try:
                    self.on_update()
                except Exception as e:
                    print(f"[Tracker]: on_update error on start {agent_id}: {e}")

    def complete_agent(self, agent_id: str):
        if agent_id in self.agents:
            now = time.time()
            start = self.agents[agent_id]["start_time"] or now
            duration = round(max(0.1, now - start), 2)
            self.agents[agent_id]["status"] = "completed"
            self.agents[agent_id]["end_time"] = now
            self.agents[agent_id]["duration"] = duration
            if self.on_update:
                try:
                    self.on_update()
                except Exception as e:
                    print(f"[Tracker]: on_update error on complete {agent_id}: {e}")

    def fail_agent(self, agent_id: str, error: str):
        if agent_id in self.agents:
            now = time.time()
            start = self.agents[agent_id]["start_time"] or now
            duration = round(max(0.1, now - start), 2)
            self.agents[agent_id]["status"] = "failed"
            self.agents[agent_id]["end_time"] = now
            self.agents[agent_id]["duration"] = duration
            self.agents[agent_id]["error"] = str(error)
            self.workflow_status = "failed"
            if self.on_update:
                try:
                    self.on_update()
                except Exception as e:
                    print(f"[Tracker]: on_update error on fail {agent_id}: {e}")

    def finish_workflow(self, status: str = "completed"):
        self.workflow_end_time = time.time()
        self.workflow_status = status
        if self.on_update:
            try:
                self.on_update()
            except Exception as e:
                print(f"[Tracker]: on_update error on finish: {e}")

    def get_summary(self) -> Dict[str, Any]:
        end = self.workflow_end_time or time.time()
        total_time = round(max(0.1, end - self.workflow_start_time), 1)

        completed_count = sum(1 for a in self.agents.values() if a["status"] == "completed")
        failed_count = sum(1 for a in self.agents.values() if a["status"] == "failed")
        failed_agents = [a["name"] for a in self.agents.values() if a["status"] == "failed"]

        return {
            "workflow_status": self.workflow_status,
            "total_execution_time": total_time,
            "completed_count": completed_count,
            "total_count": len(self.agents),
            "failed_count": failed_count,
            "failed_agents": failed_agents,
            "agents": list(self.agents.values()),
        }


# Global tracker registry
_ACTIVE_TRACKERS: Dict[str, AgentExecutionTracker] = {}


def register_tracker(thread_id: str, tracker: AgentExecutionTracker):
    _ACTIVE_TRACKERS[thread_id] = tracker


def get_tracker(thread_id: str) -> Optional[AgentExecutionTracker]:
    return _ACTIVE_TRACKERS.get(thread_id)


def unregister_tracker(thread_id: str):
    if thread_id in _ACTIVE_TRACKERS:
        del _ACTIVE_TRACKERS[thread_id]


def _status_badge_html(status: str, duration: float = 0.0, show_duration_inline: bool = True) -> str:
    status_class = {
        "completed": "completed",
        "running": "running",
        "failed": "failed",
        "pending": "pending",
    }.get(status, "pending")
    label = {
        "completed": "Completed",
        "running": "● Running",
        "failed": "Failed",
        "pending": "Pending",
    }.get(status, "Pending")
    duration_text = f" · {duration:.1f}s" if show_duration_inline and status in ("completed", "failed") and duration > 0 else ""
    return f'<span class="agent-status {status_class}">{label}{duration_text}</span>'


def render_execution_dashboard(summary_data: Dict[str, Any], is_live: bool = False):
    """
    Renders the Backend Agent Execution Dashboard.
    Matches the user reference layout:
    - Header with Workflow Status pill
    - Connected flowchart (Supervisor -> 2x2 grid -> Itinerary)
    - Execution Summary (Total execution time, agents completed, failed)
    - Horizontal execution time comparison graph
    """
    agents_map = {a["id"]: a for a in summary_data.get("agents", [])}

    supervisor = agents_map.get("supervisor", {"name": "Travel Planner Agent", "status": "pending", "duration": 0.0})
    flight = agents_map.get("flight_agent", {"name": "Flight Agent", "status": "pending", "duration": 0.0})
    hotel = agents_map.get("hotel_agent", {"name": "Hotel Agent", "status": "pending", "duration": 0.0})
    weather = agents_map.get("weather_agent", {"name": "Weather Agent", "status": "pending", "duration": 0.0})
    budget = agents_map.get("budget_agent", {"name": "Budget Agent", "status": "pending", "duration": 0.0})
    itinerary = agents_map.get("itinerary_agent", {"name": "Itinerary Agent", "status": "pending", "duration": 0.0})

    workflow_status = summary_data.get("workflow_status", "running")
    total_time = summary_data.get("total_execution_time", 0.0)
    completed_count = summary_data.get("completed_count", 0)
    total_count = summary_data.get("total_count", 6)
    failed_agents = summary_data.get("failed_agents", [])

    # Status badge for header
    if workflow_status == "completed":
        wf_badge = '<span class="agent-status completed">Completed</span>'
    elif workflow_status == "failed":
        wf_badge = '<span class="agent-status failed">Failed</span>'
    else:
        wf_badge = '<span class="agent-status running">● Running</span>'

    # Build card HTML for grid specialists
    def grid_card_html(ag: Dict[str, Any]) -> str:
        s = ag.get("status", "pending")
        dur = ag.get("duration", 0.0)
        status_class = {
            "completed": "state-completed",
            "running": "state-running",
            "failed": "state-failed",
            "pending": "state-pending",
        }.get(s, "state-pending")
        time_text = f"{dur:.1f}s" if (s == "completed" and dur > 0) else ("Active..." if s == "running" else "—")

        return (
            f'<div class="agent-flow-card {status_class}">'
            f'<div style="margin-bottom: 6px;">{_status_badge_html(s, dur, show_duration_inline=False)}</div>'
            f'<div class="agent-flow-name">{ag["name"]}</div>'
            f'<div class="agent-flow-time {status_class}">{time_text}</div>'
            f'</div>'
        )

    # Top supervisor card
    sup_status = supervisor.get("status", "pending")
    sup_dur = supervisor.get("duration", 0.0)
    sup_badge = _status_badge_html(sup_status, sup_dur, show_duration_inline=True)

    # Bottom itinerary card
    itin_status = itinerary.get("status", "pending")
    itin_dur = itinerary.get("duration", 0.0)
    itin_dur_text = f" · {itin_dur:.1f}s" if (itin_status == "completed" and itin_dur > 0) else ""
    itin_badge = _status_badge_html(itin_status, itin_dur, show_duration_inline=False)

    # Bar chart calculations
    durations = [a.get("duration", 0.0) for a in summary_data.get("agents", [])]
    max_dur = max(durations) if durations and max(durations) > 0 else 1.0

    bar_rows_html = []
    for ag in summary_data.get("agents", []):
        d = ag.get("duration", 0.0)
        pct = max(4, int((d / max_dur) * 100)) if d > 0 else 0
        s = ag.get("status", "pending")
        status_class = {
            "completed": "state-completed",
            "running": "state-running",
            "failed": "state-failed",
            "pending": "state-pending",
        }.get(s, "state-pending")
        dur_label = f"{d:.1f}s" if d > 0 else ("running..." if s == "running" else "0.0s")

        bar_rows_html.append(
            f'<div class="agent-bar-row">'
            f'<div class="agent-bar-name">'
            f'{ag["icon"]} {ag["name"]}'
            f'</div>'
            f'<div class="agent-bar-track">'
            f'<div class="agent-bar-fill {status_class}" style="width: {pct}%;"></div>'
            f'</div>'
            f'<div class="agent-bar-value">'
            f'{dur_label}'
            f'</div>'
            f'</div>'
        )

    bar_chart_html = "".join(bar_rows_html)

    failed_info_html = ""
    if failed_agents:
        failed_info_html = (
            f'<div class="agent-summary-item failed">'
            f'<div class="agent-summary-label">FAILED AGENTS</div>'
            f'<div class="agent-summary-value">{len(failed_agents)} <span>({", ".join(failed_agents)})</span></div>'
            f'</div>'
        )

    raw_dashboard_html = f"""
<div class="agent-dashboard">
<div class="agent-dashboard-header">
<div class="agent-dashboard-title">Tevelo — Backend Execution Monitor</div>
<div>{wf_badge}</div>
</div>
<div class="agent-workflow-status-label">WORKFLOW STATUS</div>
<div class="agent-flow">
<div class="agent-flow-endpoint">
<div style="margin-bottom: 4px;">{sup_badge}</div>
<div class="agent-flow-name">{supervisor['name']}</div>
</div>
<div class="agent-flow-arrow">↓</div>
<div class="agent-flow-grid">
{grid_card_html(flight)}
{grid_card_html(hotel)}
{grid_card_html(weather)}
{grid_card_html(budget)}
</div>
<div class="agent-flow-arrow">↓</div>
<div class="agent-flow-endpoint">
<div style="margin-bottom: 4px;">{itin_badge}</div>
<div class="agent-flow-name">{itinerary['name']}{itin_dur_text}</div>
</div>
</div>
<div class="agent-graph-panel">
<div class="agent-graph-heading">
<span>📊 Agent Execution Time Graph</span>
<span class="agent-graph-latency">Actual Latency (seconds)</span>
</div>
{bar_chart_html}
</div>
<div class="agent-summary">
<div class="agent-summary-item">
<div class="agent-summary-label">TOTAL EXECUTION TIME</div>
<div class="agent-summary-value completed">{total_time:.1f}s</div>
</div>
<div class="agent-summary-item">
<div class="agent-summary-label">AGENTS COMPLETED</div>
<div class="agent-summary-value">{completed_count} / {total_count}</div>
</div>
{failed_info_html}
</div>
</div>
"""

    clean_dashboard_html = "\n".join(line.strip() for line in raw_dashboard_html.split("\n") if line.strip())

    if hasattr(st, "html"):
        st.html(clean_dashboard_html)
    else:
        st.markdown(clean_dashboard_html, unsafe_allow_html=True)
