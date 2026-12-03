# Project 4 checkpoints

**Updated Mon 30 Nov: all the work is done in class.** There is no work between sessions. From Session 2 the code is given (the code pack): your graded work is your chaos round, your evidence and your README. Submit at the end of Session 3 (Thu 03 Dec).

Tick them off in your own copy. Add an entry to **PROGRESS.md** (done / next / blocked) at the end of every session.

## Session 1 · Thu 26 Nov

### Checkpoint A: key design and stack
- [ ] The kit is unzipped into `ds3022-events/project4/`, committed and pushed before you change anything
- [ ] Your key design for P1, P2 and P3 written down (it goes into the README "Data model" and design decision 1)

### Checkpoint B: first events stored
- [ ] The four terminals run: emulator, `kit/stack.py create`, `kit/local_lambda.py`, `chalice local`
- [ ] `python kit/doors.py normal`: the Lambda terminal shows `REPORT ... status: ok`; `/files` shows your files

## Session 2 · Mon 30 Nov

### Checkpoint C: the code pack runs
- [ ] Your own work committed first (`git add .`, `git commit -m "DP4: before the code pack"`)
- [ ] The code pack unzipped over `project4/`; `python kit/stack.py recreate`; the Lambda terminal restarted
- [ ] `python kit/check_project.py`: every live check `OK` (15 of 15); `pytest -q` in `access-events`: 14 passed

### Checkpoint D: chaos round (steps in [CHAOS_CARDS.md](CHAOS_CARDS.md))
- [ ] Card C1 (same file twice) with your prediction and the numbers before and after
- [ ] Card C4 (broken config, dead-letter queue, redrive) with your prediction and numbers, screenshot of the Lambda terminal in `docs/`
- [ ] "Chaos round" table in README.md (C2, C3, C5 or C6: optional extra rows)

### Checkpoint E: tests and evidence
- [ ] One test made to fail on purpose (comment out one rule in `validate.py`), the failure noted, the rule put back: 14 passed again
- [ ] Screenshot of the `check_project.py` output in `docs/`
- [ ] PROGRESS.md entry for Session 2; commit and push

## Session 3 · Thu 03 Dec

### Checkpoint F: README and submission, in class
- [ ] README complete: every heading, no `TODO` or `(replace` left; design decisions 1, 3, 4 and 5 answered (2 and 6 are optional: delete their placeholder lines if you skip them)
- [ ] Self-check: clone your own repository into a new folder and follow your README; fix the first place you got stuck (a peer test with a classmate is welcome too)
- [ ] `python kit/check_project.py` prints `READY`
- [ ] `RUBRIC.md` Self column filled; everything committed and pushed
- [ ] `git tag dp4-submit` and `git push origin dp4-submit`, **last**
- [ ] Repository link + rubric on the course platform **before the end of the class**
