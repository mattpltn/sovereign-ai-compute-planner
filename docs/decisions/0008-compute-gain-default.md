# 0008. Compute gain of 25% a year, for hardware only

**Status:** accepted with a flag, v0.9.x. **Step:** 7. **Code:** `engine/options.py::evaluate` (`gain = (1 + g)^(y - 1)`). **Tests:** `test_compute_gain_lowers_rental_and_owned_costs`, `test_compute_gain_default_is_sourced`. **Sources:** S86, S87, S134.

## Decision
A GPU bought or rented in year y does `(1 + g)^(y - 1)` times the work of a year-1 GPU. Default g = 25%, between 18% a year (memory bandwidth) and 40% a year (compute per dollar) in Epoch AI's figures.

## Evidence added in v0.11.7, corrected in v0.11.8
Epoch also reports a slower 2.95-year doubling (about +27% a year) for the top GPU at any time. SemiAnalysis InferenceX gives per-dollar costs at matched interactivity for Llama 3.3 70B (FP8, 8k in and 1k out): B200 does 1.4x to 1.45x the work per dollar of H200 at 45, 76 and 108 tokens per second per user, the points of the tool's Medium profile, and up to 2.2x on a snapshot at higher interactivity (S134). B200 followed H200 by about a year, so a generation step is about 25% to 45% a year per dollar. v0.11.7 said 25% was below every figure and quoted 35% to 55% a year from a different model (MiniMax, H100 to B200) that was not opened; both statements were too strong. 25% sits at the low end of the evidence and is not clearly below all of it.

## The gain is per dollar
A review noted that the setting was described as work per GPU at the same price, while newer GPUs rent and sell for more. The arithmetic was already per dollar: the engine charges the year-1 price for a year-1 equivalent. The label and the methodology now say so, and say that GPU counts and kW in later years are year-1 equivalents. A literal fleet in year 8 would be different, hotter and dearer GPUs. The sensitivity table now has a 40% row.

## Consequences
It drives the owned and rental totals heavily. In the DRC example (v0.11.1), at 0% GPU rental rises from $6.23M to $8.99M and own + colocation from $6.65M to $7.48M. The Costs tab shows 0%, 10%, the default and 40%. 18% is the defensible conservative alternative and has not been adopted.
