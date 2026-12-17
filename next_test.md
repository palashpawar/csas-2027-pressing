# The next test: is 3 meters the right cut-off? Locked December 17, 2026

In the main results, the gap between going and holding was concentrated where the defender could get within 3 meters of
the receiver by the first touch. We noticed that after seeing the results, so it needs new matches. This page fixes the
test before we look at any.

**Matches.** Every NWSL 2025 and WSL 2024/25 match not among the 255 already used. On the day this was written 66 were
missing their event data, and one of those had just been released. We have not opened it.

**When.** Once: when all 66 are out, or on January 10, 2027, whichever comes first, and only with at least 50 new
matches. With fewer, the cut-off stays a lead and we say so. `scripts/10_new_matches.py` refuses to run on fewer than 50
matches, or a second time.

**Definitions.** The same as `analysis_plan.md`, except that "close" means at most 3 m short at the first touch, not 6.

**Two claims, judged separately,** both leagues together. Each needs its 95% interval below zero twice: with the original
controls, and with ground gained before the pass added as a control, because that check did not come back at zero before.

1. *Going helps when close.* In close cases, going lowers the chance of being played through.
2. *3 meters is the dividing line.* The close estimate is lower than the one from 3 to 6 m short.

If only the first holds, we say going helps when close and that the dividing line is still unproven.

**Also reported, whatever it shows.** Each league with at least 10 new matches.

**What to expect.** On the 205 test matches the close estimate was -6.2 points [-8.4, -4.0]. With 50 new matches the
interval would be about 4.4 points either side, so claim 1 would be confirmed about four times in five if the
gap is really that size. Claim 2 is much harder: even if the difference is as big as it looked, we would miss it about
two times in three.
