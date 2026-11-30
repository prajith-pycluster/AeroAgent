"""
Tevelo Persistent Trip Storage Module
-------------------------------------
Handles file-based JSON persistence for multi-agent travel plans, versioning,
activity progress tracking, and modification history with atomic writes and
multi-traveler isolation.
"""

import json
import os
import re
import shutil
import tempfile
import time
from datetime import datetime
from typing import Any, Dict, List, Optional


STORAGE_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_trips")


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _atomic_write_json(filepath: str, data: Any) -> None:
    """
    Atomically write JSON data to filepath using a temp file on the same volume
    and os.replace to prevent partial writes and file corruption.
    """
    parent_dir = os.path.dirname(filepath)
    _ensure_dir(parent_dir)

    temp_fd, temp_path = tempfile.mkstemp(dir=parent_dir, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, filepath)
    except Exception:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        raise


def _read_json(filepath: str, default: Any = None) -> Any:
    """Safely read JSON data, returning default if missing or corrupted."""
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[trip_storage] Warning: Failed to read {filepath}: {e}")
        return default


def get_traveler_dir(traveler_id: str) -> str:
    clean_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', str(traveler_id or "traveler_001"))
    path = os.path.join(STORAGE_ROOT, clean_id)
    _ensure_dir(path)
    return path


def get_trip_dir(traveler_id: str, trip_id: str) -> str:
    t_dir = get_traveler_dir(traveler_id)
    clean_trip_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', str(trip_id))
    path = os.path.join(t_dir, clean_trip_id)
    _ensure_dir(path)
    return path


def save_trip(traveler_id: str, trip_data: Dict[str, Any]) -> str:
    """
    Persist or update an approved trip in JSON format.
    Creates version_1.json snapshot if new.
    """
    traveler_id = str(traveler_id or "traveler_001")
    trip_id = trip_data.get("trip_id")
    if not trip_id:
        timestamp_slug = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        trip_id = f"trip_{timestamp_slug}"
        trip_data["trip_id"] = trip_id

    trip_dir = get_trip_dir(traveler_id, trip_id)
    versions_dir = os.path.join(trip_dir, "versions")
    _ensure_dir(versions_dir)

    now_iso = datetime.utcnow().isoformat() + "Z"
    if "created_at" not in trip_data:
        trip_data["created_at"] = now_iso
    trip_data["updated_at"] = now_iso
    trip_data["traveler_id"] = traveler_id
    if "current_version" not in trip_data:
        trip_data["current_version"] = 1

    trip_json_path = os.path.join(trip_dir, "trip.json")
    _atomic_write_json(trip_json_path, trip_data)

    # Save initial version snapshot if not present
    v1_path = os.path.join(versions_dir, "version_1.json")
    if not os.path.exists(v1_path):
        v1_data = {
            "version": 1,
            "saved_at": now_iso,
            "change_summary": "Initial approved itinerary",
            "trip": trip_data,
        }
        _atomic_write_json(v1_path, v1_data)

    # Initialize progress.json if missing
    progress_path = os.path.join(trip_dir, "progress.json")
    if not os.path.exists(progress_path):
        init_progress = {
            "trip_id": trip_id,
            "traveler_id": traveler_id,
            "completed_activities": {},
            "completed_count": 0,
            "total_count": trip_data.get("total_activities", 0),
            "completion_pct": 0,
            "last_updated": now_iso,
        }
        _atomic_write_json(progress_path, init_progress)

    # Initialize modifications.json if missing
    mods_path = os.path.join(trip_dir, "modifications.json")
    if not os.path.exists(mods_path):
        _atomic_write_json(mods_path, [])

    return trip_id


def get_trip(traveler_id: str, trip_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full trip JSON by traveler ID and trip ID."""
    trip_dir = get_trip_dir(traveler_id, trip_id)
    trip_json_path = os.path.join(trip_dir, "trip.json")
    return _read_json(trip_json_path, default=None)


def list_trips(traveler_id: str) -> List[Dict[str, Any]]:
    """
    List all saved trips for a traveler with real progress statistics,
    sorted by updated_at descending.
    """
    t_dir = get_traveler_dir(traveler_id)
    trips = []

    if not os.path.exists(t_dir):
        return trips

    for entry in os.listdir(t_dir):
        entry_path = os.path.join(t_dir, entry)
        if os.path.isdir(entry_path):
            trip_file = os.path.join(entry_path, "trip.json")
            trip_data = _read_json(trip_file)
            if trip_data and isinstance(trip_data, dict):
                # Attach live progress stats
                prog_file = os.path.join(entry_path, "progress.json")
                prog_data = _read_json(prog_file, default={})
                completed_count = prog_data.get("completed_count", 0)
                total_count = prog_data.get("total_count") or trip_data.get("total_activities", 0)
                pct = prog_data.get("completion_pct")
                if pct is None and total_count > 0:
                    pct = int((completed_count / total_count) * 100)
                elif pct is None:
                    pct = 0

                trip_data["completed_count"] = completed_count
                trip_data["total_activities"] = total_count
                trip_data["completion_pct"] = pct
                trips.append(trip_data)

    trips.sort(key=lambda t: t.get("updated_at", ""), reverse=True)
    return trips


def delete_trip(traveler_id: str, trip_id: str) -> bool:
    """Delete a saved trip directory and all its contents."""
    t_dir = get_traveler_dir(traveler_id)
    clean_trip_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', str(trip_id))
    trip_dir = os.path.join(t_dir, clean_trip_id)
    if os.path.exists(trip_dir):
        try:
            shutil.rmtree(trip_dir)
            return True
        except Exception as e:
            print(f"[trip_storage] Failed to delete {trip_dir}: {e}")
            return False
    return False


def get_trip_progress(traveler_id: str, trip_id: str) -> Dict[str, Any]:
    """Retrieve completion progress for a trip."""
    trip_dir = get_trip_dir(traveler_id, trip_id)
    prog_file = os.path.join(trip_dir, "progress.json")
    return _read_json(prog_file, default={
        "trip_id": trip_id,
        "traveler_id": traveler_id,
        "completed_activities": {},
        "completed_count": 0,
        "total_count": 0,
        "completion_pct": 0,
        "last_updated": datetime.utcnow().isoformat() + "Z",
    })


def save_trip_progress(traveler_id: str, trip_id: str, completed_activities: Dict[str, bool], total_count: int = 0) -> Dict[str, Any]:
    """
    Persist updated activity checkboxes to progress.json.
    Computes completed count and percentage atomically.
    """
    trip_dir = get_trip_dir(traveler_id, trip_id)
    prog_file = os.path.join(trip_dir, "progress.json")
    now_iso = datetime.utcnow().isoformat() + "Z"

    completed_count = sum(1 for v in completed_activities.values() if v)
    if total_count <= 0:
        # Try getting total from trip.json
        trip_data = get_trip(traveler_id, trip_id) or {}
        total_count = trip_data.get("total_activities", len(completed_activities))

    pct = int((completed_count / total_count * 100)) if total_count > 0 else 0

    prog_data = {
        "trip_id": trip_id,
        "traveler_id": traveler_id,
        "completed_activities": completed_activities,
        "completed_count": completed_count,
        "total_count": total_count,
        "completion_pct": pct,
        "last_updated": now_iso,
    }
    _atomic_write_json(prog_file, prog_data)
    return prog_data


def create_trip_version(traveler_id: str, trip_id: str, updated_trip_data: Dict[str, Any], change_summary: str = "") -> int:
    """
    Create a new immutable version snapshot (e.g. version_2.json),
    bumping the current_version in trip.json.
    """
    trip_dir = get_trip_dir(traveler_id, trip_id)
    versions_dir = os.path.join(trip_dir, "versions")
    _ensure_dir(versions_dir)

    current_trip = get_trip(traveler_id, trip_id) or {}
    prev_ver = current_trip.get("current_version", 1)
    new_ver = prev_ver + 1

    now_iso = datetime.utcnow().isoformat() + "Z"
    updated_trip_data["current_version"] = new_ver
    updated_trip_data["updated_at"] = now_iso
    updated_trip_data["traveler_id"] = traveler_id
    updated_trip_data["trip_id"] = trip_id

    # 1. Write immutable version snapshot
    version_file = os.path.join(versions_dir, f"version_{new_ver}.json")
    v_data = {
        "version": new_ver,
        "saved_at": now_iso,
        "change_summary": change_summary or f"Modification applied to version {prev_ver}",
        "trip": updated_trip_data,
    }
    _atomic_write_json(version_file, v_data)

    # 2. Update primary trip.json
    trip_file = os.path.join(trip_dir, "trip.json")
    _atomic_write_json(trip_file, updated_trip_data)

    return new_ver


def save_trip_version(traveler_id: str, trip_id: str, version_num: int, change_summary: str, updated_trip_data: Dict[str, Any]) -> int:
    """Save an explicit version snapshot."""
    return create_trip_version(traveler_id, trip_id, updated_trip_data, change_summary)


def list_trip_versions(traveler_id: str, trip_id: str) -> List[Dict[str, Any]]:
    """List all version snapshots for a trip, sorted descending."""
    trip_dir = get_trip_dir(traveler_id, trip_id)
    versions_dir = os.path.join(trip_dir, "versions")
    if not os.path.exists(versions_dir):
        return []
    versions = []
    for f in os.listdir(versions_dir):
        if f.endswith(".json") and f.startswith("version_"):
            v_data = _read_json(os.path.join(versions_dir, f))
            if v_data:
                versions.append(v_data)
    versions.sort(key=lambda x: x.get("version", 0), reverse=True)
    return versions


def record_modification(traveler_id: str, trip_id: str, mod_record: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Append an entry to modifications.json for audit history and HITL tracking.
    """
    trip_dir = get_trip_dir(traveler_id, trip_id)
    mods_file = os.path.join(trip_dir, "modifications.json")
    mods = _read_json(mods_file, default=[])

    if not isinstance(mods, list):
        mods = []

    if "modification_id" not in mod_record:
        mod_record["modification_id"] = f"mod_{int(time.time()*1000)}"
    if "timestamp" not in mod_record:
        mod_record["timestamp"] = datetime.utcnow().isoformat() + "Z"

    mods.append(mod_record)
    _atomic_write_json(mods_file, mods)
    return mods


def get_modifications(traveler_id: str, trip_id: str) -> List[Dict[str, Any]]:
    """Read modifications history for a trip."""
    trip_dir = get_trip_dir(traveler_id, trip_id)
    mods_file = os.path.join(trip_dir, "modifications.json")
    return _read_json(mods_file, default=[])


def reconcile_progress(traveler_id: str, trip_id: str, active_activity_ids: set) -> Dict[str, Any]:
    """
    Reconcile progress when an itinerary modification removes or alters activities.
    Preserves completion status for remaining activities, drops obsolete keys.
    """
    prog = get_trip_progress(traveler_id, trip_id)
    old_completed = prog.get("completed_activities", {})

    reconciled = {act_id: val for act_id, val in old_completed.items() if act_id in active_activity_ids}
    total_acts = len(active_activity_ids)
    return save_trip_progress(traveler_id, trip_id, reconciled, total_acts)
