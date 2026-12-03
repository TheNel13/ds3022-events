"""Key design (given code, 30 Nov): one table, three items per event. Using your own keys? Keep your model.py.

P1 building + day, time order  ->  PK = BLDG#<code>#<YYYY-MM-DD>   SK = <access_time>#<event_id>
P2 user, newest first          ->  PK = USER#<user>                SK = <access_time>#<event_id>
P3 one event by id             ->  PK = EVENT#<event_id>           SK = EVENT
"""
FIELDS = ["event_id", "building_code", "building_door_id", "user_identity", "access_time", "result"]


def building_pk(code, date):
    return f"BLDG#{code}#{date}"


def user_pk(user):
    return f"USER#{user}"


def event_pk(event_id):
    return f"EVENT#{event_id}"


def items_for(event):
    """The items to write for one valid, normalised event. Same event -> same keys (idempotent)."""
    sk = f"{event['access_time']}#{event['event_id']}"
    date = event["access_time"][:10]
    return [
        {"PK": building_pk(event["building_code"], date), "SK": sk, **event},
        {"PK": user_pk(event["user_identity"]), "SK": sk, **event},
        {"PK": event_pk(event["event_id"]), "SK": "EVENT", **event},
    ]


def public(item):
    """Strip the keys: return the event as the API contract describes it."""
    return {f: item[f] for f in FIELDS if f in item}
