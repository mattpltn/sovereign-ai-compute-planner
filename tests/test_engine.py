"""The engine must reproduce Sovereign_AI_Compute_Planner_v0.1.xlsx on the example country.

Parity tests use the frozen v0.1 catalogue (tests/fixtures). The live catalogue has since moved to sourced defaults.
"""
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from engine import default_profile, load_catalogue, load_defaults, run

CAT, D = load_catalogue(), load_defaults()
V01 = yaml.safe_load((Path(__file__).parent / "fixtures" / "use_cases_v01.yaml").read_text())
HW01 = yaml.safe_load((Path(__file__).parent / "fixtures" / "hardware_v01.yaml").read_text())
CAT01 = {**CAT, "hardware": HW01}
# v0.1 parity: fixed diversity, flat staff, no discounting, free cached input.
D01 = deepcopy(D)
D01["diversity_mode"]["value"] = "fixed"
D01["staff_mode"]["value"] = "flat"
D01["facility_mode"]["value"] = "flat"
D01["throughput_uncertainty"] = {"low": 1.0, "base": 1.0, "high": 1.0}
for k in ("discount_rate", "demand_growth", "price_decline"):
    D01[k]["value"] = 0.0
for sc in ("low", "base", "high"):
    D01["costs"]["cached_input_price_share"][sc] = 0.0


def v01_profile():
    p = default_profile("XEX")
    p.apps = deepcopy(V01)
    p.shared_sovereign_site = False     # v0.1 had separate tiers
    return p


def base_run(**kw):
    p = v01_profile()
    p.hardware_choice = "P1"  # the Excel uses P1 for every tier
    for k, v in kw.items():
        setattr(p, k, v)
    return p, run(p, CAT01, D01)


def test_gpus_match_excel():
    _, r = base_run()
    assert [r["tiers"][t]["sizing"]["gpus"] for t in ("T1", "T2", "T3", "T4")] == [1, 184, 57, 31]


def test_facility_mw_matches_excel():
    _, r = base_run()
    assert r["totals"]["facility_mw"] == pytest.approx(0.74256, rel=1e-6)


def test_users_match_excel():
    _, r = base_run()
    u = {x["id"]: x["users"] for x in r["demand"]}
    assert u["UC01"] == pytest.approx(352664.6, rel=1e-5)
    assert u["UC02"] == 36000
    assert u["UC13"] == 0


def test_tco_matches_excel():
    _, r = base_run()
    t4 = r["tiers"]["T4"]
    assert t4["cheapest_mode"] == "Owned"
    assert t4["cheapest_cost"] == pytest.approx(8326258.896, rel=1e-6)
    assert r["tiers"]["T3"]["cheapest_mode"] == "GPU-as-a-service"
    assert r["tiers"]["T2"]["cheapest_cost"] == pytest.approx(3830173.497, rel=1e-6)


def test_ladder_steps():
    _, r = base_run()
    assert r["tiers"]["T2"]["step"].startswith("Step 0")
    assert r["tiers"]["T3"]["step"].startswith("Step 1")


def test_split_moves_traffic_between_tiers():
    p = v01_profile()
    p.hardware_choice = "P1"
    uc09 = next(a for a in p.apps if a["id"] == "UC09")
    uc09["traffic_split"] = {2: 0.5, 3: 0.5}
    r = run(p, CAT01, D01)
    _, r0 = base_run()
    assert r["tiers"]["T2"]["sizing"]["gpus"] < r0["tiers"]["T2"]["sizing"]["gpus"]
    assert r["tiers"]["T3"]["sizing"]["gpus"] > r0["tiers"]["T3"]["sizing"]["gpus"]


def test_weak_grid_forces_air_cooled():
    p = default_profile("XEX")
    r = run(p, CAT, D)  # auto hardware, 5 outages/month
    air = {h["id"] for h in CAT["hardware"] if h["weak_grid_ok"]}
    assert all(r["tiers"][t]["hardware"] in air for t in r["tiers"])


def test_quote_overrides_range():
    p = default_profile("XEX")
    p.quotes = {"gpu_hour_usd": 3.0}
    dq = deepcopy(D)
    dq["throughput_uncertainty"] = {"low": 1.0, "base": 1.0, "high": 1.0}
    r = run(p, CAT, dq)
    tco = r["tiers"]["T3"]["tco"]
    # with a quoted GPU-hour, the GPUaaS cost no longer varies across scenarios
    assert tco["low"]["GPU-as-a-service"] == pytest.approx(tco["high"]["GPU-as-a-service"])


def test_tco_range_ordered():
    _, r = base_run()
    rng = r["tiers"]["T4"]["cost_range"]
    assert rng["low"] < rng["base"] < rng["high"]


# ---------------------------------------------------------------- sourced defaults
def chat_task_tokens(a):
    k = a["agent_steps"] * a["retry"]
    return (a["isl"] + a["system_prompt_tokens"] + a["osl"] + a["reasoning_tokens"]) * k


def test_every_default_has_evidence_and_confidence():
    for a in CAT["use_cases"]:
        assert a.get("evidence"), a["id"]
        assert set(a["confidence"]) == {"volume", "tokens"}, a["id"]


def test_agent_multipliers_match_anthropic_ranges():
    by = {a["id"]: a for a in CAT["use_cases"]}
    chat = chat_task_tokens(by["UC02"])
    assert 3 <= chat_task_tokens(by["UC08"]) / chat <= 7        # single agent ~4x [S35]
    for uid in ("UC09", "UC12"):
        assert 8 <= chat_task_tokens(by[uid]) / chat <= 20      # multi-agent ~15x [S35]


def test_citizen_rate_matches_calibration():
    p = default_profile("XEX")
    p.country = dict(p.country, egdi=D["global_egdi_average"]["value"])  # no EGDI adjustment
    r = run(p, CAT, D)
    uc01 = next(x for x in r["demand"] if x["id"] == "UC01")
    per_10k = uc01["sessions"] / p.country["population"] * 10000
    assert per_10k == pytest.approx(5, rel=0.02)


# ---------------------------------------------------------------- archetypes (v0.2 builder)
from engine.archetypes import build_profile, load_archetypes  # noqa: E402

ARCH = load_archetypes()


def test_copilot_volume_from_user_input():
    p = build_profile(default_profile("XEX").country, "Base",
                      [dict(uid="a", name="x", type="staff_copilot", volume=1000, data_class=3)],
                      ARCH, dict(D["class_to_tier"]))
    r = run(p, CAT, D)
    assert r["demand"][0]["sessions"] == pytest.approx(1140)   # 1.14 actions per licence, measured [S103]
    assert r["demand"][0]["tier"] == "T3"


def test_scenario_and_override_change_result():
    c = default_profile("XEX").country
    app = dict(uid="a", name="x", type="staff_copilot", volume=200000, data_class=3)
    g = lambda amb, a: run(build_profile(c, amb, [a], ARCH, dict(D["class_to_tier"])), CAT, D)["totals"]["gpus"]
    assert g("Low", app) < g("Base", app) < g("High", app)
    assert g("Base", dict(app, rate_override=10)) > g("Base", app)


def test_nontoken_archetype_and_fine_tuning():
    c = default_profile("XEX").country
    apps = [dict(uid="s", name="stt", type="speech_to_text", volume=500, data_class=3),
            dict(uid="f", name="ft", type="fine_tuning", volume=36500, data_class=3)]
    r = run(build_profile(c, "Base", apps, ARCH, dict(D["class_to_tier"])), CAT, D)
    ft = next(x for x in r["nontoken"] if x["id"] == "f")
    assert ft["gpu_hours_day"] == pytest.approx(100 / D["production_derating"]["value"])
    assert r["tiers"]["T3"]["sizing"]["gpus"] > 0


def test_all_archetypes_have_evidence():
    for a in ARCH.values():
        assert a["evidence"] and set(a["confidence"]) == {"volume", "tokens"}


def test_liquid_vs_air_gap_matches_independent_benchmarks():
    hw = {h["id"]: h for h in CAT["hardware"]}
    ratio_L = hw["P2"]["tokens_per_s_per_gpu"]["L"]["base"] / hw["P1"]["tokens_per_s_per_gpu"]["L"]["base"]
    assert 5 <= ratio_L <= 9          # InferenceX: 4.6-7.3x at 65-130 tok/s/user [S44], not NVIDIA's 65x [S02]


def test_reliable_grid_and_large_load_allows_liquid():
    c = dict(default_profile("XEX").country, outages_per_month=0)
    apps = [dict(uid="a", name="x", type="research_agent", volume=400000, data_class=3, model_class="L")]   # large model
    r = run(build_profile(c, "Base", apps, ARCH, dict(D["class_to_tier"])), CAT, D)
    assert r["tiers"]["T3"]["hardware"] == "P2"


# ---------------------------------------------------------------- v0.3 review items
from engine.archetypes import volume_warning  # noqa: E402
from engine.model import diversity, staff_fte  # noqa: E402


def one(apps, **kw):
    c = dict(default_profile("XEX").country, **kw.pop("country", {}))
    p = build_profile(c, "Base", apps, ARCH, dict(D["class_to_tier"]), hardware_choice=kw.pop("hw", "auto"))
    for k, v in kw.items():
        setattr(p, k, v)
    return run(p, CAT, D)


COP = dict(uid="a", name="cop", type="staff_copilot", volume=50000, data_class=3)
DOC = dict(uid="b", name="doc", type="document_extraction", volume=20000, data_class=3)


def test_diversity_scales_with_number_of_apps():
    assert diversity(1, D) == 1.0
    assert diversity(2, D) == pytest.approx(0.6 + 0.4 / 2 ** 0.5)
    assert diversity(16, D) == pytest.approx(0.7)
    assert one([COP])["tiers"]["T3"]["sizing"]["diversity"] == 1.0
    assert one([COP, DOC])["tiers"]["T3"]["sizing"]["n_apps"] == 2


def test_response_speed_changes_gpus():
    fast = one([COP], speed="low")["tiers"]["T3"]["sizing"]["gpus"]
    relaxed = one([COP], speed="high")["tiers"]["T3"]["sizing"]["gpus"]
    assert fast > relaxed


def test_all_modes_and_winner_flag_present():
    t = one([COP])["tiers"]["T3"]
    assert set(t["tco"]["base"]) == {"GPU-as-a-service", "Owned"}
    assert isinstance(t["winner_changes"], bool) and set(t["winners"]) == {"low", "base", "high"}


def test_discounting_and_growth():
    base = one([COP])["tiers"]["T3"]["tco"]["base"]["GPU-as-a-service"]
    undisc = one([COP], finance={"discount_rate": 0.0})["tiers"]["T3"]["tco"]["base"]["GPU-as-a-service"]
    grown = one([COP], finance={"demand_growth": 0.2})["tiers"]["T3"]["tco"]["base"]["GPU-as-a-service"]
    cheaper = one([COP], finance={"price_decline": 0.2})["tiers"]["T3"]["tco"]["base"]["GPU-as-a-service"]
    assert base < undisc and grown > base and cheaper < base


def test_staff_scales_with_gpus():
    assert staff_fte(0, D) == 0
    m, per = D["fte_min"]["value"], D["gpus_per_fte"]["value"]
    assert m == 4                                          # raised from 2 in v0.11.1 (review of v0.10.1)
    assert staff_fte(1, D) == pytest.approx(m + 1 / per)
    assert staff_fte(300, D) == pytest.approx(m + 300 / per)


def test_below_gpu_threshold():
    r = one([dict(uid="f", name="face", type="face_verification", volume=100000, data_class=4)])
    t4 = r["tiers"]["T4"]
    assert t4["sizing"]["below_threshold"] and t4["sizing"]["gpus"] == 0
    assert t4["step"].startswith("Below GPU threshold")


def test_steps_thresholds():
    from engine.model import step_for
    sz = dict(below_threshold=False, gpus=10, facility_mw=5)
    assert step_for("T3", sz, D, "Owned", {"facility_kw": 5000, "servers": 3}).startswith("Step 2: own 3 servers in a colocation")
    assert step_for("T3", sz, D, "Owned", {"facility_kw": 12000, "servers": 90}).startswith("Step 3")
    assert step_for("T4", sz, D, "Owned", {"facility_kw": 500, "servers": 1}).startswith("Step 1: own 1 server")
    assert step_for("T3", sz, D, "GPU-as-a-service").startswith("Step 1: rent GPUs from an in-country provider")
    assert step_for("T2", sz, D, "API / managed").startswith("Step 0: buy as an API service")


def test_unknown_grid_never_ok():
    r = one([COP], country={"outages_per_month": None})
    t = r["tiers"]["T3"]
    assert t["grid"].startswith("Unknown")
    assert t["hardware"] in {h["id"] for h in CAT["hardware"] if h["weak_grid_ok"]}


def test_cached_input_is_priced():
    cit = dict(uid="c", name="cit", type="citizen_assistant", volume=5_000_000, data_class=2)
    with_cache = one([cit])["tiers"]["T2"]["tco"]["base"]["API / managed"]
    d0 = deepcopy(D)
    d0["costs"]["cached_input_price_share"]["base"] = 0.0
    c = dict(default_profile("XEX").country)
    free = run(build_profile(c, "Base", [cit], ARCH, dict(D["class_to_tier"])), CAT, d0)["tiers"]["T2"]["tco"]["base"]["API / managed"]
    assert with_cache > free


def test_volume_warning():
    c = default_profile("XEX").country   # 400,000 civil servants
    assert volume_warning(dict(type="research_agent", volume=20000), c, ARCH)
    assert volume_warning(dict(type="research_agent", volume=200), c, ARCH) is None
    assert volume_warning(dict(type="staff_copilot", volume=500000), c, ARCH)


# ---------------------------------------------------------------- facility, rent vs own, allocation
from engine.model import facility_for  # noqa: E402


def test_facility_by_country_and_cooling():
    hw = {h["id"]: h for h in CAT["hardware"]}
    ken = dict(iso3="KEN", region="Sub-Saharan Africa")
    air, liq = facility_for(ken, hw["P1"], D), facility_for(ken, hw["P2"], D)
    assert air["pue"] == pytest.approx(1.79) and liq["pue"] < air["pue"]
    assert air["capex_per_mw"] == pytest.approx(10.03e6)
    assert liq["capex_per_mw"] == pytest.approx(10.03e6 * 1.085)
    assert facility_for(dict(iso3="TZA", region="Sub-Saharan Africa"), hw["P1"], D)["capex_src"].startswith("Sub-Saharan Africa proxy")


def test_rent_vs_own_details_and_allocation():
    r = one([COP, DOC])
    t = r["tiers"]["T3"]
    own = t["detail"]["base"]["Owned"]
    assert own["upfront"] == pytest.approx(own["facility_capex"] + own["gpu_capex_y1"])
    assert t["detail"]["base"]["GPU-as-a-service"]["annual_y1"] > 0
    total = sum(sum(v.values()) for v in r["by_app"].values())
    assert total == pytest.approx(r["totals"]["cost"])


def test_throughput_uncertainty_widens_gpu_range():
    r = one([COP, DOC])
    g = r["totals"]["gpus_range"]
    assert g["low"] <= g["base"] <= g["high"] and g["low"] < g["high"]


# ---------------------------------------------------------------- v0.5: servers, shared site, local provider
def test_owned_capacity_in_whole_servers():
    r = one([dict(uid="t", name="tax", type="process_agent", volume=2000, data_class=4)])
    cap = r["tiers"]["T4"]["capacity"]
    assert cap["kind"] == "build" and cap["gpus"] % 8 == 0 and cap["servers"] == cap["gpus"] // 8


def test_api_tiers_build_nothing():
    r = one([dict(uid="c", name="cit", type="citizen_assistant", volume=5_000_000, data_class=2)])
    t2 = r["tiers"]["T2"]
    if t2["cheapest_mode"] == "API / managed":
        assert t2["capacity"]["kind"] == "service" and t2["capacity"]["gpus"] is None


def test_no_local_provider_forces_owned_t3_and_shared_site():
    apps = [COP, dict(uid="t", name="tax", type="process_agent", volume=2000, data_class=4)]
    r = one(apps, local_gpu_provider=False)
    assert r["tiers"]["T3"]["merged_into"] == "T4"
    assert r["tiers"]["T3"]["sizing"]["gpus"] == 0 and r["tiers"]["T4"]["shared_site"]
    sep = one(apps, local_gpu_provider=False, shared_sovereign_site=False)
    assert "GPU-as-a-service" not in sep["tiers"]["T3"]["tco"]["base"]
    assert r["totals"]["cost"] < sep["totals"]["cost"]          # one team, pooled servers


def test_server_rounding_reaches_physical_figures():
    r = one([dict(uid="t", name="tax", type="process_agent", volume=2000, data_class=4)])
    t4 = r["tiers"]["T4"]
    assert t4["cheapest_mode"] == "Owned"
    sz, cap = t4["sizing"], t4["capacity"]
    assert sz["gpus"] % 8 == 0 and sz["gpus"] == cap["gpus"]
    assert sz["it_kw"] == pytest.approx(cap["it_kw"])
    assert sz["facility_mw"] * 1000 == pytest.approx(cap["facility_kw"])


def test_active_days_scale_annual_not_peak():
    # Rates are per active day: annual tokens use active days, peak sizing uses the active-day rate.
    r = one([COP])
    x = r["demand"][0]
    assert x["active_days"] == 250
    assert x["annual_eq_m"] == pytest.approx(x["daily_eq"] * 250 / 1e6)
    full = dict(ARCH["staff_copilot"], active_days_per_year=365)
    p = build_profile(default_profile("XEX").country, "Base", [COP], dict(ARCH, staff_copilot=full), dict(D["class_to_tier"]))
    y = run(p, CAT, D)["demand"][0]
    assert y["peak_eq_tps"] == pytest.approx(x["peak_eq_tps"])
    assert y["annual_eq_m"] == pytest.approx(x["annual_eq_m"] * 365 / 250)


def test_every_archetype_states_its_basis():
    for t in ARCH.values():
        assert t.get("basis"), t["id"]
        if "rate" in t:
            assert t.get("active_days_per_year") in (190, 250, 300, 365), t["id"]


def test_evidence_based_rates():
    # OpenEvidence 37.1 queries per active physician-month [S62]; EEF/NFER ~1.7 AI-assisted preparations per week [S63]
    assert ARCH["frontline_health"]["rate"]["base"] == pytest.approx(37.1 * 12 / 365, rel=0.25)
    assert ARCH["teacher_assistant"]["rate"]["base"] == pytest.approx(1.7 / 5 * 3, rel=0.05)
    assert ARCH["ocr"]["gpu_seconds_per_unit"] == pytest.approx(0.74, rel=0.05)   # PP-OCRv5 on A10 [S64]


def test_agent_token_totals_include_retry():
    tok = lambda t: (t["isl"] + t["system_prompt_tokens"] + t["osl"] + t["reasoning_tokens"]) * t["agent_steps"] * t["retry"]
    assert tok(ARCH["staff_copilot"]) == pytest.approx(4455)     # 4,050 before the x1.1 retry (meeting mix, S103)
    assert tok(ARCH["research_agent"]) == pytest.approx(55000)   # 50,000 before the x1.1 retry


def test_grid_from_outages_then_firm_share():
    from engine.model import grid_weak
    assert grid_weak({"outages_per_month": 5}, D) is True
    assert grid_weak({"outages_per_month": 0.5, "firms_with_outages_share": 0.9}, D) is False   # per-month figure wins
    assert grid_weak({"firms_with_outages_share": 0.74}, D) is True    # e.g. Ghana, 74% of firms
    assert grid_weak({"firms_with_outages_share": 0.15}, D) is False
    assert grid_weak({}, D) is None
    r = one([COP], country={"outages_per_month": None, "firms_with_outages_share": 0.74})
    assert all(t["hardware"] in {h["id"] for h in CAT["hardware"] if h["weak_grid_ok"]} for t in r["tiers"].values() if t.get("hardware"))


def test_snapshot_units_are_sane():
    import json
    snap = json.loads((Path(__file__).resolve().parent.parent / "data/snapshots/countries.json").read_text())
    for iso, c in snap.items():
        if iso == "_meta":
            continue
        assert "IC.ELC.OUTG.ZS" not in c.get("_sources", {}).get("outages_per_month", ""), iso
        s = c.get("public_employment_share")
        assert s is None or 0.005 < s < 0.6, (iso, s)


# ---------------------------------------------------------------- agriculture advisory (v0.7)
import json  # noqa: E402

from engine.archetypes import low_usage_note, normalize_app, volume_warning  # noqa: E402
from sync.worldbank import check_metadata, derive_agri, store  # noqa: E402

SNAP = json.loads((Path(__file__).resolve().parent.parent / "data/snapshots/countries.json").read_text())
TOL = D["agri_volume_tolerance"]["value"]


def _est(share=0.03, year=2025):
    """Estonia: synced labour force and unemployment; ILO agriculture share supplied here (~3%) so the test
    does not depend on the next sync."""
    c = json.loads(json.dumps(SNAP["EST"]))
    c.pop("agri_employment_share", None)              # ignore whatever the last sync stored
    c["_sources"].pop("agri_employment_share", None)
    if share is not None:
        c["agri_employment_share"] = share
        c["_sources"]["agri_employment_share"] = f"World Bank API SL.AGR.EMPL.ZS, {year}"
    derive_agri(c)
    return c


def _agri(volume, basis=None):
    a = dict(uid="g", name="Agri", type="agriculture_advisory", volume=volume, data_class=2)
    if basis:
        a["population_basis"] = basis
    return a


def test_sync_agri_parse_store_and_unknown():
    meta = [{"page": 1}, [{"id": "SL.AGR.EMPL.ZS", "name": "Employment in agriculture (% of total employment) (modeled ILO estimate)",
                           "source": {"id": "2", "value": "World Development Indicators"}}]]
    m = check_metadata("SL.AGR.EMPL.ZS", meta, r"^employment in agriculture \(% of total employment\)")
    assert m["source_id"] == 2 and "modeled ILO" in m["name"]
    with pytest.raises(ValueError):   # code renamed or repurposed: stop
        check_metadata("SL.AGR.EMPL.ZS", [{}, [{"id": "SL.AGR.EMPL.ZS", "name": "Something else", "source": {"id": "2", "value": ""}}]],
                       r"^employment in agriculture")
    with pytest.raises(ValueError):   # missing
        check_metadata("SL.AGR.EMPL.ZS", [{"message": "not found"}], r".")
    data = {"EST": {"_sources": {}}}
    store(data, "agri_employment_share", "SL.AGR.EMPL.ZS", {"EST": (3.0, "2025")}, lambda v: v / 100)
    assert data["EST"]["agri_employment_share"] == pytest.approx(0.03)
    assert data["EST"]["_sources"]["agri_employment_share"] == "World Bank API SL.AGR.EMPL.ZS, 2025"
    assert "agri_workers_est" not in _est(share=None)          # missing: unknown
    assert "agri_workers_est" not in _est(year=2012)           # older than 2015: unknown


def test_estonia_150k_farmers_warns():
    c = _est()
    assert 15000 < c["agri_workers_est"] < 25000
    w = volume_warning(_agri(150000), c, ARCH, TOL)
    assert w and "7×" in w and "Estonia" in w and "ILO modeled" in w


def test_estonia_15k_farmers_no_warning():
    assert volume_warning(_agri(15000), _est(), ARCH, TOL) is None


def test_unknown_agri_data_no_warning():
    assert volume_warning(_agri(150000), _est(share=None), ARCH, TOL) is None
    assert volume_warning(_agri(150000), {"name": "Nowhere"}, ARCH, TOL) is None


def test_population_basis_rates():
    c = default_profile("XEX").country
    req = lambda a: run(build_profile(c, "Base", [a], ARCH, dict(D["class_to_tier"])), CAT, D)["demand"][0]["sessions"]
    assert req(_agri(150000, "eligible")) == pytest.approx(75)
    assert req(_agri(150000, "users")) == pytest.approx(15000)


def test_old_scenario_loads_as_eligible():
    old = _agri(150000)                       # saved before v0.7: no population_basis
    assert normalize_app(old)["population_basis"] == "eligible"
    c = default_profile("XEX").country
    r = lambda a: run(build_profile(c, "Base", [a], ARCH, dict(D["class_to_tier"])), CAT, D)["totals"]
    assert r(old) == r(normalize_app(old)) == r(_agri(150000, "eligible"))


def test_low_usage_note():
    assert low_usage_note(_agri(150000, "eligible"), ARCH, "Base")
    assert low_usage_note(_agri(150000, "users"), ARCH, "Base") is None
    assert low_usage_note(dict(COP), ARCH, "Base") is None    # not a population type


def test_owned_pv_breakdown_adds_up():
    r = one([COP], shared_sovereign_site=False, local_gpu_provider=False)
    for v in r["tiers"].values():
        own = v["detail"]["base"].get("Owned")
        if own and own["gpus"]:
            tot = v["tco"]["base"].get("Owned")
            pv = own["pv_breakdown"]
            assert all(x >= 0 for x in pv.values())
            assert pv["gpu_servers"] > 0 and pv["facility_build"] > 0
            if tot:
                assert sum(pv.values()) == pytest.approx(tot)


# ---------------------------------------------------------------- custom types, save links (v0.7)
from engine.archetypes import CUSTOM_TEMPLATE, parse_custom_types  # noqa: E402


def test_custom_template_parses_and_runs():
    types, errs = parse_custom_types(CUSTOM_TEMPLATE.read_text(), ARCH)
    assert not errs and len(types) == 2 and all(k.startswith("custom_") for k in types)
    arch = {**ARCH, **types}
    apps = [dict(uid="c1", name="Proc", type="custom_procurement_assistant", volume=1000, data_class=3),
            dict(uid="c2", name="Plates", type="custom_plate_recognition", volume=100000, data_class=3)]
    p = build_profile(default_profile("XEX").country, "Base", apps, arch, dict(D["class_to_tier"]))
    r = run(p, CAT, D)
    assert r["demand"][0]["sessions"] == pytest.approx(1500) and r["nontoken"]


def test_custom_template_rejects_bad_rows():
    bad = CUSTOM_TEMPLATE.read_text().splitlines()
    bad[1] = bad[1].replace(",M,", ",XL,")        # invalid model size
    types, errs = parse_custom_types("\n".join(bad), ARCH)
    assert len(types) == 1 and len(errs) == 1 and "model_class" in errs[0]


def test_save_link_round_trip():
    import importlib.util
    spec = importlib.util.spec_from_file_location("app_mod", Path(__file__).resolve().parent.parent / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sc = {"iso": "GHA", "apps": [_agri(150000, "users")], "custom_types": parse_custom_types(CUSTOM_TEMPLATE.read_text())[0]}
    txt = mod.encode_state(sc)
    assert all(ch.isalnum() or ch in "-_" for ch in txt)
    assert mod.decode_state(txt) == json.loads(json.dumps(sc))


# ---------------------------------------------------------------- in-country capability (v0.8)
def test_no_residency_cloud_keeps_internal_data_in_country():
    app = dict(uid="t", name="Teach", type="teacher_assistant", volume=20000, data_class=2)
    r0 = one([app])
    assert r0["demand"][0]["tier"] == "T2" and r0["tiers"]["T2"]["location"].endswith("(API)")
    r1 = one([app], residency_cloud="none", local_gpu_provider=False)
    assert r1["demand"][0]["tier"] == "T3" and r1["placement_notes"]
    assert r1["tiers"]["T3"]["cheapest_mode"] == "Owned"
    assert r1["tiers"]["T3"]["location"] == "Government data centre"


def test_existing_government_dc_drops_facility_build():
    app = [dict(COP, data_class=4)]
    fit, ready = one(app, gov_dc="fitout"), one(app, gov_dc="ready")
    f = fit["tiers"]["T4"]["detail"]["base"]["Owned"]
    g = ready["tiers"]["T4"]["detail"]["base"]["Owned"]
    assert f["facility_capex"] > 0 and g["facility_capex"] == 0 and g["pv_breakdown"]["facility_build"] == 0
    assert ready["totals"]["cost"] < fit["totals"]["cost"]
    assert "existing government data centre" in ready["tiers"]["T4"]["step"]


def test_colocation_for_confidential_owned_servers():
    app = [dict(COP, data_class=3)]
    r = one(app, local_gpu_provider=False, colocation=True, gov_dc="ready")
    t = r["tiers"]["T3"]
    assert t["cheapest_mode"] == "Owned" and "colocation" in t["location"] and "colocation" in t["step"]
    assert t["detail"]["base"]["Owned"]["facility_capex"] > 0        # colocation is not the government's existing room


def test_shared_site_label():
    r = one([dict(COP, data_class=3), dict(DOC, data_class=4)], local_gpu_provider=False)
    assert r["tiers"]["T4"]["location"] == "Government data centre" and r["tiers"]["T4"]["shared_site"]
    assert "government data centre" in r["tiers"]["T3"]["step"]


# ---------------------------------------------------------------- four options, start year and growth (v0.9)
import math as _m  # noqa: E402

from engine.data import load_countries  # noqa: E402
from engine.options import OPTIONS, colo_price, compare, evaluate, with_no_placement  # noqa: E402

COUNTRIES_ = load_countries()


def _opts(apps, meta, iso="GHA", **kw):
    c = dict(COUNTRIES_[iso], iso3=iso)
    p = with_no_placement(build_profile(c, "Base", apps, ARCH, dict(D["class_to_tier"])))
    for k, v in kw.items():
        setattr(p, k, v)
    return compare(p, CAT, D, None, meta)


def _eval(apps, meta, hw_id, iso="GHA", **kw):
    """One hardware profile, base scenario: for checks that must not depend on the hardware choice."""
    from engine.options import evaluate
    c = dict(COUNTRIES_[iso], iso3=iso)
    p = with_no_placement(build_profile(c, "Base", apps, ARCH, dict(D["class_to_tier"])))
    for k, v in kw.items():
        setattr(p, k, v)
    hw = next(h for h in CAT["hardware"] if h["id"] == hw_id)
    return evaluate(p, D, hw, D["api_prices_fallback"], meta, "base")


APPS3 = [dict(COP, uid="cop", volume=40000), dict(uid="tut", name="Tutor", type="tutor", volume=200000, data_class=2),
         dict(uid="doc", name="Docs", type="document_extraction", volume=10000, data_class=3)]
META3 = {"cop": {"start_year": 1, "growth": 0.1}, "tut": {"start_year": 3, "growth": 0.3}, "doc": {"start_year": 2, "growth": 0}}


def test_start_year_means_no_cost_before():
    r = _opts(APPS3, META3)
    y = r["apps"]["tut"]["base"]["yearly"]
    assert all(y[o][1] == 0 and y[o][2] == 0 and y[o][3] > 0 for o in ("API", "GPU-as-a-service"))
    assert r["apps"]["tut"]["base"]["fleet"][2]["servers"] == 0 and r["apps"]["tut"]["base"]["fleet"][3]["servers"] > 0


def test_growth_raises_cost():
    flat = _opts(APPS3[:1], {"cop": {"start_year": 1, "growth": 0}})["total"]["base"]["pv"]
    grow = _opts(APPS3[:1], {"cop": {"start_year": 1, "growth": 0.3}})["total"]["base"]["pv"]
    assert grow["API"] > flat["API"] * 1.5 and grow["GPU-as-a-service"] >= flat["GPU-as-a-service"]


def test_pooled_capacity_never_exceeds_sum_of_standalone():
    r = _opts(APPS3, META3)
    for o in OPTIONS:
        assert r["total"]["base"]["pv"][o] <= r["sum_standalone"][o] * 1.0001
    assert r["total"]["base"]["pv"]["API"] == pytest.approx(r["sum_standalone"]["API"], rel=0.01)   # tokens are additive
    assert r["total"]["base"]["pv"]["Owned + own data centre"] < 0.6 * r["sum_standalone"]["Owned + own data centre"]


def _gain(g):
    return {"compute_gain_per_year": g}


def test_fleet_covers_need_and_refreshes():
    b = _opts(APPS3, META3, finance={"server_life_years": 5})["total"]["base"]
    for y, f in b["fleet"].items():
        assert f["capacity"] >= b["sizing"][y]["gpus"] - 1e-9      # installed work covers the need (year-1 GPUs)
    assert b["fleet"][6]["buy"] >= 1                               # year-1 servers replaced after 5 years
    z = _opts(APPS3, META3, finance=dict(_gain(0.0), server_life_years=5))["total"]["base"]   # the v0.9.6 fleet
    for y, f in z["fleet"].items():
        assert f["servers"] >= _m.ceil(z["sizing"][y]["gpus"] / 8) and f["capacity"] == f["gpus"]
    assert z["fleet"][6]["buy"] >= z["fleet"][1]["buy"]


def test_compute_gain_lowers_rental_and_owned_costs():
    flat = {"cop": {"start_year": 1, "growth": 0}}
    big = [dict(COP, uid="cop", volume=400000)]                     # enough GPUs for the gain to show
    nc = dict(server_life_years=5, gpu_rental_reference="neocloud")          # single GPUs: the gain shows in rentals
    a = _opts(big, flat, finance=dict(_gain(0.0), **nc))["total"]["base"]
    b = _opts(big, flat, finance=dict(_gain(0.25), **nc))["total"]["base"]
    assert b["gain"][6] == pytest.approx(1.25 ** 5)
    assert b["pv"]["API"] == pytest.approx(a["pv"]["API"])        # API prices have their own decline
    assert b["pv"]["GPU-as-a-service"] < a["pv"]["GPU-as-a-service"]
    for o in ("Owned + colocation", "Owned + own data centre"):
        assert b["pv"][o] <= a["pv"][o] + 1e-6
    assert b["fleet"][1] == a["fleet"][1]                          # year 1 is unchanged
    assert b["fleet"][6]["buy"] <= a["fleet"][6]["buy"]            # the refresh needs no more servers
    e = _eval(big, flat, b["rental_hardware"], finance=dict(_gain(0.25), **nc))     # sizing on the rental hardware
    for y in e["sizing"]:
        assert e["sizing"][y]["gpus_rented"] == max(e["rental_floor_gpus"],
                                                     _m.ceil(e["sizing"][y]["gpus"] / 1.25 ** (y - 1) - 1e-9))


def test_compute_gain_default_is_sourced():
    g = D["compute_gain_per_year"]
    assert g["value"] == 0.25 and "S86" in g["source"] and "S87" in g["source"]


def test_colocation_price_lookup():
    usa = colo_price({"iso3": "USA", "region": "North America"}, D, "base", 1000)
    assert usa["value"] == 196 and not usa["small"]
    gha = colo_price(dict(COUNTRIES_["GHA"], iso3="GHA"), D, "base", 20)
    assert gha["small"] and gha["value"] == pytest.approx(250 * 1.8)
    assert colo_price({"iso3": "USA", "_quotes": {"colo_usd_per_kw_month": 150}}, D)["value"] == 150


def test_existing_data_centre_drops_build():
    a = _eval(APPS3, META3, "P3")
    b = _eval(APPS3, META3, "P3", gov_dc="ready")
    assert a["pv_parts"]["Owned + own data centre"]["facility_build"] > 0
    assert b["pv_parts"]["Owned + own data centre"]["facility_build"] == 0
    assert b["pv"]["Owned + colocation"] == pytest.approx(a["pv"]["Owned + colocation"])


def test_facility_buffer_and_operations():
    b = _opts(APPS3, META3)["total"]["base"]
    assert b["design_it_kw"] == pytest.approx(b["peak_it_kw"] * 1.3)
    assert b["facility_capex"] == pytest.approx(b["design_it_kw"] / 1000 * b["build_per_mw"])
    assert b["facility_maint_year"] == pytest.approx(0.05 * b["facility_capex"])
    assert b["pv_parts"]["Owned + own data centre"]["maintenance_facility"] > 0


def test_mena_region_has_its_own_facility_values():
    from engine.model import facility_for
    egy = [k for k, v in COUNTRIES_.items() if (v.get("region") or "").startswith("Middle East")][0]
    f = facility_for(dict(COUNTRIES_[egy], iso3="ZZZ"), {"cooling": "Air"}, D)
    assert "proxy" in f["capex_src"] and f["capex_per_mw"] == pytest.approx(10.25e6)


def test_build_cost_size_curve():
    from engine.options import build_cost_per_mw
    xex = {"region": "", "iso3": "XEX"}                    # global default country: factor 1
    air = {"cooling": "Air"}
    for mw, musd in [(0.1, 40), (0.5, 30), (1, 25), (5, 22), (10, 20), (20, 15), (50, 12)]:
        assert build_cost_per_mw(mw, xex, air, D)["value"] == pytest.approx(musd * 1e6)
    assert build_cost_per_mw(0.01, xex, air, D)["value"] == pytest.approx(40e6)      # flat below 0.1 MW
    assert build_cost_per_mw(200, xex, air, D)["value"] == pytest.approx(12e6)       # flat above 50 MW
    assert 25e6 < build_cost_per_mw(0.75, xex, air, D)["value"] < 30e6
    gha = build_cost_per_mw(1, dict(COUNTRIES_["GHA"], iso3="GHA"), air, D)
    assert gha["value"] == pytest.approx(25e6 * 10.51 / 11.0)


def test_api_option_uses_per_unit_prices_for_non_llm():
    stt = [dict(uid="stt", name="Courts", type="speech_to_text", volume=500, data_class=3)]
    r = _opts(stt, {"stt": {"start_year": 1, "growth": 0}})["total"]["base"]
    assert r["yearly"]["API"][1] == pytest.approx(500 * 365 * 0.185)            # batch by default: average of 8 list prices
    ded = [dict(uid="bd", name="Dedup", type="biometric_dedup", volume=500000, data_class=4)]
    rb = _opts(ded, {"bd": {"start_year": 1, "growth": 0}}, finance={"gpu_rental_mode": "reserved"})["total"]["base"]
    assert rb["yearly"]["API"][1] == pytest.approx(rb["yearly"]["GPU-as-a-service"][1])   # no API: rented GPUs


# ---------------------------------------------------------------- review fixes (v0.9.5)
def test_citizen_assistant_population_basis():
    c = default_profile("XEX").country
    req = lambda b: run(build_profile(c, "Base", [dict(uid="c", name="C", type="citizen_assistant", volume=9_000_000,
                                                       data_class=2, population_basis=b)], ARCH, dict(D["class_to_tier"])),
                        CAT, D)["demand"][0]["sessions"]
    assert req("eligible") == pytest.approx(4500) and req("users") == pytest.approx(900_000)


def test_api_and_hardware_price_declines_are_separate():
    meta = {"cop": {"start_year": 1, "growth": 0}}
    r = _opts(APPS3[:1], meta, finance={"gpu_rental_mode": "reserved"})["total"]["base"]          # GPUs rented all year
    assert r["yearly"]["API"][2] == pytest.approx(r["yearly"]["API"][1] * 0.8)                       # 20% default
    assert r["yearly"]["GPU-as-a-service"][2] == pytest.approx(r["yearly"]["GPU-as-a-service"][1])     # 0% default


def test_owned_infrastructure_share_and_redundancy():
    meta = {"cop": {"start_year": 1, "growth": 0}}
    a = _opts(APPS3[:1], meta)["total"]["base"]
    y1 = a["yearly_parts"]["Owned + colocation"][1]
    assert y1["network_storage_security"] == pytest.approx(0.15 * y1["gpu_servers"])
    b = _opts(APPS3[:1], meta, redundancy=True)["total"]["base"]
    k = b["gpus_per_server"]
    need = _m.ceil(b["sizing"][1]["gpus"] / k)                    # servers the load needs
    assert a["fleet"][1]["servers"] == max(need, D["min_servers_owned"]["value"])        # never fewer than 2 (v0.10.1)
    assert b["fleet"][1]["servers"] == max(need + 1, D["min_servers_owned"]["value"])    # N+1: one spare on top


def test_example_portfolio_sized_from_country():
    from engine.archetypes import example_portfolio
    gha, notes = example_portfolio(dict(COUNTRIES_["GHA"], iso3="GHA"))
    by = {a["type"]: a for a in gha}
    cs = COUNTRIES_["GHA"]["civil_servants"]
    assert by["staff_copilot"]["volume"] == pytest.approx(0.5 * cs, rel=0.05) and by["staff_copilot"]["growth"] == 0.02
    assert by["citizen_assistant"]["population_basis"] == "users" and len(notes) == len(gha)
    est, _ = example_portfolio(dict(COUNTRIES_["EST"], iso3="EST"))
    assert {a["type"]: a for a in est}["staff_copilot"]["volume"] < by["staff_copilot"]["volume"] / 3
    xex, notes_x = example_portfolio(default_profile("XEX").country)
    assert "agriculture_advisory" not in {a["type"] for a in xex} and any("left out" in n for n in notes_x)


# ---------------------------------------------------------------- speech-to-text batch / real-time (v0.9.8)
def test_stt_batch_and_realtime_prices_and_sizing():
    t = ARCH["speech_to_text"]
    b = t["processing"]["batch"]["api_price"]
    assert b["base"] == pytest.approx(round((0.04 + 0.111 + 0.15 + 0.18 + 0.18 + 0.20 + 0.258 + 0.36) / 8, 3))
    rt = t["processing"]["realtime"]["api_price"]
    assert rt["base"] == pytest.approx(round((0.15 + 0.22 + 0.462 + 0.96 + 1.00 + 1.44) / 6, 3))
    meta = {"s": {"start_year": 1, "growth": 0}}
    run_ = lambda proc: _opts([dict(uid="s", name="S", type="speech_to_text", volume=20000, data_class=3,
                                    processing=proc)], meta)["total"]["base"]
    rb, rr, old = run_("batch"), run_("realtime"), run_(None)
    assert rb["yearly"]["API"][1] == pytest.approx(20000 * 365 * 0.185)
    assert rr["yearly"]["API"][1] == pytest.approx(20000 * 365 * 0.705)
    assert old["yearly"]["API"][1] == rb["yearly"]["API"][1]                        # missing value: type default (batch)
    assert rb["sizing"][1]["gpus"] < rr["sizing"][1]["gpus"]                         # batch spreads load over 24 h


def test_stt_label_and_example_is_batch():
    from engine.archetypes import basis_label
    assert basis_label(dict(type="speech_to_text", processing="realtime"), ARCH) == "real-time"
    assert basis_label(dict(type="speech_to_text"), ARCH) == "batch"
    from engine.archetypes import EXAMPLE_RULES
    rules = yaml.safe_load(EXAMPLE_RULES.read_text())["apps"]
    assert next(r for r in rules if r["type"] == "speech_to_text")["processing"] == "batch"


# ---------------------------------------------------------------- calibration (v0.9.9)
def test_customs_example_uses_trade_then_population():
    from engine.archetypes import example_portfolio
    base = dict(population=30_000_000, internet_share=0.6, civil_servants=500_000)
    apps, notes = example_portfolio(dict(base, merch_imports_usd=15e9, merch_exports_usd=20e9))
    cus = next(a for a in apps if a["name"] == "Customs risk agent")
    assert cus["volume"] == 2200                                    # 35e9 x 16 / 1e6 / 250 = 2,240 -> 2 sig. figures
    apps, notes = example_portfolio(base)
    cus = next(a for a in apps if a["name"] == "Customs risk agent")
    assert cus["volume"] == 2000                                    # population fallback: 30M x 0.000067
    assert any("no data on US$ of merchandise" in n for n in notes)


def test_calibrated_defaults_v099():
    assert ARCH["staff_copilot"]["rate"]["base"] == 1.14 and ARCH["staff_copilot"]["isl"] == 2650
    assert ARCH["biometric_dedup"]["gpu_seconds_per_unit"] == 0.1
    assert "NOT VALIDATED" in ARCH["agriculture_advisory"]["evidence"]["rate"]


def test_processing_for_language_model_types():
    from engine.archetypes import processing_for
    assert processing_for(dict(type="staff_copilot"), ARCH["staff_copilot"]) == (None, None)   # v0.9.8 crashed here


def test_spare_capacity_rows_are_api_cheapest():
    meta = {"s": {"start_year": 1, "growth": 0}}
    r = _opts([dict(uid="s", name="S", type="speech_to_text", volume=5, data_class=3)], meta)["apps"]["s"]
    assert r["spare_capacity"] and r["cheapest"] == "API"          # GPU options are $0 (spare), not cheapest



def test_sync_retries_rate_limits():
    import requests
    import sync.worldbank as wb

    class R:
        def __init__(self, code, headers=None):
            self.status_code, self.headers, self.url = code, headers or {}, "u"

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError(str(self.status_code), response=self)

    calls, waits = [], []
    seq = [R(429, {"Retry-After": "7"}), R(503), R(200)]
    orig = wb.SESSION.get
    wb.SESSION.get = lambda *a, **k: (calls.append(1), seq.pop(0))[1]
    try:
        assert wb.fetch("u", {}, sleep=waits.append).status_code == 200
        assert waits[:2] == [7.0, 30] and len(calls) == 3       # Retry-After honoured, then backoff
        seq[:] = [R(404)]
        with pytest.raises(requests.HTTPError):                 # not retried
            wb.fetch("u", {}, sleep=waits.append)
    finally:
        wb.SESSION.get = orig


# ---------------------------------------------------------------- v0.9.11: price references and ownership choices
FLAT = {"cop": {"start_year": 1, "growth": 0}}


def test_api_reference_prices():
    from engine.options import api_reference_prices
    m = {"S": {"input": 1, "output": 1}, "M": {"input": 1, "output": 1}, "L": {"input": 1, "output": 1}}
    assert api_reference_prices(D, "open_market", m) is m
    assert api_reference_prices(D, "hyperscaler", m)["L"] == {"input": 0.74, "output": 2.22}          # Bedrock [S109]
    assert api_reference_prices(D, "frontier", m)["M"]["output"] == pytest.approx(4.50 * 1.10)       # +10% regional [S110]
    assert D["api_reference"]["value"] == "hyperscaler" and D["gpu_rental_mode"]["value"] == "on_demand"
    r = lambda ref, disc=0.0: _opts(APPS3[:1], FLAT, finance={"api_reference": ref, "api_commit_discount": disc}
                                    )["total"]["base"]["pv"]["API"]
    assert r("open_market") < r("frontier") and r("hyperscaler") < r("frontier")
    assert r("frontier", 0.3) == pytest.approx(r("frontier") * 0.7)


def test_gpu_rental_reference_and_on_demand():
    run_ = lambda **f: _eval(APPS3[:1], FLAT, "P3", finance=f)
    neo, hyp = (run_(gpu_rental_reference="neocloud", gpu_rental_mode="reserved"),
                run_(gpu_rental_reference="hyperscaler", gpu_rental_mode="reserved"))
    assert hyp["gpu_hour"] == pytest.approx(neo["gpu_hour"] * 2.216)
    assert neo["rental_unit_gpus"] == 1 and hyp["rental_unit_gpus"] == 8          # hyperscalers rent whole servers
    assert hyp["sizing"][1]["gpus_rented"] % 8 == 0
    od = run_(gpu_rental_reference="hyperscaler", gpu_rental_mode="on_demand")
    assert od["gpu_hour_on_demand"] == pytest.approx(neo["gpu_hour"] * 3.56)
    s = od["sizing"][1]                     # billed: work / utilisation, at least one unit all year, at most the peak
    work = s["busy_h"] * 365
    assert s["gpu_hours_billed"] == pytest.approx(min(s["gpus_rented"] * 8760, max(8 * 8760, work / od["on_demand_utilisation"])))
    assert od["on_demand_utilisation"] == pytest.approx(1 / (2 * 1.1))             # copilot: burst 2, SLA headroom 1.1
    h = s["gpu_hours_billed"]                       # the unit kept running is reserved, the rest on demand
    rent = od["yearly_parts"]["GPU-as-a-service"][1]["rental"]
    assert rent == pytest.approx(min(s["gpus_rented"] * 8760 * od["gpu_hour"],
                                     8 * 8760 * od["gpu_hour"] + (h - 8 * 8760) * od["gpu_hour_on_demand"]))


def test_rental_carries_operations_costs():
    r = _eval(APPS3[:1], FLAT, "P3", finance={"gpu_rental_reference": "neocloud"})
    y1 = r["yearly_parts"]["GPU-as-a-service"][1]
    assert set(y1) == {"rental", "staff", "software", "cloud_overhead"}
    assert y1["cloud_overhead"] == pytest.approx(0.10 * y1["rental"])
    avg = r["sizing"][1]["gpus_rented_avg"]
    assert y1["staff"] == pytest.approx((1 + avg / 200) * D["cost_per_fte_usd"]["value"])
    assert r["yearly"]["GPU-as-a-service"][1] == pytest.approx(sum(y1.values()))
    os_ = _eval(APPS3[:1], FLAT, "P3", finance={"gpu_rental_reference": "neocloud", "software_stack": "open_source"})
    assert os_["yearly_parts"]["GPU-as-a-service"][1]["software"] == 0
    # Apples to apples: rental delivers at least the work the API is paid for
    s = r["sizing"][1]
    assert s["gpu_hours_billed"] >= s["busy_h"] * 365 - 1e-6


def test_software_stack_and_server_life():
    run_ = lambda **f: _opts(APPS3[:1], FLAT, finance=dict(_gain(0.0), **f))["total"]["base"]
    nv, os_ = run_(), run_(software_stack="open_source")
    assert nv["pv_parts"]["Owned + colocation"]["software"] > 0 and os_["pv_parts"]["Owned + colocation"]["software"] == 0
    keep, repl = run_(server_end_policy="keep", server_life_years=8), run_(server_end_policy="keep", server_life_years=5)
    assert keep["fleet"][6]["buy"] == 0 and repl["fleet"][6]["buy"] > 0          # kept, not replaced
    assert keep["fleet"][6]["gpus_old"] == keep["fleet"][6]["gpus"]             # all out of warranty in year 6
    assert keep["pv_parts"]["Owned + colocation"]["gpu_servers"] < repl["pv_parts"]["Owned + colocation"]["gpu_servers"]
    y = 6                                                                        # maintenance x2 past warranty
    assert keep["yearly_parts"]["Owned + colocation"][y]["maintenance_gpu"] == pytest.approx(
        2 * keep["yearly_parts"]["Owned + colocation"][1]["maintenance_gpu"])


def test_idle_hours_shared_with_universities():
    run_ = lambda sh: _opts(APPS3[:1], FLAT, finance={"idle_sharing_share": sh, "gpu_rental_mode": "reserved"})["total"]["base"]
    off, on = run_(0.0), run_(0.3)
    assert "shared_capacity_value" not in off["pv_parts"]["Owned + colocation"]
    assert on["pv_parts"]["Owned + colocation"]["shared_capacity_value"] < 0
    assert on["pv"]["Owned + colocation"] < off["pv"]["Owned + colocation"]
    assert on["pv_parts"]["Owned + colocation"]["energy"] > off["pv_parts"]["Owned + colocation"]["energy"]
    assert on["pv"]["GPU-as-a-service"] < off["pv"]["GPU-as-a-service"]           # reserved GPUs idle too


def test_resale_at_auction_and_auto_policy():
    big = [dict(COP, uid="cop", volume=400000)]
    run_ = lambda pol: _opts(big, FLAT, finance={"server_end_policy": pol})["total"]["base"]
    keep, sell, auto = run_("keep"), run_("sell"), run_("auto")
    y1 = sell["yearly_parts"]["Owned + colocation"][1]["gpu_servers"]
    assert sell["yearly_parts"]["Owned + colocation"][6]["resale"] == pytest.approx(-0.05 * y1)   # 5% at auction [S117]
    assert sell["fleet"][6]["buy"] > 0 and keep["fleet"][6]["buy"] == 0
    assert "resale" not in keep["pv_parts"]["Owned + colocation"]
    assert auto["pv"]["Owned + colocation"] == pytest.approx(min(keep["pv"]["Owned + colocation"], sell["pv"]["Owned + colocation"]))
    assert auto["end_policy"] in ("keep", "sell") and D["server_end_policy"]["value"] == "auto"


def test_out_of_warranty_servers_retired_when_redundant():
    big = [dict(COP, uid="cop", volume=1200000)]                        # enough servers to retire some above the minimum
    r = _opts(big, {"cop": {"start_year": 1, "growth": 0.08}},
              finance={"server_end_policy": "keep", "server_life_years": 10})["total"]["base"]
    for y, f in r["fleet"].items():
        assert f["servers"] >= D["min_servers_owned"]["value"]
        assert f["capacity"] >= r["sizing"][y]["gpus"] - 1e-9            # need always covered
        if f["retired"]:                                                  # only old servers, and only when redundant
            assert f["buy"] or f["capacity"] >= r["sizing"][y]["gpus"]
    assert any(f["retired"] for f in r["fleet"].values())


def test_liquid_profiles_v0914():
    hw = {h["id"]: h for h in CAT["hardware"]}
    p4, p2, p3 = hw["P4"], hw["P2"], hw["P3"]
    assert p4["cooling"] == "Liquid" and p4["gpus_per_server"] == 8 and not p4["weak_grid_ok"]
    assert p4["tokens_per_s_per_gpu"]["M"] == p3["tokens_per_s_per_gpu"]["M"]          # no gain credited
    assert "M" in p2["measured"]
    assert p2["tokens_per_s_per_gpu"]["M"]["base"] == round(p3["tokens_per_s_per_gpu"]["M"]["base"] * 1.229)  # MLPerf ratio


def test_replacements_counted_separately():
    big = [dict(COP, uid="cop", volume=400000)]
    r = _opts(big, {"cop": {"start_year": 1, "growth": 0}},
              finance={"server_end_policy": "keep", "server_life_years": 8, "compute_gain_per_year": 0.0})["total"]["base"]
    f9 = r["fleet"][9]
    assert f9["aged_out"] == r["fleet"][1]["buy"] and f9["replaced"] == f9["buy"] > 0      # year-1 servers replaced


def test_electricity_tariff_layers_v0920():
    from sync.worldbank import apply_tariffs, parse_eurostat
    # JSON-stat 2.0, as nrg_pc_205 returns it: dims freq, product, nrg_cons, unit, tax, currency, geo, time
    dims = ["freq", "product", "nrg_cons", "unit", "tax", "currency", "geo", "time"]
    one = lambda k: {"category": {"index": {k: 0}}}
    payload = {"id": dims, "size": [1, 1, 1, 1, 1, 1, 3, 2],
               "dimension": {"freq": one("S"), "product": one("6000"), "nrg_cons": one("MWH2000-19999"),
                             "unit": one("KWH"), "tax": one("X_VAT"), "currency": one("EUR"),
                             "geo": {"category": {"index": {"GE": 0, "EL": 1, "FR": 2}}},
                             "time": {"category": {"index": {"2025-S1": 0, "2025-S2": 1}}}},
               "value": {"0": 0.07, "1": 0.08, "2": 0.15, "4": 0.12}}       # FR 2025-S2 missing: keeps S1
    es = parse_eurostat(payload, {"GE": "GEO", "FR": "FRA"}, 1.1)
    assert es["GEO"] == (pytest.approx(0.088), "2025-S2")
    assert es["GRC"] == (pytest.approx(0.165), "2025-S1")                 # EL is Greece
    assert es["FRA"] == (pytest.approx(0.132), "2025-S1")
    mk = lambda r: {"region": r, "_sources": {}}
    data = {"KAZ": mk("ECA"), "GEO": mk("ECA"), "ARM": mk("ECA"), "AZE": mk("ECA"), "UZB": mk("ECA"),
            "TKM": mk("ECA"), "XEX": {"region": "x", "_sources": {}, "electricity_usd_kwh": 0.15}}
    n = apply_tariffs(data, {"KAZ": (0.099, "2026", "GlobalPetrolPrices (S20)")}, es,
                      {"GEO": (9.0, "2019"), "ARM": (10.0, "2019"), "AZE": (8.0, "2019")})
    assert data["KAZ"]["electricity_usd_kwh"] == 0.099 and "S20" in data["KAZ"]["_sources"]["electricity_usd_kwh"]
    assert data["GEO"]["electricity_usd_kwh"] == pytest.approx(0.088)          # Eurostat beats Doing Business
    assert data["ARM"]["electricity_usd_kwh"] == pytest.approx(0.10)           # US cents -> USD
    assert "old" in data["ARM"]["_sources"]["electricity_usd_kwh"]
    assert data["UZB"]["electricity_usd_kwh"] == pytest.approx(0.0935)        # median of 0.08, 0.088, 0.099, 0.10
    assert "regional median of 4" in data["UZB"]["_sources"]["electricity_usd_kwh"]
    assert data["XEX"]["electricity_usd_kwh"] == 0.15                          # test country untouched
    assert n == {"curated": 1, "eurostat": 1, "doing_business": 2, "regional_median": 2}


def test_rental_hardware_chosen_separately_v0921():
    """Small 70B portfolio: rental takes 2 single H100 (one 70B copy) at a hyperscaler; owned keeps its own choice."""
    small = [dict(COP, uid="cop", volume=50000)]
    r = _opts(small, FLAT, iso="IND")["total"]["base"]
    assert r["rental_hardware"] == "P0" and r["hardware"] != "P0"
    assert r["rental_unit_gpus"] == 1 and r["rental_floor_gpus"] == 2
    assert r["sizing"][1]["gpus_rented"] >= 2
    own_only = _eval(small, FLAT, r["hardware"], iso="IND")
    assert r["pv"]["Owned + colocation"] == pytest.approx(own_only["pv"]["Owned + colocation"])   # owned unchanged
    assert r["pv"]["GPU-as-a-service"] < own_only["pv"]["GPU-as-a-service"]                     # rental cheaper on H100


def test_large_model_needs_a_full_copy_v0921():
    """A ~670B model cannot run on H100 and needs 8 H200 (or 4 B300) per copy, also at a neocloud."""
    from engine.options import _fits
    hw = {h["id"]: h for h in CAT["hardware"]}
    assert not _fits(hw["P0"], [{"model_class": "L"}]) and _fits(hw["P0"], [{"model_class": "M"}])
    big = [dict(COP, uid="cop", volume=50000, model_class="L")]
    r = _eval(big, FLAT, "P1", iso="IND", finance={"gpu_rental_reference": "neocloud"})
    assert r["rental_floor_gpus"] == 8 and r["sizing"][1]["gpus_rented"] >= 8
    assert r["sizing"][1]["gpu_hours_billed"] >= 8 * 8760


def test_agents_default_to_medium_reasoning_v0923():
    """Agents use the ~120B reasoning model by default: one GPU per copy, so no 8-GPU block for small countries."""
    assert ARCH["process_agent"]["model_class"] == "R" and ARCH["research_agent"]["model_class"] == "R"
    hw = {h["id"]: h for h in CAT["hardware"]}
    assert "R" in hw["P0"]["supported_classes"] and "R" in hw["P0"]["measured"]
    assert all(h.get("min_gpus_per_replica", {}).get("R", 1) == 1 for h in hw.values())
    a = [dict(uid="ag", name="agent", type="process_agent", volume=3200, data_class=4)]
    r = _opts(a, {"ag": {"start_year": 1, "growth": 0}}, iso="IND")["total"]["base"]
    assert r["rental_floor_gpus"] <= 1 or r["rental_hardware"] == "P0"
    assert r["sizing"][1]["gpus_rented"] <= 8
    big = [dict(a[0], model_class="L")]                     # Large reasoning stays a choice
    rl = _opts(big, {"ag": {"start_year": 1, "growth": 0}}, iso="IND")["total"]["base"]
    assert rl["rental_floor_gpus"] == 8
    assert rl["pv"]["GPU-as-a-service"] > r["pv"]["GPU-as-a-service"]
def test_bill_of_materials_reconciles_v0100():
    """Every cost is a bill-of-materials line, quantity x unit price: lines add up to each part and each yearly cost."""
    from engine.archetypes import example_portfolio
    for iso, fin in (("GTM", {}), ("IND", {"gpu_rental_mode": "reserved", "idle_sharing_share": 0.3}),
                     ("LAO", {"server_end_policy": "sell", "software_stack": "open_source"}),
                     ("KEN", {"gpu_rental_reference": "neocloud", "server_end_policy": "keep"})):
        c = dict(COUNTRIES_[iso], iso3=iso)
        lst, _ = example_portfolio(c)
        apps = [dict(a, uid=f"a{i}") for i, a in enumerate(lst)]
        meta = {a["uid"]: {"start_year": a.get("start_year", 1), "growth": a.get("growth", 0)} for a in apps}
        o = _opts(apps, meta, iso=iso, finance=fin)
        for key, res in [("total", o["total"])] + list(o["apps"].items()):
            b = res["base"]
            for opt, yearly in b["yearly"].items():
                for y, v in yearly.items():
                    lines = b["bom"][opt].get(y, [])
                    assert sum(l["cost"] for l in lines) == pytest.approx(v, rel=1e-9, abs=1e-6), (iso, key, opt, y)
                    for part, pv_ in (b["yearly_parts"].get(opt, {}).get(y) or {}).items():
                        got = sum(l["cost"] for l in lines if l["part"] == part)
                        assert got == pytest.approx(pv_, rel=1e-9, abs=1e-6), (iso, key, opt, y, part)


def test_review_fixes_v0101():
    """Pooling by weight, never below the largest application; at least 2 owned servers; on-demand billing by profile."""
    from engine.model import size_tier, diversity
    one = diversity(1.0, D)
    assert one == 1.0
    # A dominant application with small ones pools like little more than one, and adding one never lowers the need
    meta = {"cop": {"start_year": 1, "growth": 0}, "x": {"start_year": 1, "growth": 0}}
    a = _opts([dict(COP, uid="cop", volume=400000)], meta)["total"]["base"]
    b = _opts([dict(COP, uid="cop", volume=400000), dict(COP, uid="x", volume=20000)], meta)["total"]["base"]
    assert b["sizing"][1]["gpus"] >= a["sizing"][1]["gpus"]
    assert b["sizing"][1]["diversity"] > 0.9
    # Owned: never fewer than 2 servers
    small = _opts([dict(COP, uid="cop", volume=20000)], {"cop": {"start_year": 1, "growth": 0}})["total"]["base"]
    assert all(f["servers"] >= 2 for f in small["fleet"].values() if f["servers"])
    # On demand: billed hours cover the work, at least the GPUs kept running, at most the peak all year; and more
    # than the old rule (larger of the kept-running GPUs and the work) when the peak is above the kept-running GPUs
    from engine.options import _billed_hours
    prof = dict(share=0.8, window=8.0, days=250.0)
    h = _billed_hours(20000, 0.45, 8, 32, prof)
    assert h >= max(8 * 8760, 20000 / 0.45) and h <= 32 * 8760


def test_n_plus_one_covers_the_loss_of_the_largest_server_without_overbuilding_v0111():
    """N+1 (v0.11.1): the fleet still meets the need after losing its largest server, and does not add a whole extra
    server of the newest generation on top of one that already covers it (v0.10.1 built 146.6 GPU-equivalents for a
    need of 29.3 in year 10 of the DRC example)."""
    apps = [dict(COP, uid="cop", volume=400000), dict(uid="tut", name="Tutor", type="tutor", volume=300000, data_class=2)]
    meta = {"cop": {"start_year": 1, "growth": 0.05}, "tut": {"start_year": 3, "growth": 0.3}}
    on = _eval(apps, meta, "P3", redundancy=True)
    off = _eval(apps, meta, "P3")
    for y, f in on["fleet"].items():
        need = on["sizing"][y]["gpus"]
        if need:
            assert f["capacity"] - f["largest_server"] >= need - 1e-6
        assert f["servers"] <= off["fleet"][y]["servers"] + 1
    assert max(f["servers"] for f in on["fleet"].values()) >= 2
    assert on["pv"]["Owned + colocation"] > off["pv"]["Owned + colocation"]


def test_on_demand_fleet_rounds_up_to_whole_rentable_units_v0111():
    """A need of 8.2 GPUs in the busy window bills 16 when rental comes in 8-GPU units; single GPUs bill 9."""
    from engine.options import _billed_hours
    prof = dict(share=0.8, window=8.0, days=250.0)
    work_h = 41 * 250                                   # 41 GPU-hours of work per active day, 80% in the busy window
    whole = _billed_hours(work_h, 0.5, 8, 16, prof, 8)
    single = _billed_hours(work_h, 0.5, 8, 16, prof, 1)
    assert abs(whole - (250 * (8 * 16 + 16 * 8) + 115 * 24 * 8)) < 1
    assert abs(single - (250 * (8 * 9 + 16 * 8) + 115 * 24 * 8)) < 1      # whole GPUs: 8.2 rounds to 9
    assert whole > single


def test_upfront_includes_network_allowance_v0111():
    """Upfront, first year of use = servers + the 15% network, storage and security allowance (+ build for own DC)."""
    from engine.options import upfront_usd
    e = _eval([dict(COP, uid="cop", volume=400000)], {"cop": {"start_year": 1, "growth": 0}}, "P3")
    f1 = e["first_year"]
    buy = e["fleet"][f1]["buy"] * e["gpus_per_server"] * e["capex_gpu"]
    infra = D["owned_infra_share"]["value"]
    assert abs(upfront_usd(e, "Owned + colocation") - buy * (1 + infra)) < 1
    assert abs(upfront_usd(e, "Owned + own data centre") - (buy * (1 + infra) + e["facility_capex"])) < 1
    assert upfront_usd(e, "API") == 0 and upfront_usd(e, "GPU-as-a-service") == 0


def test_api_decline_grid_and_break_even_v0111():
    """The sensitivity carries an API decline x compute gain grid and the decline above which the API is cheapest."""
    r = _opts([dict(COP, uid="cop", volume=1000000)], {"cop": {"start_year": 1, "growth": 0}})["total"]
    sv = r["sensitivity"]
    assert set(sv["api_decline_grid"]) >= {0.0, 0.10, sv["defaults"]["api_decline"]}
    assert set(next(iter(sv["api_decline_grid"].values()))) >= {0.0, 0.10, sv["defaults"]["compute_gain"]}
    be = sv["break_even_api_decline"]
    # No decline: the API is dearer; the grid's API figure falls as the decline rises and does not depend on the gain
    pv0 = sv["api_decline_grid"][0.0][0.0]
    assert pv0["API"] >= sv["api_decline_grid"][0.10][0.0]["API"]
    assert pv0["API"] == sv["api_decline_grid"][0.0][0.10]["API"]
    if be not in (None, 0.0):
        # The break-even is the point where the API meets the cheapest other option, at the default compute gain
        from engine.options import evaluate
        others = min(v for o, v in r["base"]["pv"].items() if o != "API")
        hw = next(h for h in CAT["hardware"] if h["id"] == r["base"]["hardware"])
        c = dict(COUNTRIES_["GHA"], iso3="GHA")
        p = with_no_placement(build_profile(c, "Base", [dict(COP, uid="cop", volume=1000000)], ARCH, dict(D["class_to_tier"])))
        p.finance = {"api_price_decline": be}
        api = evaluate(p, D, hw, D["api_prices_fallback"], {"cop": {"start_year": 1, "growth": 0}}, "base")["pv"]["API"]
        assert abs(api - others) / others < 0.01


def test_nontoken_workloads_use_active_days_v0111():
    """Other-AI workloads annualise with their active days (default 365), not a fixed 365: courts sit about 250 days."""
    stt = dict(uid="stt", name="Court", type="speech_to_text", volume=1600, data_class=3, processing="batch")
    meta = {"stt": {"start_year": 1, "growth": 0}}

    def api_units(app):
        e = _eval([app], meta, "P3")
        ln = [x for x in e["bom"]["API"][1] if x["part"] == "per-unit APIs"]
        return ln[0]["qty"], e["pv"]["API"]

    q365, pv365 = api_units(stt)
    q250, pv250 = api_units(dict(stt, active_days_per_year=250))
    assert q365 == 1600 * 365 and q250 == 1600 * 250
    assert abs(pv250 / pv365 - 250 / 365) < 1e-6
    # The example portfolio sizes court transcription per sitting day and says so
    from engine.archetypes import example_portfolio
    apps, _ = example_portfolio(dict(COUNTRIES_["COD"], iso3="COD"))
    court = next(a for a in apps if a["type"] == "speech_to_text")
    assert court["active_days_per_year"] == 250


def test_rented_gpus_come_in_whole_model_copies_v0111():
    """A 70B model needs 2 H100 per copy (min_gpus_per_replica), so a rented H100 fleet for it is always even
    (v0.10.1 rented 5 and 3 for this portfolio)."""
    e = _eval([dict(COP, uid="cop", volume=50000)], {"cop": {"start_year": 1, "growth": 0.1}}, "P0")
    rented = [s["gpus_rented"] for s in e["sizing"].values() if s["gpus_rented"]]
    assert rented and all(n % 2 == 0 for n in rented), rented


def test_h100_profile_prices_neocloud_and_hyperscaler_separately_v0119():
    """Neocloud H100 follows the market index ($3.10, S133); the hyperscaler rates stay at the AWS and Azure list prices."""
    apps = [dict(COP, uid="cop", volume=40000)]
    meta = {"cop": {"start_year": 1, "growth": 0.0}}
    hs = _eval(apps, meta, "P0", finance={"gpu_rental_reference": "hyperscaler"})
    nc = _eval(apps, meta, "P0", finance={"gpu_rental_reference": "neocloud"})
    assert round(hs["gpu_hour"], 3) == 4.432 and round(hs["gpu_hour_on_demand"], 2) == 7.12
    assert round(nc["gpu_hour"], 2) == 3.10 and round(nc["gpu_hour_on_demand"], 2) == 3.10


def test_yearly_cost_groups_add_up_to_each_yearly_cost_v01111():
    """The chart's cost groups cover every recorded item: for each option and year they sum to the yearly cost."""
    from engine.options import yearly_by_group
    for apps, meta in ((APPS3, META3), ([dict(COP, uid="cop", volume=40000)], FLAT)):
        b = _opts(apps, meta)["total"]["base"]
        for o in b["yearly"]:
            g = yearly_by_group(b, o)
            assert all(abs(v) < 1e-6 for v in g["Other"].values()), (o, "an item has no group")
            for y, total in b["yearly"][o].items():
                assert sum(g[k][y] for k in g) == pytest.approx(total, rel=1e-9, abs=1e-6), (o, y)
