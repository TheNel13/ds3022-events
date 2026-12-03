# Project 4 code pack (Mon 30 Nov)

All the Project 4 work is now done in class. This pack gives you the code, so your time goes to the chaos round, the evidence and your README.

## What is in it

| File | What it is |
|---|---|
| `template.yaml` | One table, three items per event (the key design from the walkthrough) |
| `access-events/chalicelib/model.py` | `items_for()` and the key helpers for P1, P2, P3 |
| `access-events/chalicelib/validate.py` | Rules R1 to R6, times converted to UTC |
| `access-events/app.py` | `on_file()` and the five routes |
| `access-events/tests/test_app.py` | 14 tests (one per rule, idempotency, every route) |
| `access-events/.chalice/policy-dev.json` | Least-privilege policy for the optional AWS path |
| `kit/check_project.py` | Same check, without the "Between sessions" entry |
| `CHECKPOINTS.md` | The new plan: everything in class, submit at the end of Thu 03 Dec |
| `RUBRIC.md` | The new rubric: pipeline 20, chaos round 20, tests and evidence 10, README 45, hygiene 5 |
| `BRIEF.md` | The brief, updated for the new plan |

## How to use it (10 minutes)

1. **Keep your key design, then commit.** Copy the docstring at the top of `access-events/chalicelib/model.py` (your key design from Session 1) into your README, under **Data model**: the pack replaces that file. Then, in `ds3022-events`:
   `git add .` then `git commit -m "DP4: before the code pack"`
2. **Do not double-click the zip.** Still in `ds3022-events`, unzip it over your folder (it unzips to `project4/` and replaces only the files listed above; your README, PROGRESS.md and docs/ stay):
   - macOS / Linux: `unzip -o ~/Downloads/DP4_code_pack_30Nov.zip`
   - Windows PowerShell: `Expand-Archive -Force $HOME\Downloads\DP4_code_pack_30Nov.zip .`
3. `cd project4`, then `python kit/stack.py recreate`
4. Lambda terminal: Ctrl+C, then `python kit/local_lambda.py` again. The API terminal reloads by itself.
5. `python kit/doors.py normal`, then `python kit/check_project.py`: every live check `OK`.
6. API terminal stopped or not: `cd access-events` then `pytest -q`: `14 passed`.
7. Commit: `git add .` then `git commit -m "DP4: code pack"` then `git push`.

Your own key design from Session 1 still counts: compare it with the given one in design decision 1 of your README. Forgot to copy it? It is in your previous commit: `git show HEAD~1:project4/access-events/chalicelib/model.py` (after committing the pack), or on GitHub.
