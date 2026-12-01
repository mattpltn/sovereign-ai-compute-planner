# 0002. Owned fleets keep at least two servers

**Status:** accepted, v0.10.1. **Step:** 7 (cost). **Code:** `engine/options.py::evaluate`. **Test:** `test_review_fixes_v0101`.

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

**Open point (review of v0.10.1):** the floor of two is not N+1. Years 1 to 5 of the DRC example run three servers at 85% to 100% of peak, and losing one leaves 67%. The N+1 option over-builds in later years because it adds a spare at the current year's performance without counting that the two-server floor already covers it. To be fixed in v0.11.1.
