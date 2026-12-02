# Changelog

All notable changes to the Sovereign AI Compute Planner. Format: [Keep a Changelog](https://keepachangelog.com/). Dates are UTC.
Every change to the model, defaults or sources must also update `docs/METHODOLOGY.md` (see `CLAUDE.md`).

## [Unreleased]

## [0.11.11] - 2026-12-02
### Added
- A chart on the Costs tab, "How the cost spreads over ten years": one panel per option, stacked bars by year and by type (hardware, facility, energy, staff, software and maintenance, rental or API), not discounted, same scale in every panel. The engine gains `yearly_by_group` and a test that the groups add up to each yearly cost.

### Removed
- The "From quantities to costs" table on the Costs tab (quantity × unit price for a chosen year). The bill of materials tab and its CSV download keep every line.

## [0.11.10] - 2026-12-02
### Removed
- The "What moves the ranking" section at the end of the Costs tab (API price references, compute gain rows, the API decline by compute gain grid, reserved-peak cost). The user can change the inputs in Setup to see the same results. The headline keeps the API break-even decline and the rental cost at 0% compute gain, and the documentation site still shows the full set for the worked example.

## [0.11.9] - 2026-12-01
### Changed
- The H100 rental profile (P0) now prices the neocloud at $3.10 an hour (Silicon Data H100 index, 1 December 2026, S133) instead of $2.00, and carries its own hyperscaler rates ($4.43 reserved, $7.12 on demand, the AWS and Azure list prices). The default hyperscaler results do not change; neocloud results with the H100 profile rise by about 55%. The hardware profile gains an optional `gpu_hour_usd_hyperscaler` field.

## [0.11.8] - 2026-12-01
### Fixed
- Corrections to 0.11.7 after the sources were opened. The InferenceX per-dollar gain at the tool's own interactivity points is 1.4x to 1.45x for B200 against H200 (up to 2.2x at higher interactivity), not 1.5x to 2.2x, and the 35% to 55% a year figure came from an unopened MiniMax page. The text now says 25% is at the low end of the evidence, not below all of it.
- The cost-per-task limitation no longer says the API is understated. All options run the same model at the same tokens per request, so the ranking is unaffected; token use matters only when a client picks a different API model.
- Silicon Data index: latest reading $3.10 on 1 December 2026; the index page does not state on-demand or contract pricing, and the $2.00 reading of December 2025 is second-hand.
- Token-price paper: the half-lives are for list-price bands with weak fits (R2 0.19 and 0.31), and the flagship band has no meaningful fit (R2 0.03).

## [0.11.7] - 2026-12-01
### Added
- Six sources (S133 to S138): Silicon Data's neocloud H100 index, SemiAnalysis InferenceX per-dollar comparisons, Epoch's "plunging price of thought", two papers on inference and token prices, and Artificial Analysis cost per task.
- A 40% row in the compute-gain sensitivity table.
- Two limitations: the neocloud H100 rate ($2.00) is about a third below the market ($3.04 on 30 November 2026), and tokens per request are fixed, so cost per task is not modelled.

### Changed
- The compute gain is now described per dollar, not per GPU, in Setup, the Costs tab, the methodology and decision 0008. The arithmetic is unchanged; GPU counts and kW in later years are labelled year-1 equivalents. Evidence for the 25% default is extended (Epoch's 27% for top GPUs, InferenceX 35% to 55% a year between generations), and the note says it is conservative.
- Decision 0009 adds the evidence on token price declines (36% to 47% a year for the mid and economy tiers) and on cost per task.

## [0.11.6] - 2026-12-01
### Changed
- The headline always states that GPU rental depends on the compute-gain assumption: the gain set in Setup, the cost of rental at 0% gain and, if it changes, the cheapest option at 0%. In 0.11.5 the sentence appeared only when rental was cheapest or the winner flipped at 0%, so the Madagascar example showed nothing.

## [0.11.5] - 2026-12-01
### Added
- The headline now says when GPU rental depends on the compute-gain assumption: if rental is the cheapest option, or the cheapest option changes when the gain is 0%, it states the gain set in Setup, the cost of rental at 0% and the cheapest option at 0%.
- When N+1 is off, the Costs tab says what share of the peak need is still served if one server fails in the worst year, and that backup power is not costed.
- Decision 0010 (open): inputs to confirm with the client (copilot volume, court audio hours, cost per FTE).

### Changed
- The saved scenario file now carries `schema_version` (the layout of the file, still 0.9) and `app_version`. It said `"version": "0.9"`, which read as the app version. Older files load unchanged.
- The summary CSV writes "spare capacity" where the app does, not 0, for work that runs on spare GPU capacity (court transcription and ID deduplication in the Madagascar example).
- The app footer reads its version from one constant.

## [0.11.4] - 2026-12-01
### Changed
- README rewritten to match the tool: the eight-step calculation with links to the documentation, the four options and the app tabs, layered electricity tariffs and API price references in the data table, current known limits (technology progress assumptions, no mixed option), the documentation commands and the updated layout. Removed the out-of-date "v0.2" title and the "Known gaps (v0.1)" list, which said there was no growth curve and no discounting.

## [0.11.3] - 2026-12-01
### Added
- Download of the documentation for offline reading: a button on the documentation home page and a link in the app footer. The zip (`sovereign-ai-compute-planner-docs.zip`, about 1 MB) opens from a folder or a USB stick with no network, and search works. It carries a READ-ME with its version and date. Built by `docs/build_offline.py` with `mkdocs-offline.yml`; the iframe-worker shim that Material loads from a CDN is vendored in `docs/vendor/` (MIT), and the build fails if the offline copy still reaches the network.

## [0.11.2] - 2026-12-01
### Fixed
- The Documentation link in the footer showed "An internal server error occurred". The app runs in an iframe at `/app_<id>/`, so the relative link `docs/` pointed at `/app_<id>/docs/`, a path the app's service worker answers with an error. The link is now `../docs/`, which reaches `/docs/` next to the app.

## [0.11.1] - 2026-12-01
### Fixed
- N+1 redundancy over-built: it added a whole extra server of the newest generation every year on top of a need the two-server minimum already covered (DRC: own + colocation $8.68M, own data centre $11.56M; year-10 capacity 146.6 GPU-equivalents for a need of 29.3). N+1 now means the fleet meets the need after losing its largest server. Still off by default.
- On-demand rental did not round the fleet up to whole rentable units: a busy-window need of 8.2 GPUs billed 8.2 where an 8-GPU server rents as 16. The fleet is now rounded up to whole rentable units and whole model copies (a 70B model needs 2 H100, so rented H100 fleets are even; the Agriculture example rented 5). DRC GPU rental: $5.66M to $6.23M.
- "Upfront, first year of use" left out the 15% network, storage and security allowance. It now comes from the first-year bill of materials.
- Other-AI workloads (speech, vision, biometrics) were annualised at 365 days with no way to say otherwise. They now take `active_days_per_year` (default 365); the example Court transcription uses 250 sitting days.
- The colocation bill line was labelled "space and power". It is per kW of contracted IT load and excludes metered electricity (a separate line), and is labelled so.
### Added
- Costs, "What moves the ranking": a grid of API price decline (0%, 10%, default) against compute gain, and the API price decline above which the API is the cheapest option (found by bisection on the engine), also shown next to the cheapest option. The two assumptions stay separate settings.
- Methodology: "Follow-up review of the DRC example (v0.11.1)" and a v0.11.1 row in the India example table.
### Changed
- Documentation site regenerated on the fixed engine: worked example, assumptions register and step 8 (API decline grid and break-even). Decision log entries 0002, 0003, 0008 and 0009 updated: the N+1 and whole-unit rental points are resolved.
- Minimum operations staff per owned site (`fte_min`): 2 to 4 FTE (assumption, Low). Platform, security and on-call cover for a national platform needs more than two people. DRC own + own data centre rises by about $0.9M.
- DRC example portfolio, 10-year present value (v0.10.1 in brackets): API $4.31M ($4.43M), GPU rental $6.23M ($5.66M), own + colocation $6.65M ($5.78M), own + own data centre $8.28M ($7.41M). The API is cheapest only if its prices fall more than 9.7% a year.

## [0.11.0] - 2026-12-01
### Added
- Documentation site (`docs/site/`, built with MkDocs Material, published at `/docs/` next to the app): one page per calculation step with the same layout (question, inputs, output, formula, code and tests, worked example, assumptions used, known limits, method text), a worked example that follows the default DRC portfolio through every step, reference pages (application types, defaults, data sources, limitations, annexes, sources) and the changelog.
- Assumptions register (`docs/site/assumptions.md` and `assumptions.csv`): every default with its source, confidence, step, the effect on each option's 10-year total when moved by 20%, and the nearest value at which another option becomes cheapest.
- Decision log (`docs/decisions/`): nine entries (pooling, two-server minimum, rental billing, rental hardware, medium reasoning default, electricity tariff layers, server life, compute gain, API price decline). Two are marked with open points from the review of v0.10.1.
- `docs/build_site.py` generates the site from the method text, the catalogue and the engine; `--check` fails CI when the site is stale or a step names code or a test that no longer exists; `--refresh-example` re-freezes the worked example (`docs/worked_example.json`).
- `docs/steps.yaml` (the shape of each step page, with known limits), `mkdocs.yml`, `requirements-docs.txt`, `tests/test_docs.py`.
- Link to the documentation in the app footer.
### Changed
- Pages workflow also builds the documentation site; the tests workflow runs `python docs/build_site.py --check`.

## [0.10.1] - 2026-12-01
### Fixed
- Pooling: the factor counted applications, so small applications lowered the portfolio peak (DRC year 1 to 2) and the portfolio could be smaller than its largest application (copilot alone 48 rented GPUs, portfolio 40). Now weighted by size (effective number of applications), never below the largest application.
- On-demand GPU rental billed the larger of the GPUs kept running and the work, as if the reserved GPUs absorbed the peaks. Now billed by a daily profile (busy window, rest of the day, inactive days).
- Small-model (8B) throughput was derated twice (ratio of a measured figure, then derated): 1.8-2.4x the 70B model, now 3-4x.
### Added
- Owned options keep at least 2 servers (min_servers_owned, assumption Medium); N+1 adds a spare on top.
- Costs, "What moves the ranking": API cost by price reference, all options at 0%, 10% and the default compute gain, and the cost of reserving the rented peak fleet.
- Example portfolio: the reason for each growth rate, shown under each application.
### Changed
- Sizing table: GPU rental per application is labelled "application alone"; the note explains why the portfolio can rent a different GPU type.
- DRC example portfolio, 10-year present value: API $4.43M (cheapest, unchanged), GPU rental $4.22M to $5.66M, own + colocation $5.32M to $5.78M.

## [0.10.0] - 2026-12-01
### Added
- Tab "3 · Sizing": model and GPUs per application by option (API model name, rented GPUs, owned servers); every GPU profile with the reason it was or was not chosen and its 10-year cost for owning and for renting; requests, tokens and peak load per application (moved from the "for specialists" panel); pooled need, GPUs, servers, rented GPUs and GPU-hours year by year. A one-line answer at the top points to the costs.
- Tab "4 · Bill of materials": what each option acquires, in quantities, for a chosen year (default: peak year): tokens by model size, per-unit API volumes, reserved and on-demand GPU-hours, servers bought, licences, maintenance, staff, energy, colocation kW, data centre built; plus what is in place that year. The servers chart moved here. CSV download of every year.
- Costs: "From quantities to costs", each bill-of-materials line x unit price = cost, per option, for the year chosen.
- Engine: every cost recorded as a bill-of-materials line (quantity, unit, unit price, cost). New test: lines add up to every yearly cost and cost item, across four example portfolios and policies.
- Full calculation (ZIP): file 8_bill_of_materials.csv.
- Model names per size and API reference, for display (defaults: model_names).
### Changed
- Tabs: 1 Setup, 2 Applications, 3 Sizing, 4 Bill of materials, 5 Costs (was 3 Results).
- "Where the money goes" covers owned options with GPU rental for comparison.
- The API price note lists the prices of the reference actually used (was the open-market prices).

## [0.9.23] - 2026-11-30
### Added
- Model size "Medium reasoning (~120B MoE, gpt-oss-120b class)": one 80 GB GPU per copy, throughput measured on InferenceX for H100, H200 and B200 (S132), API prices from Bedrock and the open market (S131), synced from OpenRouter (openai/gpt-oss-120b).
- Results, cost per application: under each application, its model size and the GPUs each option uses (for example "medium reasoning model (~120B) · rent 1 × H100 · own 1 × H200 server").
### Changed
- Process agent and research agent use the medium reasoning model by default (were large reasoning, ~670B, 8 GPUs per copy). Large reasoning stays a choice per application. Hyperscaler GPU rental for the Guatemala example portfolio: $3.93M to $1.74M over 10 years; Laos: $3.93M to $1.12M.

## [0.9.22] - 2026-11-30
### Changed
- Servers chart: one unit for bars and line. The bar is the capacity installed, in year-1 servers, with the number of physical servers in white inside it; the line is the need at the busiest hour, so it never rises above the bar. Before, bars counted servers while the line counted work, so from year 6 two newer servers sat below a need of 5. The dashed capacity line is gone (it is now the bar); the legend sits above the chart.
### Fixed
- Servers sold at the end of the refresh period without a replacement were not labelled: now shown as −N.

## [0.9.21] - 2026-11-30
### Added
- H100 single-GPU rental profile (rental only): H200 throughput x 0.78 (MLPerf v4.0, S130), $2.00 base per GPU-hour, $4.43 reserved and $7.12 on demand at a hyperscaler, matching AWS p5.4xlarge and Azure NC40ads H100 v5 (S129). Not offered for the ~670B model.
- Note under the results: hyperscaler GPU rental is usually not in-country either.
### Changed
- GPU rental picks its own cheapest hardware; the owned options keep theirs. A 50,000-user copilot now rents 2 H100s ($1.12M over 10 years, was $3.93M on a whole 8-GPU server).
- Hyperscaler rental unit per hardware: 1 GPU for H100, 8 for H200 and B200, 72 for a GB300 rack (was 8 for all).
- Rented GPUs never fewer than one copy of the largest model in use: 2 H100 for 70B, 8 H200 or B200 or 4 B300 for ~670B. Also at a neocloud, which could bill one GPU for a model that cannot fit on it.
- Full calculation (ZIP) and assumptions show the rental hardware, unit and minimum.
### Fixed
- Eurostat tariff sync rejected (HTTP 400): the time filter is now the last 6 half-years, with simpler requests tried if a filter is refused, and the API's message is logged. Doing Business 2019 prices synced for 172 countries on 30 November (v0.9.20).

## [0.9.20] - 2026-11-30
### Added
- Electricity tariff by country, from the first available of: Setup, a curated table (COMESA 2026 industrial tariffs for 8 Eastern and Southern African countries S126, Ghana PURC 2025 composite tariffs for 8 West African countries S127, Kazakhstan from GlobalPetrolPrices S20), Eurostat non-household 2-20 GWh excluding VAT (synced, S125), Doing Business 2019 price of electricity (synced, labelled old, S128), the regional median. Until now every country used the $0.15 global default.
### Changed
- Country inputs table: values formatted (20.8M, 93%, $0.099/kWh); outage data older than 2020 shown as not used; share of firms with outages shown when it decides the grid; the tariff actually used and its source, including the default; civil servants and the public employment share, flagged when older than 2015.

## [0.9.19] - 2026-11-30
### Changed
- GPU rental delivers the same tokens at the same service level as the API it is compared with. Hyperscalers rent whole 8-GPU servers (a GB300 as the rack), neoclouds single GPUs (S124). On demand keeps one unit running all year at the reserved price, and bills the hours above it at the on-demand price, divided by the utilisation autoscaling can reach: 1 / (burst x SLA headroom) for interactive applications, 0.45 for the staff copilot, capped at 0.6. It was the hours of work / 0.6, as if the fleet followed every minute of demand.
- Hardware is chosen by the cost of owning; GPU rental is priced on the same GPUs.
### Added
- Operations costs for rented GPUs, also for GPUs the API option rents where no API exists: staff (1 FTE + 1 per 200 GPUs), the serving software licence (none with open source), and 10% cloud overhead (support plan, storage, network, egress; S123). Shown under "Where the money goes" and in the CSV export.
- Sources S123 (AWS support pricing) and S124 (P6-B200 sizes, regions and price).
- Full calculation (ZIP): rentable unit, GPU-hours of work, GPU-hours billed and GPUs rented on average in 4_capacity_by_year.csv; GPU rental cost items (rental, staff, software, cloud overhead) in 5_costs_by_year_and_item.csv; the rental formulas in README.txt.

## [0.9.18] - 2026-11-30
### Changed
- Owned servers kept in service: up to 10 years by default (was 8), the whole horizon, so a kept server is never replaced at end of life within the 10 years. Selling at auction after 5 years is still compared automatically.

## [0.9.17] - 2026-11-30
### Changed
- Servers chart: purchases that replace servers at the end of their life are marked ↻N, separate from additions (+N), and the note explains that a replacement is needed even when use is low, because the smallest unit is one server.

## [0.9.16] - 2026-11-30
### Fixed
- Evidence tab, "Country inputs" and "Global defaults": "Missing optional dependency 'Jinja2'" in the published (Shinylive) app. Shiny renders these tables through pandas styling, which needs Jinja2; it is now in requirements.txt and bundled from the Pyodide distribution.

## [0.9.15] - 2026-11-30
### Changed
- Servers chart: a discreet row under the years shows the share of installed capacity used at the busiest hour (red below 50%), and the note warns when the capacity is mostly idle. (Pushed for 0.9.13 after that release was merged, so it never shipped.)
- Hardware list in order of size and cooling: H200 air, B200 air, B300 liquid, GB300 NVL72 rack last.

## [0.9.14] - 2026-11-30
### Added
- Hardware profile P4, HGX B300 8-GPU, liquid-cooled: liquid cooling in 8-GPU steps, without the 72-GPU rack minimum. 1.9 kW per GPU (S120), $60,000 per GPU (S122), measured B200 throughput with no gain credited. Sources S118-S122.
- Methodology: "Liquid cooling: what it changes", with costs for the three profiles at three scales.
### Changed
- GB300 NVL72 on dense 70B models (class M) is now measured: B200 figures x 1.229, the MLPerf Llama 2 70B per-GPU ratio (S118, S119). It was a derated estimate, which made GB300 look slower than B200 on the copilot.

## [0.9.13] - 2026-11-30
### Fixed
- The note under "Servers installed by year" still said servers were "replaced after 5 years, and never sold". It now states the policy used (kept in service to the end of their life, or sold at auction) and whether it was chosen automatically. Same fix in the export README and the methodology table.
### Changed
- Owned servers past the refresh period are retired, oldest first, as soon as newer servers cover the need on their own (shown as −N on the chart). Before, a year-1 server could keep running a year after one new server had made it redundant, paying double maintenance, licence, power and space.

## [0.9.12] - 2026-11-25
### Added
- Owned servers after the 5-year refresh period: kept in service up to 8 years, or replaced and sold at auction for 5% of their price (S117, assumption). By default the tool takes the cheaper of the two and says which. Results show the auction proceeds as a negative cost.
### Changed
- GPU rental is on demand by default (billed for the hours of work, switched off when not needed); reserved all year remains an option.
- Methodology: the large example is recomputed with these defaults.

## [0.9.11] - 2026-11-25
Price references that match what governments buy, and ownership choices.
### Added
- Setup, "Price references and ownership choices": API prices from a hyperscaler in region (default, S109), the open market (OpenRouter median) or proprietary frontier models with the 10% regional-processing uplift (S110); a negotiated API discount for multi-year commitments (0% by default, S111).
- GPU rental from a hyperscaler (default; reserved 2.216x and on demand 3.56x the neocloud price, S112, S113) or a neocloud; reserved all year or on demand, billed for the hours of work.
- Serving software: NVIDIA AI Enterprise licence (default, $4,500 per GPU per year, S115) or open source with no licence.
- Owned servers kept in service 8 years by default (S114, assumption), out of warranty after 5 with maintenance x2; new servers only when the need exceeds what is installed.
- Option to open idle GPU hours to universities and research, valued at half the neocloud price, with its electricity.
- Results: a note that export controls, sanctions and GPU supply can rule out or delay an option. Methodology: price references, the effect on a large example, the studies that favour owning (S116) and an availability section.
### Changed
- Hardware is chosen on the cheapest GPU option (rental or owned); the API no longer takes part in the choice, so the profile is not picked at random when the API is cheapest.
### Included from open pull requests
- 0.9.10 (below): merged into this release.
- 0.9.4: the World Bank sync retries rate limits (HTTP 429), server errors and timeouts (Retry-After honoured, otherwise backoff up to 5 minutes, about 13 minutes in total) and pauses 1 second between calls; main only had 3 short retries.

## [0.9.10] - 2026-11-25
### Fixed
- Cost per application: an application below 0.25 GPU with an API price no longer shows a GPU option as cheapest. The API is the cheapest priced option; the GPU columns read "spare capacity" (‡), with a note that it runs at no extra cost on GPUs bought for other applications. The exports follow.

## [0.9.9] - 2026-11-25
Calibration against measured usage and volume data (S101-S108).
### Changed
- Civil servant copilot: Base rate 1.14 requests per person with access per working day, measured in the UK Department for Business and Trade pilot (S103), replacing the survey-based 1.4. Input per request 2,650 tokens (was 2,000): 16% of uses are meeting summaries (~6,000 tokens). Net: about 3% fewer tokens per person and about 5% lower API cost than before.
- Biometric deduplication: 0.1 GPU-seconds per enrolment (was an uncalibrated 2). GPUs only extract face and iris templates; the 1:N search runs on CPUs (NIST, S106). Low confidence.
- Example portfolio, customs: sized from merchandise trade (16 declarations per $1 million, WCO and WTO, S101, S102), with the population rule as fallback.
### Added
- Sync: World Bank merchandise imports and exports (TM.VAL.MRCH.CD.WT, TX.VAL.MRCH.CD.WT).
- Agriculture advisory, service users: flagged as not validated and probably high (FarmerChat open data, S107), with a note on the Applications page.
- Confirming evidence in the methodology: research agent tokens match a measured agent benchmark (S105); the land registry rule matches England and Wales volumes (S108).
### Fixed
- Results page crashed on the per-application table when the portfolio mixed language-model and speech-to-text applications (v0.9.8 regression).
- Applications below 0.25 GPU that have an API price now read "spare capacity" in the GPU columns instead of $0.

## [0.9.8] - 2026-11-25
### Added
- Speech-to-text: "How is the audio processed?" choice, batch (default) or real-time. Batch is sized as steady work over 24 hours; real-time for the busy hours.
- Results page: a note that API prices do not fix where the data is processed (applies to every API price).
- Sources S95-S100: Groq, Azure, Google Cloud, ElevenLabs, Deepgram and a comparison of Whisper APIs.
### Changed
- Speech-to-text API prices are now a blend of provider list prices (November 2026). Batch: $0.04 / $0.185 / $0.36 per audio hour (was $0.18 / $0.36 / $1.44), the average of eight providers. Real-time: $0.15 / $0.705 / $1.44, the average of six. Saved scenarios without a choice are treated as batch.
- Court transcription in the example portfolio is batch.
- Methodology: the Groq price ($0.04 per audio hour at ~216x real time) is recorded as confirming our GPU throughput for transcription.

## [0.9.7] - 2026-11-24
Calibration against Epoch AI chip data and new price and power sources.
### Added
- Newer hardware does more per GPU: servers bought or refreshed in later years, and rented GPUs, do 25% more work per GPU for each year of purchase (`compute_gain_per_year`, Setup > Finance). Epoch AI: FLOP/s per dollar of ML GPUs +40% per year (S86), memory bandwidth +18% per year (S87). Set 0% to reproduce 0.9.6. The API option is unchanged.
- Fleet chart shows installed capacity in year-1 servers; the export adds installed capacity, work per GPU by year of purchase and GPUs rented.
- Methodology Annex B: cross-checks of hardware capex and power against independent sources (S88-S94). All confirm the values used.
### Changed
- B200 capex ($50,000 per GPU) is no longer a placeholder: new HGX B200 8-GPU nodes sell for $360K-$470K (S90, S91). H200 $40,000 confirmed by the Supermicro list price (S89); GB300 2.1 kW per GPU confirmed by SemiAnalysis, 2.12 kW all-in (S92). No hardware value changed.
- Energy for owned servers uses the busy share of installed capacity, so newer, faster servers run at lower utilisation.

## [0.9.6] - 2026-11-24
### Changed
- "Load example" now sizes the portfolio from the selected country: copilot for 50% of civil servants (+2% per year), citizen assistant for 2% of internet users (service users), agriculture advisory for 5% of agricultural workers, and population ratios for land registry, customs, court transcription and ID enrolment. A collapsed note lists the rule behind each figure; applications without country data are left out. Rules in `data/catalogue/example_portfolio.yaml` (assumptions, Low confidence).

## [0.9.5] - 2026-11-23
Changes after an external review of an exported calculation.
### Added
- Citizen assistant: "Who is counted in the volume?" choice (everyone eligible, as before, or service users at 0.05 / 0.1 / 0.3 per user per day).
- Owned options: network, storage and security equipment at 15% of each server purchase (S85); optional spare server (N+1) in Setup.
- Separate price declines: API prices 20% per year by default (S82, S83); GPU rental and hardware 0% (S84). Replaces the single market price decline (0%).
- Export: "utilisation of GPUs installed" column; a note column for applications below 0.25 GPU, types with no cloud API, and the biometric deduplication licence (not included).
### Fixed
- README of the full calculation: cached tokens = system prompt x cache hit x calls x retry (the engine was right, the text was not).
- Colocation price label now shows the calculation (e.g. $190 wholesale x 1.8 under 250 kW = $342), not only the market range.

## [0.9.3] - 2026-11-17
### Added
- Two downloads on the results page: a summary CSV (each application and the portfolio under the four options) and the full calculation as a ZIP of CSV files with a README (inputs, tokens per application, demand by year, capacity, kW and energy by year, yearly costs by item with discount factors, every assumption with its source).
- Per-unit cloud API prices for other AI work in the API option: speech-to-text per audio hour, text-to-speech per audio hour, OCR per page, face verification per call, retrieval indexing per chunk (sources S76-S81).
### Changed
- The API option no longer prices other AI work as rented GPU-hours. Biometric deduplication, image and satellite analysis and fine-tuning are marked as not available as an API (†) and priced as rented GPUs; below 0.25 GPU they run on existing servers.

## [0.9.2] - 2026-11-17
### Added
- Results: a collapsed "For specialists: tokens and sizing factors" section. Per application: model size, requests per day, tokens per request (input, output, cached share), tokens per day at start, tokens per year in year 10, peak equivalent tokens per second, active days. Other AI applications: GPU-seconds per unit and GPU-hours per day. Plus the factors applied (retries and agent steps, prefill weight, peak factors, pooling, throughput per GPU, API prices).

## [0.9.1] - 2026-11-17
### Changed
- Own data centre is built with 30% spare capacity above the peak installed IT load (`facility_buffer`); facility maintenance stays at 5% of the build cost per year.
- Own data centre build cost now follows a size curve ($40M per MW at 0.1 MW down to $12M per MW at 50 MW, analyst assumption), scaled to each country by its Turner & Townsend cost relative to the global default. Small rooms are no longer priced at large-facility rates.
- Results page shows Base figures in US dollars rounded to the dollar, without price ranges; the CSV export gives one 10-year figure per option.
### Fixed
- Middle East, North Africa, Afghanistan & Pakistan countries used the global default PUE and construction cost because the region name did not match the World Bank data; they now use the regional values.
- GitHub Pages: the app failed to start because the Shiny version loaded in the browser needs pydantic; added to requirements.txt.

## [0.9.0] - 2026-11-17
### Added
- Each application has a start year (1-10) and a growth rate per year. Demand is zero before the start year and grows from it.
- Results compare four delivery options over 10 years: API, GPU rental (GPU-as-a-service), owning servers in a commercial colocation data centre, and owning servers in the government's own data centre. Shown for each application (priced on its own) and for the whole portfolio.
- Portfolio capacity is sized year by year on the combined, pooled load: servers are bought as the combined need grows, replaced after five years and never sold, so spare capacity is shared and not added up. The table shows the saving against buying each application alone.
- Colocation price per kW of IT per month by country or region (CBRE 2026 wholesale benchmarks, regional assumptions where none exist, x1.8 below 250 kW), with sources S69-S73 and a client-quote override.
- Owned options: servers by year chart and a breakdown of where the money goes (GPU servers, software, maintenance, staff, energy, colocation fee or facility build).
- Note on every results page: hosting and data regulation are not assessed; the client must check which options its rules allow for each application.
- Setup: "existing facility has spare power and cooling" removes the build cost from the own-data-centre option.
### Changed
- Data class, traffic split, placement rules and the in-country capability questions are no longer asked; placement remains in the engine (and Excel parity tests) but not in the results.
- The global demand growth setting is replaced by per-application growth; older saved scenarios apply their global rate to every application.
- Results CSV now lists each application and the portfolio under each option, Low / Base / High.

## [0.8.0] - 2026-11-16
### Added
- Setup: "In-country capability" questions. GPU provider (moved here); cloud with acceptable data residency (in-country, regional, none: with none, Internal data stays in-country); can a government data centre host GPU servers (ready: no facility build cost; fit-out or none: cost included); commercial colocation in-country (Confidential servers in colocation, Step 2 wording). Saved with the scenario; defaults keep earlier results.
### Changed
- One vocabulary for locations everywhere: Offshore cloud (API), Cloud with data residency (API or rented), In-country GPU provider (rented), Government data centre, Government-owned servers in private colocation. "Sovereign site" is no longer used. Site cards are titled by location and the data classes they serve.
- Tier names: T1 Offshore cloud or API; T2 Cloud with data residency; T3 In-country, private provider (government data centre if none); T4 Government data centre.
- Warnings explain when there is no in-country GPU provider (Confidential data on government-owned servers) and when Internal data is kept in-country.
- Step 1 and Step 2 wording follow the government data centre and colocation answers.
- Raw CSV adds the location.

## [0.7.1] - 2026-11-16
### Fixed
- Data sync failed at its test step: two agriculture tests read the freshly synced Estonia share instead of their own fixture. The sync itself had worked (all three agriculture indicator codes confirmed against API metadata; outages per month found for 145 countries).
- GitHub Actions moved to checkout v5 and setup-python v6 (Node.js 20 deprecation).

## [0.7.0] - 2026-11-16
### Added
- Agriculture advisory: "Who are these farmers?" choice. Everyone eligible keeps the Kisan e-Mitra rates (0.00015 / 0.0005 / 0.002); farmers using the advisory service use 0.05 / 0.1 / 0.3 per farmer per day (assumption, Low confidence). Saved as `population_basis`; older scenarios load as "everyone eligible" with identical results. Shown next to the volume in the results.
- Agriculture advisory volume check against estimated agricultural workers (employed labour force x ILO modeled agriculture share, World Bank WDI, S68). Warns above 1.5x (`agri_volume_tolerance`, global default). No check when the data is missing or older than 2015.
- Sync: SL.AGR.EMPL.ZS, SL.TLF.TOTL.IN and SP.RUR.TOTL are confirmed against live API metadata before use; code, name and source are recorded in the snapshot. Run the sync once to fill the new values.
- Information note when a citizen assistant, agriculture advisory or tutor makes fewer than 100 requests per day.
- Owned capacity: 10-year cost split into GPU servers, GPU software and maintenance, facility, energy and staff, so a client using colocation or an existing room can read the GPU part alone. Also in the raw CSV.
- Custom application types: CSV template to download, fill and upload; rows are validated and saved with the scenario.
- Save and resume: each save creates a timestamped link carrying the whole scenario; saved versions are listed in the browser with open, copy and remove.
- Evidence tab: source IDs in the evidence link to the Sources list; each type lists its sources. Same internal links in the methodology.
- The application type list shows the evidence confidence of each type.
- Cost by application shown two ways: share of the site (as before) and extra cost if added last, with a note that shares spread fixed costs and are not savings.
- Placement warning states the effect of moving applications above their default tier versus the default placement: servers added and change in 10-year cost.
- Owned site cards show the headroom at the busiest hour; the scenario table notes when the high end of the price range adds a server.
### Fixed
- Setup country line failed for countries without a public employment share (e.g. the example country).

## [0.6.1] - 2026-11-16
### Fixed
- Outage data: the sync had stored the share of firms experiencing outages (% of firms, IC.ELC.OUTG.ZS) as outages per month, so Ghana showed 74 "outages per month". The two measures are now separate fields. Outages per month decide when available; otherwise the grid is weak if at least 50% of firms report outages (assumption, Low confidence).
- Public employment share (WWBI) was divided by 100 twice, so civil servant reference sizes were 100x too small (Ghana ~8,000 instead of ~815,000). Current snapshot corrected; the sync no longer divides.
- The site now redeploys after each data sync (bot commits did not trigger the Pages workflow).
### Changed
- Setup country line shows which outage measure is used and its year, and the estimated number of civil servants.

## [0.6.0] - 2026-11-16
### Changed
- Usage rates are now per **active day** (working day 250, school day 190, clinic day 300, calendar day 365 for always-on services). Peak sizing uses the active-day rate; annual tokens and API cost use active days per year instead of 365. Office tools and per-item office workloads now cost about 30% less per year in API mode; GPU sizing is unchanged.
- Clinical decision support: 3 / 10 / 20 → 0.3 / 1 / 3 queries per worker with access per day, anchored on OpenEvidence (37.1 queries per active physician-month, JAMA 2026, S62). One query per consultation is kept as an override scenario.
- Teacher assistant: 0.7 / 1.4 / 3.6 → 0.34 / 1 / 2 per school day, from the EEF/NFER trial (about a third of lessons prepared with AI, S63); volume confidence Low → Medium.
- Student tutor restated per school day: 0.07 / 0.19 / 1.08 per calendar day → 0.1 / 0.27 / 1.5 per school day (same annual order of magnitude).
- OCR: 0.3 → 0.75 GPU-seconds per page, from the PP-OCRv5 A10 benchmark (S64).
- Units made explicit: retrieval indexing per 500-token chunk after overlap; image analysis per model-specific image chip; item volumes per working or clinic day.
- Staff copilot evidence: Base 1.4 described as a scenario estimate; the 0.8 factor is a scenario adjustment, not a validated bias correction.
### Added
- Each application type states the basis of its figures (observed, derived, assumption, uncalibrated, client), shown in the Evidence tab and the methodology.
- Coding assistant, research agent, biometric deduplication and image analysis marked uncalibrated, with calibration routes.
- Face verification and text-to-speech evidence (InsightFace-REST S65, Kokoro benchmarks S66); DWP Copilot evaluation (S67).
- Methodology: agent token totals stated with and without the ×1.1 retry (3,740 / 18,150 / 55,000 with it).

## [0.5.1] - 2026-11-16
### Fixed
- Server rounding now reaches the physical figures: for owned capacity, GPUs are rounded to whole servers before IT load, facility power, racks, energy and utilisation are calculated (previously only the cost used the rounded count).
- Raw CSV export: adds servers and facility kW; GPUs, kW and racks are blank for API tiers, with a separate "notional_gpus_if_api" column; file renamed and labelled as raw.
- Details table shows "service" instead of GPUs for API tiers, and "N (S servers)" for owned capacity.
- Outage data sync: the Enterprise Surveys indicator left WDI, so the sync now finds it by name across all World Bank databases. Until the sync is re-run, every country shows the grid as "Unknown".
### Added
- Results flag applications placed above their default tier by the placement rules.
### Changed
- Presenter summary: the price range is "typically ±30–40%, prices and GPU efficiency only"; adoption uncertainty is separate and often larger.
- Methodology: staff formula worded per owned site (Confidential and Restricted share one by default); shared-site rule states pooling, server rounding and the single 2-FTE minimum after the merge; duplicate table header in Section 12 removed.

## [0.5.0] - 2026-11-16
### Added
- Results page rebuilt around the client's three questions: a two-line answer banner; "How much will it cost?" with the three adoption scenarios stacked by data class and a price-range whisker; "What needs to be built or bought?" with one card per destination (servers, GPUs, power, upfront capex, annual running cost, rent alternative); "Where does the cost come from?" by application. Detailed tables collapsed below.
- Setup: "Is there an in-country GPU cloud provider?" (default no / not sure) and "Confidential and Restricted data share one secure site" (default on).
- Methodology: one-page summary for presenters; facility tables and site calibration moved to Annex A, hardware evidence and vendor claims to Annex B.
### Changed
- Owned capacity is rounded to whole servers (8 GPUs per HGX server, 72 per NVL72 rack); power and cost follow.
- Confidential work moves into the Restricted site when both would be owned: one facility, one team, pooled servers.
- The recommended step is worded after the buying option chosen (e.g. "rent GPUs from an in-country provider", "own 2 servers in an existing secure server room"); cloud and API tiers show no GPUs or racks.
- Hardware is chosen by the cost of the cheapest allowed option, so owned-only tiers compare ownership cost, not rental price.
- B200 power 1.7 → 2.0 kW per GPU (DGX B200 14.3 kW per 8 GPUs, S60); H200 large-model points taken from the same InferenceX comparison as B200 (625 / 819 / 1,591).
- Tutor rate 0.27 → 0.19 (Khanmigo weekday figure x 5/7); speech-to-text 6 → 12 GPU-seconds per audio hour (Baseten figure read per 8-GPU node).
- Agriculture advisory now uses per-farmer rates anchored on Kisan e-Mitra; the Farmer.Chat "61% meaningful users" is an impact measure, not usage (S61).
- Unverified examples removed from the evidence (Peru teacher pilot, emergency line); the voice agent example is now a government service line, with a note that 24/7 lines need a flatter peak.
### Fixed
- Changelog 0.3.0 had two "Changed" headings: the second block is now version 0.2.2.
- Methodology: Section 2 diagram lists the current steps; Section 10 no longer says derating applies to measured figures; worked example is rounded; CSV export labelled as raw.

## [0.4.0] - 2026-11-16
### Added
- Facility model by country and cooling: PUE by World Bank region (Uptime Institute) with a site PUE override; liquid cooling cuts non-IT power by 18% (NVIDIA/Vertiv); construction cost per watt from the Turner & Townsend index for 13 markets, regional proxies otherwise; liquid-cooled facility multiplier 0.90 / 1.085 / 1.10. Instructions to calibrate a site with the Schneider Electric TradeOff Tools.
- Rent-or-own table: API and GPU rental per year next to owned upfront capex, annual running cost and GPU refresh.
- Charts: 10-year cost by data class (with range) and by application.
- Six application types: clinical safety net (Penda Health model), teacher assistant, agriculture advisory, voice agent, text-to-speech, retrieval indexing.
- Throughput uncertainty (x1.3 / 1.0 / 0.75) inside the Low / Base / High range; GPU and MW ranges shown.
### Changed
- Results rounded to two significant figures and shown as "about X, range A–B"; power shown in kW below 1 MW.
- Owned staff: 2 FTE per site + 1 per 100 GPUs.
- Speech-to-text 60 → 6 GPU-seconds per audio hour (batched Whisper, Baseten); tutor rate from Khanmigo usage (0.27 per student with access per day, 15% engage); Pair added as a third copilot reference.

## [0.3.0] - 2026-11-16
### Changed
- Pooling factor D now depends on the number of applications in the tier: 1 for a single application, D(n) = 0.6 + 0.4/√n otherwise (was a flat 0.7 everywhere).
- Throughput per GPU is a Low / Base / High range tied to a response-speed target (Fast ~130, Standard ~95, Relaxed ~55 tok/s per user), from InferenceX [S44]. The 0.6 production derating no longer applies to measured figures; it remains for derived figures and non-LLM placeholders.
- Costs are present values over 10 years, with discount rate (default 8%), demand growth and market price decline (default 0%) as Setup inputs. GPUs are re-bought at each refresh for the demand at the end of the cycle.
- Owned staff sized to the deployment: 1 FTE + 1 per 100 GPUs (was a flat 4 FTE per tier).
- Cached input tokens are priced at 10% / 25% / 50% of the input price (Low / Base / High) instead of free [S46, S47].
- Ladder: Step 1 below 1 MW; new Step 2 colocation in an existing commercial data centre for 1-10 MW; PPP / IFC dedicated facility only from 10 MW (Step 3).
### Added
- Results show every allowed buying option across Low – Base – High, mark the cheapest, and flag tiers where the cheapest option changes within the range.
- "Below GPU threshold" outcome for tiers with only tiny non-LLM workloads (< 0.25 GPU).
- Volume check at entry against civil servants or population, with a warning in the portfolio list.
- Results show the number of applications and the pooling factor per tier.
### Fixed
- Missing or pre-2020 outage data now shows the grid as "Unknown" (air-cooled assumed), never "OK".

## [0.2.2] - 2026-11-16
### Changed
- Hardware throughput recalibrated to independent benchmarks (SemiAnalysis InferenceX [S44], MLPerf v5.1 [S45]) at a fixed interactivity (~90-95 tok/s per user for large reasoning models, ~75 for 70B). Liquid (GB300 NVL72) vs air (H200) gap on the large model: 65x (NVIDIA claim) → 7.3x per GPU. P1 H200: L 90 → 779, M 800 → 1,930 tok/s per GPU; kW per GPU 1.7 → 1.4. P2 rental price scaled to the ownership cost ratio ($4.92/GPU-hour).
- Automatic hardware choice: among allowed profiles (air-cooled only on weak grids or below 1 MW), picks the lowest GPU-hour cost for each tier.
- Review corrections: staff copilot Base rate 1.8 → 1.4 (UK survey shares scaled by the 80% of licence holders active monthly), Low 0.85 → 0.7; citizen assistant Low 0.0002 → 0.00015 (Kisan e-Mitra midpoint); agent multipliers stated exactly (4.9x, 14.7x); tutor and rate units defined; P1 rental vs ownership cost clarified; kW per GPU explained (1.275 kW server only vs 1.4 kW all-in).
- Methodology application table now shows burst, SLA headroom and seasonal factors.
### Added
- Profile P3: HGX B200, air-cooled (newer silicon without liquid cooling).
- Methodology section "Vendor claims versus independent benchmarks"; per-profile evidence.
- `tests/fixtures/hardware_v01.yaml` keeps Excel parity.

## [0.2.1] - 2026-11-16
### Added
- `docs/METHODOLOGY.md`: full method, formulas, evidence per application type, defaults, hardware, worked example and sources. Tables are generated from the catalogue by `docs/build_methodology.py`; CI fails if the document is out of date.
- `CHANGELOG.md` and `CLAUDE.md` (maintenance rules).

## [0.2.0] - 2026-11-16
### Added
- Application builder: applications are added one by one (type, name, volume, data class). Volumes are client inputs, no longer derived from population.
- 16 application types in `data/catalogue/archetypes.yaml` (10 generative AI, 6 non-LLM), each with sourced defaults, evidence and confidence (volume / size).
- Per-application overrides: usage rate, model size, traffic split by data class.
- Setup: grid reliability override, electricity tariff override.
- Evidence tab listing every default and its source.
### Changed
- New interface (Setup, Applications, Results, Evidence). Results show GPUs, MW and a 10-year cost range.
- Price sync matches model id prefixes; missing model sizes fall back per size instead of all-or-nothing.
### Fixed
- Edits not changing results (editable table replaced by form inputs).

## [0.1.2] - 2026-11-16
### Added
- Sources S31-S43: Azure production traces, OpenRouter State of AI, BurstGPT, Mooncake, Anthropic multi-agent, UK GDS, Australia DTA, Singapore Pair, NBER ChatGPT usage, Kisan e-Mitra, Anthropic Economic Index, TraceLab, EpiQAL.
### Changed
- Use-case defaults recalibrated to those sources. Example country: 273 → 176 GPUs, 0.74 → 0.48 MW. Largest corrections: citizen assistant (~3.5x lower) and agriculture advisory (~8x lower).
### Fixed
- CI: shinylive version pin; World Bank sync retries, longer timeout, fallback outage indicators.

## [0.1.1] - 2026-11-16
### Added
- Static deployment to GitHub Pages (Shinylive, runs in the browser).

## [0.1.0] - 2026-11-16
### Added
- Python engine reproducing `reference/Sovereign_AI_Compute_Planner_v0.1.xlsx` (tests).
- World Bank and OpenRouter weekly sync (GitHub Actions).
- Shiny for Python app, Posit Connect ready.
