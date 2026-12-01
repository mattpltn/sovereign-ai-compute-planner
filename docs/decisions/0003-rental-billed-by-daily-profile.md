# 0003. GPU rental is billed from a daily profile, with operations costs

**Status:** accepted, v0.9.19 and v0.10.1; whole-unit rounding added in v0.11.1. **Step:** 7 (cost). **Code:** `engine/options.py::_billed_hours`, `_on_demand_utilisation`. **Tests:** `test_rental_carries_operations_costs`, `test_review_fixes_v0101`, `test_on_demand_fleet_rounds_up_to_whole_rentable_units_v0111`.

## Problem
GPU rental looked oddly cheap. Reserved GPUs absorbed peaks for free, and rental carried no operations cost. The comparison with the API was not like for like: if the API delivers one billion tokens, rented GPUs must deliver the same.

## Options
1. Reserve the peak all year (24/7). Safe, but expensive for office-hours workloads.
2. Bill on demand as the larger of an always-on floor and the work. Optimistic: the floor absorbs peaks.
3. Bill from a daily profile: a busy window, the rest of the day, inactive days, with utilisation capped by burst and SLA headroom. Add the operations a renter still carries: staff, serving software licence, cloud overhead.

## Decision
Option 3 for on-demand, option 1 kept as a Setup choice. Operations: 1 FTE plus 1 per 200 GPUs, NVIDIA licence $4,500 per GPU-year (zero with open source), 10% cloud overhead. All three are Low confidence.

## Consequences
The cost of reserving the rented peak all year is shown separately as a sensitivity ($9.91M in the DRC example at v0.11.1).

**Review of v0.10.1 and the fix (v0.11.1).** The busy-window fleet was not rounded up to whole rentable units: a window demand of 8.2 GPUs billed 8.2 where a hyperscaler 8-GPU server rents as 16. The fleet is now rounded up to whole rentable units and whole model copies (a 70B model needs 2 H100, so rented H100 fleets are even). DRC GPU rental went from $5.66M to $6.23M.
