# 0009. API price decline of 20% a year (open)

**Status:** open. Raised by the review of v0.10.1. **Step:** 7 and 8. **Default:** `api_price_decline` = 0.20, confidence Low. **Sources:** S82, S83, S135, S137. **Test:** `test_api_decline_grid_and_break_even_v0111`.

## What is assumed
The API option's price per token falls 20% a year. S82 and S83 measure the price of a fixed capability (it falls roughly 10x a year), not the list price of a given model. The note on the default says clients move to newer models, so 20% is a conservative planning value. A hyperscaler list price for a given model can stay flat for a long time.

## Why it matters
In the DRC example it decides the winner. Present value of the API over 10 years (v0.11.1): $9.28M at 0%, $6.16M at 10%, $4.31M at 20%. GPU rental is $6.23M and own + colocation $6.65M. The API is cheapest only above 9.7% a year.

## Evidence added in v0.11.7
Epoch's "plunging price of thought" (September 2026) finds the cost of a fixed performance level falling about 13x a year, with a range of 9x to 900x by milestone (S135). That is the price of a capability, not the bill for a named model. Token prices of the economy and mid tiers fall about 47% and 36% a year (S137), which is closer to what a client moving to newer models in the same tier would see, and well above 20%. So 20% is conservative for the token price. The offsetting risk is cost per task: a newer reasoning model can cost less per token and more per task, and the tool holds tokens per request fixed (S136, S138). That matters for customs risk and legal research, and is listed under limitations.

## Not the same bet as compute gain
Compute gain (decision 0008) is hardware only. API price decline also includes cheaper models and competition, which hosted options do not get while they serve a fixed model. The two are therefore shown side by side, not merged into one setting.

## Done in v0.11.1
The Costs tab shows API decline against compute gain as a grid and prints the break-even decline next to the winner, found by bisection on the engine. The step 8 page of this site shows the same grid for the worked example.

## Still open
The default itself. 20% a year is Low confidence and rests on sources that measure a fixed capability, not the list price of a given model. A client who expects to stay on one model should test the API at 0%.
