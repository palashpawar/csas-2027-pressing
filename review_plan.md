# Review plan: attacking my own result. Written December 22, 2026

Everything here is **exploratory**. I wrote it after seeing the main results, so nothing below can confirm them. I fixed it
before running any of it. `analysis_plan.md` (the original hypotheses) and `next_test.md` (the locked 3-meter test) stay
exactly as they were. The locked test still can't run: 1 of the 66 missing matches is out, and it needs 50.

Before writing this I looked only at the 50 planning matches, and only at how often things happen, never at going against
holding. Estimates below use the 205 test matches unless they say otherwise. Everything gets reported in
`review_results.md`, whichever way it comes out.

## A. Is "go or hold" measured properly?

Things I found on rereading my own definitions:

1. **Hold has no lower limit.** A defender backing off counts as holding. Split holds into *set* (-1 to 1 m/s) and *drop*
   (faster than 1 m/s away), and compare going with each.
2. **Very close defenders can't "go".** From 3 m with a 2-second pass, nobody can make up 2 m/s. Drop cases where the
   distance is less than 2 m/s x travel time.
3. **"Not committed" only looks at speed towards where the receiver *was*.** A defender can be running hard across the
   field, or back towards her own goal, and be carried to where the receiver is *heading* without deciding anything. On the
   planning matches a quarter of "uncommitted" defenders were moving faster than 2.7 m/s. Three fixes:
   - *Movement controls*: her speed, her speed towards the aim (and squared), her speed towards her own goal, how fast the
     rest of the defense was dropping, how spread out it was, its deepest player, and cover within 10 m.
   - Leave out cases where carrying on at her release velocity would already have counted as going.
   - Keep only defenders moving slower than 1.5 m/s in any direction.
4. **Travel time is only known afterwards.** Predict it from what is visible at release (distance, high or low, completion
   probability; fitted on the planning matches) and redo the aim, the distance and the reach with the prediction.

**Rule.** If going against *set* defenders, with cases from item 2 removed and movement controls added, is still below zero
with its 95% interval in both leagues, the claim keeps its wording. If not, the claim is rewritten to say what is left.

## B. One defender, or the whole team?

The far-defender check failed on both leagues together (-6.2, interval -12.0 to -0.5), not only in the WSL.

1. **Movement controls on both falsification checks.** Ground gained before the pass is not a control here, because that
   would make its own check pass by construction.
2. **Fade with distance.** Something the one defender does should fade as she gets too far away. Something the whole team
   does should not. One model for every distance (3 to 35 m), with going allowed to matter by a smooth curve (restricted cubic
   spline) of meters short, and whole matches resampled 1,000 times. The individual reading is supported if the average for
   3 m short or less is below the average for the far group and the interval of the difference excludes zero.
3. **Is 3 m a boundary?** Try every cut-off from -4 to 10 m in the same model and resample matches to see how far the best
   one moves. Compare a constant, a straight line, a step at 3, a step at 6 and the curve on matches left out of the fit.
   Also ask whether distance and travel time kept separate predict better than their combination, meters short.
4. **Longer windows.** Played through within 1 to 10 s, for close, 3 to 6 m, and far defenders.
5. **Teammates who can't matter.** Put the speed of defenders 20 m or more away next to hers in one model. If theirs
   predicts as well as hers, the result is about the team.
6. **Balance and influence.** Standardized differences before and after weighting, overlap of the propensity scores, an
   overlap-weighted estimate, and leaving out each team and each match once. All for the main and the far group.

## C. What does going cost? (the extension)

The report says going leaves space behind but never measures it. Split every played-through pass by where the ball crossed
the line 10 m beyond the receiver:

- **Her lane:** within 7.5 m either side of where the defender stood at release (13% of passes in reach on the planning matches).
- **Elsewhere:** anywhere else (19%).

The two parts add up to the main result exactly, so they show what going buys and what it costs in the same units. **Guess:**
going lowers "elsewhere" and raises "her lane". Main sample (in reach) and the original 22 controls, so the parts add up to
Table 1. Checks: movement controls, and lanes of 5 and 10 m.

Also reported: whether the attacker she leaves gets the ball within 5 s; who takes the ball past (receiver, the attacker she
left, anyone else); and where the ball is 5 s after the touch, in meters, whoever has it.

**When is holding defensible?** Five things known at release, tested as interactions, both leagues together with a Holm
correction, and only believed if both leagues agree in sign: a covering defender goal-side within 10 m; an attacker within
5 m of the defender; the defender goal-side of the receiver; a central receiver (17 m from the middle or less); a
receiver moving towards goal faster than 1 m/s. The sample can only show differences of roughly 5 points or more.

---

# Addendum, same day. Written after seeing parts A to C, before running part D

What A to C showed: the rule in A was missed in the NWSL (-2.7, interval -5.4 to +0.1) and met in the WSL, so the claim gets
rewritten. My guess in C was wrong: after going, the attack got through *her lane* less often, and nothing changed elsewhere. The gap
for far defenders was already there one second after the touch, before they could have done anything. And defenders who would arrive 3 to 6 m
late were played past *more* often within three seconds. The last two are single cells picked out of 30, so they need checking.

**D1. Her side or the other side?** If this is only an easier situation, going should come with less progress on both sides of the
receiver. If it is the defender, mostly on the side she comes from. Keep cases where she starts at least 2 m to one side of
the aim, and split played through by the side of the aim where the ball crossed the line.

**D2. Is the lane finding just proportion?** Compare the *relative* drop in her lane and elsewhere, resampling matches. Repeat the lane
split with the boosted-tree estimate, and for the far group.

**D3. The late arrival.** Played through within 3 s for 3 to 6 m short: each league, movement controls, *set* defenders only, boosted trees.
I believe it only if both leagues agree and the movement controls don't remove it.

**D4. Close defenders under the strict rule from A** (set, possible, movement controls), by league, at 3 m or less.

**D5. Which combination of distance and travel time?** Add distance alone, travel time alone, and meters short at 3, 4 and 6 m/s to the
shape comparison.

**D6. Far group against set defenders only**, by second.

---

# Second addendum, same day. Written after part D, before running part E

**A mistake.** In B4 and D3 I timed a receiver's own carry from her first touch, not from when she got 10 m past. So "already there after
one second" and "late arrivals are played past within three seconds" may both be wrong. Fixed by working out when during the carry the ball crossed
the line, and rerun. This doesn't touch the main outcome, which counts possessions that *start* within five seconds, as planned.
(*Added later the same day:* that last sentence was wrong. The plan says the ball has to get there within five seconds. See `corrections.md`.)

**What D showed.** The drop is on the side the defender comes from in both leagues, with every method, and not on the other side. But the far group
shows the same lane pattern, so it isn't proof. **The rival explanation:** a defender holds *because* she sees the ball coming down
her lane.

**E. Danger in her lane at release.** Add as controls: attackers ahead of the receiver in her lane, how fast the quickest of them is
running towards goal, other defenders goal-side in her lane, and the same quickest-runner speed for the whole team. If seeing danger explains the
pattern, the drop on her side should shrink clearly. Run for the main result, her side and the other side, her lane and elsewhere, the close
group and the far group. **This is the last analysis. After it I only write up.**
