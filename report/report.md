---
title: "Go While the Ball Travels? Testing a Pressing Instruction in the NWSL and WSL"
fontsize: 11pt
---

<!-- RESULT-DEPENDENT: abstract -->

## The decision

A pass is on its way to an opponent. You are the nearest defender, about ten meters off, and you haven't moved yet. You have roughly a second and a half before the first touch. Do you go now, or hold your position?

Coaches already have an answer. FIFA's training site asks the first defender to "anticipate and engage as the ball is travelling" [1], and you will hear some version of it at most youth sessions. The logic is simple. A ball in the air can't hurt you, so the time it spends traveling is free ground. But going has a cost. A defender who arrives late can be played around, and the space she left is now open. We wanted to know whether the instruction holds up, how close you have to be for it to make sense, and what it actually buys.

That gives a coach something to set (how far off is too far to go?) and an analyst something to clip (the times we held when we could have gone).

## What has been done before

Most pressing work asks whether a press worked. exPress [2] predicts the value of pressing situations, and a student project on SkillCorner data [3] predicts whether a press forces a turnover within five seconds. Both start from presses that happened, so they can't say what holding would have done.

The closest work to ours is by Tom Harrison. Using StatsBomb events, he found that opponents progressed after 7% of presses that arrived with the ball, against 24% when they'd had it for more than two seconds [4]. He later scored eight pressing triggers the same way [5]. Those numbers shaped our question, but they also cover pressed players only, and he notes that tracking data would be needed to go further. Wu and Swartz [6] measure how quickly defenders anticipate, and Narizuka and colleagues [7] measure how long a defender needs to reach the ball. Neither asks whether going was the right call.

We add the missing comparison. For the same kind of pass, at the same distance, what happens when the defender goes and when she holds? In the work we reviewed, we didn't find that tested.

## Data and design

We used SkillCorner tracking (10 frames a second) and event data for the NWSL 2025 and WSL 2024/25. <!-- RESULT-DEPENDENT: match counts -->

The event data gives us two clean moments for every pass. **Release** is when the passer's possession ends. **Touch** is when the receiver's begins. Everything about the situation is measured at release, the decision is what happens between release and touch, and outcomes only count after the touch. So nothing we use to describe the situation could have been caused by the decision, or by how the play ended.

Each case is a completed open-play pass, 0.5 to 3 seconds long. We take the outfield defender nearest to the receiver and keep her if she was 3 to 20 meters away and **hadn't committed yet**, meaning she was moving less than 1 m/s toward or away from the receiver just before release. That last rule matters. A defender already sprinting in isn't making a choice, and 98% of them keep going. Among the uncommitted ones the split is close to even.

- **Go:** she makes up at least 2 m/s of the distance while the ball travels.
- **Hold:** she makes up 1 m/s or less. We leave out the ones in between.
- **In reach:** running at 5 m/s, she would be within 6 meters of the receiver at the first touch (Figure 1).
- **Played through:** within five seconds of the touch, and before losing the ball, the attack controls it 10 meters or more beyond the receiver.

Receivers move, sometimes because a defender is coming. So we measure distance to where the receiver was *heading* at release, not to where she ended up. SkillCorner works from broadcast video, so we also require both players to be on camera rather than filled in.

![The decision. Left, a defender 10.5 m away can get within 3.5 m by the first touch. Right, from 17.5 m she can't. Drawn by hand, not taken from the data.](go1_decision.pdf){width=92%}

### Comparing like with like

Defenders don't go at random. They go when the team is already pressing, when there is cover, and when the pass looks slow. We adjust for 22 things known at release, including distance, flight time, how fast the whole defense was already moving, cover behind the ball, who the defender would leave free, where the receiver is and which way she's moving, SkillCorner's completion probability for the pass, the score and the minute. The main estimate is a plain linear regression, with standard errors that treat each match as one unit. As a check, we repeat it with a doubly robust method built on boosted trees [8].

This is still an observational comparison. If a defender reacted to something the data doesn't record, such as a heavy touch she saw coming, we can't adjust for it. So we looked for a way to catch ourselves out.

### A test we should fail if we're wrong

The ground the attack gained in the five seconds *before* the pass can't be caused by what the defender did after it. If our adjustment works, going and holding should look the same on that measure [9]. <!-- RESULT-DEPENDENT: before the pass -->

### Choosing the rules before seeing the answer

We picked every definition using 50 NWSL matches, wrote them down with our hypotheses, and only then opened the rest. All the results below come from matches we hadn't looked at, and each league is tested on its own.

<!-- RESULT-DEPENDENT: results, coach, limits -->

## References

1. FIFA Training Centre. On the training ground with Roger Schmidt: Part 2. July 1, 2025.
2. Lee, M., Jo, G., Hong, M., Bauer, P., & Ko, S.-K. exPress: Contextual valuation of individual players within pressing situations in soccer. MIT Sloan Sports Analytics Conference, 2025.
3. Almona, D., & Rayce, N. Forced Turnover: Evaluating pressing effectiveness in soccer. Carnegie Mellon University, 2025.
4. Harrison, T. Pressing the ball reception can improve high press efficiency. Cambio de Juego, September 12, 2025.
5. Harrison, T. Pressing triggers, orientation & defensive positioning. Cambio de Juego, October 21, 2025.
6. Wu, L. Y., & Swartz, T. B. Evaluation of off-the-ball actions in soccer. *Statistica Applicata*, 35(2), 2023.
7. Narizuka, T., Sakamoto, I., Yamamoto, K., & Yamazaki, Y. Quantifying defensive pressure on the ball carrier in soccer based on minimum arrival time. arXiv:2606.09452, 2026.
8. Chernozhukov, V., et al. Double/debiased machine learning for treatment and structural parameters. *The Econometrics Journal*, 21(1), 2018.
9. Lipsitch, M., Tchetgen Tchetgen, E., & Cohen, T. Negative controls: A tool for detecting confounding and bias in observational studies. *Epidemiology*, 21(3), 2010.
