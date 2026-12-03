"""Your key design: how one event becomes DynamoDB item(s), and the keys each route queries.

The three access patterns (BRIEF.md) must each be answered by a Query or a GetItem,
never a Scan:
  P1  every access to building B on UTC day D, oldest first
  P2  the latest N accesses of user U, newest first
  P3  one event by its event_id

Write your design here first (it becomes "Data model" in your README):
  My design: ONE table "access", generic key pk (partition, S) + sk (sort, S).
Every valid event is written as THREE items, one per access pattern, each carrying
the six event fields.

  P1  pk = BLD#<building_code>#<UTC day>   e.g. BLD#A01#2026-12-01
      sk = T#<access_time UTC>#<event_id>  e.g. T#2026-12-01T08:15:23Z#A01-23-20261201081523-7f3a
      -> Query, ascending (oldest first)
  P2  pk = USER#<user_identity>            e.g. USER#mst3k
      sk = T#<access_time UTC>#<event_id>
      -> Query, ScanIndexForward=False, Limit=N (newest first)
  P3  pk = EVENT#<event_id>, sk = EVENT
      -> GetItem

UTC times sort correctly as text, so sk gives time order; event_id in sk keeps two
swipes in the same second apart. Keys use only the event's own fields, never the
file name or arrival time, so the same event always rewrites the same 3 items.
"""


FIELDS = ["event_id", "building_code", "building_door_id", "user_identity", "access_time", "result"]


def items_for(event):
    """Three items for one valid, normalised event (access_time already UTC)."""
    data = {f: event[f] for f in FIELDS}
    day = event["access_time"][:10]
    when = f"T#{event['access_time']}#{event['event_id']}"
    return [
        {"pk": f"BLD#{event['building_code']}#{day}", "sk": when, **data},   # P1
        {"pk": f"USER#{event['user_identity']}", "sk": when, **data},        # P2
        {"pk": f"EVENT#{event['event_id']}", "sk": "EVENT", **data},         # P3
    ]


def public(item):
    """The event as the API returns it: the six FIELDS only, without your key attributes."""
    return {f: item[f] for f in FIELDS if f in item}
