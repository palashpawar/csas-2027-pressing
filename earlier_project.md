# Earlier project: where pressing pays (set aside 2026-12-16)

Kept because it still runs and its checks led to the current question. `decision_memo.md` says why it was set aside.

Question: **when a team presses the ball carrier, does it actually help, compared with what would
have happened if it hadn't pressed in that same situation?** Each team and player gets
three kinds of measure: how often they press, how much their presses are worth, and whether they press
at the right moments.

## Method in one paragraph

The unit of analysis is every opponent **player possession** (SkillCorner dynamic events).

- **Treatment:** the possession was *pressed*, meaning it had at least one active on-ball
  engagement (`pressing`, `pressure`, `counter_press` or `recovery_press`). `other` (containment)
  counts as not pressing.
- **Outcome:** the drop in the attacking team's net possession value from the start of the
  possession to the start of the next one (flipped to the other team's view if possession changed).
  Positive means the possession went well for the defence.
- **Possession value** (`csas/possession_value.py`): the delivered CSVs have no EPV fields, so we fit
  our own. `v_net` = P(team in possession shoots within 15 s) − P(opponent shoots within 15 s), from
  cross-fitted gradient-boosted classifiers on the start-of-possession state (folds grouped by match).
- **Hard outcomes** as a check that doesn't depend on the value model: `regain` (the defence has the
  next possession, with no shot first) and `shot_prevented` (no shot for the attacking team within 15 s).

Cross-fitted gradient-boosted models, with folds grouped by match, estimate three things from
context that is known before the press (location, phase of play, score, starting possession value, how many
players are ahead, defensive line height, passing options):

- the outcome if the possession is pressed (`mu1`)
- the outcome if it isn't (`mu0`)
- the chance of a press (`e`)

From those come:

| Measure | Definition | Answers |
|---|---|---|
| `tau(x) = mu1 − mu0` | Press uplift in this specific context | Where on the pitch, and in which phase, pressing pays |
| `press_effect` (team) | Doubly robust effect on the possessions the team pressed (ATT) | How valuable a team's presses are |
| `decision_value` (team) | mean `tau · (pressed − e)` | Do they press more than average when it helps and less when it hurts? (Intelligent pressing) |
| `season_impact` (team) | `decision_value` × opponent possessions in a 26-match season, match-bootstrap SE | The same, in roughly net shots per season |
| `press_value_eb` (player) | Each press's outcome minus `mu1`, shrunk with empirical Bayes | Who executes presses better than an average press in that spot |
| `coordination` (tracking) | Defenders closing, passing lanes covered, block compacting in the 1.5 s after the press starts | Coordinated press, and whether it pays (`coordination_effect.csv`) |

The risk-reward split comes from SkillCorner's engagement flags:
- **Reward:** regain or disruption, `force_backward`, `stop_possession_danger`
- **Risk:** `beaten_by_possession` / `beaten_by_movement`, and a line-breaking option attempted after the press

## Robustness checks

"Not pressed" is only a fair control if the defence could have pressed and chose not to.
`03b_robustness.py` refits the whole model under four alternatives and reports the average effect,
the share of positive `tau`, propensity overlap, the rank correlation of the team tables with the
base model, and the uplift by pitch zone.

| Variant | Change | What it tests |
|---|---|---|
| `no_one_touch` | Drop one-touch possessions | The ball is gone before anyone can press, which would flatter the control group |
| `strict` | Treatment = `pressing` / `counter_press` only | Whether the effect comes from team presses rather than individual pressure. Overlap is poor (many clipped propensities), so read it cautiously |
| `proximity` | Add start-of-possession pressure covariates (`time_to_impact`, `space_constraint`, `reception_difficulty`, `passing_option_ease`) | Whether an unmarked attacker just means a disorganised defence. These are partly caused by an early press, so this over-adjusts and gives a lower bound |
| `placebo` | Treatment = containment (`other`) only, control = no engagement, pressed possessions dropped | Whether simply engaging the carrier produces the effect. It should be near zero |
| `regain`, `shot_prevented` | Outcome = regain / no attacking shot within 15 s (0/1) instead of `def_value` | Whether the zone pattern comes from the value model's 15 s shot horizon. Effects are probabilities, so compare the zone shape with `base`, not the level |
| `counter_shot` | Outcome = the defending team shoots within 15 s (0/1) | Whether a press pays through the counterattack. With `shot_prevented` it splits `def_value` into its two halves |

`03b_robustness.py regain shot_prevented` runs only those variants plus `base`, and writes
`robustness_regain_shot_prevented.csv` / `robustness_zones_regain_shot_prevented.csv` so the full tables are kept.

## Files

| File | What it does |
|---|---|
| `csas/config.py` | Paths, constants and thresholds; loads credentials from `.env` |
| `csas/api.py` | SkillCorner client wrapper: list editions and matches, download a match (resumable) |
| `csas/load.py` | Per-match CSVs → `pp`, `obe`, `matches` parquet tables |
| `csas/possession_value.py` | Shot-based possession value model (`p_shot_for`, `p_shot_against`, `v_net`) |
| `csas/features.py` | Possession-level analysis table: treatment, outcomes, covariates |
| `csas/value.py` | Cross-fitted T-learner + propensity, AIPW / ATT scores, model diagnostics |
| `csas/rankings.py` | Team and player rankings, empirical Bayes shrinkage, zone uplift map |
| `csas/coordination.py` | Press coordination metrics from 10 Hz tracking around each press |
| `scripts/00_list_editions.py` | Print the competition editions this account can access |
| `scripts/01_download.py` | Download match JSON + dynamic events (and tracking with `--tracking`) |
| `scripts/02_build_tables.py` | Build the processed tables |
| `scripts/03_fit_value.py` | Fit the value model; write aggregate tables to `outputs/tables` |
| `scripts/03b_robustness.py` | Refit under alternative definitions (below); write `robustness.csv`, `robustness_zones.csv` |
| `scripts/03c_horizon.py` | Shot-horizon sensitivity (10/15/20 s) for the main outcome and both channels; writes `horizon_sensitivity.csv` |
| `scripts/03d_defender_distance.py` | Refit both shot outcomes with the distance to the nearest defenders; the test this project did not clearly pass |
| `scripts/04_coordination.py` | Tracking coordination step (needs tracking downloaded) |
| `scripts/05_figures.py` | Report figures from the aggregate tables |
| `tests/synthetic.py`, `tests/smoke_test.py` | Fake SkillCorner-shaped data with a known press effect; end-to-end test that the model recovers it |

## Running it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # fill in the SkillCorner username and password
.venv/bin/python tests/smoke_test.py                  # synthetic, about 1 min
.venv/bin/python scripts/00_list_editions.py          # note the NWSL 2025 / FAWSL 24-25 ids
.venv/bin/python scripts/01_download.py --editions <id> <id> --limit 5   # trial
.venv/bin/python scripts/01_download.py --editions <id> <id>             # full events
.venv/bin/python scripts/02_build_tables.py
.venv/bin/python scripts/03_fit_value.py
.venv/bin/python scripts/03b_robustness.py      # refits the model 5 times, several minutes
.venv/bin/python scripts/03c_horizon.py         # 10/15/20 s shot-horizon sensitivity, ~12 min
.venv/bin/python scripts/01_download.py --editions <id> <id> --tracking --sample 50  # large: ~100+ MB per match;
#   tracking for 50 matches balanced across teams and the season (seed 0); ids in data/raw/tracking_sample.json
.venv/bin/python scripts/04_coordination.py
.venv/bin/python scripts/05_figures.py
```

## Data handling (SkillCorner terms)

- The provided data is not included and never leaves this machine. `data/` and `.env` are git-ignored.
- `outputs/tables` holds team and player aggregates only, and the figures are drawn from those
  aggregates. Neither contains event rows, coordinates of individual events, or tracking frames.

## Known limitations

- Possession value at the start of a possession is measured after the press may already have begun
  (engagements can start before the reception), so `tau` slightly understates the effect of early pressure.
- The value model only looks 15 s ahead at shots. A ball won high up the pitch that leads to a
  sustained attack but no quick shot gets little credit, so it may undervalue the high press compared
  with presses near the team's own goal. `regain` is the check on this.
- Possession-level treatment ignores *who else* is engaging. Multi-presser possessions are counted
  once (`n_pressers` is kept as a column for follow-up work).
- Tracking direction isn't normalised. The coordination metrics don't depend on direction, but any
  new metric that does must use `attacking_side`.
