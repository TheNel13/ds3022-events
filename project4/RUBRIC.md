---
course: DS 3022, Systems II: Advanced Data Science Systems
term: Fall 2026, UVA in Valencia
artifact: Data Project 4, Grading Rubric
project: Data Project 4, Event-Driven Ingestion (individual)
assigned: Project 4 Session 1, Thursday 26 November 2026
due: Thursday 03 December 2026, end of Project 4 Session 3 (in class)
total: 100 points
weight: 20% of the course grade
---

# Data Project 4: Rubric (updated Mon 30 Nov)

**Event-Driven Ingestion** · brief: [BRIEF.md](BRIEF.md) · checkpoints: [CHECKPOINTS.md](CHECKPOINTS.md) · chaos round: [CHAOS_CARDS.md](CHAOS_CARDS.md)

> **What changed on Mon 30 Nov.** All the work is done in class and the code is given (the code pack). The points move from writing code to **running it, breaking it, showing the evidence and explaining it in your own words**. Your own key design from Session 1 still counts, in design decision 1.

## Point structure at a glance

| Section | Points | Done in |
|---|---:|---|
| 1. The pipeline runs | 20 | Session 2 · Mon 30 Nov (code pack, checkpoint C) |
| 2. Chaos round | 20 | Session 2 · Mon 30 Nov (checkpoint D) |
| 3. Tests and evidence | 10 | Session 2 · Mon 30 Nov (checkpoint E) |
| 4. README: explain and defend | **45** | Sessions 2 and 3 |
| 5. Hygiene and submission | 5 | Session 3 · Thu 03 Dec (checkpoint F) |
| **Total** | **100** | |

1. **Event-driven is required.** If events reach DynamoDB in any way other than `on_file()` triggered by the bucket, the project is capped at **60**.
2. **The check is the contract.** The grader runs `kit/check_project.py` on your tag.
3. **Your words, your numbers.** The code is the same for everyone. Your chaos numbers, your test and your README text must be yours.

## How to use this

**Before you submit,** mark the Self column `Y` (done and verified), `P` (partial) or `N` (not attempted) for every row, commit this file, and upload it to the course platform with your repository link.

---

## 1. The pipeline runs (20 pts)

| # | Requirement | Pts | Evidence to look for | Self | Score |
|---|---|---:|---|:--:|:--:|
| 1.1 | **Stack and trigger**: `kit/stack.py create` deploys `template.yaml`; files reach DynamoDB through `on_file()` | 5 | Grader follows your README | Y | |
| 1.2 | **All live checks OK**: 15 of 15 on the grader's run | 15 | `check_project.py` | Y | |

**Subtotal: ___ / 20**

---

## 2. Chaos round (20 pts)

| # | Requirement | Pts | Evidence to look for | Self | Score |
|---|---|---:|---|:--:|:--:|
| 2.1 | **C1, the same file twice**: prediction, what you did, your numbers before and after, an explanation that names the line of code | 8 | README Chaos round table | Y | |
| 2.2 | **C4, broken config, DLQ, redrive**: the same four parts, and the screenshot of the Lambda terminal (errors, `GAVE UP`, the redrive) | 12 | README table, `docs/` | Y | |

C2, C3, C5 and C6 are optional extra rows (no extra points; they help design decisions 3 and 4).

**Subtotal: ___ / 20**

---

## 3. Tests and evidence (10 pts)

| # | Requirement | Pts | Evidence to look for | Self | Score |
|---|---|---:|---|:--:|:--:|
| 3.1 | **Tests pass**: `pytest -q` in `access-events`, 14 passed | 4 | `pytest` | Y | |
| 3.2 | **A test that fails on purpose**: which lines you changed, which test failed and its message, and that you restored it | 4 | README Tests section | Y | |
| 3.3 | **Check screenshot**: the `check_project.py` output in `docs/`, linked in the README | 2 | `docs/`, README | Y | |

**Subtotal: ___ / 10**

---

## 4. README: explain and defend (45 pts)

| # | Requirement | Pts | Evidence to look for | Self | Score |
|---|---|---:|---|:--:|:--:|
| 4.1 | **How to run** works from a fresh clone (self-checked in Session 3) | 6 | Grader follows it | Y | |
| 4.2 | **Architecture**: a diagram with the real names, including the error path (retries, DLQ, redrive) | 4 | README / `docs/` | Y | |
| 4.3 | **Data model**: the key table for P1, P2, P3 and one example item | 5 | README section | Y | |
| 4.4 | **Four design decisions** (numbers as in the README template), each in your own words with your own numbers: **1** keys (compare the given design with yours from Session 1), **3** idempotency, **4** data vs infrastructure errors (one example of each from your chaos round), **5** time and UTC | 20 | README section (5 points each) | Y | |
| 4.5 | **API**: one real example call and a shortened response for each of the five routes | 4 | README section | Y | |
| 4.6 | **Reflection** (about 150 words) and **Acknowledgements** (help, the given code, AI use and how it was checked) | 6 | README sections | Y | |

Design decisions **2** (hot partitions) and **6** (cost and limits) in the README template are optional: answer them or delete their placeholder lines.

**Subtotal: ___ / 45**

---

## 5. Hygiene and submission (5 pts)

| # | Requirement | Pts | Evidence to look for | Self | Score |
|---|---|---:|---|:--:|:--:|
| 5.1 | Work in `project4/` of `ds3022-events`; no `.env`, `.venv/`, `out/`, caches or Chalice deployments committed; `PROGRESS.md` kept; tag `dp4-submit` | 5 | `git ls-files`; `kit/check_project.py` | Y | |

**Subtotal: ___ / 5**

---

## Total

| Section | Score |
|---|---:|
| 1. The pipeline runs | ___ / 20 |
| 2. Chaos round | ___ / 20 |
| 3. Tests and evidence | ___ / 10 |
| 4. README: explain and defend | ___ / 45 |
| 5. Hygiene and submission | ___ / 5 |
| **Total** | **___ / 100** |

**Academic integrity.** This is an individual project with open collaboration (see BRIEF.md). The code pack is given to everyone; your chaos numbers, your test and your README text must be your own, and help must be declared in Acknowledgements. Submission is due before the end of Project 4 Session 3 (Thu 03 Dec).