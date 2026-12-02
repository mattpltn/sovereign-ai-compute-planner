# Sovereign AI Compute Planner (draft)

Planning tool for governments: from a list of AI applications to tokens, GPUs, megawatts and a 10-year cost for four ways of delivering them: **API**, **GPU rental**, **owning servers in a colocation data centre**, and **owning servers in the government's own data centre**. Planning-grade, not engineering design or a procurement specification. The current version is the top entry of [CHANGELOG.md](CHANGELOG.md).

**Status:** private draft. Not cleared for publication. Do not share outside the core team until clearance.

**Documentation:** one page per calculation step, a worked example, an assumptions register and a decision log, in [`docs/site/`](docs/site/index.md). Published at `/docs/` next to the app, with a zip for offline reading. `mkdocs serve` shows it locally. **Methodology:** [docs/METHODOLOGY.md](docs/METHODOLOGY.md), the whole method in one file (formulas, evidence, sources). **Changes:** [CHANGELOG.md](CHANGELOG.md).

## The calculation in eight steps

Each step has a page in the documentation with its formula, worked numbers, assumptions and known limits.

1. [**Inputs.**](docs/site/step-1-inputs.md) A country and a list of applications chosen from a catalogue, each with a volume, a data class, a start year and a growth rate.
2. [**Requests per day.**](docs/site/step-2-requests.md) Volume times the usage rate of the application type, over its active days.
3. [**Tokens per request.**](docs/site/step-3-tokens.md) Input, cached and output tokens, with reasoning, agent steps and retries. Method: NVIDIA AI Tokenomics worksheet [S01], input and output kept separate [S07].
4. [**Peak load and pooling.**](docs/site/step-4-peak.md) Busy-hour tokens per second by model size, pooled across applications with a factor weighted by size.
5. [**Placement.**](docs/site/step-5-placement.md) Data class to tier [S13, S14]. The results price every application under all four options and flag where the client's rules may not allow one.
6. [**GPUs, power and facility.**](docs/site/step-6-gpus-power.md) Peak ÷ (tokens per second per GPU × derating) → GPUs → IT kW → facility MW (PUE) [S02, S03]. Hardware is chosen separately for owning and for renting.
7. [**Cost of the four options.**](docs/site/step-7-cost.md) Year by year, discounted, with every cost recorded as a bill of materials line (quantity × unit price).
8. [**Ranking and sensitivity.**](docs/site/step-8-recommendation.md) The cheapest option, a range, and the assumptions that change it: API price reference, compute gain, reserved rental, and API price decline against compute gain with the break-even.

## The app

Tabs: **1 Setup** (country, scenario, finance and ownership choices), **2 Applications**, **3 Sizing** (model and GPUs per application and option, and why each hardware profile was or was not chosen), **4 Bill of materials** (what each option acquires, in quantities, for a chosen year), **5 Costs** (the ranking, costs by application, and a chart of cost by year and type), **Evidence** (every default with its source and confidence) and **Saved work** (save a scenario as a link that holds the whole scenario; nothing is stored on a server). Downloads are on the Costs tab: summary (CSV), the full calculation (ZIP of CSV files), the bill of materials for every year (CSV) and the scenario (JSON).

The user provides a country, a scenario and the applications. For each application: a type (staff copilot, citizen assistant, document extraction, process agent, research agent, speech to text, OCR, biometrics and others), the volume the client knows (staff with access, documents per day, audio hours per day) and a data class. The tool proposes an example portfolio sized from the country's population, labour force and trade, to edit.

Usage rates, token sizes, peaks and GPU-seconds come from the type (`data/catalogue/archetypes.yaml`), each with its evidence and a confidence level. Any of them can be overridden per application under Advanced.

## What the tool gets itself

| Input | Source | How |
|---|---|---|
| Population, internet use, outages, labour force, unemployment | World Bank API (WDI) | `sync/worldbank.py`, weekly |
| Public employment share | World Bank Worldwide Bureaucracy Indicators | same |
| Electricity tariff | Layers: Setup entry, curated `data/electricity.csv` (COMESA, PURC, national sources), Eurostat `nrg_pc_205` (about 38 countries), Doing Business 2019, regional median, global default | `sync/worldbank.py`, weekly; the table shows source and year per country |
| API prices | Three references: hyperscaler list prices (default), open-market median from OpenRouter, frontier | `sync/openrouter.py`, weekly, and `defaults.yaml` |
| EGDI | UN E-Government Survey | curated `data/egdi.csv` (no API, biennial) |
| PUE, derating, facility and colocation cost, hardware, refresh, compute gain | cited defaults | `data/catalogue/*.yaml`, reviewed yearly |

The sync runs in GitHub Actions (`.github/workflows/sync.yml`, Mondays) and commits a dated snapshot. The app reads snapshots only, so it works on servers without outbound internet (Posit Connect).

## Known limits

The documentation lists them per step and in [Limitations](docs/site/limitations.md). The main ones:

- **Usage rates, token sizes and the example portfolio are analyst defaults**, mostly Low confidence, not data. Next: upload of pilot gateway logs to replace them.
- **The ranking depends on two assumptions about technology progress:** compute gain per year (hardware only) and API price decline per year. The Costs tab shows both as a grid with the break-even; the [assumptions register](docs/site/assumptions.md) lists what else moves the result. Decision [0009](docs/decisions/0009-api-price-decline.md) is open.
- **GPU throughput mixes measured benchmarks and derived figures** (InferenceX, MLPerf, vendor data). The small model is derived and conservative.
- **No mixed option yet:** some applications on the API and the rest hosted. Today each option is priced for the whole portfolio.
- **The tool does not decide which options are allowed.** The client checks its data protection and sector rules.

## Run

```bash
pip install -r requirements.txt
python -m pytest -q          # engine must reproduce reference/Sovereign_AI_Compute_Planner_v0.1.xlsx
shiny run app.py             # http://127.0.0.1:8000
```

Deploy to Posit Connect: `rsconnect deploy shiny . --entrypoint app:app`.

**GitHub Pages (no server).** `.github/workflows/pages.yml` exports the app with Shinylive on every push to `main`: Python runs in the visitor's browser (WebAssembly), nothing is sent to a server. It also builds the documentation into `/docs/` and the offline zip. Enable it once in Settings → Pages → Source: GitHub Actions. First load takes 20-40 seconds.
Note: on GitHub Free/Pro, a Pages site is public even when the repo is private. That includes the documentation and its zip.

Local static test: `shinylive export . site && python -m http.server --directory site 8008`.

## Documentation commands

```bash
pip install -r requirements-docs.txt
python docs/build_methodology.py        # docs/METHODOLOGY.md from docs/methodology_text.md
python docs/build_site.py               # docs/site/ (step pages, worked example, assumptions register)
python docs/build_site.py --check       # what CI runs: stale pages, or a step naming code or a test that no longer exists
python docs/build_offline.py            # the offline zip, into site/docs
mkdocs serve                            # read the site locally
```

The maintenance rules for every change, by a person or an assistant, are in [CLAUDE.md](CLAUDE.md).

## Layout

```
engine/        pure-Python model (no UI): demand, sizing, options, bill of materials
data/catalogue application types, non-token workloads, hardware, defaults, colocation, facility, sources (YAML, every value sourced or flagged)
data/snapshots synced country data and API prices (JSON, written by sync/)
sync/          World Bank, Eurostat and OpenRouter sync scripts
app.py         Shiny for Python interface
docs/          method text, generated METHODOLOGY.md, documentation site (docs/site, generated), steps, decision log
reference/     the Excel v0.1 and its generator, the audited reference
tests/         engine vs Excel, sizing, rental billing, bill of materials, documentation checks
```
