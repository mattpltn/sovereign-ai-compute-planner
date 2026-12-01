# 0001. Pool applications by weight, not by count

**Status:** accepted, v0.10.1. **Step:** 4 (peak load and pooling). **Code:** `engine/model.py::size_tier`. **Test:** `test_review_fixes_v0101`.

## Problem
Applications do not peak together, so the pooled peak is lower than the sum of the peaks. Until v0.10.0 the pooling factor depended on the number of applications: `D = D_min + (1 - D_min) / sqrt(n)`. Adding small applications lowered D, so the portfolio could be sized below its largest application. A reviewer found a portfolio smaller than the copilot alone.

## Options
1. Keep the count rule and cap it. Hides the problem.
2. Weight the count by size. A dominant application then pools like a single one.
3. Drop pooling. Overstates the need, which favours the API.

## Decision
Option 2. `n_eff = (sum of peaks)^2 / sum of squared peaks`, `D = D_min + (1 - D_min) / sqrt(n_eff)`, and D is never below the largest application's share of the total.

## Consequences
A dominant copilot pools at 0.91 to 1.00 instead of 0.76 in the DRC example. Total GPUs rise by a few units. `D_min = 0.6` is still an assumption (Low confidence) and is listed in the assumptions register.
