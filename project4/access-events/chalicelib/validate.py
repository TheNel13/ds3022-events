"""Data-quality rules R1 to R6 for one access event (given code, 30 Nov)."""
import re
from datetime import datetime, timedelta, timezone

FIELDS = ["event_id", "building_code", "building_door_id", "user_identity", "access_time", "result"]
BUILDINGS = {"A01", "B02", "C03", "D04", "E05", "F06", "G07", "H08", "I09", "J10"}
USER_ID = re.compile(r"^[a-z]{2,3}[0-9][a-z]{1,3}$")
MAX_FUTURE = timedelta(minutes=5)


def to_utc(text):
    """ISO 8601 with a time zone -> 'YYYY-MM-DDTHH:MM:SSZ' in UTC. Raises ValueError otherwise."""
    dt = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("no time zone")
    return dt.astimezone(timezone.utc)


def check(event, now=None):
    """Return (normalised event, None) if valid, or (None, reason)."""
    now = now or datetime.now(timezone.utc)
    if not isinstance(event, dict):
        return None, "R1 not an object"
    for f in FIELDS:                                                        # R1
        if event.get(f) in (None, ""):
            return None, f"R1 missing {f}"
    if event["building_code"] not in BUILDINGS:                             # R2
        return None, "R2 unknown building"
    door = str(event["building_door_id"])
    if not door.isdigit() or not 10 <= int(door) <= 69:                     # R3
        return None, "R3 door not 10-69"
    if not isinstance(event["user_identity"], str) or not USER_ID.match(event["user_identity"]):  # R4
        return None, "R4 bad user_identity"
    try:                                                                    # R5
        t = to_utc(event["access_time"])
    except (ValueError, TypeError):
        return None, "R5 access_time not ISO 8601 with time zone"
    if t > now + MAX_FUTURE:
        return None, "R5 access_time in the future"
    if event["result"] not in ("granted", "denied"):                        # R6
        return None, "R6 result not granted/denied"
    clean = {f: str(event[f]) for f in FIELDS}
    clean["access_time"] = t.strftime("%Y-%m-%dT%H:%M:%SZ")
    return clean, None


def split(document, now=None):
    """{"reader", "uploaded_at", "events": [...]} -> (valid, rejected [{index, reason}])."""
    if not isinstance(document, dict) or not isinstance(document.get("events"), list):
        return [], [{"index": None, "reason": "no 'events' list"}]
    valid, rejected = [], []
    for i, e in enumerate(document["events"]):
        clean, reason = check(e, now)
        if reason:
            rejected.append({"index": i, "reason": reason})
        else:
            valid.append(clean)
    return valid, rejected
