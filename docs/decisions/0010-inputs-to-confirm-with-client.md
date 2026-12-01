# 0010. Inputs to confirm with the client (open)

**Status:** open. Raised by the review of v0.11.4. **Step:** 1 and 6. **Defaults:** application volumes in the example portfolio; `cost_per_fte_usd` = 60000, confidence Low. **Test:** `test_scenario_file_labels_its_schema_v0115`.

## What is assumed
Three inputs in the Madagascar example look high or generic and move the result.

The civil-servant copilot has 210,000 users at about 1.1 requests a day. It is the largest application by cost: $0.67M of the $0.97M API total. Court transcription is 470 audio hours per sitting day, which is high for Madagascar. Cost per FTE is one flat figure, US$60,000, for every country. It is a global value and not a local salary, and it drives the staff line of both owned options.

## Why it is not changed
These are example volumes and a global default, not findings. Replacing them with other round numbers would be the same guess. The right fix is the client's own figures: staff headcount and licences for the copilot, court calendars and recording hours for transcription, and the public-sector pay scale for staff.

## What the tool does now
Nothing automatic. The methodology lists these inputs under limitations, and the Madagascar example carries them as defaults that the user can overwrite in the application list and in Setup.

## Still open
A per-country cost per FTE. Staff cost is the part of the owned options that varies most between countries after electricity.
