"""Four ways to deliver the same applications, year by year, over the horizon (v0.9).

For each application, and for all applications together:
  API              : pay per token (language models); non-LLM work on rented cloud GPUs
  GPU-as-a-service : rent the GPUs needed each year, by the hour
  Owned + colocation: buy whole servers when needed, host them in a commercial data centre (price per kW)
  Owned + own data centre: buy servers and build (or use) a facility sized for the peak year

Demand starts in each application's start year and grows at its own rate. Capacity for the portfolio is sized
on the combined, pooled load of each year: excess capacity of one application is not added to another's.
No data classification or hosting rule is applied here; the results carry a note that the client must check
data regulation.
"""
from __future__ import annotations

import dataclasses
import math

from engine.model import (SCENARIOS, candidate_hardware, grid_weak, cost_params, demand_rows, facility_for, finance,
                          nontoken_rows, size_tier, staff_fte, _roundup)

OPTIONS = ("API", "GPU-as-a-service", "Owned + colocation", "Owned + own data centre")
SIZE_NAME = {"S": "small model (~8B)", "M": "medium model (~70B)", "R": "medium reasoning model (~120B)",
             "L": "large reasoning model (~670B)"}
POOL = "P"
_SCALE = ("sessions", "peak_eq_tps", "avg_eq_tps", "annual_uncached_input_m", "annual_cached_input_m",
          "annual_output_m", "annual_eq_m", "daily_eq")
_SCALE_NT = ("gpu_hours_day", "peak_gpus", "units_per_day")


def colo_price(country: dict, d: dict, scenario: str = "base", it_kw: float = 0.0) -> dict:
    """USD per kW of committed IT per month for this country, with provenance."""
    c = d["colocation"]
    iso, region = country.get("iso3"), (country.get("region") or "").strip()
    q = (country.get("_quotes") or {}).get("colo_usd_per_kw_month")
    if q:
        return dict(value=q, src="client quote", small=False)
    mk = c["wholesale_by_country"].get(iso) if iso else None
    rg = c["wholesale_by_region"].get(region)
    if mk:
        v, src = mk["value"], f'{mk["market"]} [{mk["source"]}]'
    elif rg:
        v, src = rg["value"], f'{region} proxy: {rg["note"]} [{rg["source"]}]'
    else:
        v, src = c["wholesale_default"]["value"], "global default"
    small = 0 < it_kw < c["small_deployment_kw"]["value"]
    f = c["small_deployment_factor"]["value"] if small else 1.0
    return dict(value=v * f * c["price_range"][scenario], wholesale=v, src=src, small=small)


def build_cost_per_mw(design_mw: float, country: dict, hw: dict, d: dict, scenario: str = "base") -> dict:
    """Own data centre build cost, USD per MW of IT capacity, from the size curve scaled to the country."""
    f = d["facility"]
    pts = f["capex_scale_curve"]["points"]
    x = max(design_mw, 1e-6)
    if x <= pts[0][0]:
        base = pts[0][1]
    elif x >= pts[-1][0]:
        base = pts[-1][1]
    else:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= x <= x1:
                t = (math.log(x) - math.log(x0)) / (math.log(x1) - math.log(x0))
                base = y0 + t * (y1 - y0)
                break
    fac = facility_for(country, hw, d, scenario)          # country $/W x range x cooling, relative to the default
    rel = fac["capex_per_mw"] / (f["capex_usd_per_w_default"]["value"] * 1e6)
    return dict(value=base * 1e6 * rel, curve_musd_per_mw=base, country_factor=rel, src=fac["capex_src"])


def _factor(app_meta: dict, y: int) -> float:
    s, g = int(app_meta.get("start_year") or 1), float(app_meta.get("growth") or 0.0)
    return 0.0 if y < s else (1 + g) ** (y - s)


def _year_rows(dem, nt, meta, y):
    out_d = [dict(r, tier=POOL, **{k: r[k] * _factor(meta.get(r["id"], {}), y) for k in _SCALE if k in r}) for r in dem]
    out_n = [dict(w, tier=POOL, **{k: w[k] * _factor(meta.get(w["id"], {}), y) for k in _SCALE_NT if k in w}) for w in nt]
    return out_d, out_n


def _years(d):
    return range(1, int(d["horizon_years"]["value"]) + 1)


def api_reference_prices(d, ref, market):
    """Token prices per model class for the chosen API reference (v0.9.11).

    open_market: synced median of open models (OpenRouter); hyperscaler: the same kind of open models on a
    hyperscaler in a regional data centre; frontier: proprietary frontier models with the regional-processing uplift."""
    if ref == "open_market" or ref not in d["api_reference_prices"]:
        return market
    t = d["api_reference_prices"][ref]
    up = 1 + t.get("regional_uplift", 0.0)
    return {c: {"input": t[c]["input"] * up, "output": t[c]["output"] * up} for c in ("S", "M", "R", "L") if c in t}


def _daily_profile(p, dem, nt, eff):
    """Busy-window share of daily work, window length and active days per year, weighted by GPU-hours (v0.10.1)."""
    meta = {a["id"]: a for a in p.apps}
    tot = P = W = A_ = 0.0
    for r in dem:
        a = meta.get(r["id"], {})
        w = r["avg_eq_tps"] / eff[r["model_class"]]
        tot += w
        P += w * a.get("peak_share", 0.8)
        W += w * a.get("peak_window_h", 8)
        A_ += w * r.get("active_days", 365)
    for x in nt:                                     # other AI work: spread evenly, every day
        w = x["gpu_hours_day"] / 24
        tot += w
        P += w * 10 / 24
        W += w * 10
        A_ += w * x.get("active_days", 365)
    if not tot:
        return dict(share=10 / 24, window=10.0, days=365.0)
    return dict(share=P / tot, window=W / tot, days=A_ / tot)


def _billed_hours(work_h, u, floor_gpus, peak_gpus, prof, unit=1):
    """On-demand GPU-hours billed in a year, from a busy window and the rest of the day (v0.10.1).

    The rented fleet in each period is rounded up to whole rentable units (v0.11.1): a hyperscaler rents an 8-GPU
    server, so a need of 8.2 GPUs bills 16."""
    days, win, share = prof["days"], prof["window"], prof["share"]
    per_day = work_h / days                           # GPU-hours of work on an active day
    unit = max(int(unit), 1)
    fleet = lambda work, hours: min(peak_gpus, max(floor_gpus, _roundup(work / (hours * u) / unit - 1e-9) * unit))
    active = days * (win * fleet(per_day * share, win) + (24 - win) * fleet(per_day * (1 - share), 24 - win))
    return min(peak_gpus * 8760, active + (365 - days) * 24 * floor_gpus)


def _on_demand_utilisation(p, dem, nt, eff, cap):
    """Share of billed on-demand GPU-hours that do work, weighted by each workload's GPU-hours (v0.9.19).

    Autoscaling follows hourly demand, not bursts: in each hour the rented fleet is sized for the burst and SLA
    headroom the application was sized for, so an interactive workload uses at most 1 / (burst x SLA headroom) of
    it, capped at on_demand_utilisation. Batch work runs at the cap."""
    meta = {a["id"]: a for a in p.apps}
    w_sum = billed = 0.0
    for r in dem:
        a = meta.get(r["id"], {})
        w = r["avg_eq_tps"] / eff[r["model_class"]]
        w_sum += w
        billed += w / min(cap, 1 / (a.get("burst", 1) * a.get("sla_headroom", 1)))
    nmeta = {w["id"]: w for w in p.nontoken}
    for x in nt:
        w = x["gpu_hours_day"]
        u = min(cap, 1 / nmeta.get(x["id"], {}).get("burst", 1)) if x["mode"] == "Interactive" else cap
        w_sum += w
        billed += w / u
    return w_sum / billed if billed else cap


def evaluate(p, d, hw, api_prices, meta, scenario="base", ids=None) -> dict:
    """Year-by-year cost of each option for the applications in `ids` (all if None), pooled together."""
    f0 = p.finance or {}
    policy = f0.get("server_end_policy") or d["server_end_policy"]["value"]
    if policy == "auto":
        # The cheaper of keeping servers in service and replacing them at the refresh period with an auction sale.
        runs = []
        for pol in ("keep", "sell"):
            q_ = dataclasses.replace(p, finance=dict(f0, server_end_policy=pol))
            runs.append(evaluate(q_, d, hw, api_prices, meta, scenario, ids))
        best = min(runs, key=lambda e: e["pv"]["Owned + colocation"])
        best["end_policy_auto"] = True
        return best
    um = d.get("throughput_uncertainty", {}).get(scenario, 1.0)
    dem_all, nt_all = demand_rows(p, d), nontoken_rows(p, d)
    dem = [r for r in dem_all if ids is None or r["id"] in ids]
    nt = [w for w in nt_all if ids is None or w["id"] in ids]
    cp = cost_params(p, d, scenario)
    q = p.quotes or {}
    r_, _, _ = finance(p, d)
    f_ = p.finance or {}
    pick = lambda k: f_[k] if f_.get(k) is not None else d[k]["value"]
    dec_api, dec_hw = pick("api_price_decline"), pick("hw_price_decline")
    cg = pick("compute_gain_per_year")                       # inference capacity per GPU of a newer purchase
    infra = d["owned_infra_share"]["value"]
    spare = 1 if getattr(p, "redundancy", False) else 0      # N+1: the fleet meets the need without its largest server
    min_srv = int(d.get("min_servers_owned", {}).get("value", 1))   # never a single point of failure (v0.10.1)
    R = int(d["gpu_refresh_years"]["value"])
    idle = d["idle_power_fraction"]["value"]
    fac = facility_for(p.country, hw, d, scenario)
    pue = fac["pue"]
    # GPU rental: the hardware profile price is a specialised (neocloud) on-demand price; a hyperscaler costs a
    # multiple of it, reserved (1-year commitment) or on demand (v0.9.11).
    base_rate = (q.get("gpu_hour_usd") or hw["gpu_hour_usd"]) * cp["hour_mult"]
    rent_ref, rent_mode = pick("gpu_rental_reference"), pick("gpu_rental_mode")
    rm = d["gpu_rental_multipliers"]["value"][rent_ref]
    rate = base_rate * (rm["reserved"] if not q.get("gpu_hour_usd") else 1.0)       # rented all year (and API fallback)
    rate_od = base_rate * (rm["on_demand"] if not q.get("gpu_hour_usd") else 1.0)   # rented only when needed
    hs = hw.get("gpu_hour_usd_hyperscaler")   # a profile may carry its own hyperscaler rates (H100, v0.11.9)
    if hs and rent_ref == "hyperscaler" and not q.get("gpu_hour_usd"):
        rate, rate_od = hs["reserved"] * cp["hour_mult"], hs["on_demand"] * cp["hour_mult"]
    od_cap = d["on_demand_utilisation"]["value"]
    # Smallest rentable unit: a hyperscaler rents whole servers (8-GPU HGX, 72-GPU rack), a neocloud single GPUs.
    unit = d["gpu_rental_unit"]["value"][rent_ref]
    inst = (hw.get("rental_unit_hyperscaler", hw.get("gpus_per_server", 1)) if unit == "server" else int(unit))
    # A model copy needs enough GPU memory: the smallest rented fleet holds one copy of the largest model (v0.9.21).
    rep = max([hw.get("min_gpus_per_replica", {}).get(r["model_class"], 1) for r in dem] + [1])
    floor_gpus = _roundup(max(inst, rep) / inst) * inst
    r_fte_min, r_gpus_fte = d["rental_fte_min"]["value"], d["rental_gpus_per_fte"]["value"]
    cloud_oh = d["cloud_overhead_share"]["value"]
    software_gpu = 0.0 if pick("software_stack") == "open_source" else hw["software_per_gpu_year_usd"]
    end_policy = policy                                      # keep in service, or replace and sell at auction
    life = int(pick("server_life_years")) if end_policy == "keep" else R
    resale = d["resale_share"]["value"] if end_policy == "sell" else 0.0
    maint_old = d["maintenance_after_warranty_multiplier"]["value"]
    share_night = pick("idle_sharing_share")                 # share of idle GPU-hours opened to universities/research
    night_rate = base_rate * d["idle_sharing_price_share"]["value"]
    capex_gpu = (q.get("gpu_capex_usd") or hw["capex_per_gpu_usd"]) * cp["capex_mult"]
    ref = pick("api_reference")
    prices = q.get("api_prices") or api_reference_prices(d, ref, api_prices)
    api_disc = 1 - pick("api_commit_discount")               # negotiated multi-year commitment
    k = hw.get("gpus_per_server", 1)
    kw_gpu = hw["kw_per_gpu"]
    fte_cost = d["cost_per_fte_usd"]["value"]
    maint = d["maintenance_share"]["value"]

    yrs = list(_years(d))
    nt_meta = {w["id"]: w for w in p.nontoken}
    sz = {}
    for y in yrs:
        dy, ny = _year_rows(dem, nt, meta, y)
        sz[y] = size_tier(POOL, dy, ny, hw, d, p.speed, p.country, um)
        sz[y]["api_llm"] = sum(x["annual_uncached_input_m"] * prices[x["model_class"]]["input"]
                               + x.get("annual_cached_input_m", 0) * prices[x["model_class"]]["input"] * cp["cache_share"]
                               + x["annual_output_m"] * prices[x["model_class"]]["output"] for x in dy) * cp["api_mult"]
        sz[y]["nt_gpus"] = (sz[y]["gpus_nontoken"] + sz[y]["gpus_batch_extra"])
        # Non-LLM work in the API option: per-unit cloud API prices where such an API exists, otherwise rented GPUs.
        api_nt, no_api_gpus = 0.0, 0.0
        for w in ny:
            ap = (nt_meta.get(w["id"]) or {}).get("api_price") or {}
            if ap.get("available", True) and scenario in ap:
                api_nt += w["units_per_day"] * w["active_days"] * ap[scenario]
            elif w["gpu_hours_day"]:
                no_api_gpus += w["peak_gpus"] if w["mode"] == "Interactive" else w["gpu_hours_day"] / 24
        below = no_api_gpus < d["gpu_threshold"]["value"]      # tiny work runs on existing servers, as elsewhere
        sz[y]["api_units"] = api_nt
        # Rented all year in whole rentable units, with the same staff, licence and cloud costs as GPU rental (v0.9.19).
        fb = 0 if below or not no_api_gpus else _roundup(_roundup(no_api_gpus / (1 + cg) ** (y - 1)) / inst) * inst
        sz[y]["api_fb_gpus"] = fb
        sz[y]["api_gpu_fallback"] = fb * 8760 * rate * (1 + cloud_oh)
        sz[y]["api_gpu_fallback_fixed"] = (fb * software_gpu + (r_fte_min + fb / r_gpus_fte) * fte_cost) if fb else 0.0
        sz[y]["api_nt"] = sz[y]["api_units"] + sz[y]["api_gpu_fallback"]
        sz[y]["busy_h"] = sz[y]["utilisation"] * sz[y]["gpus"] * 24
        sz[y]["below_threshold"] = bool(sz[y].get("below_threshold"))
    od_util = _on_demand_utilisation(p, dem, nt, sz[yrs[0]]["eff_tps"], od_cap)
    prof = _daily_profile(p, dem, nt, sz[yrs[0]]["eff_tps"])
    disc = {y: 1 / (1 + r_) ** (y - 1) for y in yrs}
    price = {y: (1 - dec_hw) ** (y - 1) for y in yrs}          # GPU rental and server purchases
    price_api = {y: (1 - dec_api) ** (y - 1) for y in yrs}     # API tokens and per-unit API prices

    # Hardware generations: a GPU bought (or rented) in year y does gain[y] times the work of a year-1 GPU,
    # at the same price per GPU. Sizing (sz[y]["gpus"]) is in year-1 GPUs.
    gain = {y: (1 + cg) ** (y - 1) for y in yrs}
    for y in yrs:
        # Rented in whole model copies as well as whole rentable units (v0.11.1): a 70B model needs 2 H100 per copy,
        # so 3.2 GPUs of need rent 4, not 5 (floor_gpus is the smallest fleet that is a whole number of both).
        sz[y]["gpus_rented"] = (max(floor_gpus, _roundup(_roundup(sz[y]["gpus"] / gain[y]) / floor_gpus) * floor_gpus)
                                if sz[y]["gpus"] else 0)

    # Owned fleet: whole servers bought when the pooled need exceeds the installed capacity; each cohort is
    # replaced after the refresh period if still needed, by newer servers that do more per GPU. Never sold.
    cohorts, fleet, sold = [], {}, {}

    def _cap(cs):
        return sum(n * k * gain[b] for b, n in cs)

    def _covers(cs, need):
        """The fleet meets the need; with redundancy, it still does after losing its largest server (N+1, v0.11.1)."""
        biggest = max((k * gain[b] for b, n in cs if n), default=0.0)
        return _cap(cs) - spare * biggest >= need - 1e-9

    for y in yrs:
        sold[y] = sum(n * k * capex_gpu * price[b] for b, n in cohorts if y - b >= max(life, R)) * resale
        aged_out = sum(n for b, n in cohorts if y - b >= max(life, R))   # end of life (or sold) this year
        cohorts = [(b, n) for b, n in cohorts if y - b < max(life, R)]
        need_cap = sz[y]["gpus"] if sz[y]["gpus"] else 0     # in year-1 GPUs; N+1 is checked on the fleet, not added here
        buy = 0
        while need_cap and not _covers(cohorts + ([(y, buy)] if buy else []), need_cap):
            buy += 1                                         # one newer server at a time, until the need is covered
        if need_cap and sum(n for _, n in cohorts) + buy < min_srv:
            buy = min_srv - sum(n for _, n in cohorts)       # at least min_srv servers whenever servers are needed
        if buy:
            cohorts.append((y, buy))
        # Retire out-of-warranty servers, oldest first, as soon as the rest covers the need: an operator does not keep
        # paying double maintenance, licences, power and space for servers newer ones have made redundant (v0.9.13).
        retired = 0
        for b_, n_ in sorted(cohorts):
            if (y - b_ >= R and need_cap and _covers([c_ for c_ in cohorts if c_ != (b_, n_)], need_cap)
                    and sum(n for _, n in cohorts) - n_ >= min_srv):
                cohorts.remove((b_, n_))
                retired += n_
                sold[y] += n_ * k * capex_gpu * price[b_] * resale
        active = sum(n for _, n in cohorts) if (need_cap or cohorts) else 0
        cap = sum(n * k * gain[b] for b, n in cohorts)
        old = sum(n for b, n in cohorts if y - b >= R)       # past the refresh period: kept, out of warranty
        replaced = min(buy, aged_out)                        # purchases that replace servers at end of life
        fleet[y] = dict(servers=active, gpus=active * k, buy=buy, replaced=replaced, aged_out=aged_out, retired=retired, capacity=cap, gpus_old=old * k,
                        largest_server=max((k * gain[b] for b, n in cohorts if n), default=0.0))
    peak_it_kw = max((f["gpus"] for f in fleet.values()), default=0) * kw_gpu
    first = next((y for y in yrs if fleet[y]["gpus"]), None)
    # Own data centre: built once, in the first year of use, for the peak installed IT load plus a spare buffer.
    design_kw = peak_it_kw * (1 + d["facility_buffer"]["value"])
    bc = build_cost_per_mw(design_kw / 1000, p.country, hw, d, scenario)
    per_mw = q.get("facility_capex_usd_per_mw_it") or bc["value"]
    build = 0.0 if p.gov_dc == "ready" else design_kw / 1000 * per_mw
    fac_maint = maint * build                                # facility maintenance, 5% of build per year

    yearly = {o: {} for o in OPTIONS}
    parts = {o: {} for o in OPTIONS}
    # Bill of materials (v0.10.0): every cost line as quantity x unit price, recorded where the cost is computed.
    # tests/test_engine.py checks that the lines add up to the yearly costs and to each part, option by option.
    bom = {o: {} for o in OPTIONS}
    nt_name = {w["id"]: (w.get("name") or w.get("label") or w["id"]) for w in p.nontoken}

    def line(o, y, part, item, qty, unit, unit_price, kind="quantity", **kw):
        if not qty:
            return                                           # nothing acquired, no cost
        bom[o].setdefault(y, []).append(dict(part=part, item=item, qty=qty, unit=unit, unit_price=unit_price,
                                             cost=qty * unit_price, kind=kind, **kw))

    for y in yrs:
        s, f = sz[y], fleet[y]
        dy, ny = _year_rows(dem, nt, meta, y)
        # API: tokens by model size and type, per-unit APIs, and rented GPUs for work with no API
        pa = price_api[y] * api_disc * cp["api_mult"]
        for c in ("S", "M", "R", "L"):
            rows_c = [x for x in dy if x["model_class"] == c]
            if not rows_c:
                continue
            pin, pout = prices[c]["input"], prices[c]["output"]
            line("API", y, "tokens", f"Input tokens, {SIZE_NAME[c]}", sum(x["annual_uncached_input_m"] for x in rows_c),
                 "million tokens", pin * pa, model_class=c)
            cached = sum(x.get("annual_cached_input_m", 0) for x in rows_c)
            if cached:
                line("API", y, "tokens", f"Cached input tokens, {SIZE_NAME[c]}", cached, "million tokens",
                     pin * cp["cache_share"] * pa, model_class=c)
            line("API", y, "tokens", f"Output tokens, {SIZE_NAME[c]}", sum(x["annual_output_m"] for x in rows_c),
                 "million tokens", pout * pa, model_class=c)
        for w in ny:
            ap = (nt_meta.get(w["id"]) or {}).get("api_price") or {}
            if ap.get("available", True) and scenario in ap:
                u_ = (ap.get("unit") or "per unit").replace("per ", "", 1)
                u_ = u_ if u_.endswith("s") else u_ + "s"
                line("API", y, "per-unit APIs", nt_name.get(w["id"], w["id"]), w["units_per_day"] * w["active_days"],
                     u_, ap[scenario] * price_api[y] * api_disc)
        if s["api_fb_gpus"]:
            fbh = s["api_fb_gpus"] * 8760
            line("API", y, "rented GPUs (no API)", "GPU-hours reserved (work with no API)", fbh, "GPU-hours",
                 rate * price[y])
            line("API", y, "rented GPUs (no API)", "Cloud overhead", fbh * rate * price[y], "USD of rental", cloud_oh,
                 kind="allowance")
            if software_gpu:
                line("API", y, "rented GPUs (no API)", "Serving software licence", s["api_fb_gpus"], "GPU-years",
                     software_gpu)
            line("API", y, "rented GPUs (no API)", "Staff", r_fte_min + s["api_fb_gpus"] / r_gpus_fte, "FTE", fte_cost)
        # API: tokens priced per million; non-LLM rented as cloud GPU-hours
        yearly["API"][y] = (s["api_llm"] + s["api_units"]) * price_api[y] * api_disc + s["api_gpu_fallback"] * price[y] + s["api_gpu_fallback_fixed"]
        # GPU-as-a-service delivers the same tokens at the same service level as the API (v0.9.19).
        # Reserved: the GPUs for the peak, in whole rentable units, all year. On demand: the hours of work divided by
        # the utilisation autoscaling can reach (bursts and SLA headroom are not followed), never less than one unit
        # kept running (a loaded model answers the first request) and never more than renting the peak all year.
        work_h = s["busy_h"] * 365 / gain[y]                 # GPU-hours of work on GPUs of that year
        G = "GPU-as-a-service"
        if rent_mode == "on_demand":
            # The unit kept running all year is reserved (cheaper than on demand for 24/7 use); hours above it are
            # on demand. Never more than reserving the peak all year.
            floor_h = floor_gpus * 8760 if s["gpus_rented"] else 0.0
            # Billed hours follow a daily profile (v0.10.1): in the busy window the fleet carries the window's share
            # of the day's work; outside it, the rest; on inactive days, only the GPUs kept running. In each period
            # the fleet is never below the GPUs kept running, and never above the peak fleet. Before, billed hours
            # were the larger of the GPUs kept running and the work: the reserved GPUs were assumed to absorb the
            # peaks for free.
            hrs = _billed_hours(work_h, od_util, floor_gpus, s["gpus_rented"], prof, floor_gpus) if s["gpus_rented"] else 0.0
            capped = s["gpus_rented"] * 8760 * rate <= floor_h * rate + (hrs - floor_h) * rate_od
            rent = min(s["gpus_rented"] * 8760 * rate, floor_h * rate + (hrs - floor_h) * rate_od)
            idle_rent = 0.0
            if hrs and capped:
                line(G, y, "rental", "GPU-hours reserved (peak fleet all year, cheaper than on demand)",
                     s["gpus_rented"] * 8760, "GPU-hours", rate * price[y])
            elif hrs:
                line(G, y, "rental", f"GPU-hours reserved ({floor_gpus} GPUs kept running all year)", floor_h,
                     "GPU-hours", rate * price[y])
                if hrs > floor_h:
                    line(G, y, "rental", "GPU-hours on demand (above the reserved GPUs)", hrs - floor_h, "GPU-hours",
                         rate_od * price[y])
        else:
            hrs = s["gpus_rented"] * 8760
            rent = hrs * rate
            idle_rent = max(0.0, hrs - work_h)
            if hrs:
                line(G, y, "rental", f"GPU-hours reserved ({s['gpus_rented']} GPUs all year)", hrs, "GPU-hours",
                     rate * price[y])
        night_rent = share_night * idle_rent
        avg_rented = hrs / 8760                              # GPUs rented on average over the year
        rparts = dict(rental=rent * price[y], night_share_value=-night_rent * night_rate * price[y],
                      staff=(r_fte_min + avg_rented / r_gpus_fte) * fte_cost if hrs else 0.0,
                      software=avg_rented * software_gpu)
        rparts["cloud_overhead"] = cloud_oh * rparts["rental"]
        if not rparts["night_share_value"]:
            rparts.pop("night_share_value")
        else:
            line(G, y, "night_share_value", "Idle GPU-hours shared with universities (value)", night_rent, "GPU-hours",
                 -night_rate * price[y])
        if hrs:
            line(G, y, "staff", "Staff to run the models", r_fte_min + avg_rented / r_gpus_fte, "FTE", fte_cost)
            line(G, y, "software", "Serving software licence", avg_rented, "GPU-years", software_gpu)
            line(G, y, "cloud_overhead", "Cloud overhead (support plan, storage, network, egress)", rparts["rental"],
                 "USD of rental", cloud_oh, kind="allowance")
        parts["GPU-as-a-service"][y] = rparts
        yearly["GPU-as-a-service"][y] = sum(rparts.values())
        s["gpu_hours_billed"], s["gpus_rented_avg"] = hrs, avg_rented
        g = f["gpus"]
        util = min(1.0, s["busy_h"] / (f["capacity"] * 24)) if g else 0.0   # busy share of installed capacity
        idle_h = (1 - util) * g * 8760                       # idle GPU-hours of the installed fleet
        night_h = share_night * idle_h                       # opened to universities and research (optional)
        it_kwh = g * kw_gpu * (idle + (1 - idle) * util) * 8760 + night_h * kw_gpu * (1 - idle)
        gpu_capex = f["buy"] * k * capex_gpu * price[y]
        common = dict(gpu_servers=gpu_capex, network_storage_security=infra * gpu_capex, software=g * software_gpu,
                      maintenance_gpu=maint * capex_gpu * ((g - f["gpus_old"]) + maint_old * f["gpus_old"]),
                      staff=staff_fte(g, d) * fte_cost if g else 0.0,
                      energy=it_kwh * pue * cp["kwh"])
        if resale:
            common["resale"] = -sold[y]
        if share_night:
            common["shared_capacity_value"] = -night_h * night_rate * price[y]
        s["night_hours"], s["night_hours_rented"] = night_h, night_rent
        cpr = colo_price(dict(p.country, _quotes=q), d, scenario, peak_it_kw)
        colo = dict(common, colocation=g * kw_gpu * cpr["value"] * 12)
        fb = build if y == first else 0.0
        own = dict(common, facility_build=fb, maintenance_facility=fac_maint if first and y >= first else 0.0)
        n_sold = ((f["aged_out"] if resale else 0) + f["retired"]) if resale else 0
        for o in ("Owned + colocation", "Owned + own data centre"):
            if f["buy"]:
                line(o, y, "gpu_servers", f'{hw["name"]} ({k} GPUs)', f["buy"], "servers bought", k * capex_gpu * price[y])
                line(o, y, "network_storage_security", "Network, storage and security equipment", gpu_capex,
                     "USD of servers bought", infra, kind="allowance")
            if g:
                if software_gpu:
                    line(o, y, "software", "Serving software licence", g, "GPU-years", software_gpu)
                if g - f["gpus_old"]:
                    line(o, y, "maintenance_gpu", "Maintenance, GPUs under warranty", g - f["gpus_old"], "GPU-years",
                         maint * capex_gpu)
                if f["gpus_old"]:
                    line(o, y, "maintenance_gpu", "Maintenance, GPUs out of warranty", f["gpus_old"], "GPU-years",
                         maint * capex_gpu * maint_old)
                line(o, y, "staff", "Staff (operations, security, platform)", staff_fte(g, d), "FTE", fte_cost)
                line(o, y, "energy", "Electricity (IT x PUE)", it_kwh * pue / 1000, "MWh", cp["kwh"] * 1000)
            if resale and sold[y]:
                line(o, y, "resale", "Servers sold at auction", n_sold or 1, "servers", -sold[y] / (n_sold or 1))
            if share_night and night_h:
                line(o, y, "shared_capacity_value", "Idle GPU-hours shared with universities (value)", night_h,
                     "GPU-hours", -night_rate * price[y])
        if g:
            line("Owned + colocation", y, "colocation", "Colocation, per kW of contracted IT load (metered electricity is a separate line)", g * kw_gpu * 12,
                 "kW-months", cpr["value"])
        if fb:
            line("Owned + own data centre", y, "facility_build", f"Data centre built ({design_kw:,.0f} kW of IT)",
                 design_kw, "kW of IT", per_mw / 1000)
        if own["maintenance_facility"]:
            line("Owned + own data centre", y, "maintenance_facility", "Facility maintenance", build, "USD of build",
                 maint, kind="allowance")
        parts["Owned + colocation"][y], parts["Owned + own data centre"][y] = colo, own
        yearly["Owned + colocation"][y] = sum(colo.values())
        yearly["Owned + own data centre"][y] = sum(own.values())
    pv = {o: sum(disc[y] * yearly[o][y] for y in yrs) for o in OPTIONS}
    pv_parts = {o: {} for o in ("GPU-as-a-service", "Owned + colocation", "Owned + own data centre")}
    for o in pv_parts:
        for y in yrs:
            for kk, v in parts[o][y].items():
                pv_parts[o][kk] = pv_parts[o].get(kk, 0.0) + disc[y] * v
    return dict(pv=pv, yearly=yearly, pv_parts=pv_parts, yearly_parts=parts, disc=disc, fleet=fleet, sizing=sz, hardware=hw["id"],
                bom=bom, hardware_name=hw["name"], gpus_per_server=k, kw_per_gpu=kw_gpu, rack_kw=hw.get("rack_kw"),
                cooling=hw.get("cooling"), kwh_price=cp["kwh"],
                peak_it_kw=peak_it_kw, peak_facility_kw=peak_it_kw * pue, pue=pue, design_it_kw=design_kw,
                colo=colo_price(dict(p.country, _quotes=q), d, scenario, peak_it_kw),
                facility_capex=build, facility_maint_year=fac_maint, build_per_mw=per_mw, build_curve=bc,
                gpu_hour=rate, gpu_hour_on_demand=rate_od, rental_reference=rent_ref, rental_mode=rent_mode,
                rental_unit_gpus=inst, rental_floor_gpus=floor_gpus, on_demand_utilisation=od_util,
                rental_hardware=hw["id"], rental_hardware_name=hw["name"],
                api_reference=ref, api_prices_used=prices, server_life=max(life, R),
                end_policy=end_policy, resale_share=resale, night_share=share_night, night_rate=night_rate,
                capex_gpu=capex_gpu, first_year=first, compute_gain=cg, gain=gain,
                tokens_pv_m=sum(disc[y] * sz[y]["annual_eq_m"] for y in yrs))


def upfront_usd(b: dict, option: str) -> float:
    """What an owned option buys in its first year of use (v0.11.1), from that year's bill of materials: servers, the
    network, storage and security allowance, and the data centre build. Zero for API and GPU rental."""
    if not option.startswith("Owned") or not b.get("first_year"):
        return 0.0
    return sum(ln["cost"] for ln in b["bom"][option].get(b["first_year"], [])
               if ln["part"] in ("gpu_servers", "network_storage_security", "facility_build"))


def _fits(h, dem):
    """The profile has a throughput figure for every model size in use (H100 cannot hold the large model)."""
    return all(r["model_class"] in h.get("supported_classes", h["tokens_per_s_per_gpu"]) for r in dem)


def _hardware(p, catalogue, d, api_prices, meta, ids=None):
    """(owned hardware, rental hardware) for this set of applications.

    Owned: the lowest cost of owning among profiles that can be bought (v0.9.19). Rental (v0.9.21): the lowest GPU
    rental cost among all profiles, including rental-only ones such as a single H100, and whatever the grid, since
    rented GPUs sit in the provider's data centre. The two choices are independent, so a cheap rental GPU does not
    change which servers the owned options buy.

    The API option does not depend on the hardware, so it is left out of both choices."""
    hw_list = catalogue["hardware"]
    air = next(h for h in hw_list if h["weak_grid_ok"] and not h.get("rental_only"))
    dem = [r for r in demand_rows(p, d) if ids is None or r["id"] in ids]
    probe = size_tier(POOL, [dict(r, tier=POOL) for r in dem],
                      [dict(w, tier=POOL) for w in nontoken_rows(p, d) if ids is None or w["id"] in ids],
                      air, d, p.speed, p.country)
    owned = [h for h in candidate_hardware(p, [h for h in hw_list if not h.get("rental_only")], probe["it_kw"] / 1000, d)
             if _fits(h, dem)]
    rental = ([h for h in hw_list if h["id"] == p.hardware_choice] if p.hardware_choice != "auto" else
              [h for h in hw_list if _fits(h, dem)])
    best_own = best_rent = None
    weak = grid_weak(p.country, d)
    cand = {h["id"]: dict(id=h["id"], name=h["name"], own_pv=None, rent_pv=None,
                          own_reason=("rental only" if h.get("rental_only") else
                                      "cannot hold the largest model in use" if not _fits(h, dem) else
                                      "not the hardware chosen in Setup" if p.hardware_choice != "auto" else
                                      "weak grid: air-cooled only" if weak is not False else
                                      f'liquid cooling only above {d["dense_profile_min_it_mw"]["value"]:g} MW of IT'),
                          rent_reason=("cannot hold the largest model in use" if not _fits(h, dem) else
                                       "not the hardware chosen in Setup"))
            for h in hw_list}
    for h in {x["id"]: x for x in owned + rental}.values():
        e = evaluate(p, d, h, api_prices, meta, "base", ids)
        if h in owned:
            key = min(v for o, v in e["pv"].items() if o.startswith("Owned"))
            cand[h["id"]].update(own_pv=key, own_reason="")
            if best_own is None or key < best_own[0]:
                best_own = (key, h)
        if h in rental:
            key = e["pv"]["GPU-as-a-service"]
            cand[h["id"]].update(rent_pv=key, rent_reason="")
            if best_rent is None or key < best_rent[0]:
                best_rent = (key, h)
    own = best_own[1] if best_own else air
    rent = best_rent[1] if best_rent else own
    for c_ in cand.values():
        c_["own_chosen"], c_["rent_chosen"] = c_["id"] == own["id"], c_["id"] == rent["id"]
    _hardware.candidates = list(cand.values())      # read by compare() for the Sizing tab (v0.10.0)
    return own, rent


RENTAL_KEYS = ("gpu_hour", "gpu_hour_on_demand", "rental_unit_gpus", "rental_floor_gpus", "on_demand_utilisation",
               "rental_hardware", "rental_hardware_name")
RENTAL_SIZING = ("gpus_rented", "gpu_hours_billed", "gpus_rented_avg", "api_gpu_fallback", "api_gpu_fallback_fixed")


def _with_rental(own: dict, rent: dict) -> dict:
    """The owned-hardware result with GPU rental (and the GPUs the API option rents) taken from the rental hardware."""
    if rent is own:
        return own
    out = dict(own)
    for o in ("GPU-as-a-service", "API"):
        out["yearly"] = {**out["yearly"], o: rent["yearly"][o]}
        out["pv"] = {**out["pv"], o: rent["pv"][o]}
        if o in rent.get("yearly_parts", {}):
            out["yearly_parts"] = {**out["yearly_parts"], o: rent["yearly_parts"][o]}
        if o in rent.get("pv_parts", {}):
            out["pv_parts"] = {**out["pv_parts"], o: rent["pv_parts"][o]}
    for k in RENTAL_KEYS:
        out[k] = rent[k]
    out["bom"] = {**own["bom"], "GPU-as-a-service": rent["bom"]["GPU-as-a-service"], "API": rent["bom"]["API"]}
    out["sizing"] = {y: {**s, **{k: rent["sizing"][y][k] for k in RENTAL_SIZING if k in rent["sizing"][y]},
                         "rental_work_h": rent["sizing"][y]["busy_h"] * 365 / rent["gain"][y]}
                     for y, s in own["sizing"].items()}
    return out


def compare(p, catalogue, d, api_prices=None, meta=None) -> dict:
    """Per application (standalone) and for the portfolio (pooled), each option with a Low / Base / High range."""
    api_prices = api_prices or d["api_prices_fallback"]
    meta = meta or {}
    ids = [a["id"] for a in p.apps] + [w["id"] for w in p.nontoken]

    def run_set(sel):
        hw, hw_rent = _hardware(p, catalogue, d, api_prices, meta, sel)
        res = {}
        for sc in SCENARIOS:
            e = evaluate(p, d, hw, api_prices, meta, sc, sel)
            res[sc] = e if hw_rent is hw else _with_rental(e, evaluate(p, d, hw_rent, api_prices, meta, sc, sel))
        res["base"]["hardware_candidates"] = getattr(_hardware, "candidates", [])
        pv = res["base"]["pv"]
        # Below the GPU threshold the GPU options cost nothing extra: the work fits on spare capacity of GPUs bought
        # for other applications. That is not a price, so the cheapest priced option is the API.
        spare = pv["API"] > 0 and not any(pv[o] for o in OPTIONS if o != "API")
        return dict(base=res["base"], range={o: {sc: res[sc]["pv"][o] for sc in SCENARIOS} for o in OPTIONS},
                    cheapest="API" if spare else min(pv, key=pv.get), spare_capacity=spare)

    apps = {i: run_set({i}) for i in ids}
    total = run_set(set(ids)) if ids else None
    if total:
        total["sensitivity"] = _sensitivity(p, catalogue, d, api_prices, meta, total)
    return dict(apps=apps, total=total,
                sum_standalone={o: sum(a["base"]["pv"][o] for a in apps.values()) for o in OPTIONS})


def _sensitivity(p, catalogue, d, api_prices, meta, total):
    """What moves the ranking (v0.10.1): API price reference, compute gain, and reserving rented GPUs.

    Hardware stays as chosen for the base case, so each line changes one thing."""
    b = total["base"]
    hw = {h["id"]: h for h in catalogue["hardware"]}
    own_hw, rent_hw = hw[b["hardware"]], hw[b["rental_hardware"]]
    f0 = p.finance or {}

    def run(**fin):
        q = dataclasses.replace(p, finance={**f0, **fin})
        e = evaluate(q, d, own_hw, api_prices, meta, "base")
        return e if rent_hw is own_hw else _with_rental(e, evaluate(q, d, rent_hw, api_prices, meta, "base"))

    pick = lambda k: f0[k] if f0.get(k) is not None else d[k]["value"]
    out = dict(api_reference={}, compute_gain={}, reserved=None)
    for ref in ("hyperscaler", "open_market", "frontier"):
        out["api_reference"][ref] = (b["pv"]["API"] if ref == pick("api_reference")
                                     else run(api_reference=ref)["pv"]["API"])
    for g in sorted({0.0, 0.10, 0.40, pick("compute_gain_per_year")}):
        out["compute_gain"][g] = (b["pv"] if g == pick("compute_gain_per_year")
                                  else run(compute_gain_per_year=g)["pv"])
    if pick("gpu_rental_mode") == "on_demand":
        out["reserved"] = run(gpu_rental_mode="reserved")["pv"]["GPU-as-a-service"]
    out["defaults"] = dict(api_reference=pick("api_reference"), compute_gain=pick("compute_gain_per_year"),
                           api_decline=pick("api_price_decline"))
    # API price decline x compute gain (v0.11.1). The API decline decides the winner in many portfolios and is as
    # uncertain as the compute gain, but the two are different mechanisms (cheaper models and competition against
    # hardware only), so they are shown as a grid and never merged into one setting.
    cur_d, cur_g = pick("api_price_decline"), pick("compute_gain_per_year")
    out["api_decline_grid"] = {ad: {g: (b["pv"] if (ad, g) == (cur_d, cur_g) else run(api_price_decline=ad, compute_gain_per_year=g)["pv"])
                                    for g in sorted({0.0, 0.10, cur_g})} for ad in sorted({0.0, 0.10, cur_d})}
    out["break_even_api_decline"] = _break_even_api_decline(b["pv"], run)
    return out


def _break_even_api_decline(pv, run):
    """The yearly API price decline above which the API is the cheapest option, with everything else as set.

    Found by bisection on the engine (API cost falls as the decline rises; the other options do not depend on it).
    Returns 0.0 if the API is cheapest even with no decline, None if it is not cheapest even at 90% a year."""
    others = min(v for o, v in pv.items() if o != "API")
    api = lambda x: run(api_price_decline=x)["pv"]["API"]
    if api(0.0) <= others:
        return 0.0
    if api(0.9) > others:
        return None
    lo, hi = 0.0, 0.9
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if api(mid) > others else (lo, mid)
    return hi


def with_no_placement(p):
    """All applications in one pool: placement does not apply in the options view."""
    return dataclasses.replace(p, class_to_tier={c: POOL for c in (1, 2, 3, 4)})


# Cost items grouped for the yearly cost chart (v0.11.11). Every item the engine records falls in one group, so the
# groups of a year add up to that year's cost; an item not listed here goes to "Other".
COST_GROUPS = (
    ("Hardware", ("gpu_servers", "network_storage_security", "resale")),
    ("Facility", ("colocation", "facility_build", "maintenance_facility")),
    ("Energy", ("energy",)),
    ("Staff", ("staff",)),
    ("Software and maintenance", ("software", "maintenance_gpu", "cloud_overhead")),
    ("Rental or API", ("rental",)),
)


def yearly_by_group(b: dict, option: str) -> dict:
    """Yearly cost of one option split into COST_GROUPS (not discounted): {group: {year: usd}}.

    The API has no item breakdown: its yearly cost is all "Rental or API".
    """
    parts = (b.get("yearly_parts") or {}).get(option) or {}
    out = {g: {} for g, _ in COST_GROUPS}
    out["Other"] = {}
    where = {k: g for g, ks in COST_GROUPS for k in ks}
    for y, total in b["yearly"][option].items():
        items = parts.get(y)
        for g in out:
            out[g][y] = 0.0
        if not items:
            out["Rental or API"][y] = total
            continue
        for k, v in items.items():
            out[where.get(k, "Other")][y] += v
    return out
