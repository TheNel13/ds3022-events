"""Data Project 4, given code (30 Nov): badge-reader files -> Lambda -> DynamoDB -> API."""
import json
import logging
import os
import re
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from chalice import BadRequestError, Chalice, NotFoundError

from chalicelib import model, validate

app = Chalice(app_name="access-events")
app.log.setLevel(logging.INFO)

BUCKET = os.environ.get("APP_BUCKET_NAME", "")
ACCESS_TABLE = os.environ.get("ACCESS_TABLE", "access")
FILELOG_TABLE = os.environ.get("FILELOG_TABLE", "file_log")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")


@app.on_s3_event(bucket=BUCKET, events=["s3:ObjectCreated:*"], suffix=".json")
def on_file(event):
    key = event.key  # already URL-decoded by Chalice
    body = s3.get_object(Bucket=event.bucket, Key=key)["Body"].read()  # infrastructure error -> raise -> retry
    try:
        document = json.loads(body)
    except (ValueError, UnicodeDecodeError) as e:
        log_file(key, "rejected", 0, [{"index": None, "reason": f"not JSON: {e}"[:120]}])
        app.log.warning(f"{key}: not JSON, rejected")
        return {"file": key, "status": "rejected"}

    valid, rejected = validate.split(document)
    with dynamodb.Table(ACCESS_TABLE).batch_writer(overwrite_by_pkeys=["PK", "SK"]) as bw:
        for e in valid:
            for item in model.items_for(e):
                bw.put_item(Item=item)
    status = "ok" if not rejected else ("partial" if valid else "rejected")
    log_file(key, status, len(valid), rejected)
    app.log.info(f"{key}: {len(valid)} stored, {len(rejected)} rejected")
    return {"file": key, "status": status, "valid": len(valid), "rejected": len(rejected)}


def log_file(key, status, valid, rejected):
    dynamodb.Table(FILELOG_TABLE).put_item(Item={
        "file_key": key,
        "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": status,
        "valid": valid,
        "rejected": len(rejected),
        "reasons": [r["reason"] for r in rejected][:10],
    })


def query_all(**kwargs):
    table, items = dynamodb.Table(ACCESS_TABLE), []
    while True:
        resp = table.query(**kwargs)
        items += resp["Items"]
        if "LastEvaluatedKey" not in resp or "Limit" in kwargs:
            return items
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]


def date_param():
    date = (app.current_request.query_params or {}).get("date")
    if not date or not DATE.match(date):
        raise BadRequestError("date=YYYY-MM-DD is required")
    return date


@app.route("/buildings/{code}/access", methods=["GET"])
def building_access(code):
    date = date_param()
    items = query_all(KeyConditionExpression=Key("PK").eq(model.building_pk(code, date)))
    events = [model.public(i) for i in items]
    return {"building_code": code, "date": date, "count": len(events), "events": events}


@app.route("/buildings/{code}/after-hours", methods=["GET"])
def building_after_hours(code):
    date = date_param()
    items = query_all(KeyConditionExpression=Key("PK").eq(model.building_pk(code, date)))
    events = [model.public(i) for i in items
              if i["result"] == "granted" and (int(i["access_time"][11:13]) >= 22 or int(i["access_time"][11:13]) < 6)]
    return {"building_code": code, "date": date, "count": len(events), "events": events}


@app.route("/users/{user}/access", methods=["GET"])
def user_access(user):
    try:
        limit = min(int((app.current_request.query_params or {}).get("limit", 10)), 100)
    except ValueError:
        raise BadRequestError("limit must be a number")
    items = query_all(KeyConditionExpression=Key("PK").eq(model.user_pk(user)), ScanIndexForward=False, Limit=limit)
    events = [model.public(i) for i in items]
    return {"user_identity": user, "count": len(events), "events": events}


@app.route("/events/{event_id}", methods=["GET"])
def get_event(event_id):
    item = dynamodb.Table(ACCESS_TABLE).get_item(Key={"PK": model.event_pk(event_id), "SK": "EVENT"}).get("Item")
    if not item:
        raise NotFoundError(f"event {event_id} not found")
    return model.public(item)


@app.route("/files", methods=["GET"])
def files():
    items = dynamodb.Table(FILELOG_TABLE).scan()["Items"]  # small table: a Scan is acceptable here
    out = [{k: (int(v) if k in ("valid", "rejected") else v) for k, v in i.items()} for i in items]
    return sorted(out, key=lambda x: x["processed_at"], reverse=True)
