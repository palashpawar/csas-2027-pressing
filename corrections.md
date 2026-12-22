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
