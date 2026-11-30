"""
Google Calendar OAuth 2.0 Integration & Availability Analysis Service for Tevelo.
Provides secure token management, FreeBusy/Events analysis, continuous free-window detection,
and smart trip recommendation algorithms based on real calendar commitments.
"""
import os
import json
import urllib.parse
from datetime import datetime, date, time as dtime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import requests

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI

# Read-only calendar scope (minimum permission required)
CALENDAR_READONLY_SCOPE = "https://www.googleapis.com/auth/calendar.readonly"

# Token storage directory
STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saved_trips")


def _get_token_path(user_id: str) -> str:
    user_dir = os.path.join(STORAGE_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)
    return os.path.join(user_dir, "google_calendar_token.json")


def get_oauth_authorization_url(state: str = "smart_scheduler") -> Tuple[str, Optional[str]]:
    """
    Generates the Google OAuth 2.0 authorization URL.
    Returns (auth_url, error_message).
    """
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return "", (
            "Google Calendar API credentials are not configured. "
            "Please add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to your .env file."
        )

    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": CALENDAR_READONLY_SCOPE,
        "access_type": "offline",
        "prompt": "consent",  # Ensures refresh_token is returned
        "state": state,
    }

    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
    return url, None


def exchange_code_for_tokens(code: str, user_id: str = "traveler_001") -> Tuple[bool, str]:
    """
    Exchanges an authorization code for access and refresh tokens.
    Saves the tokens securely in user storage.
    """
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return False, "Google OAuth credentials not configured."

    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
    }

    try:
        response = requests.post(token_url, data=data, timeout=15)
        if response.status_code != 200:
            err_data = response.json() if response.headers.get("content-type") == "application/json" else {}
            err_desc = err_data.get("error_description", response.text)
            return False, f"Token exchange failed: {err_desc}"

        token_data = response.json()
        token_path = _get_token_path(user_id)

        # Merge with existing refresh token if Google didn't return a new one on re-auth
        if os.path.exists(token_path) and "refresh_token" not in token_data:
            try:
                with open(token_path, "r", encoding="utf-8") as f:
                    old_tokens = json.load(f)
                    if "refresh_token" in old_tokens:
                        token_data["refresh_token"] = old_tokens["refresh_token"]
            except Exception:
                pass

        token_data["created_at"] = datetime.utcnow().isoformat()
        with open(token_path, "w", encoding="utf-8") as f:
            json.dump(token_data, f, indent=2)

        return True, "Successfully connected Google Calendar."
    except Exception as e:
        return False, f"Network or authentication error: {str(e)}"


def get_calendar_credentials(user_id: str = "traveler_001") -> Optional[Credentials]:
    """
    Retrieves stored Google Calendar credentials for the user, refreshing if expired.
    Returns valid Credentials or None.
    """
    token_path = _get_token_path(user_id)
    if not os.path.exists(token_path):
        return None

    try:
        with open(token_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")

        if not access_token:
            return None

        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_SECRET,
            scopes=[CALENDAR_READONLY_SCOPE],
        )

        # Refresh token if expired or close to expiry
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                data["access_token"] = creds.token
                data["updated_at"] = datetime.utcnow().isoformat()
                with open(token_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            except Exception as ref_err:
                print(f"[Calendar Auth]: Token refresh failed: {ref_err}")
                return None

        return creds
    except Exception as e:
        print(f"[Calendar Auth]: Error loading credentials: {e}")
        return None


def disconnect_calendar(user_id: str = "traveler_001") -> bool:
    """Removes stored tokens and disconnects Google Calendar."""
    token_path = _get_token_path(user_id)
    if os.path.exists(token_path):
        try:
            os.remove(token_path)
            return True
        except Exception as e:
            print(f"[Calendar Auth]: Error removing token file: {e}")
            return False
    return True


def get_calendar_status(user_id: str = "traveler_001") -> Dict[str, Any]:
    """
    Checks if Google Calendar is connected, valid, and retrieves primary calendar timezone/email.
    """
    creds = get_calendar_credentials(user_id)
    if not creds:
        return {
            "connected": False,
            "configured": bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET),
            "email": "",
            "timezone": "UTC",
        }

    try:
        service = build("calendar", "v3", credentials=creds, cache_discovery=False)
        cal = service.calendars().get(calendarId="primary").execute()
        return {
            "connected": True,
            "configured": True,
            "email": cal.get("id", "Connected Account"),
            "timezone": cal.get("timeZone", "UTC"),
        }
    except Exception as e:
        print(f"[Calendar Status]: Error verifying calendar: {e}")
        return {
            "connected": False,
            "configured": bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET),
            "email": "",
            "timezone": "UTC",
            "error": str(e),
        }


def generate_trip_recommendations(
    free_blocks: List[List[date]],
    preferred_duration: Optional[int] = None,
    today: Optional[date] = None,
) -> List[Dict[str, Any]]:
    """
    Generates and scores travel window recommendations from continuous free-day blocks.
    If preferred_duration is provided and > 0, strictly generates windows of that exact duration.
    """
    if today is None:
        today = date.today()

    if preferred_duration and preferred_duration > 0:
        # Strictly generate only windows of the exact preferred trip length
        durations_to_generate = [preferred_duration]
    else:
        # Flexible mode: short getaways to week-long trips
        durations_to_generate = [3, 4, 2, 5, 6, 7]

    recommendations: List[Dict[str, Any]] = []
    seen_windows = set()
    min_required_len = min(durations_to_generate)

    for block in free_blocks:
        block_len = len(block)
        if block_len < min_required_len:
            continue

        for dur in durations_to_generate:
            if block_len >= dur:
                for offset in range(block_len - dur + 1):
                    win_start = block[offset]
                    win_end = block[offset + dur - 1]
                    win_key = (win_start, win_end, dur)
                    if win_key in seen_windows:
                        continue
                    seen_windows.add(win_key)

                    # Analyze weekday/weekend composition
                    weekdays_spanned = [(win_start + timedelta(days=k)).weekday() for k in range(dur)]
                    weekend_count = sum(1 for w in weekdays_spanned if w in (5, 6))
                    weekday_count = dur - weekend_count
                    is_long_weekend = (weekend_count >= 2 and weekday_count >= 1)
                    is_pure_weekend = (dur == 2 and weekend_count == 2)

                    # Score recommendation
                    score = 100
                    if preferred_duration and dur == preferred_duration:
                        score += 50
                    score += (weekend_count * 20)
                    if is_long_weekend:
                        score += 30
                    days_from_now = (win_start - today).days
                    score -= min(30, max(0, days_from_now))

                    start_fmt = win_start.strftime("%d %b")
                    end_fmt = win_end.strftime("%d %b")
                    s_weekday = win_start.strftime("%a")
                    e_weekday = win_end.strftime("%a")

                    if is_pure_weekend:
                        explanation = (
                            f"Zero calendar conflicts. Perfect 2-day weekend getaway ({s_weekday}–{e_weekday}) "
                            f"requiring 0 days off work."
                        )
                        tag = "🎉 Weekend Getaway"
                        tag_color = "#10b981"
                    elif is_long_weekend:
                        explanation = (
                            f"Continuous {dur}-day open window ({s_weekday} to {e_weekday}). Combines your free weekend "
                            f"with {weekday_count} free weekday{'s' if weekday_count > 1 else ''} for minimal vacation impact."
                        )
                        tag = "⭐ Long Weekend"
                        tag_color = "#2563eb"
                    elif dur >= 5:
                        explanation = (
                            f"Continuous {dur}-day vacation window ({s_weekday} to {e_weekday}) with zero calendar commitments. "
                            f"Great for an extended holiday."
                        )
                        tag = "✈️ Extended Vacation"
                        tag_color = "#0ea5e9"
                    elif weekend_count > 0:
                        explanation = (
                            f"Continuous {dur}-day free block from {s_weekday} to {e_weekday}. "
                            f"Spans both weekdays and weekend with zero calendar commitments."
                        )
                        tag = "🗓️ Flexible Trip"
                        tag_color = "#8b5cf6"
                    elif dur == 1:
                        explanation = f"1-day completely open schedule ({s_weekday}). Perfect for a day tour or excursion."
                        tag = "⚡ Day Trip"
                        tag_color = "#f59e0b"
                    else:
                        explanation = (
                            f"Continuous {dur}-day midweek window ({s_weekday} to {e_weekday}) with completely open schedule. "
                            f"Ideal for off-peak flights and stays."
                        )
                        tag = "🌿 Off-Peak Window"
                        tag_color = "#059669"

                    recommendations.append({
                        "start_date": win_start.strftime("%Y-%m-%d"),
                        "end_date": win_end.strftime("%Y-%m-%d"),
                        "start_display": f"{start_fmt} ({s_weekday})",
                        "end_display": f"{end_fmt} ({e_weekday})",
                        "duration_days": dur,
                        "weekend_days": weekend_count,
                        "leave_days_needed": weekday_count,
                        "explanation": explanation,
                        "tag": tag,
                        "tag_color": tag_color,
                        "score": score,
                    })

    # Rank recommendations (highest score first)
    recommendations.sort(key=lambda r: r["score"], reverse=True)
    return recommendations


def analyze_calendar_availability(
    user_id: str = "traveler_001",
    search_start: Optional[date] = None,
    search_end: Optional[date] = None,
    preferred_duration: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Analyzes actual Google Calendar availability within the selected date range.
    Detects busy periods, identifies continuous free-day windows (2 to 5 days),
    and generates ranked trip recommendations.
    """
    today = date.today()

    if search_start is None:
        search_start = today + timedelta(days=1)
    if search_end is None:
        search_end = search_start + timedelta(days=30)

    # Disallow dates in the past
    if search_start < today:
        search_start = today

    if search_end <= search_start:
        return {
            "success": False,
            "error": "End date must be after the start date.",
            "recommendations": [],
            "busy_days_count": 0,
            "free_days_count": 0,
        }

    creds = get_calendar_credentials(user_id)
    if not creds:
        return {
            "success": False,
            "error": "Google Calendar is not connected. Please connect your account first.",
            "recommendations": [],
            "busy_days_count": 0,
            "free_days_count": 0,
        }

    try:
        service = build("calendar", "v3", credentials=creds, cache_discovery=False)

        # 1. Primary Calendar Timezone
        try:
            cal_info = service.calendars().get(calendarId="primary").execute()
            user_tz = cal_info.get("timeZone", "UTC")
        except Exception:
            user_tz = "UTC"

        time_min = datetime.combine(search_start, dtime.min).isoformat() + "Z"
        time_max = datetime.combine(search_end, dtime.max).isoformat() + "Z"

        # 2. Query FreeBusy API
        fb_query = {
            "timeMin": time_min,
            "timeMax": time_max,
            "timeZone": user_tz,
            "items": [{"id": "primary"}],
        }
        fb_result = service.freebusy().query(body=fb_query).execute()
        busy_intervals = fb_result.get("calendars", {}).get("primary", {}).get("busy", [])

        # 3. Query Events API for event transparency and all-day commitments
        events_result = service.events().list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
        ).execute()
        items = events_result.get("items", [])

        # Map each calendar day in [search_start, search_end] to busy status
        day_count = (search_end - search_start).days + 1
        day_calendar: Dict[date, Dict[str, Any]] = {}

        for i in range(day_count):
            curr_d = search_start + timedelta(days=i)
            day_calendar[curr_d] = {
                "date": curr_d,
                "is_busy": False,
                "is_weekend": curr_d.weekday() in (5, 6),  # Saturday or Sunday
                "weekday_name": curr_d.strftime("%A"),
                "reasons": [],
            }

        # Tag busy days from freebusy intervals
        for interval in busy_intervals:
            start_str = interval.get("start", "")
            end_str = interval.get("end", "")
            try:
                # Parse ISO timestamp
                int_start = datetime.fromisoformat(start_str.replace("Z", "+00:00")).date()
                int_end = datetime.fromisoformat(end_str.replace("Z", "+00:00")).date()
                cur = int_start
                while cur <= int_end:
                    if cur in day_calendar:
                        day_calendar[cur]["is_busy"] = True
                        day_calendar[cur]["reasons"].append("Scheduled Meeting / Commitment")
                    cur += timedelta(days=1)
            except Exception as parse_err:
                print(f"[Calendar Parser]: Error parsing interval: {parse_err}")

        # Tag busy days from events list (respecting transparency)
        for ev in items:
            status = ev.get("status", "")
            if status == "cancelled":
                continue

            transparency = ev.get("transparency", "opaque")
            if transparency == "transparent":
                # User marked this event as "Available / Free" -> do not block travel
                continue

            summary = ev.get("summary", "Busy")
            start_obj = ev.get("start", {})
            end_obj = ev.get("end", {})

            # All-day event (specified by 'date')
            if "date" in start_obj:
                try:
                    s_date = datetime.strptime(start_obj["date"], "%Y-%m-%d").date()
                    e_date = datetime.strptime(end_obj.get("date", start_obj["date"]), "%Y-%m-%d").date()
                    cur = s_date
                    # Note: all-day end dates are exclusive in Google Calendar
                    while cur < e_date or cur == s_date:
                        if cur in day_calendar:
                            day_calendar[cur]["is_busy"] = True
                            day_calendar[cur]["reasons"].append(f"All-day event: {summary}")
                        cur += timedelta(days=1)
                        if cur >= e_date:
                            break
                except Exception:
                    pass
            elif "dateTime" in start_obj:
                try:
                    s_date = datetime.fromisoformat(start_obj["dateTime"].replace("Z", "+00:00")).date()
                    e_date = datetime.fromisoformat(end_obj.get("dateTime", start_obj["dateTime"]).replace("Z", "+00:00")).date()
                    cur = s_date
                    while cur <= e_date:
                        if cur in day_calendar:
                            day_calendar[cur]["is_busy"] = True
                            day_calendar[cur]["reasons"].append(summary)
                        cur += timedelta(days=1)
                except Exception:
                    pass

        # 4. Identify Continuous Free-Day Blocks
        free_blocks: List[List[date]] = []
        current_block: List[date] = []

        for i in range(day_count):
            curr_d = search_start + timedelta(days=i)
            info = day_calendar[curr_d]
            if not info["is_busy"]:
                current_block.append(curr_d)
            else:
                if current_block:
                    free_blocks.append(current_block)
                    current_block = []
        if current_block:
            free_blocks.append(current_block)

        # 5. Generate Trip Recommendations
        longest_free_block = max((len(b) for b in free_blocks), default=0)
        recommendations = generate_trip_recommendations(
            free_blocks=free_blocks,
            preferred_duration=preferred_duration,
            today=today,
        )

        free_days_count = sum(1 for d in day_calendar.values() if not d["is_busy"])
        busy_days_count = len(day_calendar) - free_days_count

        serializable_free_blocks = [
            [d.strftime("%Y-%m-%d") for d in block]
            for block in free_blocks
        ]

        return {
            "success": True,
            "timezone": user_tz,
            "search_start": search_start.strftime("%Y-%m-%d"),
            "search_end": search_end.strftime("%Y-%m-%d"),
            "preferred_duration": preferred_duration,
            "total_days_inspected": len(day_calendar),
            "free_days_count": free_days_count,
            "busy_days_count": busy_days_count,
            "longest_free_block": longest_free_block,
            "free_blocks": serializable_free_blocks,
            "recommendations": recommendations[:6],  # Top 6 best recommendations
        }

    except Exception as e:
        print(f"[Calendar Analysis]: Error querying calendar: {e}")
        return {
            "success": False,
            "error": f"Failed to retrieve Google Calendar availability: {str(e)}",
            "recommendations": [],
            "busy_days_count": 0,
            "free_days_count": 0,
        }
