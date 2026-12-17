---
title: "The Second Before the First Touch: When Defenders Go and When They Hold"
fontsize: 11pt
indent: true
abstract: |
  Coaches tell the nearest defender to close down while the ball is still traveling. I tested that against holding, using tracking data from 205 NWSL and WSL matches set aside for the test. When an uncommitted defender was within reach, the attack played through her less often if she went: 3 percentage points less in the NWSL and 5 points less in the WSL, from about 34% when she held. Both leagues passed the rule I wrote down in advance. The gap was clearest when she could get within about 3 meters by the first touch, though I didn't set that cut-off in advance. It's a modest gap and an association, not proof: two of my own checks didn't come back clean, and I show both. The best use is in the film room. Find the passes where your nearest defender could have arrived and held, and ask why.
---

## Introduction

A pass is on its way to an opponent. You are the nearest defender, about ten meters off, and you haven't moved yet. You have a bit over a second before the first touch. Do you go now, or hold your position?

Coaches already have an answer. FIFA's training site asks the first defender to "anticipate and engage as the ball is travelling" [1]. A ball on its way can't hurt you yet, so its travel time is free ground. But going has a cost. A defender who arrives late can be played around, and the space she left is now open. I wanted to know whether the instruction holds up, and what it actually buys.

The answer helps a coach decide how hard to push the instruction, and it gives an analyst something to clip: the times a defender held when she could have gone.

## Related Work

Most pressing work asks whether a press worked. exPress [2] predicts the value of pressing situations, and a student project on SkillCorner data [3] predicts whether a press forces a turnover within five seconds. Both start from presses that happened, so they can't say what holding would have done.

The closest work to mine is by Tom Harrison. Using StatsBomb events, he found that opponents progressed after 7% of presses that arrived with the ball, against 24% when they'd had it for more than two seconds [4]. He later scored eight pressing triggers the same way [5]. But those numbers cover pressed players only, and he notes that going further needs tracking data. Wu and Swartz [6] measure how quickly defenders anticipate, and Narizuka and colleagues [7] measure how long a defender needs to reach the ball. Neither asks whether going was the right call.

I add the missing comparison. For the same kind of pass, at the same distance, what happens when the defender goes and when she holds? In the work I reviewed, I didn't find that tested.

## Data and Methods

### Data and Definitions

I used SkillCorner tracking (10 frames a second) and event data for the NWSL 2025 and WSL 2024/25. That covers 255 matches with both: 161 from the NWSL and 94 from the WSL. Together they have 139,509 completed passes that fit the description below.

The event data gives me two clean moments for every pass. **Release** is when the passer's possession ends. **Touch** is when the receiver's begins. Everything about the situation is measured at release, except how long the pass takes. I use that to work out where the receiver is heading and whether the defender is in reach. The decision is what happens between release and touch, and outcomes only count after the touch.

Each case is a completed open-play pass, 0.5 to 3 seconds long. I take the outfield defender nearest to the receiver and keep her if she was 3 to 20 meters away and **hadn't committed yet**, meaning she was moving less than 1 m/s toward or away from the receiver just before release. A defender already sprinting in isn't making a choice, and 98% of them keep going. Among the uncommitted ones within reach, 51% go.

- **Go:** she makes up at least 2 m/s of the distance while the ball travels.
- **Hold:** she makes up 1 m/s or less. I leave out the ones in between.
- **In reach:** running at 5 m/s, she would be within 6 meters of the receiver at the first touch (Figure 1).
- **Played through:** within five seconds of the touch, and before losing the ball, the attack controls it 10 meters or more beyond the receiver.

Receivers move, sometimes because a defender is coming. So I measure distance to where the receiver was *heading* at release, not to where she ended up. The two are typically 1.2 meters apart. SkillCorner works from broadcast video, so I also require both players to be on camera rather than filled in.

![The decision. The dashed circle is 6 m around the receiver. Left, a defender 10.5 m away can get within 3.5 m by the first touch. Right, from 17.5 m she can't. Drawn by hand, not from data.](go1_decision.pdf){width=96%}

### Adjusting for Context

Defenders don't go at random. They go when the team is already pressing, when there is cover, and when the pass looks slow. I adjust for 22 things, including distance, the pass's travel time, how fast the whole defense was already moving, cover behind the ball, who the defender would leave free, where the receiver is and which way she's moving, SkillCorner's completion probability for the pass, the score and the minute. The main estimate is a linear regression,

$$Y_i = \alpha + \beta\,\mathrm{Go}_i + \mathbf{X}_i^{\top}\boldsymbol{\gamma} + \varepsilon_i,$$

\noindent where $Y_i$ is 1 if pass $i$ was played through, $\mathbf{X}_i$ holds the controls, and $\beta$ is the gap I report. Standard errors are clustered by match. As a check, I repeat it with a doubly robust method built on boosted trees [8].

This is still an observational comparison. If a defender reacted to something the data doesn't record, such as a heavy touch she saw coming, I can't adjust for it. So I added two checks where I shouldn't see a gap if the comparison is fair.

### Falsification Checks

The first is ground the attack gained in the five seconds *before* the pass. Nothing a defender does after the pass can cause that, so going and holding should look the same on it [9]. My rule was that if going defenders had faced attacks that gained *less* ground beforehand, in either league, I wouldn't claim the main result there.

The second is defenders 16 to 35 meters away, who are too far to reach the receiver in time. This one is only a warning light, because they can still get involved later.

### Pre-Specified Analysis

I picked every definition using 50 NWSL matches, wrote them down with my hypotheses, and only then ran the analysis on the rest: 111 NWSL matches and all 94 from the WSL. Unless I say otherwise, every result below comes from those 205 matches. I ran the test once, and each league stands on its own. (I had used the NWSL event data, and tracking from two of these matches, for an earlier and different question.)

On the 50 matches I also asked whether a second defender should join a press. Nothing moved, so I dropped it.

## Results

### Main Result

In both leagues, when the defender was in reach and went, the attack played through less often (Table 1). The adjusted gap is 3.1 points in the NWSL and 5.0 in the WSL, and both intervals stay below zero. The boosted-tree version gives slightly bigger gaps, 4.2 and 7.1. The raw gaps are smaller, so the adjustment isn't what creates the result.

\begin{table}[H]
\centering\small
\caption{Going minus holding on the 205 test matches, in percentage points, with 95\% intervals. When the defender held in reach, the attack played through 34\% of the time in both leagues.}
\begin{tabular}{@{}lrlrl@{}}
\toprule
 & \multicolumn{2}{c}{NWSL} & \multicolumn{2}{c}{WSL} \\
\cmidrule(lr){2-3}\cmidrule(l){4-5}
 & Gap & 95\% interval & Gap & 95\% interval \\
\midrule
\multicolumn{5}{@{}l}{\textit{Played through, in reach}} \\
\quad Raw, no adjustment & −2.7 & & −4.1 & \\
\quad \textbf{Adjusted (main result)} & \textbf{−3.1} & \textbf{[−5.6, −0.5]} & \textbf{−5.0} & \textbf{[−7.7, −2.3]} \\
\quad Doubly robust & −4.2 & [−6.9, −1.6] & −7.1 & [−10.0, −4.1] \\
\addlinespace
\multicolumn{5}{@{}l}{\textit{Other outcomes, adjusted}} \\
\quad Played through, out of reach & −0.4 & [−5.2, +4.4] & −4.2 & [−10.1, +1.8] \\
\quad Shot against, defending third, in reach & −1.8 & [−6.4, +2.8] & −0.1 & [−4.7, +4.5] \\
\quad Ball won within 5 s, in reach & +2.0 & [−0.2, +4.1] & +3.7 & [+1.8, +5.6] \\
\addlinespace
\multicolumn{5}{@{}l}{\textit{Falsification checks, adjusted (should be near zero)}} \\
\quad Ground gained before the pass & +3.4 & [+0.6, +6.2] & +6.5 & [+3.2, +9.8] \\
\quad Played through, too far away to arrive & −2.6 & [−9.9, +4.7] & −12.0 & [−21.1, −2.9] \\
\midrule
Passes in reach & 7,333 & & 7,009 & \\
\bottomrule
\end{tabular}
\end{table}

On camera, a team holds in reach about 17 times a match and gets played through on about 6 of those. If the whole 4-point gap came from the decision, turning every hold into a go would save less than one of those a match.

### Distance

I set "in reach" at 6 meters short. The gap looks concentrated closer than that (Figure 2). When the defender could arrive in time, or get within 3 meters, the gap favored going in both leagues. From 3 to 9 meters short I can't see a clear difference in either league, and past 9 meters the two leagues point in different directions.

I didn't write down a 3-meter cut-off in advance, so it's a lead. I've now fixed the rule for testing it on newly released matches (`next_test.md`). What I did write down, that the benefit would be smaller out of reach than in reach, wasn't confirmed: the difference is −2.3 points, with an interval from −6.5 to +1.9.

![Adjusted difference between going and holding, by how far short the defender would be at the first touch. Below zero means played through less often after going. Bars are 95% intervals.](go2_result.pdf){width=86%}

### Robustness

**The first check didn't come back at zero.** On the 50 matches I used for planning, the adjustment removed the gap before the pass completely (+0.2 points). On the test matches it only removed about two thirds of it, and 3 to 7 points were left. Defenders who went were more often facing an attack that had just moved up the field.

By the rule I'd written, the result still stands. But that rule only looked for a gap in the other direction, and a stricter one would have asked for zero. So I added two more tests after seeing the results.

First, I controlled for it. An attack that has just gained ground is slightly *less* likely to play through next, so the leftover gap does flatter going, but only a little. Adding earlier ground gained as a control moves the combined result from −4.9 to −4.7 points, on the passes where I can measure it. That only fixes the difference I can see.

Second, I asked how strong something I *didn't* measure would have to be [10]. Of everything I measured, distance matters most here. A hidden factor just as strong would cut the combined gap from 4.1 to 3.2 points, with the interval still below zero. It would take about three times that before I couldn't claim a gap.

**The second check lit up in the WSL.** Defenders too far away to arrive also had a gap there, bigger than the main one. It's only 775 passes, but it suggests that part of what I measure is the situation, or the whole team moving up, and not the one defender. But controlling for what the next two defenders did still gives −4.0 points, and so does comparing within the same teams and opponents.

![(a) The gap before the pass and after the touch, raw and adjusted. (b) The main result with one choice changed at a time. Both leagues together.](go3_checks.pdf){width=96%}

The result holds for different running speeds, stricter definitions of going, and 5-, 10- or 15-meter versions of being played through (Figure 3). **It disappears when I only look at the first three seconds** (+0.2 points). Going doesn't seem to stop the quick pass around the corner.

## Practical Application

**On the grass.** The instruction holds up as a default for a nearest defender who can nearly get there. A quick way to judge it: at a 5 m/s run, she covers 5 meters for every second the ball travels. To end up within 3 meters of the receiver, she can start about this far away:

\begin{table}[H]
\centering\small
\caption{A rule of thumb from the running speed and the 3-meter lead, which still needs testing. The offline page \texttt{tool/go\_or\_hold.html} does this for any distance and keeps a clip list.}
\begin{tabular}{@{}lcccc@{}}
\toprule
Pass takes & 0.5 s & 1.0 s & 1.5 s & 2.0 s \\
\midrule
Starting distance & 5.5 m & 8 m & 10.5 m & 13 m \\
\bottomrule
\end{tabular}
\end{table}

**In the film room.** From tracking data, or by eye:

1. Pause when the pass is played. Find the defender nearest to the receiver, and check that she isn't already moving in.
2. Estimate how long the pass takes and use Table 2. Could she have got within 3 meters?
3. If she could and held, tag it. Expect around 11 a match for each team.
4. Let it run for five seconds. Did they get 10 meters past the receiver?

A made-up example: a center back plays a 1.5-second pass into a winger, and your fullback is 9 meters away and flat-footed. She could cover 7.5 meters and be right there at the first touch. If she holds, that's a clip. It isn't automatically a mistake, because she may have seen a runner behind her, but it's worth asking.

**What it doesn't say.** Don't sell it as a way to stop shots. I expected going in the defending third to cut them, and on my planning matches it seemed to (−7 points). On the test matches that was gone. Don't rank teams with it either. Between random halves of a team's matches, go rates barely agreed (correlation 0.17 in the NWSL and 0.37 in the WSL, on all 255 matches).

## Limitations

- **It's an association.** My checks show the comparison isn't perfectly fair, so the true effect could be smaller than the numbers here.
- **Completed passes only.** I can't judge the decision when the pass goes astray, because defenders seem to stop running once they see it. That leaves out balls won before the first touch, and I can't tell which way that cuts.
- **Travel time isn't known at release.** The distance to the receiver and being in reach both depend on it, so a defender has to judge it from how the ball is hit.
- **On camera only.** Both players were visible in 74% of passes.
- **Ball won** rises after going, but I'd said in advance I wouldn't claim it, because it moved in my checks too.
- **One season per league**, and only the matches with event data.

## Conclusion

The old instruction mostly holds up. When an uncommitted defender can nearly get there, going while the ball travels comes with being played through less, in two leagues. The gap is a few points, and some of it may come from the situation and not the choice. So stop the tape when the pass is hit, and ask why she held.

## References {-}

\small

1. FIFA Training Centre. On the training ground with Roger Schmidt: Part 2. July 1, 2025.
2. Lee, M., Jo, G., Hong, M., Bauer, P., & Ko, S.-K. exPress: Contextual valuation of individual players within pressing situations in soccer. MIT Sloan Sports Analytics Conference, 2025.
3. Almona, D., & Rayce, N. Forced Turnover: Evaluating pressing effectiveness in soccer. Carnegie Mellon University, 2025.
4. Harrison, T. Pressing the ball reception can improve high press efficiency. Cambio de Juego, September 12, 2025.
5. Harrison, T. Pressing triggers, orientation & defensive positioning. Cambio de Juego, October 21, 2025.
6. Wu, L. Y., & Swartz, T. B. Evaluation of off-the-ball actions in soccer. *Statistica Applicata*, 35(2), 2023.
7. Narizuka, T., Sakamoto, I., Yamamoto, K., & Yamazaki, Y. Quantifying defensive pressure on the ball carrier in soccer based on minimum arrival time. arXiv:2606.09452, 2026.
8. Chernozhukov, V., et al. Double/debiased machine learning for treatment and structural parameters. *The Econometrics Journal*, 21(1), 2018.
9. Lipsitch, M., Tchetgen Tchetgen, E., & Cohen, T. Negative controls: A tool for detecting confounding and bias in observational studies. *Epidemiology*, 21(3), 2010.
10. Cinelli, C., & Hazlett, C. Making sense of sensitivity: Extending omitted variable bias. *Journal of the Royal Statistical Society: Series B*, 82(1), 2020.
