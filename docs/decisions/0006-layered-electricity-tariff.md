# 0006. Electricity tariff in layers

**Status:** accepted, v0.9.20. **Step:** 6 (power) and 7. **Code:** `sync/worldbank.py` (`read_tariffs`, `apply_tariffs`). **Test:** `test_electricity_tariff_layers_v0920`.

## Problem
The country table showed no electricity price for several countries (Kazakhstan among them), and a single global default of $0.15 per kWh hid large differences.

## Decision
Use the first available of: the value entered in Setup; the curated `data/electricity.csv` (17 countries, from COMESA 2026, PURC 2025 and national sources); Eurostat `nrg_pc_205` for 2 to 20 GWh excluding VAT (about 38 countries); Doing Business 2019 (US cents per kWh, old and labelled as such); the median of the country's region; the global default.

## Consequences
Every value shows its source and year. Doing Business 2019 is old, and the regional median is a proxy: both are marked in the table.
