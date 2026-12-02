# Sovereign AI Compute Planner: Methodology

Version 0.11 (draft). Planning-grade estimates for early discussions with governments. It does not replace an engineering design or a procurement specification.

## Summary for presenters (one page)

**What the tool estimates.** For a government's planned AI applications: the 10-year cost (present value, with a range) of delivering them four ways, for each application and for the whole portfolio. The four options are: **API** (pay per token), **GPU rental** (GPU-as-a-service), **owning servers in a commercial colocation data centre**, and **owning servers in the government's own data centre**. It is a planning-grade estimate to open a conversation, not an engineering design or a procurement specification. Figures are shown at Base prices, in US dollars, rounded to the dollar; the precision of the display is not the precision of the estimate. Adoption uncertainty is a separate setting (cautious, expected, aggressive).

**The inputs that matter.**
1. *The applications*: type, volume (staff with access, documents per day, citizens served), the year each one starts and its growth per year. Volume is the single biggest driver.
2. *The country*: grid reliability, electricity price, construction cost and colocation price per kW.
3. *The adoption scenario*: cautious, expected or aggressive use.

**What the tool does not decide.** Data classification and hosting rules are not modelled in the results (since v0.9). The results carry a note: the client must check its data protection and sector rules to know which options are allowed for each application. The cheapest option may not be allowed.

**How to read the results page.**
- *The banner* names the cheapest option for the portfolio, its 10-year cost and range, the other three options, and the servers needed if owning.
- *1 · 10-year cost of the portfolio, four ways* compares the options for all applications together. Capacity is sized each year on the combined, pooled load: spare capacity of one application serves the others.
- *2 · Cost per application* prices each application on its own under each option, then shows the portfolio together and the sum of the standalone costs. The gap is what sharing saves.
- *3 · What owning means* shows the servers installed by year (bought as the combined need grows, replaced after five years) and where the money goes for each owned option.
- *2 · Cost per application*: an application that needs less than 0.25 GPU on its own reads "spare capacity" in the GPU columns, marked ‡. Bought alone, only the API has a price, so the API is shown as the cheapest; if GPUs are bought for other applications, the work runs on their spare capacity at no extra cost.
- *Download* gives two files. Applications below 0.25 GPU on their own show $0 with a note (they run on existing servers); types with no cloud API carry a note in the API column.
- The two files: The **summary** (CSV) has the 10-year cost of each application and of the portfolio under the four options. The **full calculation** (ZIP of CSV files with a README) has every step: inputs and type defaults, requests and tokens per application, demand by application and year, GPUs, servers, kW, utilisation and energy by year, yearly cost by option and item with discount factors, and every price, factor and default used with its source.
- *For specialists: tokens and sizing factors* (closed by default) shows, per application, the model size, requests per day, tokens per request (input and output, cached share), tokens per day at start and per year in year 10, peak equivalent tokens per second and active days; for other AI applications, GPU-seconds per unit and GPU-hours per day. It also lists the factors applied: retries and agent steps, the prefill weight, peak factors, pooling, throughput per GPU and API prices.

**What the figures can be used for.** Comparing options, sizing the order of magnitude of an investment, and showing which applications drive the cost.

**What they cannot be used for.** Procurement quantities, budget lines, or quotes. Before any commitment, replace the defaults with the client's own data: pilot logs, vendor quotes, and a site assessment (Annex A explains how).

**Key caveats.** Usage rates for several application types are assumptions (marked Low confidence). Colocation prices outside North America, Europe, Latin America and the main Asia-Pacific markets are regional assumptions (Low confidence): replace them with a local quote. Backup fuel on weak grids is not costed.

## 1. Purpose and scope

The tool answers four questions for a government:

1. How much AI compute will our planned applications need?
2. Where may each application run, given its data sensitivity?
3. What is the cheapest allowed way to buy that compute over 10 years?
4. What should we do first?

**In scope:** GPU compute for generative AI (language models, measured in tokens), other deep-learning workloads (speech-to-text, OCR, biometrics, image analysis), and model fine-tuning.

**Out of scope:** core digital public infrastructure (ID, payments, data exchange) and classical machine learning scoring. These run on CPUs and are sized with conventional data centre capacity tools.

The approach follows the World Bank's hybrid guidance for government cloud: use commercial cloud where the data allows it, and build local capacity only where sovereignty requires it [S13, S14].

## 2. Overview of the calculation

```
Applications (type + volume + data class)
   │  Layer 0: requests per day
   ▼
Tokens per request (input, cached input, output, reasoning)          Layer 1-2
   │
Daily tokens → peak tokens per second                                 Layer 3
   │
Placement: data class → tier (T1 offshore cloud or API ... T4 government data centre), adjusted by in-country capability
   │
GPUs per tier → IT kW → facility MW → energy                         Layer 4
   │
10-year cost per allowed buying mode → cheapest option                Layer 5
   │
Recommended step, worded after the option chosen:
  below GPU threshold · Step 0 buy as a service · Step 1 rent in-country or own servers in an existing room
  · Step 2 own servers in a colocation data centre · Step 3 dedicated facility via PPP
```

**How the app presents the calculation (v0.10.0).** Three tabs follow the same order as the calculation:

- *3 · Sizing*: what the workload needs and where it runs. For each application, its model size and the model each option uses (API: the model priced by the API reference; GPU rental and owned servers: an open model of the same size on the chosen hardware); every GPU profile with the reason it was or was not chosen and its 10-year cost for owning and for renting; requests, tokens and peak load per application; the pooled need, GPUs and servers year by year.
- *4 · Bill of materials*: what each option acquires, in quantities only, for a year chosen by the user (by default the peak year, the year with the most GPUs needed): tokens by model size and per-unit API volumes for the API; reserved and on-demand GPU-hours, staff and licences for GPU rental; servers bought, licences, maintenance, staff, energy and colocation kW for owning; the data centre built and its maintenance for the own data centre. Lines in italics show what is in place that year (servers installed, GPUs rented at the peak, data-centre capacity).
- *5 · Costs*: the comparison, the cost of the four options by application, and a chart of each option's cost by year and by type (hardware, facility, energy, staff, software and maintenance, rental or API; not discounted, same scale in every panel). Every bill-of-materials line × its unit price = its cost is in tab 4 and in the bill of materials download; the Costs tab no longer repeats it (v0.11.11).

The engine records each cost as a bill-of-materials line (quantity, unit, unit price, cost) at the point where it computes it. A test checks, for every option and year of several example portfolios and policies, that the lines add up to the yearly cost and to each cost item, so the bill of materials and the costs cannot drift apart. Some lines are allowances, a share of another line (network, storage and security equipment: 15% of servers bought; cloud overhead: 10% of rental; facility maintenance: 5% of the build). The bill of materials for every year is in the full calculation download (file 8) and as its own CSV.

The token layers follow the structure of the NVIDIA AI Tokenomics worksheet [S01], with two corrections: input and output tokens are kept separate, because they load the hardware differently [S07], and the system prompt is added to input before cache savings are removed.

## 3. Inputs

### 3.1 What the user enters

| Input | Where | Notes |
|---|---|---|
| Country | Setup | Sets grid reliability and electricity tariff (both can be overridden). |
| Adoption scenario | Setup | Low / Base / High usage rate for each application type. |
| Response speed | Setup | Fast / Standard / Relaxed tokens per second per user; selects the throughput point. |
| Finance | Setup | Discount rate (default 8%), demand growth and market price decline (default 0%). |
| In-country capability | Setup | GPU provider, residency cloud, government data centre readiness, colocation (Section 7). |
| Placement rules | Setup | Which tier each data class may use. Set once per country from its data protection law. |
| Client quotes (optional) | Setup | GPU rental price, GPU server cost, data centre build cost. A quote replaces the default range. |
| Applications | Applications | One by one: type, name, volume, start year, growth per year (data class is kept internally from the type but not asked since v0.9). Optional: usage rate, model size, traffic split. For agriculture advisory, also who the farmers are (everyone eligible, or service users). The type list shows the evidence confidence of each type in parentheses. |
| Custom application types (optional) | Applications | Uploaded from a CSV template when no type fits (Section 9). |

The volume is always something a client can give: staff with access, people in the target population, documents per day, audio hours per day. The tool never derives it from population statistics.

**Volume check at entry.** The tool compares each volume with a country reference and warns when it is implausible: staff copilot above the number of civil servants; coding assistant above 2% and research agent above 1% of civil servants; frontline health above 0.5% of population; tutor above 30% and citizen assistant above 100% of population. Civil servants come from the World Bank Worldwide Bureaucracy Indicators [S18]: employed labour force × public sector share of employment. This counts all public sector employees, including teachers and health workers, so it is an upper bound for office staff; it is shown on the Setup country line; if missing, a rough 2% of population is used and labelled as an estimate. The limits are assumptions meant to catch input errors (e.g. 20,000 analysts in a country of 400,000 civil servants).

**Agriculture advisory check.** The volume is compared with the estimated number of agricultural workers: employed labour force × ILO modeled share of employment in agriculture [S68], synced from the World Bank API with its indicator code and year. The tool warns when the volume exceeds 1.5 times that estimate (`agri_volume_tolerance`, assumption, in the global defaults). Agricultural employment counts **workers, not holdings or households**; in smallholder countries several household members may use one service, hence the tolerance. If the share is missing or older than 2015, the estimate is treated as unknown and no check is run. The ILO share is a share of employment, so it is applied to the employed labour force (labour force × (1 − unemployment)), not to the whole labour force.

**Who is counted in the volume?** Agriculture advisory and the citizen assistant have two usage rates, chosen per application. For the citizen assistant, *everyone eligible* keeps the Kisan e-Mitra rates and *service users* (people registered or onboarded to the service) uses 0.05 / 0.1 / 0.3 queries per user per day, a Low-confidence assumption. For agriculture advisory: *Everyone eligible* (all farmers, or all beneficiaries of a scheme; most will not use the AI service) keeps the Kisan e-Mitra rates, 0.00015 / 0.0005 / 0.002 queries per farmer per day [S40]. *Farmers using the advisory service* (onboarded through extension, cooperatives or an app) uses 0.05 / 0.1 / 0.3, a Low-confidence assumption: Base assumes about 1 in 6 onboarded farmers is active on a given day at about 0.6 queries per active user per day. The choice is saved with the scenario (`population_basis`); older scenarios load as *everyone eligible* and give the same results. 

**Agriculture service-user rate: not validated, likely high.** The open FarmerChat dataset has 1,446,866 questions from August 2024 to June 2026 for a service that reaches 1.2 million farmers or more [S107]: about 0.0017 questions per farmer reached per day, 60 times below the service-user Base of 0.1. Farmers reached includes farmers served through extension agents, and the dataset has no user ID, so it cannot give a rate per active user. Until Digital Green or a pilot gives monthly active users, treat agriculture results on the service-user basis as an upper bound.

**Very low usage note.** For citizen assistant, agriculture advisory and tutor, the tool shows an information note (not a warning, no effect on results) when an application makes fewer than 100 requests per day: the volume may be the whole eligible population rather than service users.

### 3.2 What the tool provides

Each application type carries defaults for usage rate, request size, peak pattern and model size, each with its evidence and a confidence level (Section 9). Country data (population, internet use, outages, labour force, agricultural employment, rural population, merchandise imports and exports) is synced weekly from the World Bank API; when the API limits requests (HTTP 429) or times out, the sync waits and retries (honouring the API's Retry-After, otherwise 15 s doubling to 5 min, up to about 13 minutes) and pauses 1 s between calls; indicator codes used for the agriculture check are confirmed against the API's own metadata at each sync, and the code, name and source are recorded in the snapshot. A code whose name no longer matches is not stored and the sync log says so; API prices are synced weekly from OpenRouter [S21]. EGDI is a curated table. Electricity tariffs combine a curated table with two synced sources (Section 15).

## 4. Layer 0: requests per day

For each application:

```
requests per active day = volume × rate(scenario)
annual requests         = requests per active day × active days per year
```

- Every rate is per **active day**: a working day for office tools (250 per year), a school day for education (190), a clinic day for patient visits (300), and a calendar day for always-on services (365). Each type states its active days.
- **Peak sizing uses the active-day rate**, because the busiest day is an active day. **Annual tokens and API cost use active days per year.** A working-day rate is never multiplied by 365.
- **Other AI applications (speech, vision, biometrics) follow the same rule since v0.11.1.** Their units per day are per active day, and the annual volume is units per day × `active_days_per_year` (365 unless the type or the application says otherwise). The example Court transcription uses 250 sitting days a year (assumption, Low): before v0.11.1 it was counted every day of the year, 584,000 audio hours a year in the DRC example instead of 400,000.
- For types measured in **people** (staff copilot, citizen assistant, tutor, health, coding, research agent, teacher, farmer), `rate` is requests per person with access per active day. It already includes the fact that most people with access are not active every day.
- For types measured in **items** (documents, texts, calls, cases, visits), `rate` = 1: each item is one request, and the client gives the volume per active day.
- The user can override `rate` per application under Advanced.

Example: the staff copilot rate of 1.4 per working day is a **scenario estimate**, not an observed requests-per-licence rate. It is derived from the UK cross-government trial [S36]: among survey respondents, 39% used Copilot several times a day and 43% several times a week, so 0.39 × 4 + 0.43 × 0.5 = 1.78 requests per respondent per day. Respondents over-represent active users, so the figure is multiplied by 0.8, the share of licence holders active in the last 30 days: 1.78 × 0.8 ≈ 1.4. The 0.8 is a scenario adjustment, not a validated correction for respondent bias.

## 5. Layers 1-2: tokens per request

A request is one task. A task may need several model calls (agents) and some retries.

```
k              = calls per task × retry multiplier
input          = (input tokens per call + system prompt tokens) × k
cached input   = system prompt tokens × cache hit rate × k
output         = (output tokens per call + reasoning tokens per call) × k
```

Reasoning tokens are generated tokens and cost the same as output [S32].

Daily totals are requests per day × each of the three values.

Because generating an output token costs much more GPU time than reading an input token, the tool converts everything to **equivalent output tokens**:

```
daily equivalent tokens = daily output + (daily input − daily cached input) × prefill weight
```

Prefill weight default: 0.15 [S03, S07]. If throughput per GPU is calibrated with AIConfigurator at the real input and output lengths, prefill is already inside the measured figure and the weight can be lowered.

**Sanity check:** tokens per user per day above ~240,000 (the volume a person processes in a working day, Epoch AI [S24]) are flagged. Agents may exceed it legitimately.

## 6. Layer 3: peak load

GPUs are sized for the busiest moment, not the daily average.

```
average tokens/s = daily equivalent tokens / 86,400
peak tokens/s    = daily equivalent tokens × peak share / (peak window hours × 3,600)
                   × burst × SLA headroom × seasonal factor
```

- **Peak share / window:** share of daily traffic in the busy hours (e.g. 80% in 8 office hours).
- **Burst:** short spikes above the busy-hour average. Production LLM traffic is bursty [S33].
- **SLA headroom:** spare capacity to keep response times stable. Kept low (1.1) because burst already covers most spikes.
- **Seasonal:** planting season, tax deadlines, epidemics.

## 7. Placement

*Since v0.9 the results page does not use placement: all applications are priced under all four options and the client checks which options its rules allow (Section 11a). Placement remains in the engine and in the Excel parity tests, and is documented here for reference.*

Each application runs in the tier of its data class (the "high-water mark": the most sensitive data it touches decides). The default mapping follows the World Bank data classification approach [S14]:

| Data class | Example | Default tier |
|---|---|---|
| 1 Public | open data, public information | T1 public cloud or API, offshore allowed |
| 2 Internal | non-sensitive government data | T2 cloud with data residency (in-country or regional) |
| 3 Confidential | personal and confidential data | T3 in-country, private provider (government data centre if there is none) |
| 4 Restricted | health, social protection, tax, security | T4 government data centre |

**One vocabulary for locations.** Results name where work actually runs, after the cheapest buying option is chosen: *Offshore cloud (API)*; *Cloud with in-country / regional data residency (API)*; *Cloud GPUs with data residency (rented)*; *In-country GPU provider (rented)*; *Government data centre* (government-owned servers in a government facility); *Government-owned servers in private colocation*. The tier codes T1-T4 are kept in the detail tables only.

**In-country capability (Setup).** Four questions decide what is possible in the country:

| Question | Answers | Effect |
|---|---|---|
| In-country GPU cloud provider (GPU-as-a-service)? | No / not sure (default), Yes | Without a provider, Confidential work cannot be rented in-country: it runs on government-owned servers (capex). |
| Cloud with acceptable data residency for Internal data? | In-country region, Regional (default), No | With No, Internal data is kept in-country: it is placed with Confidential data (T3) and follows the same rules. |
| Can a government data centre host GPU servers? | Ready (power and cooling available), Fit-out needed (default), No | Ready: no facility build cost for government-run sites (energy, staff and maintenance remain). Otherwise the facility cost by country applies. Also words Step 1. |
| Commercial colocation data centre in-country? | No / not sure (default), Yes | With Yes, Confidential work on owned servers is placed in private colocation (facility cost applies as a proxy for colocation charges). Words Step 2. |

So when there is no in-country GPU provider, everything that must stay in-country is government capex in the government data centre, unless a colocation site exists for Confidential data.

**Traffic split (optional).** If an application routes sensitive requests separately (e.g. 90% public questions, 10% personal cases), the user enters a split such as `1:0.9, 3:0.1`. Each part is sized in its own tier. This often decides whether a local node is needed at all.

## 8. Layer 4: GPUs, power, energy

Calculated separately for each tier.

**Pooling (diversity factor D).** Applications sharing a tier rarely peak at the same moment, so the tier needs less than the sum of their individual peaks. The benefit grows with the number of applications n in the tier:

```
D(n) = 1                                   for a single application (no pooling)
D(n) = D_min + (1 − D_min) / √n            for n ≥ 2                 (D_min = 0.6, assumption)
```

The square root follows the usual behaviour of independent fluctuations: their sum grows with √n, not n. Examples: D(2) = 0.88, D(4) = 0.80, D(9) = 0.73, D(16) = 0.70. n counts language-model applications and interactive non-LLM applications in the tier.

**Language-model GPUs.**

```
diversified peak(size) = Σ peak tokens/s of applications of that size × D(n)
effective tokens/s per GPU(size) = measured figure                       if measured
                                 = figure × production derating (0.6)    if derived or placeholder
LLM GPUs = roundup( Σ over sizes [ diversified peak(size) / effective tokens/s per GPU(size) ] )
```

- **Tokens/s per GPU** comes from the hardware profile at the **response speed** chosen in Setup (Section 10): Fast (~130 tokens/s per user), Standard (~95) or Relaxed (~55). Faster responses leave fewer users per GPU.
- **Production derating** (0.6) applies only to figures that are not measured at a fixed response speed (small-model figures, the GB300 medium figure) and to non-LLM GPU-seconds, which are placeholders [S11]. Measured benchmark figures [S44] are used as they are. Calibrate both with GenAI-Perf on a real endpoint [S06].

**Non-LLM GPUs.**

```
GPU-hours per day = units per day × GPU-seconds per unit / 3,600 / derating
peak GPUs (interactive only) = units per day × GPU-seconds per unit × peak share / (window × 3,600) × burst / derating
non-LLM GPUs = roundup( Σ peak GPUs × D(n) )
```

**Below the GPU threshold.** If a tier has no language-model application and its non-LLM workloads need less than 0.25 GPU in total (e.g. a few face verifications per second), the tool does not size a GPU. The result reads "Below GPU threshold: run on existing servers (CPU or a shared GPU)".

**Batch work fills idle time first.** Batch workloads (OCR, deduplication, image analysis, fine-tuning) use idle GPU-hours of the interactive fleet before any extra GPU is added:

```
busy GPU-hours/day  = Σ average tokens/s / tokens/s per GPU / derating × 24 + interactive non-LLM GPU-hours
idle GPU-hours/day  = max(0, (LLM GPUs + non-LLM GPUs) × 24 − busy)
extra GPUs          = roundup( max(0, batch GPU-hours − idle) / 24 )
total GPUs          = LLM GPUs + non-LLM GPUs + extra GPUs
utilisation         = min(1, (busy + batch) / (total GPUs × 24))
```

**Power and energy.**

```
IT load (kW)          = total GPUs × kW per GPU (all-in, includes CPU, network, storage share)
facility power (MW)   = IT load × PUE / 1,000                          (PUE by region and cooling, Section 8.1)
racks                 = roundup(IT load / rack kW)
annual energy (MWh)   = IT load × (idle fraction + (1 − idle fraction) × utilisation) × PUE × 8,760 / 1,000
```

**Throughput uncertainty.** Serving software, batching and model mix move tokens/s per GPU by more than the hardware choice in many cases. The Low / Base / High cases multiply tokens/s per GPU by 1.3 / 1.0 / 0.75, so GPUs, MW and cost all carry a range [S44].

### 8.1 Facility: PUE and construction cost by country and cooling

The facility (building, power distribution, backup, cooling) matters for the Owned option and for the air-versus-liquid decision. API and GPU-as-a-service prices already include the provider's facility.

```
PUE (air)        = site PUE entered by the user, else the regional value below, else the global average 1.56 [S22]
PUE (liquid)     = 1 + (PUE air − 1) × 0.82          (liquid cooling cut non-IT facility power by 18.1% [S51])
facility capex   = $ per W of IT × 1,000,000 × IT MW × cooling multiplier × range (0.85 / 1.0 / 1.2)
$ per W of IT    = the country's market in the Turner & Townsend cost index [S52, S53],
                   else the average of indexed markets in its region (labelled as a proxy), else $11/W [S23]
cooling multiplier (liquid vs air) = 0.90 / 1.085 / 1.10 (Low / Base / High)
```

Why a range for the liquid multiplier: Turner & Townsend measured liquid-cooled AI facilities in the US at 7-10% more than air-cooled facilities of the same IT capacity [S53]. Schneider Electric's cost model found the two equal at the same rack density, and 10-14% cheaper for liquid when it allows 2-4 times denser racks [S54]. Construction costs normally include UPS and generators; diesel and fuel logistics on weak grids are not costed (Section 16).

Country and regional values, and how to calibrate a specific site with the Schneider Electric calculators: Annex A.

**Owned capacity comes in whole servers.** GPUs are sold in servers, not one by one: 8 GPUs per HGX server (H200, B200, B300) and 72 per GB300 NVL72 rack. For owned capacity, GPUs are rounded up to whole servers first; IT load, facility power, racks, energy, utilisation and cost are then all calculated from the rounded number. Rented GPUs are counted one by one.

**One government data centre for Confidential and Restricted data (default).** In a small country, Confidential (T3) and Restricted (T4) data would realistically share one secure site. When both tiers would otherwise be owned, the tool moves the Confidential work into the Restricted site: data can always move to a more secure tier. After the merge, the site is sized as one tier: pooling uses the number of applications on the site (e.g. 3 applications give D = 0.83), servers are rounded once for the combined load, there is one facility, and one 2-FTE staff minimum instead of two. The option can be switched off in Setup.

**Is there an in-country GPU provider?** Renting GPUs for Confidential data assumes an in-country provider exists. Setup asks the question (default: no or not sure). Without one, owning is the only option for Confidential data.

**Hardware choice (automatic).** For each tier the tool first decides which profiles are allowed, then picks the cheapest:

1. If the grid is weak (more than 1 outage per month, World Bank Enterprise Surveys [S19]; where outages per month are not published, at least 50% of firms reporting outages, a Low-confidence assumption; or set by the user in Setup), **unknown**, or the tier's IT load on air-cooled hardware is below 1 MW, only air-cooled profiles are allowed. Dense liquid-cooled racks (above 100 kW per rack) need a reliable grid and a specialised facility.
2. Among allowed profiles, the tool sizes the tier with each and keeps the one with the lowest cost for the cheapest allowed buying option. An owned-only tier is therefore compared on ownership cost (servers, energy, facility), not on rental price.

The user can force a profile in Setup.

**Two outage measures, never mixed.** Enterprise Surveys publish the number of outages in a typical month and, separately, the percentage of firms that experienced outages. The tool uses the first when available and the second only as a fallback, each with its own threshold. The country line in Setup shows which one is used and its year.

**Unknown grid.** If the country has neither measure, or the data is older than 2020, the grid is shown as "Unknown: check grid reliability" and air-cooled hardware is assumed. It is never shown as OK without data.

**What the grid setting changes, and what it does not.** It changes which hardware is allowed and the grid warning in the results. It does not yet add the cost of backup power (UPS, generators, batteries) or diesel, which on a weak grid is material. This is a known gap (Section 16).

## 9. Application types and their evidence

Each default below has a source or is marked as an assumption. Confidence: **High** = direct measurement or client data, **Medium** = indirect evidence or a derivation, **Low** = assumption to replace with client data.

Each type also states the **basis** of its rate and size, so a reader can tell measurement from estimate:

- **observed**: a measured usage figure or benchmark, used with its stated denominator and hardware.
- **derived**: computed from observed data with stated assumptions (for example a survey frequency turned into a daily rate, or a benchmark on one GPU applied to another).
- **assumption**: a planning value with no direct measurement.
- **uncalibrated**: a placeholder that must be replaced with client, pilot or vendor data before results are relied on (coding assistant, research agent, satellite and image analysis).
- **client**: the volume comes from the client and the rate is 1 per item.

{{TYPES}}

### Example portfolio, sized from the country

*Load example* (Applications page) builds eight applications sized from the selected country's synced data. The rules are rough planning assumptions (Low confidence), meant to show the tool, not to forecast; every figure can be edited after loading, and a collapsed note lists the rule behind each one.

| Application | Volume rule | Driver (source) | Start | Growth |
|---|---|---|---|---|
| Civil servant copilot | 50% of civil servants get access | Civil servants [S18] | Year 1 | 2% |
| National services assistant (service users) | 2% of internet users register | Population × internet use [S16] | Year 2 | 25% |
| Agriculture advisory (service users) | 5% of agricultural workers onboarded | Agricultural workers, ILO modeled [S68] | Year 2 | 20% |
| Land registry intake | 1 document per working day per 3,000 people | Population [S108 check] | Year 1 | 0% |
| Customs risk agent | 16 declarations per $1 million of merchandise trade a year, over 250 working days | Merchandise imports + exports [S16, S101, S102]; population rule if trade is missing | Year 2 | 5% |
| Legal research | 0.05% of civil servants | Civil servants | Year 3 | 10% |
| Court transcription | 1 hour of hearings a day per 70,000 people | Population | Year 1 | 0% |
| ID enrolment deduplication | 2.5% of the population enrols each year | Population | Year 1 | 0% |

Volumes are rounded to two significant figures. An application whose driver is unknown for the country is left out, and the note says so.

**Checks against measured volumes (v0.9.9).**

- *Customs.* The risk agent screens every declaration. Declarations follow trade, not population: the WCO counted 610 million declarations a year (excluding postal and express) [S101] when world merchandise exports were $18.95 trillion [S102], with imports about the same. That is 16 declarations per $1 million of trade, applied to the country's merchandise imports plus exports (World Bank TM.VAL.MRCH.CD.WT and TX.VAL.MRCH.CD.WT, synced). Where trade data is missing, the earlier population rule is used and the note says so.
- *Land registry.* The rule gives 83 documents per 1,000 people a year. England and Wales processed 4.6 million register change applications in a year [S108], about 75 per 1,000 people. The rule matches a mature registry, so it is an upper end where less land is formally registered. The rules are in `data/catalogue/example_portfolio.yaml`.

### Custom application types

When no type fits, the user downloads a CSV template (one row per type), fills it and uploads it on the Applications page. `kind` = `llm` for language-model applications (usage rates, active days, token sizes, calls per task, retry, cache hit, model size, peak pattern) or `other` for other AI (GPU-seconds per unit, batch or interactive, peak pattern). Each row also states its data class, confidence (High / Medium / Low), basis (observed, derived, assumption, uncalibrated, client) and evidence. Rows with a missing or out-of-range value are skipped and listed; nothing is guessed. Custom types are marked "(custom)", appear under "Custom (uploaded)", and are saved with the scenario.

### Saving and resuming work

Each save creates a new link with a timestamp, so several versions can be kept. The link carries the whole scenario (setup, applications, custom types, quotes) in compressed form after the `#` of the address; nothing is stored on a server, and anyone with the link can open that scenario. Saved versions are listed in the browser where they were saved, with open, copy and remove. The JSON file save and load remain available.

### How the agent sizes were checked

Anthropic reports that a single agent uses about 4 times the tokens of a chat interaction, and a multi-agent system about 15 times [S35]. The process agent is sized at 4.1 times a copilot request and the research agent at 12.3 times. Per task, the copilot uses ≈4,455 tokens, the process agent ≈18,150 and the research agent ≈55,000. These totals **include the ×1.1 retry multiplier**; without it they are ≈4,050, ≈16,500 and ≈50,000. The copilot rose from ≈3,740 in v0.9.9, when meeting summaries were added to its input mix; the agents did not change. A measured agent benchmark confirms the research agent: 48,000 input and 6,900 output tokens per medium-difficulty task (GAIA Level 2) [S105]. The ratios are the same either way. The test suite enforces both ranges.

### How the citizen assistant rate was checked

India's Kisan e-Mitra chatbot answers 8,000-20,000 queries per day for about 93 million PM-KISAN beneficiaries [S40], i.e. 0.9-2.2 queries per 10,000 people per day. The citizen assistant Low rate (0.00015) is the midpoint of that range; Base is about 3 times higher and High about 13 times higher, for assistants that cover several services (assumption).

### Units used for usage rates

All rates are **requests per person with access per active day**, with the active days per year stated for each type (Section 4). When a source gives messages per *active* user, the rate is that figure multiplied by the share of people with access who are active (stated in each type's evidence). When a source gives a calendar-day rate for a working-day tool, it is converted to the active day (× 365 / active days), never the reverse. ChatGPT's 3.6 is messages per *weekly* active user per calendar day [S39].

Non-LLM units are stated explicitly: OCR per page; face verification per verification (detection plus one embedding, liveness excluded); retrieval indexing per 500-token chunk counted after overlap; image analysis per model-specific image chip (for example 512 × 512 pixels), so scenes must be converted to chips first.

### How the newer rates were checked

- **Clinical decision support** [S62]: on OpenEvidence, US physicians averaged 37.1 queries per active user-month, and nurse practitioners and physician assistants 44.5. That is about 1.2-1.5 per calendar day for an active user. The default is 0.3 / 1 / 3 per worker with access per calendar day. One query per consultation (3-20 per day) is an intensive scenario, entered as an override. Caveat: US clinicians, voluntary use, and the data came from the platform operator.
- **Teacher assistant** [S63]: in the EEF/NFER trial, teachers prepared about a third of their lessons with ChatGPT, about 1.7 preparations per week, or 0.34 per school day. With 1 / 3 / 6 requests per preparation (assumption) the rate is 0.34 / 1 / 2 per school day, equivalent to 0.24 / 0.73 / 1.46 per calendar day.
- **OCR** [S64]: PP-OCRv5 server pipeline, 0.74 s per image on an A10 (wall time, including image reading). Default 0.75 GPU-seconds per page, provisional; layout and table models need separate calibration.

## 10. Hardware profiles

{{HARDWARE}}

Throughput figures come from independent, open benchmarks run at a fixed **interactivity** (output speed seen by each user): about 90-95 tokens/s per user for the large reasoning model and about 75 for the medium model, from SemiAnalysis InferenceX [S44]; small-model figures from MLPerf Inference v5.1 [S45] or derived (marked). Power per GPU is implied by the benchmark's tokens per MW or taken from the vendor's system rating. Measured figures are used as they are; the production derating (0.6) applies only to derived figures (Section 8).

Evidence for each figure, and the comparison of vendor claims with independent benchmarks: Annex B.

## 11. Layer 5: 10-year cost (present value)

For each tier, the tool computes the cost of every buying mode the tier allows (Section 7 table), year by year, discounts it to present value, and picks the cheapest. In USD. Structure follows NVIDIA's inference cost method [S03] and the FinOps Foundation AI cost estimation guidance [S12].

**Year factors** (year y = 1 … 10, costs counted at the start of each year):

```
growth(y)   = (1 + demand growth)^(y−1)          user input, default 0%
price(y)    = (1 − market price decline)^(y−1)   user input, default 0%; applies to API tokens, GPU rental, GPU purchases
discount(y) = 1 / (1 + discount rate)^(y−1)      user input, default 8% (6-10% is a common range for public infrastructure)
GPUs(y)     = roundup( GPUs in year 1 × growth(y) )
```

**Buying modes:**

```
API / managed(y)    = price(y) × [ growth(y) × Σ ( uncached input (M) × input price
                                                   + cached input (M) × input price × cached share
                                                   + output (M) × output price ) × API multiplier
                                   + non-LLM and batch GPUs(y) × 8,760 × $/GPU-hour ]
GPU-as-a-service(y) = price(y) × GPUs(y) × 8,760 × $/GPU-hour
  (v0.1 tier view. The four-option view, Section 11a, adds rentable units, on-demand billing and operations costs)
Owned:
  facility capex (year 1)      = IT MW in the last year × facility cost per MW
  GPU purchase (each refresh)  = GPUs needed at the end of the cycle × capex per GPU × price(first year of cycle)
  opex(y)                      = energy × tariff + GPUs × software per GPU + staff(GPUs) × cost per FTE
                                 + 5% × (GPU capex + facility capex)
  staff(GPUs)                  = 4 FTE per site + GPUs / 100        (assumption: one site per owned destination, and
                                                                     Confidential + Restricted share one site by default;
                                                                     1 FTE per ~100 GPUs)
present value                  = Σ discount(y) × cost(y)
  breakdown (shown per site)   = GPU servers incl. refresh · GPU software + maintenance · facility build + maintenance
                                 · energy · staff
$ per million tokens           = present value / Σ discount(y) × annual equivalent tokens × growth(y)
```

**GPU part versus facility.** For owned capacity the results split the 10-year present value into GPU servers (including refresh), GPU software and maintenance, facility build and its maintenance, energy and staff. A client using colocation or an existing server room can drop the facility line and add its colocation rent or room costs, which the tool does not model; energy and staff usually remain unless the colocation fee bundles power. The same breakdown is in the raw CSV export.

**Cached input is priced, not free.** Providers charge cached input tokens at a discount: 10% of the normal input price at Anthropic [S46], up to 50% at OpenAI [S47]. The tool uses 10% / 25% / 50% (Low / Base / High). On owned or rented GPUs cached tokens skip the prefill computation, so they do not add GPU load.

**Rent or own, side by side.** The results show, per tier, what the client would actually pay: API cost per year, GPU rental per year, and for owning the upfront capex (first-year servers, the network, storage and security allowance on them, and the facility build), the annual running cost (energy, staff, software, maintenance) and the GPU refresh. The cheapest option is marked, but the decision is the client's: renting has no upfront cost and can scale down; owning needs sustained utilisation.

**The results page** is organised around three client questions (see the summary at the top): the 10-year cost under three adoption scenarios, the capacity to build or buy per destination, and the cost per application. Detailed tables (every option Low – Base – High, tiers and hardware, rent or own per tier, demand) are collapsed below. The raw CSV export is unrounded, for analysts.

**Why moving a small application to the government data centre barely changes its cost.** The site is sized by the largest workloads, usually the staff copilot. A small application placed on the same site uses spare capacity on servers that are bought anyway, so its share of the cost is small, and it may be close to its API cost. Its cost only jumps if it is the only workload on a site, or if it pushes the site to another server. The results therefore show cost per application two ways: **share of site** (fixed costs spread by GPU need, as in the charts; removing the application would not save this amount) and **extra cost if added last** (10-year total with all applications minus the total without this one). When placement rules move applications above their default tier, the warning states what the move changes versus the default placement: servers added and the change in 10-year cost, which can be negative when API spending is replaced by spare capacity. Each owned site card also shows the **headroom at the busiest hour** (1 − GPU need at peak ÷ GPUs bought), and the scenario table notes when the high end of the price range needs an extra server, which explains a lopsided range.

**Charts.** The tool plots the 10-year present value by data class (with the Low – High range) and by application. Application costs share each tier's cost in proportion to the application's GPU need (peak tokens/s ÷ tokens/s per GPU for language models; GPUs at peak or GPU-hours per day ÷ 24 for other workloads).

**Rounding.** Results are rounded to two significant figures and shown as "about X" with a Low – High range (e.g. "about $1.6M, range $1.4–2.1M"). The tool does not have more precision than that.

**Ranges and the cheapest option.** Every cost item has a Low / Base / High value (Section 14). The results table shows **every allowed option** across Low – Base – High, marks the cheapest at Base with ★, and flags any tier where the cheapest option changes within the range. In that case the choice depends on prices and the client should obtain quotes. A client quote replaces the range for that item.

## 11a. Four delivery options, start year and growth (v0.9)

**Start year and growth.** Each application has a start year (1 to 10) and a growth rate per year. Its demand in year y is:

```
demand(y) = 0                                         before the start year
demand(y) = demand at start × (1 + growth)^(y − start) from the start year
```

The global demand growth setting is replaced by these per-application rates (older saved scenarios apply their global rate to every application).

**Sizing each year, pooled.** For each year, the tool sizes one pool with the demand of every application active that year (Section 8, with pooling across all of them). So a server bought for one application serves the others' spare needs: excess capacity is never added up across applications.

**The four options**, each priced year by year and discounted to present value:

| Option | Cost each year |
|---|---|
| API | Language-model tokens × API prices (cached input at a discount, Section 11). Other AI work at per-unit cloud API prices (table below). Work with no cloud API is priced as rented GPUs (marked † in the results); below 0.25 GPU it runs on existing servers. |
| GPU rental (GPU-as-a-service) | On demand (default): one rentable unit reserved all year, plus the hours of work ÷ utilisation reached by autoscaling above it at the on-demand price, with the fleet in each period rounded up to whole rentable units and whole model copies (v0.11.1), never more than reserving the peak all year. Reserved: GPUs needed that year (newer GPUs do more each, below), in whole rentable units, × 8,760 hours × reserved price. Both add staff, software licence and cloud overhead (v0.9.19). Rented capacity follows demand year by year. |
| Own + colocation | Server purchases (whole 8-GPU servers, bought when the pooled need exceeds what is installed; after 5 years kept in service or sold at auction, below; optionally one spare server, N+1) + network, storage and security equipment (15% of each server purchase) + software + GPU maintenance + staff + energy (IT energy × PUE × tariff, paid to the operator) + colocation fee (installed IT kW × price per kW per month × 12; the price is per kW of contracted IT load and excludes metered electricity, which is the separate energy line). |
| Own + own data centre | The same server, software, maintenance, staff and energy lines + facility build in the first year with demand + facility maintenance every year from then on. If an existing facility has spare power and cooling (Setup), there is no build and no facility maintenance cost. |

Staff follow Section 11 (4 FTE minimum per site + 1 per 100 GPUs; the minimum was 2 until v0.11.1, when a review found it too thin for platform, security and on-call cover) and are the same in both owned options; a colocation operator runs the building, not the servers.

**Network, storage and security equipment.** Each server purchase carries 15% of its price for switches, storage, firewalls and security appliances, including key management (`owned_infra_share`, Medium confidence). Bills of materials for AI clusters put GPU servers at 60-70% of capital cost and networking at 10-25% [S85]; a small inference deployment needs little storage beyond the servers' own drives, so the lower end is used.

**Redundancy (optional).** Setup can add N+1, for workloads that must survive a server failure: the fleet must still meet the need after losing its largest server. The test is applied to the fleet as a whole, so it counts the two-server minimum and servers of older generations, and a spare is bought only when the fleet does not already pass it. Until v0.11.0 a whole extra server of the newest generation was added on top of the need every year, which built 146.6 GPU-equivalents for a need of 29.3 in year 10 of the DRC example. The extra servers add their purchase, equipment, software, maintenance, energy and colocation space. A second site for disaster recovery is not modelled. With N+1 off (the default), the Costs tab says what share of the peak need one failed server would still leave served, for the worst year (v0.11.5). In the Madagascar example two servers run at 50% to 92% of capacity, so at year 10 one server serves 55% of the need.

**Price declines.** Two rates, set in Setup:

- *API prices* (tokens and per-unit API prices): 20% per year by default (`api_price_decline`, Low confidence). The price of a fixed level of performance has fallen 9x to 900x per year depending on the task [S82], about 10x per year for an LLM of equivalent performance [S83]. A government does not keep paying for last year's capability: it moves to newer models, so its bill per token for a chosen tier falls far less. 20% is a conservative planning value.
- *GPU rental and GPU server prices*: 0% by default (`hw_price_decline`). Rental prices fell more than 60% in 2025 and then rose about 40% between October 2025 and March 2026 [S84]: there is no stable trend to project.

**Newer hardware does more per GPU.** A GPU bought or rented in year y does `(1 + gain)^(y − 1)` times the work of a year-1 GPU, for the same spend (`compute_gain_per_year`, 25% by default, Medium confidence). The gain is per dollar, not per GPU: newer GPUs cost more per hour and per unit (an H100 rents for about $3 an hour from a neocloud, a B200 for $6 to $8), and the model nets that out by charging the year-1 price for a year-1 equivalent. GPU counts, server counts and kW in later years are therefore year-1 equivalents, not literal instances; a real year-8 purchase is a different, hotter and dearer GPU. Sizing stays in year-1 GPUs; the conversion happens when capacity is bought or rented:

```
work per GPU bought in year y   = (1 + gain)^(y − 1)
GPUs rented in year y           = ceil(GPUs needed (year-1 GPUs) / work per GPU of year y)
installed capacity (year-1 GPUs)= Σ over cohorts still in service: servers × GPUs per server × work per GPU of their year
servers bought in year y        = ceil((need + spare − installed capacity) / (GPUs per server × work per GPU of year y))
energy                          = installed GPUs × kW per GPU × (idle + (1 − idle) × need / installed capacity) × 8,760 × PUE × tariff
```

So a refresh in year 6 replaces year-1 servers with fewer, newer ones, and growth later in the period needs fewer added servers. Power per GPU is kept constant, which is consistent with the profiles (H200 1.4 kW, B200 2.0 kW, GB300 2.1 kW all-in, Annex B). The API option is unaffected: its prices have their own decline.

Evidence: Epoch AI finds that FLOP/s per dollar of ML GPUs doubles every 2.07 years, about +40% per year [S86]. For the top GPU at any time the doubling is 2.95 years, about +27% [S86]. SemiAnalysis InferenceX gives cost per million tokens at matched interactivity for Llama 3.3 70B (FP8, 8k in and 1k out, owning-hyperscaler TCO of $1.73 per B200 chip-hour and $1.22 per H200 chip-hour): B200 is 1.4x to 1.45x the work per dollar of H200 at 45, 76 and 108 tokens per second per user, the interactivity points of the tool's Medium profile, and a snapshot at higher interactivity shows up to 2.2x [S134]. B200 followed H200 by about a year, so one generation step is worth roughly 25% to 45% a year per dollar on this model. 25% sits at the low end of the measured and Epoch figures, not clearly below all of them; the sensitivity table adds a 40% row.

With 0% on both price declines, owning is favoured, because API and rental are paid every year while servers are bought upfront.

**Own data centre: build and maintenance.**

```
design IT load      = peak installed IT load over 10 years × (1 + 30% buffer)
facility build      = design IT load (MW) × build cost per MW (size curve × country factor)
facility maintenance = 5% of the build cost per year, from the first year of use
```

- *Buffer.* Facilities are built with spare capacity above the IT load installed: 30% is used as best practice (`facility_buffer`, adjustable).
- *Build cost by size.* Small sites cost more per MW because power intake, UPS, cooling plant, fire suppression and security are largely fixed. The tool uses this curve (analyst assumption from the World Bank team, Medium confidence), interpolated on the logarithm of capacity and flat outside its ends:

| Design IT capacity | 0.1 MW | 0.5 MW | 1 MW | 5 MW | 10 MW | 20 MW | 50 MW |
|---|---|---|---|---|---|---|---|
| Build cost, $M per MW | 40 | 30 | 25 | 22 | 20 | 15 | 12 |

- *Country factor.* The curve is the global level. Each country is scaled by its Turner & Townsend construction cost relative to the global default of $11.0 per W (Section 8.1): Ghana uses the Sub-Saharan Africa average, $10.51 per W, so × 0.955. Liquid cooling and the Low / High cases apply as in Section 8.1. A client quote in $ per MW replaces the curve.
- *Maintenance.* 5% of the build cost per year (`maintenance_share`, the same rate as GPU maintenance). Facility staff, security, insurance and generator fuel are not counted separately.
- *Energy* (IT × PUE) is counted separately in both owned options.

Example: a peak of 1 MW of IT in Ghana is built as 1.3 MW. Curve at 1.3 MW: $24.5M per MW, × 0.955 = $23.4M per MW, so the build costs $30.4M and maintenance $1.5M per year. One 8-GPU server (11 kW peak, 15 kW built) sits below the curve's first point: $38.2M per MW, a build of $0.56M.

**Per application and for the portfolio.** The per-application table prices each application alone, so each owned row carries its own servers, staff and facility. The portfolio row prices all applications together. The difference between the portfolio and the sum of the rows is the saving from sharing: large for owned options (one team, one facility, pooled servers), small for GPU rental (pooled peaks), nil for API (tokens add up).

**Hardware.** For each set of applications the tool picks the hardware with the lowest cost of its cheapest option, with the same grid and size rules as before (Section 8).

### Price references and ownership choices (v0.9.11)

The cost of each option depends on what the government actually buys. The defaults follow what a government usually buys, not the cheapest offer on the market; every choice is in Setup.

**API prices.** Three references, per model class (dollars per million tokens, input / output):

| Reference | Small (8B) | Medium (70B) | Medium reasoning (~120B, v0.9.23) | Large (DeepSeek class) | Source |
|---|---|---|---|---|---|
| Hyperscaler in region (default): the same open models on AWS or Azure | 0.15 / 0.15 (Ministral 8B) | 0.72 / 0.72 (Llama 3.3 70B) | 0.18 / 0.72 (gpt-oss-120b, Bedrock regional; 0.15 / 0.60 in US East) | 0.74 / 2.22 (DeepSeek v3.2, Mumbai, São Paulo, Jakarta) | [S109, S131] |
| Open market: median of the cheapest providers | synced weekly | synced weekly | synced weekly (fallback 0.10 / 0.50) | synced weekly | [S21, S131] |
| Proprietary frontier models, regional processing (+10%) | 0.22 / 1.375 (GPT-5.4 nano) | 0.825 / 4.95 (GPT-5.4 mini) | 0.825 / 4.95 (GPT-5.4 mini) | 2.75 / 16.50 (GPT-5.4) | [S110] |

**Model sizes (v0.9.23).** Four sizes: small (~8B), medium (~70B), medium reasoning (~120B mixture of experts, gpt-oss-120b class) and large reasoning (~670B mixture of experts, DeepSeek R1 class). The process and research agents use medium reasoning by default; large reasoning stays a choice for each application. Until v0.9.22 both agents used the large model. That was an assumption, not a requirement: the agents need multi-step reasoning and tool use, which gpt-oss-120b provides on a single 80 GB GPU (its mixture-of-experts weights are quantized to about 4 bits) [S132]. On published benchmarks it is close to DeepSeek R1 (GPQA with tools 80.9% vs 81.0%; SWE-bench Verified 62.4% vs about 65.8%), though below it on Artificial Analysis's overall index [S132]. The difference in cost is large: one copy of the large model needs 8 H200 (about 700 GB of weights), the medium reasoning model one GPU. Throughput is measured on InferenceX: 6,362 tokens/s per H100, 6,798 per H200 and 36,090 per B200 at 90 tokens/s per user, 8,000 input and 1,000 output tokens [S132]. For small countries this removes an 8-GPU block rented all year: hyperscaler GPU rental for the Guatemala example portfolio falls from $3.93M to $1.74M over 10 years, and for Laos from $3.93M to $1.12M.

A government can also commit for several years and negotiate a discount. Published discounts apply to reserved capacity (Azure provisioned reservations: up to 64% for a month, 70% for a year, against the hourly provisioned rate [S111]), not to the per-token price, so the default is 0% and the discount is set from a real offer.

**GPU rental.** The hardware profiles carry a specialised-cloud (neocloud) price, $2.60 per H200 GPU-hour [S11]. Hyperscalers, which governments usually choose, cost more:

| H200, per GPU-hour | On demand | Reserved 1 year |
|---|---|---|
| Azure ND H200 v5 | $10.60 [S112] | -35% (ND H100 v5: $7.93 vs $12.29) [S112] |
| AWS p5en | $7.91 [S113] | up to -40% [S113] |
| Average used | $9.255 = 3.56 × neocloud | $5.76 = 2.216 × neocloud |

The same multiples are applied to B200 and GB300 (assumption). *Reserved* rents the GPUs all year, 24/7, at the reserved price. *On demand* (default) follows the work, with four rules that make the rented capacity deliver the same tokens, at the same service level, as the API it is compared with (v0.9.19):

- *Whole rentable units.* Hyperscalers rent B200 and H200 only as whole 8-GPU servers: AWS sells P6-B200 in a single size, p6-b200.48xlarge, $113.93 an hour for 8 GPUs, offered only in US regions [S124]. H100 is the exception: AWS (p5.4xlarge, since August 2025) and Azure (NC40ads H100 v5) rent a single H100, at $6.88 and $6.98 an hour on demand in US East, $4.42 with a 1-year AWS reservation; Google's 1-, 2- and 4-GPU H100 are Spot or Flex-start only, not usable for a production service [S129]. The tool rents hyperscaler capacity by the unit of each hardware profile (1 GPU for H100, 8 for H200 and B200, 72 for a GB300 rack) and neocloud capacity by the GPU (v0.9.21).
- *One copy of the largest model.* Whatever the unit, the rented fleet never has fewer GPUs than one copy of the largest model in use needs: 2 H100 for a 70B model in 8-bit (about 70 GB of weights on 80 GB GPUs, which need tensor parallelism [S130]), 8 H200 or B200 and 4 B300 for a ~670B model (about 700 GB). This also applies at a neocloud (v0.9.21; before, a neocloud could bill one GPU for a model that cannot fit on it).
- *One unit always running.* An interactive service keeps at least that minimum running, with the model loaded: a new instance and a 70B model take minutes to start, too long for the first request. That unit runs all year and is billed at the reserved price, the cheaper way to pay for 24/7 use.
- *Autoscaling does not follow bursts.* Above that unit, billed hours are the hours of work divided by the utilisation autoscaling can reach. Applications are sized for minute-scale bursts and SLA headroom that autoscaling (minutes to start) cannot track, so in any hour the rented fleet carries that headroom: an interactive application uses at most 1 ÷ (burst × SLA headroom) of it, 0.45 for the staff copilot, capped at 0.6 (assumption, Low). Batch work uses the cap. The portfolio's figure is weighted by GPU-hours of work. Taking the larger of the running unit and the scaled hours, rather than their sum, is a lower bound on what is billed.
- *Never more than reserving the peak all year.*

Large on-demand capacity is not always available at hyperscalers, and B200 is not offered in most client-country regions; reserving removes the first risk, not the second.

**Operating rented GPUs (v0.9.19).** Renting GPUs is running your own model on someone else's hardware. Three costs are added to the rental, and to the GPUs the API option rents for work with no API:

- *Staff:* 1 FTE plus 1 per 200 GPUs rented on average (serving stack, autoscaling, model updates, security, on-call), half the owned ratios because there is no hardware to run (assumption, Low).
- *Software:* the same serving licence as owned GPUs (NVIDIA AI Enterprise, $4,500 per GPU per year [S115]), per GPU rented on average; none with the open-source option.
- *Cloud overhead:* 10% of the rental for the support plan and the services around the GPUs. AWS support is billed as a sliding share of the monthly bill, 10% on the first slice down to 3% above it, about 5-7% for a $20,000 to $500,000 monthly bill [S123]; storage, load balancing, logging and egress add about 3-5% (assumption, Low).

The API price already includes all of these; integration work on the government side is the same for every option and is not counted.

**Hardware for rental and for owning (v0.9.21).** The owned options take the hardware that is cheapest to own (v0.9.19), and GPU rental takes the hardware that is cheapest to rent, chosen separately among all profiles, including an H100 profile that exists only for rental (H100 is the previous generation and no longer the cheapest to buy) and whatever the country's grid, since rented GPUs sit in the provider's data centre. The two choices do not affect each other. The H100 profile takes H200 throughput × 0.78: MLPerf v4.0 put 8 H200 at 31,712 tokens/s on Llama 2 70B against 21,806 for 8 H100, of which up to 14% came from a 1,000 W thermal solution [S130]. Its base price, $2.00 per GPU-hour, is the AWS 1-year reserved price divided by the hyperscaler multiple, which then reproduces $4.43 reserved and $7.12 on demand at a hyperscaler, close to the AWS and Azure list prices [S129]. H100 cannot hold the ~670B model and is not offered for it.

**Serving software on owned GPUs.** By default the NVIDIA AI Enterprise licence, $4,500 per GPU per year [S115], because serving skills are scarce in most low- and middle-income countries. The open-source option (vLLM or SGLang on Kubernetes) has no licence fee; staff is unchanged, which may understate the skills it needs.

**After the 5-year refresh period: keep or sell.** Two policies, and by default the tool takes the cheaper of the two for the portfolio (by the cost of owning with colocation), and says which one it chose:

- *Keep in service.* Servers stay in service for up to 10 years, the whole horizon, so none needs an end-of-life replacement (v0.9.18; was 8), or until newer servers cover the whole need on their own: out-of-warranty servers are then retired, oldest first, rather than kept running for nothing (assumption, Low; hyperscalers depreciate servers over 6 years and the hardware physically lasts longer [S114]). Out of warranty, their maintenance doubles (10% of capex per year, assumption), and new servers are bought only when the need exceeds the installed capacity.
- *Replace and sell at auction.* At the refresh period the servers are replaced by newer ones and sold at a public auction for 5% of their purchase price (assumption, Low). A 5-year-old HGX H100 server sits at 5-14% of its price new in American Compute's conservative band for 2028, and 2-6% a year later [S117]; a quick public sale gets the low end.

The servers chart (v0.9.22) draws capacity installed and the need at the busiest hour in one unit, year-1 servers: a server bought later does more work, so its share of the bar is larger, and the number of physical servers is printed inside the bar. Since servers are bought as soon as the need would exceed capacity, the need line stays under the bar. Labels above the bar: +N added, ↻N replaced at end of life, −N sold or retired without replacement. The chart prints, under each year, the share of installed capacity used at the busiest hour (need ÷ capacity, both in year-1 servers), in red below 50%; the note warns when the average is below 50%, which is typical of a 72-GPU rack bought for a small portfolio.

Keeping servers is often the dearer policy. Newer GPUs do much more work each (25% per year), while software, maintenance, colocation and energy are paid per GPU. For a copilot for 1 million civil servants with flat demand, keeping costs $5.51M (10 years; $5.40M with 8) and replacing and selling $4.77M over 10 years (own + colocation); the auction itself brings little ($0.04M in present value): the saving comes from running fewer, newer GPUs. Keeping wins when demand grows fast enough to use the old servers alongside the new ones.

**Idle hours opened to universities and research (option).** Owned or reserved GPUs sized for office-hour peaks are idle most of the night and at weekends: typical government use leaves 85-90% of GPU-hours idle. A share of those idle hours (Setup, 30% when ticked) can be opened to universities and research. The shared hours are valued at half the neocloud rental price (what they would otherwise pay, at an academic rate; assumption, Low) and shown as a negative cost; their electricity is added. This is the strongest economic case for owning: the same servers serve two communities.

**Effect on a large example** (copilot for 1 million civil servants, India, present value over 10 years):

| Settings | API | GPU rental | Own + colocation |
|---|---|---|---|
| Before v0.9.11 (open market, neocloud, servers replaced at 5 years) | $2.57M | $2.35M | $4.81M |
| v0.9.11 to v0.9.18 defaults (rental billed for the hours of work ÷ 0.6, no operations cost) | $3.04M | $1.53M | $4.77M |
| v0.9.19 defaults (hyperscaler on demand: whole 8-GPU B200 servers, one kept running, operations costs) | $3.04M | $5.28M | $4.77M |
| v0.9.21 defaults (rental on its cheapest hardware: 8 H200 at a hyperscaler) | $3.04M | $4.11M | $4.77M |
| Same, GPUs reserved all year | $3.04M | $8.34M | $4.77M |
| Same, neocloud on demand (single GPUs) | $3.04M | $1.16M | $4.77M |
| Defaults + open-source software + 30% of idle hours shared | $3.04M | $3.84M | $3.74M |
| Frontier API + open-source software + 30% of idle hours shared | $5.38M | $3.84M | $3.74M |

The v0.9.18 rental figure billed 31,810 GPU-hours in year 1 for work needing 19 GPUs at the peak: as if the fleet tracked every minute of demand and dropped to nothing at night. With v0.9.21 rules, year 1 costs $719,905 against $829,521 for the API: one 8-GPU H200 server reserved all year carries the average load, and staff, licence and overhead add $163,134. Over 10 years the API wins, because API prices fall faster and the reserved server does not shrink as newer GPUs need fewer of them. A neocloud renting single GPUs in-country stays the cheapest option, where one exists.

At 50,000 users, rental moves to 2 single H100s at a hyperscaler: $1.12M over 10 years (v0.9.19: $3.93M on a whole 8-GPU server), against $0.15M for the API and $2.10M to own. A portfolio that includes a ~670B model needs a full 8-GPU H200 copy at a hyperscaler, rented all year: with the agents on the large model (the default until v0.9.22), the Laos example portfolio cost $3.93M in hyperscaler rental over 10 years, the most expensive option. With the agents on the medium reasoning model (v0.9.23), it is $1.12M on 2 H100s.

| v0.10.1 defaults (pooling by weight, 2 servers minimum, on-demand billing by daily profile) | $3.04M | $5.48M | $5.54M |
| v0.10.1, neocloud on demand | $3.04M | $1.27M | $5.54M |
| v0.10.1, open-source software + 30% of idle hours shared | $3.04M | $5.15M | $4.18M |
| v0.11.1 defaults (rental fleet in whole units and model copies, 4 FTE minimum) | $3.04M | $6.01M | $6.41M |
| v0.11.1, neocloud on demand | $3.04M | $1.34M | $6.41M |
| v0.11.1, open-source software + 30% of idle hours shared | $3.04M | $5.65M | $5.05M |

Shared idle hours apply to owned and reserved GPUs only.

**Review of the DRC example portfolio (v0.10.1).** An external review of the default portfolio for the Democratic Republic of the Congo found five defects and two assumptions that needed exposing. Changes:

- *Pooling by weight.* The pooling factor depended on the number of applications, so adding small applications lowered the peak of the whole portfolio (from year 1 to year 2 in the DRC example, when three small applications start) and could make the portfolio smaller than its largest application (the copilot alone needed 48 rented GPUs, the portfolio 40). The factor now uses an effective number of applications, n_eff = (sum of peaks)² / sum of squared peaks, in GPUs, and is never below the largest peak's share. A dominant copilot with small applications pools at 0.91 to 1.00 instead of 0.76, consistent with applications that all peak in office hours.
- *At least 2 owned servers.* The refresh could leave the whole portfolio on one 8-GPU server. One server is a single point of failure, and a failed GPU server can take days or weeks to repair; the owned options now keep at least 2 servers (assumption, Medium), with N+1 in Setup on top. Power outages are a facility question (UPS and generators in the colocation or own data centre) and are already in the facility costs; a second server does not address them. GPU rental keeps one unit kept running: a cloud provider replaces a failed instance in minutes.
- *On-demand billing by daily profile.* Billed hours were the larger of the GPUs kept running and the hours of work: the reserved GPUs were assumed to absorb the peaks for free, so from year 3 the DRC bill was exactly 8 GPUs × 8,760 hours while the peak needed 16 to 32. Billed hours now follow a daily profile: in the busy window (the work-weighted peak window and peak share of the applications) the fleet carries that share of the day's work at the on-demand utilisation; outside it, the rest; on inactive days, the GPUs kept running. In each period the fleet is at least the GPUs kept running and at most the peak fleet.
- *Small-model throughput.* The small (8B) figures were derived as 3-4 times the measured 70B figure and then derated, which counted the production discount twice and left the 8B model at 1.8-2.4 times the 70B model. Figures derived as a ratio of a measured figure are no longer derated again.
- *Growth assumptions shown.* The example portfolio's growth rates now carry their reason (headcount growth, adoption ramp, trade growth, or no growth where volume follows a stable flow), shown under each application.
- *What moves the ranking (removed from the Costs tab in v0.11.10).* The Costs tab used to end with a section showing the API cost under each price reference, the four options at 0%, 10% and the default compute gain, the API decline by compute gain grid and the cost of reserving the rented peak. Changing an input in Setup shows the same result, so the section is gone from the app. The headline still states the API decline at which the API stops being cheapest and the rental cost at 0% compute gain. The documentation site (step 8) still prints the full set for the worked example, computed by the engine.

The review also suggested that the medium reasoning throughput (36,090 tokens/s per B200) was a low-interactivity point. It is measured at 90 tokens/s per user, close to the 76 used for the 70B model [S132]; the model activates about 5 billion parameters per token, which explains most of the gap.

**Follow-up review of the DRC example (v0.11.1).** A second review of v0.10.1 reproduced the sizing chain by hand and raised the following. Changes:

- *N+1 redundancy.* Switching it on added a whole extra server of the newest generation every year, on top of a two-server minimum that already covered it (colocation $8.68M, own data centre $11.56M). The rule is now that the fleet meets the need after losing its largest server. Switching it on costs $8.53M in colocation and $10.62M in an own data centre with the other changes below. It stays off by default, so the headline figures carry no spare. Years 1 to 5 of the DRC example run 3 servers at 85% to 100% of the peak, so losing one leaves 67%.
- *Rental fleet in whole units and whole copies.* The busy-window fleet was a continuous number of GPUs: a window need of 8.2 GPUs billed 8.2, where an 8-GPU server rents as 16. It is now rounded up to whole rentable units and whole model copies (a 70B model needs 2 H100, so a rented H100 fleet for it is even; v0.10.1 rented 5 and 3). GPU rental in the DRC example rises from $5.66M to $6.23M.
- *Upfront column.* The "Upfront, first year of use" figure left out the 15% network, storage and security allowance. It is now taken from the first-year bill of materials.
- *API price decline against compute gain.* The 20% a year API price decline decides the DRC ranking, and it is a different assumption from the 25% compute gain: the gain is hardware only, while the API price also falls as clients move to newer, cheaper models and as providers compete (the sources S82 and S83 measure the price of a fixed capability, not the list price of one model). The Costs tab now shows a grid of API decline (0%, 10% and the default) against compute gain, and the decline above which the API is cheapest, found by bisection on the engine: 9.7% a year in the DRC example, with the other settings at their defaults. The two settings stay separate.
- *Colocation line.* The bill line said "space and power". The price is per kW of contracted IT load and excludes metered electricity, which has its own line, so power is not counted twice. It is now labelled that way. The Sub-Saharan Africa price ($250 wholesale × 1.8 for small deployments) is Low confidence; the only local check is a retail rate card [S73].
- *Other AI applications and active days.* Annual volumes of non-token workloads were units per day × 365 with no active-days field. The field now exists (Section 4); Court transcription uses 250 sitting days.
- *Staffing.* The minimum of 2 FTE per owned site was too thin for a national platform with security and on-call duties, and is now 4 (assumption, Low); the ratio of 1 FTE per 100 GPUs is unchanged.

Result for the DRC example, 10-year present value, Base scenario, hardware as chosen by the tool: API $4.31M, GPU rental $6.23M, own + colocation $6.65M, own + own data centre $8.28M (v0.10.1: $4.43M, $5.66M, $5.78M, $7.41M). The API is cheapest only if its prices fall more than 9.7% a year.

Independent studies that find owning cheaper compare it with frontier APIs or hyperscaler on-demand prices; against the cheapest open-model APIs, owning rarely wins [S116]. The tool shows both, by its choice of reference.

### Availability: export controls, sanctions and supply (context only)

Not every option is open to every country, whatever its cost. The tool does not model this, because the rules change several times a year and no maintained dataset exists; the results page reminds the user to check.

- **Buying GPUs** depends on export licences. Some countries need a licence for advanced GPUs, some get only older generations under quotas, and sanctioned countries are closed. New GPUs also have long delivery times when supply is short.
- **Renting GPUs** abroad is being brought under the same controls for customers from restricted countries; renting in-country means the provider imports the GPUs, with the same constraints.
- **APIs** from some providers are not offered in, or to entities owned from, some countries, and a provider can suspend access to a model at short notice. Open models served by several providers reduce that risk.

**Where API data is processed.** Every API price in the tool (language models, transcription, OCR, face verification, embeddings) is a public list price. These providers mostly process data outside the client's country, often in the United States, and may move it between regions; the price does not fix the location. In-region or in-country processing, where offered, can cost more and must be agreed in the contract. The results page says so in its footnote.

**Data regulation.** The tool does not check whether an option is allowed. The results page states that the client must assess, for each application, whether its data may be processed by an API provider or a cloud outside the country, hosted by a private operator in-country (colocation or GPU rental), or must stay in a government data centre.

### Which applications can be bought as an API

All language-model types can be bought from API providers. For other AI work the tool uses these per-unit prices (Low / Base / High):

| Type | Unit | Low | Base | High | Basis |
|---|---|---|---|---|---|
| Speech-to-text, batch (default) | audio hour | $0.04 | $0.185 | $0.36 | Average of eight list prices, below |
| Speech-to-text, real-time | audio hour | $0.15 | $0.705 | $1.44 | Average of six list prices, below |
| Text-to-speech | audio hour | $0.20 | $0.80 | $1.50 | $4 / $16 / $30 per million characters [S78] × ~50,000 characters per spoken hour (assumption) |
| OCR | page | $0.0006 | $0.0015 | $0.01 | $1.50 per 1,000 pages on AWS, Google and Azure, $0.60 above 5 million a month, ~$10 with layout [S79] |
| Face verification (1:1) | verification | $0.0004 | $0.001 | $0.002 | Amazon Rekognition, Face++ [S80]; liveness not included; some providers restrict identity use |
| Retrieval indexing | 500-token chunk | $0.000002 | $0.00001 | $0.000065 | $0.02 per million tokens, $0.13 for a large model [S81] |
| Biometric deduplication (1:N) | – | not available | | | Bought from an identity-system (ABIS) vendor and run in-country; priced as rented GPUs. Compute only: the ABIS licence and matching software, usually the larger cost, are not included |
| Image and satellite analysis | – | not available | | | Custom models; priced as rented GPUs |
| Fine-tuning | – | not available | | | Training an open model; priced as rented GPUs |

**Speech-to-text prices are a blend.** Transcription APIs differ by a factor of ten, so the Base price is the simple, unweighted average of the list prices of the main providers in November 2026, and Low and High are the cheapest and dearest of them. Each transcription application is either batch (recorded audio, transcribed within hours; the default) or real-time (live captions and voice services).

| Provider and model | Batch $/audio hour | Real-time $/audio hour | Source |
|---|---|---|---|
| Groq Whisper large-v3 turbo | 0.04 | – (files only) | [S95] |
| Groq Whisper large-v3 | 0.111 | – (files only) | [S95] |
| AssemblyAI Universal-2 / Universal-Streaming | 0.15 | 0.15 | [S76] |
| Azure AI Speech batch / real-time | 0.18 | 1.00 | [S97] |
| Google Cloud dynamic batch / standard | 0.18 | 0.96 | [S98] |
| ElevenLabs Scribe v3 / Scribe v3 Live | 0.20 | 0.22 | [S99] |
| Deepgram Nova-3 pre-recorded / streaming | 0.258 | 0.462 | [S100], [S96] |
| OpenAI Whisper | 0.36 | – | [S77], [S96] |
| AWS Transcribe | – | 1.44 | [S77] |
| **Average (Base)** | **0.185** | **0.705** | |

Batch is sized as steady work over 24 hours, real-time for the busy hours (70% of the audio in 10 hours, bursts of 1.5). Both use 12 GPU-seconds per audio hour: streaming servers batch concurrent streams.

**Confirmation of the GPU estimate.** Groq sells Whisper large-v3 turbo at $0.04 per audio hour at about 216 times real time [S95]. Our rented-GPU cost is about $0.04 per audio hour (12 GPU-seconds, derated, at $2.60 per GPU-hour, sized for peaks). The cheapest API is priced at about what the GPU work costs, which supports the throughput used.

At the Base batch price, 20,000 audio hours a day cost $1.35M a year through an API, against about $0.27M for the GPUs that do the same work. At Groq's price the two are level.

Beyond technical availability, an API may be ruled out by data rules (see the note on the results page), offline use in the field, latency for real-time voice, local-language coverage, rate limits at national scale, or payment in foreign currency.

### Colocation price per kW

Colocation is priced per kW of committed IT load per month, excluding energy, which is paid on top. Wholesale benchmarks are asking rates for 250–500 kW requirements in Tier III facilities [S69, S70]. Smaller deployments, which is most government AI starts (one to a few servers, 10–60 kW), pay retail rates: published US cabinet prices work out at a median of about $364 per kW per month [S71] against the $196 wholesale average, so the tool multiplies by 1.8 below 250 kW. For Sub-Saharan Africa, the Middle East and North Africa, South Asia and developing East Asia no public wholesale benchmark was found; the regional values are assumptions (Low confidence), checked against retail points: power above the rack allowance costs $500 per kW per month in Nairobi, Dar es Salaam and Lagos [S73], and Indian providers quote INR 12,000–25,000 per kW per month [S72]. A client quote replaces the value (Setup, Client quotes). The Low / Base / High cases use ×0.8 / 1 / 1.3 in the engine; since v0.9.1 the results page shows Base figures only.

{{COLOCATION}}

## 12. Recommended step (the ladder)

*Not shown on the results page since v0.9; kept for reference and for the engine's placement view.*

The step is worded after the buying option the tool actually chose, so the two never contradict each other.

| Condition | Step |
|---|---|
| Only tiny non-LLM workloads (below 0.25 GPU) | **Below GPU threshold:** run on existing servers (CPU or a shared GPU). |
| Cheapest option is API | **Step 0:** buy as an API service (with data residency for internal data). |
| Cheapest option is GPU rental | **Step 0:** rent cloud GPUs (public or internal data), or **Step 1:** rent GPUs from an in-country provider (confidential data). |
| Owned, facility power below 1 MW | **Step 1:** own N servers in the existing government data centre / the government data centre (fit-out needed) / a secure server room to be built or leased, following the Setup answer. In colocation if Confidential servers are placed there. |
| Owned, 1 to 10 MW | **Step 2:** own N servers in a colocation data centre run by a private operator, or in a new or expanded government data centre when there is no colocation in-country. |
| Owned, 10 MW or more | **Step 3:** dedicated facility through a PPP or private operator (IFC-investable). |

Cloud and API tiers show no GPUs, racks or power in the results: nothing is built for them. The raw CSV export keeps their notional GPU count in a separate, labelled column for analysts.

If the placement rules put an application above its default tier (e.g. internal data mapped to the government data centre), the results flag it with the servers and 10-year cost it adds versus the default placement.

A PPP or IFC transaction for a facility of one or two megawatts is not realistic: transaction costs and minimum ticket sizes call for roughly 10 MW or more (assumption, adjustable). Between 1 and 10 MW, hosting in an existing colocation site is the practical route.

Triggers to move up a step: a confidential or restricted application reaches production; measured utilisation of a node stays above ~60% for two quarters; the grid check shows a warning or "unknown" (budget backup and storage before committing capex).

## 13. Worked example

{{EXAMPLE}}

## 14. Global defaults

{{DEFAULTS}}

## 15. Data sources and automatic updates

| Input | Source | Update |
|---|---|---|
| Population, internet use, labour force, unemployment | World Bank API (WDI) [S29, S15] | Weekly, GitHub Actions (`sync/worldbank.py`) |
| Public employment share | World Bank Worldwide Bureaucracy Indicators [S18] | Weekly (API source 64) |
| Electrical outages per month; share of firms with outages (fallback) | World Bank Enterprise Surveys [S19] | Weekly; the per-month indicator moved in 2026 and is found by name |
| Employment in agriculture (% of employment, ILO modeled), labour force, rural population | World Bank WDI [S68] | Weekly; codes confirmed against API metadata at each sync |
| API prices per model size | OpenRouter model list [S21] | Weekly (`sync/openrouter.py`), median of reference models |
| EGDI | UN E-Government Survey [S17] | Curated `data/egdi.csv`, every two years |
| Electricity tariff | Curated regulator data [S126, S127, S20]; Eurostat [S125]; Doing Business [S128] | Curated `data/electricity.csv`, plus weekly sync (below) |

Each synced value keeps its indicator code and year.

**Electricity tariff (v0.9.20).** What a data centre pays per kWh, as a large non-household customer. Each country takes the first value available, and the Country inputs table shows which:

1. *Entered in Setup*, from a utility quote or the tariff schedule.
2. *Curated table* (`data/electricity.csv`), checked by hand, with source and year: industrial tariffs from the COMESA Market Monitoring Report 2026 for Eastern and Southern Africa (approximate figures; Burundi commercial only) [S126]; the composite commercial and industrial tariff from the Ghana regulator's Regulatory Brief 18 for West Africa (October 2025; several of its figures come from GlobalPetrolPrices; Mali left out because its table is ambiguous) [S127]; GlobalPetrolPrices business price at 1,000,000 kWh a year where a country needs one (Kazakhstan, $0.099, March 2026) [S20].
3. *Eurostat*, synced: non-household prices for 2,000 to 19,999 MWh a year (the band of a 0.3 to 2 MW data centre), excluding VAT, latest half-year, converted at the World Bank's euro exchange rate [S125]. Covers the EU and Albania, Bosnia and Herzegovina, Georgia, Kosovo, Moldova, Montenegro, North Macedonia, Serbia, Türkiye and Ukraine.
4. *Doing Business price of electricity*, synced, for most other countries: the 2019 price for a small commercial warehouse in the largest business city [S128]. Old, and likely higher than what a data centre would pay; labelled as such.
5. *Regional median* of the values above (at least three countries).
6. *Global default*, $0.15 ($0.10 to $0.25 by scenario) [S20], only if nothing else exists.

Household prices are not used: many countries price households and industry very differently, in both directions (Kazakhstan households about half the business price; Uganda households almost four times the industrial price). Aggregator sites that republish household prices were reviewed and not used. The app reads stored snapshots only, so it also works on servers without internet access.

### How this documentation is produced (v0.11.0)

The method is written once, in `docs/methodology_text.md`. Two documents are generated from it: the single-file `docs/METHODOLOGY.md` (for printing and for clearance review) and a documentation site in `docs/site/`, built with MkDocs and published at `/docs/` next to the app. The site has one page per calculation step (inputs, requests per day, tokens per request, peak load and pooling, placement, GPUs power and facility, cost of the four options, ranking and sensitivity). Each page states the question, the inputs and output, the formula, the code and tests that implement it, a worked example, the assumptions used, the known limits and open points, and the method text.

The worked example is the default portfolio for the Democratic Republic of the Congo, with the country record frozen in `docs/worked_example.json` so that the weekly data sync does not change the documentation. Its numbers come from running the engine when the site is built. The assumptions register lists every default with its source, its confidence, and what happens to each option's 10-year total when it is moved down and up by 20%, and the nearest value at which another option becomes cheapest. The decision log (`docs/decisions/`) records the problem, the options and the reason for each choice that was argued, and marks the ones that are still open after review.

The site can be read offline: `python docs/build_offline.py` builds a zip (`sovereign-ai-compute-planner-docs.zip`, published next to the site and offered by a button on the home page and a link in the app footer) that opens from a folder with no network, search included. The zip states its version and date.

`python docs/build_site.py` rewrites the site, `python docs/build_site.py --check` fails if it is out of date or if a step names code or a test that no longer exists, and `python docs/build_site.py --refresh-example` re-freezes the example from the current country data.

## 16. Limitations

- **Usage rates for several types are assumptions** (marked Low, basis "assumption" or "uncalibrated"). They should be replaced with client data or pilot logs.
- **Pilot calibration is the next step.** Public data gives starting values, not a forecast for a specific client. A pilot's gateway or tracing export can replace measurable values: requests per day, model mix and token sizes from timestamps and token counts; active users from stable user IDs; calls per task from session or trace IDs. Adoption still needs the number of eligible users from the client, and task success needs outcome labels.
- **Hardware throughput** for small models, the GB300 medium-model figure and **GPU-seconds for non-LLM workloads** are derived or placeholders until calibrated (AIConfigurator, MLPerf [S08]). Benchmarks run one model per GPU pool; real deployments mixing several models will do somewhat worse, which the derating partly covers.
- **Rental depends on the compute gain.** GPU rental needs fewer GPUs each year only because each GPU is assumed to do more work (25% a year by default). In the Madagascar example the rented fleet falls from 18 GPUs in year 1 to 6 in year 10 while demand grows, which needs a rented GPU to do about 7.5 times more work by year 10 at an unchanged hourly price. From v0.11.6 the headline always states the gain, the cost of rental at 0% gain and, if it changes, the cheapest option at 0% (decision 0008).
- **Neocloud H100 rate follows one index.** Since v0.11.9 the H100 profile is priced at $3.10 an hour for a neocloud (Silicon Data's H100 index on 1 December 2026, 30-day range $2.94 to $3.13 [S133]) and carries its own hyperscaler rates, $4.43 reserved and $7.12 on demand, set to the AWS and Azure list prices (AWS $6.88 and $4.418 reserved, Azure $6.98, S129). Before v0.11.9 the profile was $2.00 and the hyperscaler rates were that figure times the generic multiples, so the neocloud H100 was priced about a third below the market and the default hyperscaler results are unchanged. The index page does not say whether it reflects on-demand or contract pricing, and the $2.00 reading of December 2025 is second-hand. A neocloud price is a market index and moves; check it before client use.
- **Tokens per request are fixed.** The API, rental and owned options all run the same open model at the same tokens per request, so the comparison between them is like for like and this is not an error in it. It matters when the client would choose a different API model, for example a frontier reasoning model for customs or legal work, or one that takes more steps per task: cost per task is price per token times tokens used, and tokens per task differ by model [S136, S138]. The frontier price reference already shows the scale (Madagascar example: $1.71M against $0.97M for the hyperscaler reference). Read the per-task spreads in S138 as an argument about which model to buy, not as evidence that the API is understated for the model priced.
- **Inputs to confirm with the client** (decision 0010): the copilot's user count and requests per user per day, the court's audio hours per sitting day, and the cost per FTE, which is one global figure (US$60,000) and not a local salary.
- **Backup fuel on weak grids**: facility construction costs include UPS and generators, but diesel and fuel logistics are not costed; the tool flags weak or unknown grids.
- **PUE by region** uses fleet averages from surveys (2020 regional, 2024 global), which overstate a new, well-designed site. Use the site PUE input when known.
- **Demand is flat by default.** Growth and price decline are single optional annual rates (default 0%); there is no adoption curve per application.
- **Deliberately not modelled** (planning grade): hourly load curves, per-model-copy and GPU memory checks, Monte Carlo simulation, AIConfigurator lookup tables, spillover between tiers.
- **Vendor figures** (NVIDIA) are used for structure and calibration ranges, not as final values.
- **Placement** is a policy decision. The tool applies the rules the user sets; it does not interpret the law.

## Annex A. Facility values by country and site calibration

{{FACILITY}}

**Calibrating a specific site.** The Schneider Electric TradeOff Tools [S48] give a site-level estimate (±20%):
1. *Data center capital cost calculator*: enter IT load (kW), rack density, cooling architecture (air or liquid), redundancy and build or prefabricated. Read the $/W; enter it in Setup → Client quotes as data centre build cost per MW IT (× 1,000,000).
2. *Data center efficiency and PUE calculator*: enter the location (climate), cooling type and load. Read the annual PUE; enter it in Setup → Site PUE.


## Annex B. Hardware evidence and vendor claims

Evidence per profile:

{{HARDWARE_EVIDENCE}}

### Cross-checks against new sources (v0.9.7)

The hardware defaults were checked against chip prices from Epoch AI [S88], vendor list prices and independent power figures. Every check confirms the values already used; none was changed.

| Figure | Value used | Independent evidence | Result |
|---|---|---|---|
| H200 capex per GPU | $40,000 | Supermicro HGX H200 8-GPU server from $319,421.64, about $39,900 per GPU [S89]; Epoch chip price × server factor ~1.35 [S88] | Confirmed |
| B200 capex per GPU | $50,000 (was marked placeholder) | New HGX B200 8-GPU nodes $360K-$470K, midpoint about $51,900 per GPU [S90]; street prices $300K-$500K+, Aivres from about $340K [S91] | Confirmed; no longer a placeholder |
| GB300 capex per GPU | $65,000 | Epoch chip price $38-49k [S88] × rack-scale server factor ~1.35-1.5 | Consistent; Low confidence (no public rack price) |
| GB300 power per GPU | 2.1 kW all-in | 2.12 kW all-in per chip at 1,400 W TDP [S92]; HPE rack 132 kW nominal for 72 GPUs, 1.83 kW per GPU before network and storage [S93] | Confirmed |
| B200 power per GPU | 2.0 kW all-in | 1,000 W TDP per GPU [S94]; all-in is about 2x TDP, as for H200 (1.4 kW for 700 W) | Consistent |
| GB300 vs B200 on a dense 70B model (v0.9.14) | was B200 × 1.3, derived and derated | MLPerf Llama 2 70B offline: GB300 NVL72 15,779 tok/s per GPU [S118] vs 8x B200 12,841 [S119]: 1.229x | Now measured: B200 InferenceX figures × 1.229, no derating. Rack-scale result on a short-sequence batch workload |
| GB300 vs H200 throughput | 4.6-7.3x per GPU (large model) | InferenceX at fixed interactivity [S44]; MLPerf about 5x [S45] | Unchanged; vendor 65x rejected (below) |

Server factor = server price per GPU ÷ chip price: it covers CPUs, memory, NVLink switches, network cards, chassis and margin.

### Liquid cooling: what it changes (v0.9.14)

Three profiles cover liquid cooling against the air-cooled HGX B200:

- **HGX B300 8-GPU, liquid-cooled (P4)**: the realistic first step, bought in 8-GPU servers. 1.9 kW per GPU all-in [S120], $60,000 per GPU [S122], cooling overhead 18% lower (PUE), facility 8.5% dearer per MW. Throughput is taken as the measured B200 figures: B300 has the same memory bandwidth, so no gain is credited for dense models.
- **GB300 NVL72 (P2)**: 72 GPUs per rack. 1.229 times B200 per GPU on a dense 70B model (measured, above) and about 4 times on large mixture-of-experts models [S44].

Liquid cooling on its own saves energy, not money: energy is a small share of the cost of owning, and liquid-cooled servers cost more. On a copilot for 1 million civil servants (India, 10 years, own + colocation): B200 air $4.77M, B300 liquid $5.09M, GB300 rack $19.36M (one rack, mostly idle). For 20 million: $54.74M, $60.11M and $63.67M. For a research agent on a large model for 200,000 users the GB300 rack wins: $19.51M against $35.32M for B200, because one rack does the work of 30 servers. Liquid cooling pays where the workload uses the rack-scale interconnect, where power or space is scarce, or above the density air cooling can remove. "Automatic" allows liquid profiles only on a reliable grid above 1 MW of IT.

### Vendor claims versus independent benchmarks

NVIDIA states that GB300 NVL72 delivers 65 times the tokens per GPU of HGX H200 (6,000 vs 90) and 50 times the tokens per MW on DeepSeek-R1 [S02]. Version 0.1 of this tool used those figures, which produced a 10x difference in GPUs between liquid-cooled and air-cooled hardware.

Independent measurements give a smaller gap. At 94 tokens/s per user, InferenceX measures 5,667 tokens/s per GPU on GB300 NVL72 and 779 on H200: 7.3 times per GPU, and about 3.8 times lower cost per token [S44]. Across 65-130 tokens/s per user the per-GPU gap is 4.6-7.3 times. MLPerf v5.1 reports about 5 times Hopper per GPU for GB300 on DeepSeek-R1 [S45]. NVIDIA's 65x corresponds to an operating point where H200 barely produces tokens.

The gap also depends on the model. It is largest for large mixture-of-experts reasoning models, which benefit from the 72-GPU NVLink domain, and much smaller for dense 70B models (about 2x between B200 and H200 [S44]).

For a mixed government portfolio the tool now gives a liquid-versus-air gap of roughly 2-4 times in GPUs and 1.3-3.5 times in cost. The higher end applies to portfolios dominated by large reasoning models. The hardware choice remains a policy decision tied to the grid. The air-cooled B200 profile (P3) is the middle option: newer silicon without liquid cooling.


## 17. Sources

{{SOURCES}}

Additional sanity-check tools (not used as sources): AI-DC calculator, Netray, GPUAdvisor.
