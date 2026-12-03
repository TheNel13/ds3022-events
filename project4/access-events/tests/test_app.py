"""Data Project 4 tests (given code, 30 Nov): 14 tests. Run from access-events:  pytest -q
Your part: make one fail on purpose (README "Tests"), then put it back."""
import json
from datetime import datetime, timedelta, timezone

import boto3
import pytest
from chalice.test import Client

from chalicelib import validate
from tests.conftest import APP_DIR, BUCKET


def ev(i, **change):
    e = {"event_id": f"J10-11-test-{i}", "building_code": "J10", "building_door_id": "11",
         "user_identity": "mst3k", "access_time": f"2026-11-09T09:00:{i:02d}Z", "result": "granted"}
    e.update(change)
    return e


def drop(client, key, body):
    boto3.client("s3").put_object(Bucket=BUCKET, Key=key, Body=body)
    return client.lambda_.invoke("on_file", client.events.generate_s3_event(bucket=BUCKET, key=key)).payload


def doc(events):
    return json.dumps({"reader": "J10-11", "uploaded_at": "2026-11-09T09:01:00Z", "events": events})


def get(client, path):
    r = client.http.get(path)
    return r.status_code, json.loads(r.body) if r.body else None


def test_good_file_then_building_route(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        assert drop(c, "uploads/a.json", doc([ev(i) for i in range(5)]))["status"] == "ok"
        status, body = get(c, "/buildings/J10/access?date=2026-11-09")
    assert status == 200 and body["count"] == 5
    assert [e["access_time"] for e in body["events"]] == sorted(e["access_time"] for e in body["events"])


def test_same_file_twice_and_duplicate_inside_file(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        body = doc([ev(1), ev(2), ev(2)])
        drop(c, "uploads/a.json", body)
        drop(c, "uploads/a.json", body)
        drop(c, "uploads/retry.json", doc([ev(1)]))
        _, b = get(c, "/buildings/J10/access?date=2026-11-09")
        _, files = get(c, "/files")
    assert b["count"] == 2
    assert len(files) == 2


def test_user_route_newest_first(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        drop(c, "uploads/a.json", doc([ev(i) for i in range(5)]))
        _, b = get(c, "/users/mst3k/access?limit=2")
    assert [e["event_id"] for e in b["events"]] == ["J10-11-test-4", "J10-11-test-3"]


def test_event_route_and_404(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        drop(c, "uploads/a.json", doc([ev(1, access_time="2026-11-09T00:30:00+01:00")]))
        s1, e = get(c, "/events/J10-11-test-1")
        s2, _ = get(c, "/events/nope")
    assert s1 == 200 and e["access_time"] == "2026-11-08T23:30:00Z"
    assert s2 == 404


def test_after_hours(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        drop(c, "uploads/a.json", doc([ev(1, access_time="2026-11-09T23:10:00Z"),
                                       ev(2, access_time="2026-11-09T02:00:00Z", result="denied"),
                                       ev(3)]))
        _, b = get(c, "/buildings/J10/after-hours?date=2026-11-09")
    assert [e["event_id"] for e in b["events"]] == ["J10-11-test-1"]


def test_broken_json_is_rejected_not_raised(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        assert drop(c, "uploads/b.json", '{"events": [')["status"] == "rejected"


def test_missing_date_is_400(aws):
    with Client(aws.app, stage_name="dev", project_dir=str(APP_DIR)) as c:
        status, _ = get(c, "/buildings/J10/access")
    assert status == 400


NOW = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("change, rule", [
    ({"user_identity": None}, "R1"),
    ({"building_code": "Z99"}, "R2"),
    ({"building_door_id": "7"}, "R3"),
    ({"user_identity": "Student 42"}, "R4"),
    ({"access_time": (NOW + timedelta(hours=1)).isoformat()}, "R5"),
    ({"access_time": "2026-11-09 09:00:00"}, "R5"),
    ({"result": "maybe"}, "R6"),
])
def test_rules(change, rule):
    _, reason = validate.check(ev(1, **change), now=NOW)
    assert reason.startswith(rule)
