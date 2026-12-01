# 0007. Owned servers are kept for the horizon unless selling is cheaper

**Status:** accepted, v0.9.18 (10-year life) and v0.9.13 (retirement of redundant servers). **Step:** 7. **Code:** `engine/options.py::evaluate`. **Tests:** `test_resale_at_auction_and_auto_policy`, `test_out_of_warranty_servers_retired_when_redundant`.

## Decision
After the 5-year refresh period the tool runs both policies, keep (out of warranty, with maintenance at twice the warranty rate) and sell (5% of the purchase price at auction), and uses the cheaper (`server_end_policy: auto`). `server_life_years` is 10, so a server and its rack last the whole horizon. Out-of-warranty servers are retired when newer ones make them redundant.

## Consequences
The 5% resale value and the 2x maintenance multiplier are Low confidence assumptions. They matter less than the compute gain (decision 0008).
