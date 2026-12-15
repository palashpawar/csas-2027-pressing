# Which project to submit (decided 2026-12-16)

**Decision: pivot** to "a pass is on its way, do you go or hold?", reusing the loaders, tracking reader, match-clustered
errors and test habits of the earlier project.

Scores are 1 to 5 on the official criteria. Data and effort are kept separate because they are not criteria.

| | A. Keep: where pressing pays | B. Sharpen: which triggers earn a press | C. Pivot: should a second defender join | D. Pivot: go or hold while the pass travels |
|---|---|---|---|---|
| Decision, and whose | Coach: which zones to press | Coach: which cues start the press | Second defender: join or keep the passing lane | Nearest defender: close down during the flight or hold |
| Unit | Every player possession | Receptions showing a cue | First press on a carrier, free defender 3-12 m away | Completed open-play pass, uncommitted defender 3-20 m away |
| Outcome | Shots each way, next-state value | Same | Ball won, played through, shots | Played through in 5 s; shots against in 15 s |
| Simplest baseline | Pressed minus unpressed | Success rate when pressed | Joined minus stayed | Went minus held |
| Closest prior work | exPress (Lee et al. 2025); Almona and Rayce (2025) | Harrison (Oct 2025): eight triggers, pressed cases only | Forcher et al. (2024): more pressure near the ball goes with winning it | Harrison (Sep 2025): time on the ball before a press, pressed cases only; Wu and Swartz (2023): how well players anticipate |
| What we could defend | Unpressed comparison | A hold group for each trigger | First test of the joining choice we found | Tests a standard coaching instruction against its alternative, at the moment it is given |
| Coach-facing visual | Zone map | Trigger league table | Lane left open | One curve: pay-off by how late you would be |
| Feasibility result | Own-third shots +2.7 [-0.3, +5.8] once defender distance is added; misses its own test | Not run separately: D contains it, and the trigger labels come from the same events | 41% join, no outcome moves: ball won +1.6 [-1.2, +4.3], through +0.4 [-2.3, +3.0] | Both choices common (53% go). Through -4.6 [-8.1, -1.2]; the before-the-pass check goes from +8.7 to +0.2 |
| Main validation risk | "Pressed" is labelled using how the possession ends | Same label problem | Null result, weak story | Something the defender saw that the data does not record |
| Abandon if | Distance removes the effect | Cues differ only by pitch zone | No outcome moves (it happened) | Held-out leagues do not confirm, or the before-the-pass check fails |
| Originality | 2 | 3 | 4 | 4 |
| Applicability | 3 | 4 | 3 | 5 |
| Methods | 2 | 3 | 3 | 4 |
| Communication | 3 | 4 | 3 | 5 |
| **Total of 20** | **10** | **14** | **13** | **18** |
| Data available | Events, all matches | Events, all matches | Tracking needed | Tracking needed, both leagues now open |
| Effort left | Low | Medium | Medium | Medium |

Scores are our judgement. The feasibility row is measured, on the 50 exploration matches.

## Why the earlier project lost

1. Its press label is set over the whole possession, so it can depend on how the possession ended.
2. Its regain measure missed intercepted passes. Fixed, the zone pattern reversed: pressing adds most regains near the
   opponent's goal (+7.5 points) and almost none in the defending third (+0.7).
3. With regain fixed, the coordination result survives in one of three versions.
