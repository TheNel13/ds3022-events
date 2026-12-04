# Door-Access Events

**Author:** Nelson Lattimer
**DS 3022 Data Project 4, Fall 2026**

## How to run

Tested on Windows 11 (PowerShell) with Python 3.14. macOS / Linux commands are given where they differ.

### 1. Clone and create the virtual environment (once)

```bash
git clone https://github.com/TheNel13/ds3022-events.git
cd ds3022-events
python -m venv .venv
# Windows:        .\.venv\Scripts\Activate.ps1
# macOS / Linux:  source .venv/bin/activate
python -m pip install boto3 "moto[server]" chalice pytest pyyaml python-dotenv
```

If Windows says *Activate.ps1 cannot be loaded*: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.

> On some Windows machines an Application Control policy blocks the small `.exe` launchers that pip creates (`moto_server.exe`, `chalice.exe`, `pytest.exe`). Run them through Python instead, as shown below; the result is the same. On macOS / Linux the short commands (`moto_server -p 9324`, `chalice local --stage local --port 8000`, `pytest -q`) also work.

### 2. Four terminals (activate `.venv` in each one, starting from `ds3022-events`)

| Terminal | Folder | Command | Leave running? |
|---|---|---|---|
| **Emulator** | `ds3022-events` | `python -m moto.server -p 9324` | Yes |
| **Work** | `ds3022-events/project4` | `python kit/stack.py create` (expect `CREATE_COMPLETE`) | It is where you type |
| **Lambda** | `ds3022-events/project4` | `python kit/local_lambda.py` (start it **after** the stack) | Yes |
| **API** | `ds3022-events/project4/access-events` | `python -c "from chalice.cli import main; main()" local --stage local --port 8000 --no-autoreload` | Yes |

On Windows, write the kit paths with a backslash if you prefer (`python kit\stack.py create`); both work in PowerShell. `--no-autoreload` is needed when Chalice is started through `python -c`; after editing a file in `access-events`, stop the API terminal (Ctrl+C) and start it again.

### 3. Upload reader files, check, test (Work terminal, in `project4`)

```bash
python kit/doors.py normal          # 5 reader files; the Lambda terminal prints one REPORT ... 'status': 'ok' per file
python kit/check_project.py         # every live check OK
cd access-events
python -m pytest -q                 # 14 passed
```

Open http://127.0.0.1:8000/files in a browser to see one row per processed file.

**If the emulator restarts** it forgets everything: run `python kit/stack.py create` again, restart the Lambda terminal, and upload files again with `doors.py`.

## Architecture

```
 kit/doors.py (badge readers)
        │  PUT uploads/<reader>/<time>-<id>.json
        ▼
 S3 bucket  ds3022-access-events
        │  s3:ObjectCreated, suffix .json   (a .txt object does not trigger anything)
        ▼
 on_file()  (Chalice Lambda, app.py; run locally by kit/local_lambda.py)
        │  1. read the object, json.loads   ── not JSON ──► file_log: status "rejected", return (no retry)
        │  2. validate.split(): rules R1–R6, access_time → UTC
        │  3. model.items_for(): 3 items per valid event ──► DynamoDB table  access   (PK, SK)
        │  4. log_file(): one row per file             ──► DynamoDB table  file_log (file_key)
        │
        │  infrastructure error (e.g. ResourceNotFoundException) → the function RAISES
        ▼
 retries: attempt 1, 2, 3 (about 10 s apart) ── still failing ──► GAVE UP → dead-letter queue  access-file-dlq
                                                                              │
                                                     kit/redrive.py --go  ◄───┘  (sends the S3 events back to on_file)

 chalice local :8000  ──►  /buildings/{code}/access   /buildings/{code}/after-hours
                           /users/{user}/access        /events/{event_id}        /files
```


## Data model

| Pattern | Table | Partition key | Sort key | Operation |
|---|---|---|---|---|
| P1 building + day | `access` | `BLDG#<building_code>#<UTC day>` e.g. `BLDG#G07#2026-12-03` | `<access_time UTC>#<event_id>` e.g. `2026-12-03T18:23:17Z#G07-27-20261203182317-02f9` | Query, ascending (oldest first) |
| P2 user, newest first | `access` | `USER#<user_identity>` e.g. `USER#ir8lq` | `<access_time UTC>#<event_id>` (same as P1) | Query, `ScanIndexForward=False`, `Limit=N` |
| P3 one event | `access` | `EVENT#<event_id>` e.g. `EVENT#G07-27-20261203182317-02f9` | `EVENT` | GetItem |

Example: the event `G07-27-20261203182317-02f9` (user `ir8lq`, door 27, `2026-12-03T18:23:17Z`, granted) is stored as these three items:

```json
{"PK": "BLDG#G07#2026-12-03", "SK": "2026-12-03T18:23:17Z#G07-27-20261203182317-02f9", "event_id": "G07-27-20261203182317-02f9", "building_code": "G07", "building_door_id": "27", "user_identity": "ir8lq", "access_time": "2026-12-03T18:23:17Z", "result": "granted"}
{"PK": "USER#ir8lq",          "SK": "2026-12-03T18:23:17Z#G07-27-20261203182317-02f9", "...": "same six fields"}
{"PK": "EVENT#G07-27-20261203182317-02f9", "SK": "EVENT", "...": "same six fields"}
```

**My Session 1 design** (commit `DP4: my key design`, before the code pack) had the same structure: attributes `pk` / `sk`, P1 partition `BLD#<code>#<day>`, and sort key `T#<access_time>#<event_id>`. The code pack's design (above) is what runs now; the comparison is in design decision 1.

## Design decisions

1. Keys. My design uses separate partition keys for the building and day, user, and event ID, allowing P1 and P2 to use a single Query and P3 to use GetItem without a Scan. Each event requires three writes, but this is worth it because it makes reading data more efficient, while the sort key keeps events in chronological order. The original key design required scans for building and user searches and could overwrite events that occurred in the same second.

2. Hot partitions. At 08:30 on a Monday, the busiest building's partition would receive the most writes because every swipe in that building goes into the same daily partition. If the university had 100 times more readers, I would use a hash of the event ID to distribute writes across 10 partitions and merge the query results in time order.

3. Idempotency. Two events are considered the same if they have the same event ID and fields, meaning they generate the same three keys. Re-uploading a file overwrites the existing event items and file log, while a reader retry overwrites the event items but creates a new file log entry because the filename is different. Events repeated within the same file are removed before the batch write to prevent duplicate key errors.

4. Data errors vs infrastructure errors. Invalid data is recorded in the file log with a rejection reason, and the function returns normally because retrying would produce the same result, as demonstrated in C3. Infrastructure errors are allowed to raise exceptions because the problem could be resolved before retrying. In C4, the incorrect table name caused three failed attempts before the files were sent to the DLQ, where they were recovered after correcting the table name.

5. Time. I store timestamps in UTC to maintain consistent dates and chronological ordering across readers in different time zones. An event occurring at 2026-11-16T00:30:00+01:00 would be stored as 2026-11-15T23:30:00Z and belong to November 15. Late events are stored under the correct day because the partition key uses the event's access time rather than the file's arrival time.

6. Cost and limits. At one million events per day with 50 events per file, there would be approximately 600,000 Lambda invocations per month, costing $0 within the free tier or around $0.18 without it (AWS Lambda Pricing). My design would generate approximately 90.6 million DynamoDB writes per month, including file log entries, costing around $57 on demand (DynamoDB Pricing). I would consider moving away from Lambda if traffic became consistently high enough to make a long-running consumer cheaper, processing exceeded the 15-minute limit, or strict ordering across files was required.
Sources: [AWS Lambda pricing](https://aws.amazon.com/lambda/pricing/) ($0.20 per million requests, $0.0000166667 per GB-second, free tier 1M requests + 400,000 GB-s/month); [Amazon DynamoDB on-demand pricing](https://aws.amazon.com/dynamodb/pricing/on-demand/) ($0.625 per million write request units, US East). Checked 4 Dec 2026.

## Chaos round

| Card | Prediction | What I did | Numbers before → after | Explanation |
|---|---|---|---|---|
| C1 Same file twice | Building count unchanged; `/files` keeps one row for the file (newer `processed_at`); two REPORT lines | `doors.py normal --files 1` → `uploads/G07-40/20261203T192412-d713.json` (G07, 2026-12-03, 8 events); then `doors.py again` with the same key | G07 on 2026-12-03: **17 → 17**; `/files` rows **11 → 11**; Lambda terminal: 2 REPORTs (20:24:12 and 20:25:18 local), both `ok, valid 8` | The keys come only from the event (in `model.py`, `items_for` builds every key from the event: `sk = f"{event['access_time']}#{event['event_id']}"` and the partition keys `BLDG#<code>#<day>`, `USER#<user>`, `EVENT#<id>`), so the second run writes the same keys and DynamoDB overwrites the items. `file_log` is keyed by `file_key`, so the same file name replaces its row. |
| C4 Broken config, DLQ, redrive | Every write fails with ResourceNotFoundException; the function raises, each file is tried 3 times then sent to the DLQ; no new `/files` rows; after the fix and redrive both files are `ok` | In `.chalice/config.json` (stage `local`) set `ACCESS_TABLE` to `acess`, restarted `local_lambda.py`, `doors.py normal --files 2` (`uploads/F06-31/20261203T192744-3332.json`, `uploads/A01-24/20261203T192744-428f.json`); `redrive.py`; fixed the name, restarted, `redrive.py --go` | ERROR lines for attempts 1, 2, 3 per file (`ResourceNotFoundException ... BatchWriteItem`), then `GAVE UP` for both; `redrive.py` listed **2 files in the DLQ**; `/files` **11 → 11** during the failure, **11 → 13** after `--go` (two REPORT ... `ok`, valid 9 and 6); DLQ empty afterwards | A missing table is an infrastructure error, not bad data: the write raises, so the event is retried and finally kept in the dead-letter queue instead of lost. Once the configuration is fixed the same events succeed. Without the DLQ, both files would have been dropped after the third attempt. |
| C2 A reader retries | `/files` gains one row (new file name); building count unchanged | `doors.py retry uploads/G07-40/20261203T192412-d713.json` → new file `uploads/G07-40/20261204T010816-2ff0.json` (same 8 events) | G07 on 2026-12-03: **17 → 17**; `/files` rows **13 → 14** (new row `ok`, valid 8) | The file name is new, so `file_log` gets a new row; the events are not new, so they produce the same `PK`/`SK` and overwrite. |
| C3 Bad rows, not JSON | `bad` → `partial`, 10 valid, 6 rejected; `broken` → `rejected`, attempt 1 only | `doors.py bad` → `uploads/F06-53/20261204T010852-8e8f.json`; `doors.py broken` → `uploads/G07-58/20261204T010858-88d9.json` | `bad`: **partial, valid 10, rejected 6**, reasons R1, R2, R3, R4, R5, R6 (one each); `broken`: **rejected, valid 0**, reason `not JSON: Unterminated string ...`, one attempt, no retry | Bad data is recorded and the function returns normally, so there is no retry: the file would be just as broken on attempt 2 and 3. The valid events of a partial file are kept. |

![Lambda terminal during card C4](docs/c4_lambda.png)

## API

Base URL: `http://127.0.0.1:8000`. Every event in a response has exactly the six fields. Responses are shortened with `...`.

**P1 — `GET /buildings/G07/access?date=2026-12-03`** (oldest first; HTTP 400 without a valid `date`)
```json
{"building_code": "G07", "date": "2026-12-03", "count": 17, "events": [
  {"event_id": "G07-27-20261203182317-02f9", "building_code": "G07", "building_door_id": "27", "user_identity": "ir8lq", "access_time": "2026-12-03T18:23:17Z", "result": "granted"},
  {"event_id": "G07-40-20261203182608-0293", "building_code": "G07", "building_door_id": "40", "user_identity": "zy9vez", "access_time": "2026-12-03T18:26:08Z", "result": "granted"},
  ...]}
```

**After hours — `GET /buildings/F06/after-hours?date=2026-12-04`** (only `granted`, 22:00–06:00 UTC)
```json
{"building_code": "F06", "date": "2026-12-04", "count": 10, "events": [
  {"event_id": "F06-53-20261204001210-fff3", "building_code": "F06", "building_door_id": "53", "user_identity": "aaq2ww", "access_time": "2026-12-04T00:12:10Z", "result": "granted"},
  ...]}
```

**P2 — `GET /users/ir8lq/access?limit=2`** (newest first; `limit` default 10, at most 100)
```json
{"user_identity": "ir8lq", "count": 2, "events": [
  {"event_id": "G07-40-20261203192048-bb1c", "building_code": "G07", "building_door_id": "40", "user_identity": "ir8lq", "access_time": "2026-12-03T19:20:48Z", "result": "granted"},
  {"event_id": "G07-40-20261203190011-9c19", "building_code": "G07", "building_door_id": "40", "user_identity": "ir8lq", "access_time": "2026-12-03T19:00:11Z", "result": "granted"}]}
```

**P3 — `GET /events/G07-27-20261203182317-02f9`**
```json
{"event_id": "G07-27-20261203182317-02f9", "building_code": "G07", "building_door_id": "27", "user_identity": "ir8lq", "access_time": "2026-12-03T18:23:17Z", "result": "granted"}
```
`GET /events/NOPE` → `HTTP/1.1 404 Not Found`, `{"Code": "NotFoundError", "Message": "event NOPE not found"}`

**Files — `GET /files`** (newest first)
```json
[{"file_key": "uploads/G07-58/20261204T010858-88d9.json", "processed_at": "2026-12-04T01:08:58+00:00", "status": "rejected", "valid": 0, "rejected": 1, "reasons": ["not JSON: Unterminated string starting at: line 42 column 22 (char 1156)"]},
 {"file_key": "uploads/F06-53/20261204T010852-8e8f.json", "processed_at": "2026-12-04T01:08:52+00:00", "status": "partial", "valid": 10, "rejected": 6, "reasons": ["R4 bad user_identity", "R2 unknown building", "R1 missing user_identity", "R6 result not granted/denied", "R5 access_time in the future", "R3 door not 10-69"]},
 {"file_key": "uploads/G07-40/20261204T010816-2ff0.json", "processed_at": "2026-12-04T01:08:16+00:00", "status": "ok", "valid": 8, "rejected": 0, "reasons": []},
 ...]
```

## Tests

Run from `project4/access-events`: `python -m pytest -q` (or `pytest -q`) → **14 passed**. All in `tests/test_app.py`:

- `test_rules` (7 cases): one bad event per rule (R1 missing field, R2 unknown building `Z99`, R3 door `"7"`, R4 user `"Student 42"`, R5 time one hour in the future, R5 time without a time zone, R6 result `"maybe"`); each must be rejected with a reason starting with the rule number.
- The other 7 tests cover idempotency (the same event written twice gives one item set), UTC conversion, and the API routes (shapes, order, `limit`, 400 and 404).

**A test made to fail on purpose.** I commented out the two R3 lines in `chalicelib/validate.py` (lines 30–31):

```python
#    if not door.isdigit() or not 10 <= int(door) <= 69:   # R3
#        return None, "R3 door not 10-69"
```

`python -m pytest -q` then gave **1 failed, 13 passed**: `FAILED tests/test_app.py::test_rules[change2-R3] - AttributeError: 'NoneType' object has no attribute 'startswith'`. The event with `building_door_id: "7"` was accepted as valid, so `check()` returned no reason (`None`) and `reason.startswith("R3")` failed. After restoring the two lines (`git checkout -- chalicelib/validate.py`): **14 passed** again.

![check_project.py output](docs/check_project.png)

## Reflection

Before November 19, I did not fully understand how event-driven systems could process data without needing a program to constantly run. Through Project 4, I learned how uploading a file can automatically trigger a Lambda function and how DynamoDB keys can be designed around specific access patterns to make queries more efficient. I also learned the importance of idempotency and how to handle different types of errors without losing data or creating duplicates. In Project 3, we used Kafka to continuously collect data, store it in Parquet files, and later process it through a Prefect flow for analysis. I would choose the Project 3 approach when dealing with a continuous stream of data that needs to be collected and analyzed over time. I would choose the serverless approach in Project 4 when data arrives periodically and needs to be processed as it comes in, without the cost of maintaining a constantly running consumer.

## Acknowledgements

- **AI assistance:** I used Claude a bit during this project: to set up my Windows environment/tell me exact windows commands as some required extra steps  (outlined in how to run), to explain the chaos cards, and to help sketch out and think about the factual parts of this README from my own terminal output. I checked everything by running it: the stack, every chaos card, the broken test and `kit/check_project.py` (all live checks OK, 14 tests passing). The design decisions and the reflection are written by me.
- **Given code:** the code pack of 30 Nov (`app.py`, `model.py`, `validate.py`, `tests/test_app.py`, `template.yaml`, `policy-dev.json`) and the kit tools in `kit/`.
- **Pricing sources:** AWS Lambda pricing and Amazon DynamoDB on-demand pricing pages (linked in design decision 6).