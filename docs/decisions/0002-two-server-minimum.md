# 0002. Owned fleets keep at least two servers

**Status:** accepted, v0.10.1; the N+1 rule fixed in v0.11.1. **Step:** 7 (cost). **Code:** `engine/options.py::evaluate`. **Test:** `test_review_fixes_v0101`.

## Problem
After the first servers were replaced by newer, faster ones, the DRC example ran on a single server in years 6 to 9. One server is a single point of failure for a national platform.

## Options
1. One server when one is enough. Cheapest, no tolerance for a hardware failure.
2. A minimum of two servers (`min_servers_owned`).
3. Full N+1 on top of the need (the Setup option, off by default).

## Decision
Option 2 as the floor. N+1 stays a separate Setup option.

## Consequences
The reason is hardware failure: a failed GPU server can take weeks to replace. It is not power: outages are covered by UPS and generators in the facility costs, and a second server does not help there. Rental keeps one unit, because a cloud provider replaces a failed instance in minutes.

**Review of v0.10.1 and the fix (v0.11.1).** The floor of two is not N+1. Years 1 to 5 of the DRC example run three servers at 85% to 100% of peak, and losing one leaves 67%. The N+1 option was also broken: it added a spare at the current year's performance on top of the need, without counting that the two-server floor already covers it, so year 10 built 146.6 GPU-equivalents for a need of 29.3 (own + colocation $8.68M, own data centre $11.56M). N+1 now means the fleet still meets the need after losing its largest server. It stays off by default. Tests: `test_review_fixes_v0101`, `test_n_plus_one_covers_the_loss_of_the_largest_server_without_overbuilding_v0111`.
