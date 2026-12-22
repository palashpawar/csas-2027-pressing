---
title: "The Second Before the First Touch: When Defenders Go and When They Hold"
fontsize: 11pt
indent: true
abstract: |
  Coaches tell the nearest defender to close down while the ball is still traveling. I compared going with holding on 14,342 passes from 205 NWSL and WSL matches I had set aside for the test. When a defender in reach went, the attack played through within five seconds less often: 2.5 percentage points less in the NWSL and 4.2 less in the WSL, from 32% when she held. Both leagues met the rule I wrote in advance, the NWSL only just. Under a stricter definition the NWSL interval includes zero, and two checks that should have come back at zero didn't. So this is an association, and part of it may be defenders choosing their moments. Two patterns I found afterwards matter most for film review: within reach, the gap is clearest when she could nearly arrive, and it sits on her own side of the receiver, where I expected going to leave a hole.
---

## Introduction

A pass is on its way to an opponent. You are the nearest defender, about seven meters off. You have a bit over a second before the first touch. Do you go now, or hold your position?

Coaches already have an answer. FIFA's training site asks the first defender to "anticipate and engage as the ball is travelling" [1]. But going has a cost: the space you leave is now open (Figure 1). So my question is this: when a defender could close down an opponent before the first touch, what happens when she goes compared with when she holds?

![The same moment, two choices. White circles are attackers, filled ones defenders. Drawn by hand, using typical distances.](go1_decision.pdf){width=98%}

## Related Work

Most pressing research starts from presses that happened. Some studies value presses or predict how they end [2, 3, 4], and others turn a defender's arrival time into a measure of pressure [5, 6]. None of them compares a defender who went with one who could have gone and didn't.

The closest work is Tom Harrison's. In StatsBomb events, opponents progressed after 7% of presses that arrived with the ball, against 24% when they'd had it for over two seconds [7]. But that covers pressed players only. I add the missing side: the same kind of pass, at the same distance, when the defender held.

## Data and Methods

### Data and Definitions

I used SkillCorner tracking (10 frames a second) and event data for 161 NWSL 2025 matches and 94 WSL 2024/25 matches, with 139,055 completed passes I could measure.

**Release** is when the passer's possession ends, and **touch** is when the receiver's begins. The decision happens between them. The situation is measured at release, except for the pass's travel time, and outcomes only count after the touch.

Each case is a completed open-play pass lasting 0.5 to 3 seconds. I take the outfield defender nearest to the receiver and keep her if she was 3 to 20 meters away and *uncommitted*: moving less than 1 m/s toward or away from the receiver just before release.

- **Go:** she makes up at least 2 m/s of the distance while the ball travels.
- **Hold:** she makes up 1 m/s or less. I leave out the ones in between.
- **In reach:** running at 5 m/s, she'd be within 6 meters at the touch. About half go.
- **Played through:** within five seconds of the touch, and before losing the ball, the attack controls it 10 meters or more beyond where the receiver was heading.

To time that last one, I follow the player on the ball frame by frame until she is that far on. A pass in the air counts only once a teammate controls it, and a missing frame is filled with a straight line. I use where the receiver was *heading* at release because her later movement may be a response to the defender. Both players must be on camera.

### Adjusting for Context

Defenders don't go at random. I adjust for 22 things, including distance, travel time, how the defense was already moving, cover, who she would leave free, the receiver's position and movement, the difficulty of the pass, the score and the minute. The main estimate is a linear regression,

$$Y_i = \alpha + \beta\,\mathrm{Go}_i + \mathbf{X}_i^{\top}\boldsymbol{\gamma} + \varepsilon_i,$$

\noindent where $Y_i$ is 1 if pass $i$ was played through, $\mathbf{X}_i$ holds the controls, and $\beta$ is the gap I report. Standard errors are clustered by match. I repeat it with a doubly robust method built on boosted trees, always fitted on other matches [8].

I left out what happens after the decision, such as teammates' later runs, because going may cause it. I can't adjust for what the data doesn't record, like a coach's instructions. So I added two checks that should come back near zero if the comparison is fair [9]. The first is whether the attack had gained 10 meters or more in the five seconds *before* the pass. The second repeats the comparison for defenders 16 to 35 meters away, who can't arrive by the touch.

### What Was Set in Advance

I picked every definition using 50 NWSL matches, wrote them down with my hypotheses, and only then ran the analysis on the rest: 111 NWSL matches and all 94 from the WSL. Every result below comes from those 205. (I had used the NWSL events, and tracking from two of these matches, for an earlier question.)

A league counted as confirmed if its adjusted interval was entirely below zero, and if the ground gained before the pass didn't show a gap in that same direction. The far defenders were only a warning light, because they can still arrive within the five seconds.

After seeing the results I ran a second round of tests, marked exploratory. I also corrected my own code, which had counted any possession that *began* within five seconds, even if the ball got 10 meters past later. Fixing it changed 2.4% of the cases and took the combined gap from −4.1 to −3.4. The definitions didn't change (`corrections.md`).

## Results

### Main Result

In both leagues the attack played through less often when the defender went, and both meet the rule (Table 1). The NWSL only just does.

\begin{table}[H]
\centering\small
\caption{Going minus holding on the 205 test matches, in percentage points, with 95\% intervals. When defenders in reach held, the attack played through 32\% of the time in both leagues.}
\begin{tabular}{@{}lrlrl@{}}
\toprule
 & \multicolumn{2}{c}{NWSL} & \multicolumn{2}{c}{WSL} \\
\cmidrule(lr){2-3}\cmidrule(l){4-5}
 & Gap & 95\% interval & Gap & 95\% interval \\
\midrule
\multicolumn{5}{@{}l}{\textit{Set in advance}} \\
\quad Raw, no adjustment & −1.8 & & −2.9 & \\
\quad \textbf{Adjusted (main result)} & \textbf{−2.5} & \textbf{[−4.9, −0.1]} & \textbf{−4.2} & \textbf{[−7.0, −1.5]} \\
\quad Boosted trees & −3.8 & [−6.4, −1.2] & −6.2 & [−9.2, −3.3] \\
\quad Out of reach & +1.1 & [−3.8, +6.0] & −2.8 & [−8.7, +3.1] \\
\quad Shot against, defending third & −1.8 & [−6.4, +2.8] & −0.1 & [−4.7, +4.5] \\
\addlinespace
\multicolumn{5}{@{}l}{\textit{Checks, should be near zero}} \\
\quad Ground gained before the pass & +4.9 & [+2.5, +7.3] & +7.9 & [+5.1, +10.6] \\
\quad Too far away to arrive & −3.9 & [−11.3, +3.5] & −11.7 & [−20.3, −3.1] \\
\addlinespace
\multicolumn{5}{@{}l}{\textit{Exploratory}} \\
\quad Stricter version & −2.0 & [−4.6, +0.7] & −3.7 & [−6.6, −0.8] \\
\quad Could get within 3 m & −5.4 & [−8.4, −2.3] & −5.8 & [−8.7, −2.8] \\
\midrule
Passes in reach & 7,333 & & 7,009 & \\
\bottomrule
\end{tabular}
\end{table}

It's a modest gap. A team holds in reach about 17 times a match on camera and gets played through on about 6 of those. If the whole gap came from the decision, always going would save less than one.

Two hypotheses failed. Going in the defending third didn't cut shots, and I couldn't show a smaller gap out of reach.

### Testing the Result

**Other choices.** Figure 2 repeats the comparison in other ways. The gap survives most of them. The clearest exception is the first three seconds after the touch, where there's no gap overall. It's there when she could get within 3 meters (−2.0 [−3.8, −0.3]) and reversed when she'd be later than that (Section 4.3).

**A stricter version.** Some holds were defenders backing off. And defenders who went were often already drifting to where the receiver was heading, by 1.1 standard deviations more than those who held. Weighting the two groups until they match gives −3.5. The stricter version drops the holds that backed off and the cases too close to count as going, and controls for how everyone was already moving. I had written that I'd cut the claim back if either interval touched zero. The NWSL's does, so the claim I stand behind is the WSL's. That doesn't mean the leagues differ: in the main comparison the difference is 1.8 points [−1.8, +5.4]. Keeping only defenders who were nearly standing still, about half the passes, leaves −1.8 for both leagues together, and that includes zero too [−4.3, +0.6].

**The checks.** Neither came back at zero. Defenders who went were more often facing an attack that had just gained ground. That passes my rule, because it points the other way from the result, and controlling for it changes little where I could measure it (−4.1 to −3.9).

The far defenders are the bigger problem. They couldn't arrive by the touch, yet in the WSL their gap is −11.7, larger than the main result. It suggests that defenders go at moments that already differ in ways I didn't measure, which could explain some or all of the main gap. Controlling for movement made it bigger, and it doesn't look like the whole team moving up, because distant teammates' speed predicted almost nothing. I'd also said I would credit the individual defender only if the gap faded with distance, and I couldn't show that (−2.7 points [−8.2, +2.4]). This is the main reason I call the result an association.

A hidden factor as strong as distance, the strongest thing I measured, would cut the combined gap from 3.4 to 2.5 points [10]. At twice that strength, the interval would include zero.

![Both leagues together, with 95% intervals. The shaded band is the main result. Overlap weights, guessed pass time and the stricter version are exploratory.](go2_checks.pdf){width=96%}

### How Close Is Close Enough

Within reach, the closer she could get, the wider the gap (Figure 3). When she could get within 3 meters it is over 5 points in both leagues, and the stricter version barely moves it (−5.6 and −5.4). From 3 to 6 meters short, the curve puts it 3.8 points smaller [1.8, 5.8], and that group on its own shows no gap (+0.1 [−3.1, +3.3]).

I noticed 3 meters in the results, so I checked whether it's a real line. I can't tell. A step at 3 meters fits no better than a steady slope, and when I resampled the matches the best cut-off moved anywhere from −0.8 meters (arriving early) to 7.8. So 3 meters is only a round number. The WSL curve dips again far out, which matches the failed check and isn't a reason to chase.

![The adjusted gap, with 95% bands, drawn where passes were common. Bars count passes. Exploratory.](go3_distance.pdf){width=98%}

Arriving late may have its own cost. When defenders went but would be 3 to 6 meters short, the attack got past within three seconds *more* often (+6.3 points [+3.8, +8.9]), evening out by five. Boosted trees agree only in the NWSL, so it's just a lead.

### Where the Attack Gets Through

I expected going to open the space she left, and wrote that down before looking. I didn't find it (Figure 4). Out of 100 holds, about 14 were played through on the defender's own side and 18 on the other. When she went, her side dropped by 4.6 points [3.1, 6.1] and the other barely moved (+1.4 [−0.2, +3.0]). So the other side's *share* grows, mostly because hers got quieter.

![Where the attack got through, for defenders starting at least 2 m to one side of the receiver. "Her side" is the side she started on, not the exact spot she left. The left side combines both leagues.](go4_side.pdf){width=94%}

Maybe she holds *because* she sees a runner. Defenders did go less often with an attacker ahead in their lane (47% against 62%), but controlling for it left the drop at 4.5 points. But the drop in that lane is even bigger for the far defenders (−12.2, against −2.9 in reach), so this shows where the attack got through, not that she's the reason.

## Practical Application

**On the grass.** Going has the most support when the defender can nearly get there (Table 2). More than 3 meters short, neither choice clearly wins.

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

Five meters a second is a yardstick. Defenders in this group who went closed at about 2.7 m/s and were typically 4 meters away at the touch.

**In the film room.** The offline page `tool/go_or_hold.html` does the math and keeps a clip list.

1. Pause when the pass is hit. Find the nearest defender who isn't already closing in.
2. Could she have got within 3 meters? If she held, tag it. Expect around 11 a match for each team.
3. Let it run for five seconds. Did they get 10 meters past the receiver, and on which side?

Look for close holds that were played through, goes that were always going to be late, and one side giving way again and again. A held clip isn't automatically a mistake, and most weren't played through.

**What it doesn't say.** It doesn't show that turning holds into presses would help, or that going prevents shots. It can't rank teams: between random halves of a team's matches, go rates barely agreed. Nor could I find a situation where holding was reliably better, out of five I tested.

## Limitations

- **It's an association.** The true effect could be smaller, or zero.
- **Completed passes, on camera.** Balls won before the touch are missing, and so are the 26% of passes where I couldn't see both players. I can't tell which way that cuts.
- **Travel time isn't known at release.** Predicting it gives a similar gap (−4.6), but a defender has to judge it by eye.
- **One season per league.** The 3-meter pattern needs new matches. That test is already fixed (`next_test.md`), but too few have been released.

## Conclusion

When a defender could nearly get there, going while the ball traveled came with being played through less often in both leagues, and I didn't find the hole it's supposed to leave behind her. How much of it is the decision itself, I can't say: the NWSL evidence is thin, and the far defenders suggest that some of this is players picking their moments well. It still matters, because a press that didn't happen never shows up in a count of presses. The data can find those moments. The video and the player have to explain them. So stop the tape when the pass is hit, and ask why she held.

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
