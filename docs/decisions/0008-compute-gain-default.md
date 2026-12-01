# 0008. Compute gain of 25% a year, for hardware only

**Status:** accepted with a flag, v0.9.x. **Step:** 7. **Code:** `engine/options.py::evaluate` (`gain = (1 + g)^(y - 1)`). **Tests:** `test_compute_gain_lowers_rental_and_owned_costs`, `test_compute_gain_default_is_sourced`. **Sources:** S86, S87.

## Decision
A GPU bought or rented in year y does `(1 + g)^(y - 1)` times the work of a year-1 GPU. Default g = 25%, between 18% a year (memory bandwidth) and 40% a year (compute per dollar) in Epoch AI's figures.

## Consequences
It drives the owned and rental totals heavily. In the DRC example, at 0% rental rises from $5.66M to $9.28M and own + colocation from $5.78M to $6.61M. The Costs tab shows 0%, 10% and the default. 18% is the defensible conservative alternative and has not been adopted.
