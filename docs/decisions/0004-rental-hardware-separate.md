# 0004. Rental and ownership choose their hardware separately

**Status:** accepted, v0.9.21. **Step:** 6 and 7. **Code:** `engine/options.py::_hardware`. **Test:** `test_rental_hardware_chosen_separately_v0921`.

## Problem
In Laos the hyperscaler rental option was the most expensive. A hyperscaler rents an 8-GPU server as one unit, so a small need still paid for eight GPUs. The same hardware was forced on owning and renting.

## Decision
Rental takes the cheapest hardware among all profiles, including a rental-only single H100 (S129). Owning takes the cheapest hardware that can be bought and fits the grid. The rentable unit is a property of each hardware profile (`rental_unit_hyperscaler`: H100 1, H200, B200 and B300 8, GB300 72). A neocloud rents single GPUs.

## Consequences
The Sizing tab shows every candidate profile with its cost and the reason for exclusion. A 70B model needs two H100 per copy (`min_gpus_per_replica`), so large models can still force big units.
