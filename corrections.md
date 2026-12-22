# Corrections to my code, December 22, 2026

The definitions in `analysis_plan.md` haven't changed. In four places the code didn't do what the plan or the report said. I wrote this
page and committed it before rerunning anything with the fixes. I had one hint of what to expect: `scripts/12_review.py` already timed
crossings by a rougher method, and its five-second numbers were slightly smaller than the main ones.

## 1. "Within five seconds" wasn't

**The plan:** within 5 s of the touch, the attack controls the ball 10 m or more beyond the aim, before losing it.

**The code:** counted any possession that *started* within 5 s, wherever it ended. A receiver who got 10 m past after 13 seconds counted.
`review_plan.md` says the main outcome counts possessions that start within five seconds "as planned". That was wrong too: it isn't what I planned.

**The fix:** `csas/outcomes.py` follows the player on the ball frame by frame (10 a second) and notes the first frame in which she is 10 m or more
beyond the aim. That frame has to come within the window and before the other team's next possession starts.

- 5.0 s counts, 5.1 s doesn't.
- A carry that gets 10 m past and comes back counts, from the moment it got there. The old code only looked at where a carry began and ended.
- A pass counts when a teammate controls it beyond the line, not while it is in the air.
- Where the ball crossed the line (for the side and lane results) comes from the same event: her tracked position on a carry, or the straight line
  between the two players on a pass.
- If tracking misses a frame, I join the positions on either side with a straight line. The event data's start and end points are the same tracked positions,
  so there is always something to join.

The three-second results in the main analysis and in the review used different rules. Now every window, distance, side and lane uses this one.

## 2. Ground gained before the pass

**The report:** ground gained in the five seconds before the pass.

**The code:** measured from where the possession running five seconds earlier had *started*, which could be several seconds before that.

**The fix:** measured from where the ball was exactly five seconds before release: with the player on it, or on the straight line between passer and receiver
if a pass was in the air. The outcome is still yes or no: did they gain 10 m or more? The old version is kept as `gained_before_old` and reported next to it.

## 3. The interval for "in reach against out of reach"

**The code:** added the two standard errors as if the two groups were unrelated. They come from the same matches. The same shortcut was in `scripts/10_new_matches.py`,
the script for the locked 3-meter test. That script also gets the corrected outcome and the corrected ground gained before, since it uses the same functions.

**The fix:** `effects.difference` adds up each match's pull on both estimates together, so what they share is counted. The claims, groups and pass marks in
`next_test.md` haven't changed, and no new match has been opened. Its "what to expect" numbers came from the old outcome. I'm leaving that page as it was locked.

## 4. Old tables could be reused by accident

`data/processed/passes.parquet` was used if it existed, even after the code behind it changed. It now carries a fingerprint of that code and is rebuilt
if the two don't match. A rebuild only takes the 255 matches in `matches_used.json`, so new ones can't slip into the main analysis.

## What I'll do with the results

Everything gets rerun and reported, whichever way it moves. The rule for H1 stays the one in `analysis_plan.md`: a league is confirmed if its main 95% interval is
below zero and ground gained before the pass doesn't show a gap in the same direction whose interval excludes zero. If a league fails it now, the report says so.

# What changed

Written after the rerun, the same day. Numbers are percentage points, going minus holding, on the 205 test matches, with 95% intervals.

**Cases.** 338 of the 14,342 test cases changed (2.4%). 284 had been counted as played through but got there after five seconds, usually by a second or two
(median 6.1 s after the touch). 54 are new: carries that got 10 m past and came back, or whose end point was missing. More of the late ones were holds (173 of 7,088, or 2.4%) than
goes (111 of 7,254, or 1.5%), so the old code made holding look worse than it was. The leagues are similar (1.8% of NWSL cases lost, 2.1% of WSL cases), and so are
the distance groups (1.8% within 3 m, 2.3% from 3 to 6 m, 3.5% beyond). Every other column for every pass is unchanged.

| Finding | Before | After | Interpretation changed? |
|---|---|---|---|
| Main result, NWSL | -3.1 [-5.6, -0.5] | -2.5 [-4.9, -0.1] | Still meets the rule, only just |
| Main result, WSL | -5.0 [-7.7, -2.3] | -4.2 [-7.0, -1.5] | No |
| Main result, both | -4.1 [-5.9, -2.2] | -3.4 [-5.2, -1.6] | No, but smaller |
| Raw, NWSL / WSL | -2.7 / -4.1 | -1.8 / -2.9 | No |
| Boosted trees, NWSL / WSL | -4.2 / -7.1 | -3.8 [-6.4, -1.2] / -6.2 [-9.2, -3.3] | No |
| Stricter version, NWSL | -2.7 [-5.4, +0.1] | -2.0 [-4.6, +0.7] | No: still includes zero |
| Stricter version, WSL | -4.3 [-7.2, -1.3] | -3.7 [-6.6, -0.8] | No |
| Defenders slower than 1.5 m/s, both | -2.5 [-5.1, -0.0] | -1.8 [-4.3, +0.6] | Yes: now includes zero |
| Within 3 m, NWSL / WSL | -6.1 / -6.3 | -5.4 [-8.4, -2.3] / -5.8 [-8.7, -2.8] | No |
| 3 to 6 m short, both | +0.5 [-2.6, +3.6] | +0.1 [-3.1, +3.3] | No |
| Curve: within 3 m minus 3 to 6 m | -3.2 [-5.3, -1.1] | -3.8 [-5.8, -1.8] | No |
| Curve: within 3 m minus too far away | -2.3 [-7.9, +2.9] | -2.7 [-8.2, +2.4] | No: fading with distance still not shown |
| Within 3 s, everyone in reach | +0.2 | +1.3 [-0.2, +2.8] | No |
| Within 3 s, 3 to 6 m short | +5.9 [+3.3, +8.4] | +6.3 [+3.8, +8.9] | No |
| Her side of the receiver | -5.1 [-6.6, -3.6] | -4.6 [-6.1, -3.1] | No |
| The other side | +1.2 [-0.4, +2.9] | +1.4 [-0.2, +3.0] | No |
| Ground gained before, NWSL | +3.4 [+0.6, +6.2] | +4.9 [+2.5, +7.3] | Same direction, clearer failure |
| Ground gained before, WSL | +6.5 [+3.2, +9.8] | +7.9 [+5.1, +10.6] | Same direction, clearer failure |
| Too far away, NWSL / WSL | -2.6 / -12.0 | -3.9 [-11.3, +3.5] / -11.7 [-20.3, -3.1] | No |
| In reach minus out of reach, both | not shown | -3.0 [-7.2, +1.1] | No: still not shown |
| Hidden factor as strong as distance | 4.1 falls to 3.2 | 3.4 falls to 2.5 | Weaker: the interval includes zero at twice that strength, not three times |

**One thing the plan got wrong because of correction 2.** `analysis_plan.md` says that on the 50 planning matches the controls took ground gained before the pass down to +0.2. That was with
the first version. Measured properly it is +4.6 [+0.9, +8.4] there too. So this check was already failing on the planning matches, and I would have seen
it before the test if I'd measured it right. The rule only blocks a gap in the *same* direction as the result, and this one points the other way.

`06_go_hold.py` prints both versions of ground gained side by side. The "before" numbers come from the last run of the old code.
