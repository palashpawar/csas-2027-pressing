# The Second Before the First Touch: When Defenders Go and When They Hold

Code for my CSAS 2027 Data Challenge entry. Coaches tell the nearest defender to close down *while the ball is
travelling*. I test that instruction against holding, in the NWSL 2025 and WSL 2024/25, using SkillCorner event and
tracking data.

`analysis_plan.md` holds every definition, the hypotheses and the rule for what counts as confirmed. It was written on
50 NWSL matches, before any of the other matches were analyzed.

## Check that it works, without the challenge data

You need Python 3.11 to 3.14. `requirements.txt` pins the package versions this was tested with. Run everything from this folder. On Windows, use `.venv\Scripts\python` wherever it says
`.venv/bin/python`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python tests/test_go_hold.py
```

This makes up 60 matches in which going has a known effect and the raw comparison is misleading, runs the full
analysis on them, and fails unless the known effect comes back. It takes about a minute.

## Reproduce the results

```bash
cp .env.example .env                                                      # then add your SkillCorner username and password
.venv/bin/python scripts/00_list_editions.py                              # shows NWSL 2025 = 1093, WSL 2024/25 = 892
.venv/bin/python scripts/01_download.py --editions 1093 892 --tracking --report   # about 22 GB, several hours
.venv/bin/python scripts/02_build_tables.py
.venv/bin/python scripts/06_go_hold.py                                    # all tests and sensitivity checks
.venv/bin/python scripts/07_teams.py
.venv/bin/python scripts/08_go_figures.py
.venv/bin/python scripts/09_after_the_fact.py                             # checks added later, and other numbers the report quotes
```

The download can be stopped and restarted. The report uses the 255 matches that had event data on December 16, 2026.
SkillCorner was still adding matches then, so `--report` keeps to those 255, with the same 50 for planning and 205 for the
test. Tables go to `outputs/tables` and figures to `outputs/figures`.

| In the report | Script | Output |
|---|---|---|
| Table 1 | `06_go_hold.py` | `go_tests.csv` |
| Out of reach compared with in reach (section 4.2) | `06_go_hold.py` | `go_h2.csv` |
| Figure 1, an illustration | `08_go_figures.py` | `go1_decision.pdf` |
| Figure 2 | `06_go_hold.py`, then `08_go_figures.py` | `go_curve.csv`, `go2_result.pdf` |
| Figure 3 | `06_go_hold.py`, then `08_go_figures.py` | `go_tests.csv`, `go_sensitivity.csv`, `go3_checks.pdf` |
| Table 2 | none: distance = 3 m + 5 m/s x pass time | |
| Team go rates (section 5) | `07_teams.py` | `go_reliability.csv` |
| Hidden-factor check and the other numbers in the text | `09_after_the_fact.py` | printed |

## Files

| File | What it does |
|---|---|
| `analysis_plan.md` | Definitions, hypotheses, confirmation rule, and the ideas tested and dropped |
| `requirements.txt`, `.env.example` | Packages to install, and a blank template for the SkillCorner login |
| `matches_used.json` | The 255 matches in the report and which 50 were for planning, as hashed match ids |
| `csas/__init__.py`, `scripts/_path.py` | Make the `csas` folder importable from the scripts |
| `next_test.md` | The 3-meter test, fixed before looking at any newly released match |
| `csas/config.py` | Paths and constants; reads the SkillCorner login from `.env` |
| `csas/api.py` | Lists and downloads matches. Interrupted downloads resume |
| `csas/load.py` | Per-match event files to one table of possessions |
| `csas/tracking.py` | Reads player positions at chosen frames from a tracking file |
| `csas/approach.py` | For each completed pass: the nearest defender, the situation at release, and how fast they closed during the flight |
| `csas/outcomes.py` | What happened after the first touch: played through, shots, ball won |
| `csas/effects.py` | Who is eligible, what counts as going or holding, and the two estimates with match-clustered errors |
| `scripts/00_list_editions.py` | Shows which competitions the login can open |
| `scripts/01_download.py` | Downloads events and tracking, for the report's matches or for everything |
| `scripts/02_build_tables.py` | Builds the possession table |
| `scripts/06_go_hold.py` | The analysis: hypotheses, falsification tests, curve and sensitivity checks, league by league |
| `scripts/07_teams.py` | Team go rates compared with expected, and whether they repeat |
| `scripts/08_go_figures.py` | The report figures, from the aggregate tables only |
| `scripts/09_after_the_fact.py` | Two checks added after the results were seen, labeled as such, and descriptive numbers the report quotes |
| `scripts/10_new_matches.py` | Runs the test in `next_test.md`, once, when at least 50 new matches are out |
| `tool/go_or_hold.html` | Open in any browser, no setup: drag the defender, set the pass, play it, and see what the report found at that distance. It also keeps a list of clips you tag and saves it as a CSV; the list never leaves the browser. League averages only |
| `tests/test_go_hold.py` | The known-answer test above |

The GitHub repo also has a few files that aren't in the submission ZIP: `report/` holds the report's text and the script
that builds the PDF and ZIP, and `earlier_project.md` lists the files from an earlier question I set aside.
`decision_memo.md` says why I dropped it. None of the results in the report use them.

## Data handling

No challenge data is included. Downloads and row-level tables go to `data/`, which is git-ignored. `outputs/tables`
holds league and team summaries only, and the pitch scene in the report is drawn by hand.
