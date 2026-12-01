# 0009. API price decline of 20% a year (open)

**Status:** open. Raised by the review of v0.10.1. **Step:** 7 and 8. **Default:** `api_price_decline` = 0.20, confidence Low. **Sources:** S82, S83.

## What is assumed
The API option's price per token falls 20% a year. S82 and S83 measure the price of a fixed capability (it falls roughly 10x a year), not the list price of a given model. The note on the default says clients move to newer models, so 20% is a conservative planning value. A hyperscaler list price for a given model can stay flat for a long time.

## Why it matters
In the DRC example it decides the winner. Present value of the API over 10 years: $9.52M at 0%, $6.33M at 10%, $5.26M at 15%, $4.43M at 20%. GPU rental is $5.66M and own + colocation $5.78M. The API is cheapest only above about 13% a year.

## Not the same bet as compute gain
Compute gain (decision 0008) is hardware only. API price decline also includes cheaper models and competition, which hosted options do not get while they serve a fixed model. The two are therefore shown side by side, not merged into one setting.

## To do (v0.11.1)
Add API decline to the sensitivity as a grid with compute gain, and show the break-even decline next to the winner.
