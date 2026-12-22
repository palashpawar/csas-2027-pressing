# What I found when I challenged my own result (December 22, 2026)

The plan is in `review_plan.md`; each part of it was committed before it ran. Code: `scripts/11_details.py` (measurements) and
`scripts/12_review.py` (analysis). Numbers are percentage points, going minus holding, on the 205 test matches, with 95% intervals.
**Everything here came after the main results, so none of it confirms anything.** `analysis_plan.md` and `next_test.md` haven't changed.

All numbers are from the rerun after `corrections.md`, which fixed how the outcome is timed.

| Kind of result | What |
|---|---|
| Set in advance | The main result in both leagues, the out-of-reach comparison, shots, both checks that should be zero |
| Written down after seeing the main results, before running | Everything in this file |
| Noticed in the results | Within 3 m, late arrivals, her side of the receiver |

## How I picture the comparison

```mermaid
flowchart LR
  S["What the defender sees at release:<br/>distance, cover, score, runners, team press"] --> G["Go or hold<br/>(treatment)"]
  S --> Y["Played through within 5 s<br/>(outcome)"]
  U["What I can't see:<br/>instructions, body shape, a heavy pass"] -.-> G
  U -.-> Y
  B["How the ball was hit"] --> T["Travel time"]
  T --> G
  T --> Y
  G --> R["Where the receiver ends up,<br/>what teammates do next"]
  R --> Y
  G --> C["Pass completed<br/>(selection)"]
  B --> C
  C --> Y
```

- **Confounders** (left): 22 are controlled, all measured at release except travel time.
- **After the decision** (right): the receiver's real position and teammates' later movement could be results of going, so neither is in the main
  model. That is why distance is measured to where the receiver was heading. Teammates' movement appears only as a check.
- **Selection:** only completed passes and players on camera. If going spoils passes, those cases are missing. I can't fix that, and I can't sign it.
- **Middle speeds** (making up 1 to 2 m/s) are left out. Counting every pass, with going at 1.5 m/s or more, gives -3.0.
- **Overlapping windows:** passes in the same possession share outcomes, so every interval, including those for differences between groups, is clustered by match or resamples whole matches.
- **Folds:** the boosted trees are fitted with whole matches held out, so no match helps predict itself.

## A. My definitions had weaknesses

7% of holds were defenders backing off. 11% of goes would have happened if the defender had just kept moving as she was. 0.6% were too close to be
able to "go". Half the "uncommitted" defenders were moving faster than 1.5 m/s in some direction, so "standing still" is the wrong picture.

| Version | NWSL | WSL | Both |
|---|---|---|---|
| As planned | -2.5 [-4.9, -0.1] | -4.2 [-7.0, -1.5] | -3.4 [-5.2, -1.6] |
| Holds that didn't back off | -1.6 [-4.1, +0.9] | -4.0 [-6.7, -1.4] | -2.9 [-4.7, -1.1] |
| **The rule I wrote** (that, plus possible cases, plus movement controls) | **-2.0 [-4.6, +0.7]** | **-3.7 [-6.6, -0.8]** | -3.0 [-5.0, -1.1] |
| Travel time guessed from what is visible at release | -4.2 | -4.9 | -4.6 [-6.3, -2.9] |
| Moving slower than 1.5 m/s in any direction | -1.1 [-4.5, +2.3] | -2.3 [-6.0, +1.3] | -1.8 [-4.3, +0.6] |

**The rule was missed in the NWSL, so I rewrote the claim.** Defenders who went closed at 2.7 m/s (median), not 5. Among those who could get within 3 m
at 5 m/s, the typical one who went was 3.9 m from the receiver at the touch.

## B. One defender, or the whole team?

- **Both checks still fail.** With movement controls: ground gained before +5.3 [+3.4, +7.1]; too far away -10.5 [-16.6, -4.4]. The far check fails with
  both leagues together (-7.1 [-12.8, -1.3]), mostly because of the WSL. Leaving out any one team keeps it between -8.3 and -5.9.
- **It isn't teammates pushing up together.** Speed of defenders 20 m or more away: -0.2 per m/s [-1.5, +1.1]. The nearest defender: -2.2 [-2.8, -1.5].
- **Fade with distance: not shown.** Close minus far is -2.7 [-8.2, +2.4]. By my rule, the reading that this is one defender's doing is **not supported**.
- **I can't show that 3 m is a boundary.** A step at 3 m and a straight line fit equally well. The best cut-off is 1.5 m, and it moves between -0.8 and 7.8 m when matches are resampled. On matches left out of the fit, every shape
  improves on "no difference" by 0.2% or less. Distance and time kept apart did slightly better than meters short, but not enough to justify a decision map.
- **Close against 3 to 6 m:** -3.8 [-5.8, -1.8], read off the smooth curve. Fitted as a group of its own, 3 to 6 m is +0.1 [-3.1, +3.3], so the curve is the cautious version. Within 3 m: NWSL -5.4, WSL -5.8, both -5.5 [-7.6, -3.4]; under the strict rule -5.6, -5.4, -5.7.
- **Balance:** the largest standardized difference is 1.08 before weighting (her speed towards where the receiver is heading) and 0 after. Overlap-weighted main result
  -3.5 [-5.6, -1.5]. 13% of main cases, and 29% of far cases, have a predicted chance of going outside 5% to 95%.
- **Influence:** leaving out one team at a time, -3.9 to -3.1; one opponent, -4.1 to -2.9; one match, -3.5 to -3.2.

## C to E. What going costs

I guessed that the lane the defender leaves would be used more. **It was used less.**

| Where the attack got through | NWSL | WSL | Both |
|---|---|---|---|
| Her lane (7.5 m either side of where she stood) | -2.1 [-3.9, -0.4] | -3.7 [-5.6, -1.8] | -2.9 [-4.2, -1.6] |
| Anywhere else | -0.4 | -0.5 | -0.5 [-1.9, +0.9] |
| Her side of the receiver (held: 14.4%) | -3.8 [-5.7, -1.9] | -5.4 [-7.8, -3.1] | -4.6 [-6.1, -3.1] |
| The other side (held: 18.3%) | +1.8 | +1.0 | +1.4 [-0.2, +3.0] |

- Boosted trees agree (her side -5.1, other side -0.2). The attacker she left doesn't get the ball more often (-0.7 [-2.1, +0.8]).
- **Rival explanation: she holds because she sees danger coming down her lane.** Defenders go 47% of the time with an attacker ahead in the lane and 62% without.
  Controlling for that danger leaves her side at -4.5 and the main result at -3.2 [-5.2, -1.3].
- **But the far group shows the same lane pattern, only bigger** (-12.2), so where the gap sits doesn't prove the defender causes it.
- **Arriving late.** 3 to 6 m short, through within 3 s: NWSL +8.3 [+4.8, +11.8], WSL +4.4 [+0.7, +8.2], both +6.3 [+3.8, +8.9]. Gone by 5 s (+0.1). Boosted trees: NWSL +6.5,
  WSL +0.4. It met the rule I wrote, but the WSL depends on the method, so it is a lead.

**When is holding the better call?** I tested five situations: cover within 10 m, an attacker nearby, the defender goal-side, a central receiver, a receiver running at goal.
None survives a Holm correction, and the leagues disagree in sign on three. No advice from this.

## Tried and left out of the report

- **Expected-threat or possession-value outcomes:** they need a model on top, and the ball's position five seconds later already says the same (-1.8 m [-2.4, -1.2]).
- **A distance by travel-time decision map:** barely beats one line (see B).
- **Confirming 3 m on new matches:** 1 of the 66 missing matches is out, and `next_test.md` needs 50. I haven't opened it.

## Mistakes I found on the way

- I first timed a receiver's own carry from her first touch and not from when she got 10 m past. That made two early numbers wrong. Fixed and rerun. I wrote here that the main
  outcome was never affected. It was, by the same mistake: `corrections.md` has the fix and what it changed.
- The interval I used to give for "in reach against out of reach" treated the two groups as independent, though they come from the same matches. Fixed too: -3.0 [-7.2, +1.1], so still not
  confirmed.
