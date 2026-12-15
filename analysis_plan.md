# Analysis plan, fixed before the held-out matches were analysed

**Question.** A pass is on its way to an opponent and you are the nearest defender. Do you go while the ball is
travelling, or hold? Who uses the answer: a coach setting pressing rules and an analyst choosing clips.

**Split.** Everything below was chosen on 50 NWSL matches with tracking (the balanced sample, seed 0). It is tested on
matches not looked at until this file was committed: the other NWSL 2025 matches, and all WSL 2024/25 matches, each
league on its own.

## Definitions

| Item | Definition |
|---|---|
| Moment | `release`: the passer's possession ends. `touch`: the intended receiver's possession begins |
| Passes | Completed, open play (no set plays), 0.5 to 3 s between release and touch |
| Defender | Outfield defender nearest to the receiver at release, 3 to 20 m from the receiving point |
| Not committed yet | Moving less than 1 m/s towards or away from the receiver in the half-second before release |
| On camera | Defender and receiver both seen by the tracker at release and touch, not filled in |
| Go / hold | Makes up at least 2 m/s / at most 1 m/s of the distance during the flight. In between is left out |
| In reach | At most 6 m short of the receiving point at the touch if they run at 5 m/s |
| Played through | Within 5 s of the touch, attackers control the ball 10 m or more nearer goal before losing it |
| Shot against | Attackers shoot within 15 s of the touch |
| Ball won | The defending team has the ball within 5 s of the touch |

Every control is known at release. Phase-of-play labels are not used: a phase can be labelled by what happens later.

## Hypotheses

- **H1 (main).** In reach, going lowers the chance of being played through.
- **H2.** The benefit is smaller, or gone, when the defender is out of reach.
- **H3.** In the defending third, in reach, going lowers the chance of a shot against.
- **Falsification.** When the nearest defender is 16 to 35 m away and more than 8 m short, going cannot matter much.
  An outcome that still moves there is picking up something else, such as the whole team pressing. Ball won failed this
  on the exploration matches, so it is reported but not claimed. Played through passed.

## Estimates

Main: linear regression on the controls, standard errors clustered by match. Check: cross-fitted doubly robust
estimate with boosted trees. H1 is confirmed in a league if its main 95% interval is below zero. H2 compares the two
effects. Sensitivity: go and hold cut-offs, running speed, reach, outcome window and distance, the commitment rule,
off-camera players, team fixed effects, and what the next two defenders do.

## Ideas tested and dropped on the exploration matches

- **Pressed vs unpressed possessions, by zone (the earlier project).** After adding defender distance, its own pre-set
  test came out +2.7 points [-0.3, +5.8]. The pressed label also uses the whole possession, including its end.
- **Second defender joining a press.** Both choices are common (41% join) but no outcome moved: ball won +1.6
  [-1.2, +4.3], played through +0.4 [-2.3, +3.0], shot against -0.1 [-1.6, +1.4].
- **Going as the pass is released, failed passes included.** Defenders stop running when they see a pass going astray,
  so holding gets credit for bad passes. Restricting to completed passes fixes the comparison but leaves out balls
  won before the touch.
