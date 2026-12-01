# 0009. API price decline of 20% a year (open)

**Status:** open. Raised by the review of v0.10.1. **Step:** 7 and 8. **Default:** `api_price_decline` = 0.20, confidence Low. **Sources:** S82, S83, S135, S137. **Test:** `test_api_decline_grid_and_break_even_v0111`.

## What is assumed
The API option's price per token falls 20% a year. S82 and S83 measure the price of a fixed capability (it falls roughly 10x a year), not the list price of a given model. The note on the default says clients move to newer models, so 20% is a conservative planning value. A hyperscaler list price for a given model can stay flat for a long time.

## Why it matters
In the DRC example it decides the winner. Present value of the API over 10 years (v0.11.1): $9.28M at 0%, $6.16M at 10%, $4.31M at 20%. GPU rental is $6.23M and own + colocation $6.65M. The API is cheapest only above 9.7% a year.

## Evidence added in v0.11.7, corrected in v0.11.8
Epoch's "plunging price of thought" (September 2026) finds the cost of a fixed performance level falling about 13x a year, with a range of 9x to 900x by milestone (S135). That is the price of a capability, not the bill for a named model. A paper on token prices (S137) fits list input prices by tier: economy (under $0.5 per million tokens) has a half-life of 1.10 years and mid ($0.5 to $5) of 1.55 years, about 47% and 36% a year, with weak fits (R2 of 0.19 and 0.31). The flagship band has a 3.59-year half-life with an R2 of 0.03, which the paper says is not a meaningful rate. The tiers are price bands, not one model over time. So 20% is conservative for the economy and mid tiers and unmeasured for the flagship tier, which is the one the tool's frontier reference prices.

Cost per task (S136, S138) does not change the ranking. The API, rental and owned options run the same model at the same tokens per request, so the comparison is like for like. Token use matters when a client would choose a different API model: the frontier reference already shows the scale ($1.71M against $0.97M in the Madagascar example).

## Not the same bet as compute gain
Compute gain (decision 0008) is hardware only. API price decline also includes cheaper models and competition, which hosted options do not get while they serve a fixed model. The two are therefore shown side by side, not merged into one setting.

## Done in v0.11.1
The Costs tab shows API decline against compute gain as a grid and prints the break-even decline next to the winner, found by bisection on the engine. The step 8 page of this site shows the same grid for the worked example.

## Still open
The default itself. 20% a year is Low confidence and rests on sources that measure a fixed capability, not the list price of a given model. A client who expects to stay on one model should test the API at 0%.
