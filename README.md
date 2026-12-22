# The Second Before the First Touch: When Defenders Go and When They Hold

Code for my CSAS 2027 Data Challenge entry. Coaches tell the nearest defender to close down *while the ball is
traveling*. I test that instruction against holding, in the NWSL 2025 and WSL 2024/25, using SkillCorner event and
tracking data.

`analysis_plan.md` holds every definition, the hypotheses and the rule for what counts as confirmed. It was written on
50 NWSL matches, before any of the other matches were analyzed. `review_plan.md` is a second plan, written later, for
challenging the main result. Everything under it is exploratory, and `review_results.md` has all of it, including what didn't work.
`corrections.md` lists the mistakes I found in my own code, how I fixed them, and what every main number was before and after.

## Check that it works, without the challenge data

You need Python 3.11 or newer. It was tested on 3.11 and 3.14. `requirements.txt` pins the package versions this was tested with. Run everything from this
folder. On Windows, use `.venv\Scripts\python` wherever it says `.venv/bin/python`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python tests/test_outcomes.py
.venv/bin/python tests/test_go_hold.py
```

The first takes seconds. It checks small worked cases: the ball getting 10 meters past after 4.9, 5.0, 5.1 and 13 seconds, before and after a turnover,
on a pass in the air, with missing frames, in both directions, and against a slower calculation written separately.

The second takes about two minutes. It makes up 60 matches in which going has a known effect, only on the defender's own side, and the raw comparison is
misleading. It runs the full analysis on them and fails unless the known effects come back.

## Reproduce the results

```bash
cp .env.example .env                                                      # then add your SkillCorner username and password
.venv/bin/python scripts/00_list_editions.py                              # shows NWSL 2025 = 1093, WSL 2024/25 = 892
.venv/bin/python scripts/01_download.py --editions 1093 892 --tracking --report   # about 22 GB, several hours
.venv/bin/python scripts/02_build_tables.py
.venv/bin/python scripts/06_go_hold.py                                    # all tests and sensitivity checks
.venv/bin/python scripts/07_teams.py
.venv/bin/python scripts/09_after_the_fact.py                             # checks added later, and other numbers the report quotes
.venv/bin/python scripts/11_details.py                                    # extra measurements for the review
.venv/bin/python scripts/12_review.py                                     # the review: stricter version, distance curve, sides
.venv/bin/python scripts/08_go_figures.py                                 # last, because it draws from all the tables
```

The download can be stopped and restarted. The report uses the 255 matches that had event data on December 16, 2026.
SkillCorner was still adding matches then, so `--report` keeps to those 255, with the same 50 for planning and 205 for the
test. Tables go to `outputs/tables` and figures to `outputs/figures`.

| In the report | Script | Output |
|---|---|---|
| Table 1 | `06_go_hold.py`; `12_review.py` for the stricter rows | `go_tests.csv`, `review_definitions.csv` |
| Table 2 | none: distance = 3 m + 5 m/s x pass time | |
| Figure 1, drawn by hand with typical distances | `12_review.py`, then `08_go_figures.py` | `review_pace.csv`, `go1_decision.pdf` |
| Figure 2 | `06_go_hold.py`, `12_review.py`, then `08_go_figures.py` | `go2_checks.pdf` |
| Figure 3, and the curve in the tool | `12_review.py`, then `08_go_figures.py` | `review_curve.csv`, `go3_distance.pdf` |
| Figure 4 | `12_review.py`, then `08_go_figures.py` | `review_followups.csv`, `review_side_rates.csv`, `go4_side.pdf` |
| Team go rates (section 5) | `07_teams.py` | `go_reliability.csv` |
| Hidden-factor check and the counts per match | `09_after_the_fact.py` | printed |
| Every other review number in the text | `12_review.py` | `review_*.csv`, listed in `review_results.md` |

## Files

| File | What it does |
|---|---|
| `analysis_plan.md` | Definitions, hypotheses, confirmation rule, and the ideas tested and dropped |
| `review_plan.md` | What I planned to check when I challenged the main result, with two additions I wrote along the way |
| `review_results.md` | Everything the review found, a diagram of what could mislead the comparison, and what I left out of the report |
| `corrections.md` | Four corrections to my code, written before the rerun, and the main numbers before and after |
| `requirements.txt`, `.env.example` | Packages to install, and a blank template for the SkillCorner login |
| `matches_used.json` | The 255 matches in the report and which 50 were for planning, as hashed match ids |
| `csas/__init__.py`, `scripts/_path.py` | Make the `csas` folder importable from the scripts |
| `next_test.md` | The 3-meter test, fixed before looking at any newly released match |
| `csas/config.py` | Paths and constants; reads the SkillCorner login from `.env` |
| `csas/api.py` | Lists and downloads matches. Interrupted downloads resume |
| `csas/load.py` | Per-match event files to one table of possessions |
| `csas/tracking.py` | Reads player positions at chosen frames from a tracking file |
| `csas/approach.py` | For each completed pass: the nearest defender, the situation at release, and how fast they closed during the flight |
| `csas/outcomes.py` | What happened after the first touch, timed frame by frame: played through, when, where and by whom; shots; ball won. Also ground gained before the pass |
| `csas/measure.py` | Measures every match and saves the table. A table made by older code is rebuilt, never reused |
| `csas/routes.py` | Which side of the receiver the attack got past on, and who took it there |
| `csas/effects.py` | Who is eligible, what counts as going or holding, the two estimates, and differences between groups, all with match-clustered errors |
| `scripts/00_list_editions.py` | Shows which competitions the login can open |
| `scripts/01_download.py` | Downloads events and tracking, for the report's matches or for everything |
| `scripts/02_build_tables.py` | Builds the possession table |
| `scripts/06_go_hold.py` | The analysis: hypotheses, falsification tests, curve and sensitivity checks, league by league |
| `scripts/07_teams.py` | Team go rates compared with expected, and whether they repeat |
| `scripts/08_go_figures.py` | The report figures, from the aggregate tables only |
| `scripts/09_after_the_fact.py` | Two checks added after the results were seen, labeled as such, and descriptive numbers the report quotes |
| `scripts/10_new_matches.py` | Runs the test in `next_test.md`, once, when at least 50 new matches are out |
| `scripts/11_details.py` | Measures what the review needs from the tracking data: how everyone was moving, who the defender left, where the ball was |
| `scripts/12_review.py` | The review in `review_plan.md`, in parts A to E |
| `tool/go_or_hold.html` | Open in any browser, no setup: drag the defender, set the pass, play it, and see what the report found at that distance, with its uncertainty. It also keeps a list of clips you tag and saves it as a CSV; the list never leaves the browser. League averages only |
| `tests/test_outcomes.py`, `tests/test_go_hold.py` | The two tests above |

The GitHub repo also has a few files that aren't in the submission ZIP: `report/` holds the report's text and the script
that builds the PDF and ZIP, and `earlier_project.md` lists the files from an earlier question I set aside.
`decision_memo.md` says why I dropped it. None of the results in the report use them.

## Data handling

No challenge data is included. Downloads and row-level tables go to `data/`, which is git-ignored. `outputs/tables`
holds league and team summaries only, and the pitch scene in the report is drawn by hand.
