---
title: "The Second Before the First Touch: When Defenders Go and When They Hold"
fontsize: 11pt
indent: true
abstract: |
  Coaches tell the nearest defender to close down while the ball is still traveling. I compared going with holding on 14,342 passes from 205 NWSL and WSL matches I had set aside for the test. When a defender in reach went, the attack played through less often: 3.1 percentage points less in the NWSL and 5.0 less in the WSL, from about 34% when she held. Both leagues passed the rule I wrote in advance. Then I tried to break it. Under a stricter definition the WSL gap held and the NWSL gap became uncertain, and two checks that should have come back at zero didn't. So this is an association, not proof. Two patterns I found afterwards matter most to a coach. The gap is clearest when she could get within about 3 meters, and it sits on her own side of the receiver, where I expected going to leave a hole.
---

## Introduction

A pass is on its way to an opponent. You are the nearest defender, about seven meters off. You have a bit over a second before the first touch. Do you go now, or hold your position?

Coaches already have an answer. FIFA's training site asks the first defender to "anticipate and engage as the ball is travelling" [1]. A ball on its way can't hurt you yet, so its travel time is free ground. But going has a cost: the space you leave is now open (Figure 1). I wanted to know whether the instruction holds up, how close you have to be, and what it gives away.

![The same moment, two choices. White circles are attackers, filled ones defenders. The scene is drawn by hand. Her distances are the typical ones for defenders who went when they could get close.](go1_decision.pdf){width=98%}

## Related Work

Most pressing research starts from presses that happened. exPress [2] values pressing situations, a student project on SkillCorner data [3] predicts which presses force a turnover, and Song and colleagues [4] predict how high presses end from the shape of both teams. Bekkers [5] and Narizuka and colleagues [6] turn a defender's arrival time into a measure of pressure. None of them compares a defender who went with one who could have gone and didn't.

The closest work is Tom Harrison's. Using StatsBomb events, he found that opponents progressed after 7% of presses that arrived with the ball, against 24% when they'd had it for more than two seconds [7]. But those numbers cover pressed players only, and he notes that going further needs tracking data.

I add the missing side. For the same kind of pass, at the same distance, what happens when the defender goes and when she holds? In the work I reviewed, I didn't find that tested.

## Data and Methods

### Data and Definitions

I used SkillCorner tracking (10 frames a second) and event data for the NWSL 2025 and WSL 2024/25: 255 matches with both, 161 from the NWSL and 94 from the WSL, and 139,509 completed passes of the right length.

**Release** is when the passer's possession ends, and **touch** is when the receiver's begins. The decision happens between them. Everything about the situation is measured at release, except how long the pass takes, and outcomes only count after the touch.

Each case is a completed open-play pass lasting 0.5 to 3 seconds. I take the outfield defender nearest to the receiver and keep her if she was 3 to 20 meters away and *uncommitted*: moving less than 1 m/s toward or away from the receiver just before release. She may still be moving sideways.

- **Go:** she makes up at least 2 m/s of the distance while the ball travels.
- **Hold:** she makes up 1 m/s or less. I leave out the ones in between.
- **In reach:** running at 5 m/s, she'd be within 6 meters at the touch. About half go.
- **Played through:** within five seconds of the touch, and before losing the ball, the attack controls it 10 meters or more beyond the receiver.

Receivers move, sometimes because a defender is coming, so I measure distance to where the receiver was *heading* at release. SkillCorner works from broadcast video, so I also require both players to be on camera.

### Adjusting for Context

Defenders don't go at random. I adjust for 22 things, including distance, travel time, how fast the defense was already moving, cover behind the ball, who the defender would leave free, where the receiver is and which way she's moving, how hard the pass was to complete, the score and the minute. The main estimate is a linear regression,

$$Y_i = \alpha + \beta\,\mathrm{Go}_i + \mathbf{X}_i^{\top}\boldsymbol{\gamma} + \varepsilon_i,$$

\noindent where $Y_i$ is 1 if pass $i$ was played through, $\mathbf{X}_i$ holds the controls, and $\beta$ is the gap I report. Standard errors are clustered by match. I repeat it with a doubly robust method built on boosted trees, always fitted on other matches [8].

I left out what happens after the decision, such as teammates' later runs, because going may cause it. What I can't adjust for is anything the data doesn't record, like a coach's instructions or a heavy touch she saw coming. So I added two checks that should come back at zero if the comparison is fair [9]: ground the attack gained in the five seconds *before* the pass, and defenders 16 to 35 meters away, who can't arrive in time.

### What Was Set in Advance

I picked every definition using 50 NWSL matches, wrote them down with my hypotheses, and only then ran the analysis on the rest: 111 NWSL matches and all 94 from the WSL. Every result below comes from those 205. (I had used the NWSL event data, and tracking from two of these matches, for an earlier and different question.) Later I planned a second round to attack my own result. It is exploratory, and I mark it that way.

## Results

### Main Result

In both leagues, the attack played through less often when the defender went (Table 1). Boosted trees give slightly bigger gaps. The raw gaps are smaller, so the adjustment isn't what creates the result.

\begin{table}[H]
\centering\small
\caption{Going minus holding on the 205 test matches, in percentage points, with 95\% intervals. When defenders in reach held, the attack played through 34\% of the time in both leagues.}
\begin{tabular}{@{}lrlrl@{}}
\toprule
 & \multicolumn{2}{c}{NWSL} & \multicolumn{2}{c}{WSL} \\
\cmidrule(lr){2-3}\cmidrule(l){4-5}
 & Gap & 95\% interval & Gap & 95\% interval \\
\midrule
\multicolumn{5}{@{}l}{\textit{Set in advance}} \\
\quad Raw, no adjustment & −2.7 & & −4.1 & \\
\quad \textbf{Adjusted (main result)} & \textbf{−3.1} & \textbf{[−5.6, −0.5]} & \textbf{−5.0} & \textbf{[−7.7, −2.3]} \\
\quad Boosted trees & −4.2 & [−6.9, −1.6] & −7.1 & [−10.0, −4.1] \\
\quad Out of reach & −0.4 & [−5.2, +4.4] & −4.2 & [−10.1, +1.8] \\
\quad Shot against, defending third & −1.8 & [−6.4, +2.8] & −0.1 & [−4.7, +4.5] \\
\addlinespace
\multicolumn{5}{@{}l}{\textit{Checks, should be zero}} \\
\quad Ground gained before the pass & +3.4 & [+0.6, +6.2] & +6.5 & [+3.2, +9.8] \\
\quad Too far away to arrive & −2.6 & [−9.9, +4.7] & −12.0 & [−21.1, −2.9] \\
\addlinespace
\multicolumn{5}{@{}l}{\textit{Exploratory}} \\
\quad Stricter version & −2.7 & [−5.4, +0.1] & −4.3 & [−7.2, −1.3] \\
\quad Could get within 3 m & −6.1 & [−9.3, −2.9] & −6.3 & [−9.3, −3.3] \\
\midrule
Passes in reach & 7,333 & & 7,009 & \\
\bottomrule
\end{tabular}
\end{table}

It's a modest gap. A team holds in reach about 17 times a match on camera and gets played through on about 6 of those. If the whole gap came from the decision, always going would save less than one.

Two hypotheses failed. Going in the defending third didn't cut shots, and I couldn't show that the gap was smaller out of reach.

### Trying to Break It

**Other choices.** Figure 2 redoes the comparison in other ways. The gap survives almost all of them, including different running speeds and comparing within the same teams and opponents. The exception is the first three seconds after the touch, where there's no gap overall. It leans the right way when she could get within 3 meters (−1.7 [−3.4, +0.1]) and the wrong way when she'd be late (Section 4.3).

**A stricter version.** Rereading my definitions, I found soft spots. Some holds were defenders backing off. And defenders who went were often already drifting to where the receiver was heading, by 1.1 standard deviations more than those who held. Weighting the two groups until they match gives −4.2. I also counted only defenders who stood their ground as holding, dropped the ones too close to count as going, and controlled for how she and the defense were already moving. I had written that I'd cut the claim back if either interval touched zero. The NWSL's did, just. So the claim I stand behind is the WSL's, and the NWSL only points the same way.

**The checks.** Neither came back at zero. Defenders who went were more often facing an attack that had just moved up the field. Attacks like that are slightly less likely to play through next, so on the passes where I could measure it, controlling for it changes little (−4.9 to −4.7). Defenders too far away to matter also showed a gap, mostly in the WSL. I couldn't explain it: controlling for movement made it bigger. It doesn't look like the whole team moving up, because the speed of teammates 20 meters or more away predicted almost nothing next to hers. But I'd also said I would credit the individual defender only if the gap faded between close and far, and I couldn't show that (−2.3 points [−7.9, +2.9]). The likeliest reading is that defenders choose their moments in ways I can't see.

**Something I didn't measure.** A hidden factor as strong as distance, the most important thing I did measure, would cut the combined gap from 4.1 to 3.2 points [10]. At three times that strength, the interval would include zero.

![Both leagues together, with 95% intervals. The shaded band is the main result. Overlap weights, guessed pass time and the stricter version came from the second round.](go2_checks.pdf){width=96%}

### How Close Is Close Enough

Within reach, the gap shrinks as the defender gets farther from arriving (Figure 3). When she could get within 3 meters it is about 6 points in both leagues, and the stricter version barely moves it (−6.4 and −5.7). From 3 to 6 meters short, the curve puts it 3.2 points smaller [1.1, 5.3], and that group on its own shows no gap (+0.5 [−2.6, +3.6]).

I noticed 3 meters in the results, so I checked whether it's a real line. It isn't. When I resampled the matches, the best cut-off moved anywhere from 1.2 to 8.3 meters. Within reach, closer looks better, but there's no magic number. The WSL curve bends down again far out, which matches the failed check, so I wouldn't read it as a reason to chase.

![The adjusted gap at every distance, with 95% bands. Bars count passes. Exploratory.](go3_distance.pdf){width=98%}

Arriving late may have its own cost. When defenders went but would be 3 to 6 meters short, the attack got past within three seconds *more* often (+5.9 points [+3.3, +8.4]), and it evened out by five. Boosted trees agree in the NWSL but not in the WSL, so it's only a lead.

### What Going Gives Away

I expected going to open the space she left, and wrote that down before looking. The opposite happened. Figure 4 splits every play through by the side of the receiver it went past. On the defender's own side it dropped by 5.1 points [3.6, 6.6]. On the other side it barely moved (+1.2 [−0.4, +2.9]).

![Where the attack got through, for defenders starting at least 2 m to one side of the receiver. Left, both leagues, when she held. Right, the adjusted change when she went.](go4_side.pdf){width=94%}

Maybe she holds *because* she sees a runner coming down her side. Defenders did go less often with an attacker ahead of them there (47% against 62%), but controlling for it left the drop at 5.3 points. Defenders too far away show a similar pattern, though, so this isn't proof either.

## Practical Application

**On the grass.** Go early when you can nearly get there. If you'd be more than 3 meters short, neither choice clearly wins. Table 2 turns the 3-meter lead into starting distances.

\begin{table}[H]
\centering\small
\caption{The farthest she can start and still get within 3 meters at 5 m/s.}
\begin{tabular}{@{}lcccc@{}}
\toprule
Pass takes & 0.5 s & 1.0 s & 1.5 s & 2.0 s \\
\midrule
Starting distance & 5.5 m & 8 m & 10.5 m & 13 m \\
\bottomrule
\end{tabular}
\end{table}

Five meters a second is a yardstick, not a prediction. Defenders who went in this group closed at about 2.7 m/s and were typically 4 meters away at the touch.

**For her teammates.** When she goes, about two thirds of the plays through come on the other side of the receiver, up from 55%. If this holds up, the next defender should cover that side first, not the hole behind the presser.

**In the film room.** The offline page `tool/go_or_hold.html` does the math and keeps a clip list.

1. Pause when the pass is hit. Find the nearest defender and check that she isn't already closing in.
2. Use Table 2. Could she have got within 3 meters? If she held, tag it. Expect around 11 a match for each team.
3. Let it run for five seconds. Did they get 10 meters past the receiver, and on which side?

A held clip isn't automatically a mistake. It's a question for the player.

**What it doesn't say.** Don't sell it as a way to stop shots, and don't rank teams with it: between random halves of a team's matches, go rates barely agreed. I also tested five situations where holding might be the better call, such as cover nearby. None gave a reliable answer.

## Limitations

- **It's an association.** The failed checks mean the true effect could be smaller than the numbers here.
- **Completed passes only.** That leaves out balls won before the touch, and I can't tell which way that cuts.
- **Travel time isn't known at release.** Predicting it from the start of the pass gives a similar gap (−5.3), but a defender has to judge it by eye.
- **On camera only.** Both players were visible in 74% of passes.
- **One season per league.** The 3-meter lead needs new matches. The rule for that test is already fixed (`next_test.md`), but too few have been released.

## Conclusion

The numbers lean the instruction's way. When a defender can nearly get there, going while the ball travels comes with being played through less, in two leagues, though the evidence is firmer in the WSL. I couldn't find the hole it's supposed to leave behind her. Some of this may be defenders picking their moments well. So stop the tape when the pass is hit, and ask why she held.

## References {-}

\small

1. FIFA Training Centre. On the training ground with Roger Schmidt: Part 2. July 1, 2025.
2. Lee, M., Jo, G., Hong, M., Bauer, P., & Ko, S.-K. exPress: Contextual valuation of individual players within pressing situations in soccer. MIT Sloan Sports Analytics Conference, 2025.
3. Almona, D., & Rayce, N. Forced Turnover: Evaluating pressing effectiveness in soccer. Carnegie Mellon University, 2025.
4. Song, Y., Torricelli, M., & Klein, B. Structural pressure networks and the collective resolution of high-pressing sequences in football. arXiv:2611.39934, 2026.
5. Bekkers, J. Pressing Intensity: An intuitive measure for pressing in soccer. arXiv:2501.04712, 2025.
6. Narizuka, T., et al. Quantifying defensive pressure on the ball carrier in soccer based on minimum arrival time. arXiv:2606.09452, 2026.
7. Harrison, T. Pressing the ball reception can improve high press efficiency. Cambio de Juego, September 12, 2025.
8. Chernozhukov, V., et al. Double/debiased machine learning for treatment and structural parameters. *The Econometrics Journal*, 21(1), 2018.
9. Lipsitch, M., Tchetgen Tchetgen, E., & Cohen, T. Negative controls: A tool for detecting confounding and bias in observational studies. *Epidemiology*, 21(3), 2010.
10. Cinelli, C., & Hazlett, C. Making sense of sensitivity: Extending omitted variable bias. *Journal of the Royal Statistical Society: Series B*, 82(1), 2020.
