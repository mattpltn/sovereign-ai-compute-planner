"""Sync country inputs from the World Bank API into data/snapshots/countries.json.

Run by .github/workflows/sync.yml. Each value keeps its indicator code and year.
Indicator codes are checked on every run: a missing indicator is logged, never fatal.

    python sync/worldbank.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "snapshots" / "countries.json"
API = "https://api.worldbank.org/v2"

# field: (indicator, source id or None for WDI, transform)
INDICATORS = {
    "population": ("SP.POP.TOTL", None, lambda v: v),
    "internet_share": ("IT.NET.USER.ZS", None, lambda v: v / 100),
    # Enterprise Surveys outages: archived from WDI in 2026; candidates tried in order (see CANDIDATES).
    "outages_per_month": ("IC.ELC.OUTG", None, lambda v: v),
    # Share of firms experiencing outages (% of firms). Fallback signal only: a different unit from outages per month.
    "firms_with_outages_share": ("IC.ELC.OUTG.ZS", None, lambda v: v / 100),
    "labour_force": ("SL.TLF.TOTL.IN", None, lambda v: v),
    "unemployment_share": ("SL.UEM.TOTL.ZS", None, lambda v: v / 100),
    # Worldwide Bureaucracy Indicators: public sector employment as share of total employment.
    # VERIFY the code on first run (WWBI is API source 64).
    # WWBI publishes shares as fractions (0-1), not percentages: no division by 100.
    "public_employment_share": ("BI.EMP.TOTL.PB.ZS", 64, lambda v: v),
    # Agriculture (v0.7): employment share is % of total employment, ILO modeled estimate.
    "agri_employment_share": ("SL.AGR.EMPL.ZS", None, lambda v: v / 100),
    "rural_population": ("SP.RUR.TOTL", None, lambda v: v),   # context only
    # Trade (v0.9.9): driver for the customs example (declarations follow trade value).
    "merch_imports_usd": ("TM.VAL.MRCH.CD.WT", None, lambda v: v),
    "merch_exports_usd": ("TX.VAL.MRCH.CD.WT", None, lambda v: v),
}

# Indicators whose code is confirmed against live API metadata before use. If the name returned by the API
# does not match, the field is NOT stored and the sync log says STOPPED (code changed or missing).
VERIFY = {
    "labour_force": r"^labor force, total$",
    "agri_employment_share": r"^employment in agriculture \(% of total employment\)",
    "rural_population": r"^rural population$",
    "merch_imports_usd": r"^merchandise imports \(current us\$\)$",
    "merch_exports_usd": r"^merchandise exports \(current us\$\)$",
}
AGRI_MIN_YEAR = 2015


# Alternative (indicator, source) pairs tried when the first one fails.
CANDIDATES = {
    # IC.ELC.OUTG.ZS is NOT a candidate: it is % of firms, kept separately as firms_with_outages_share.
    "outages_per_month": [("IC.ELC.OUTG", 13), ("IC.ELC.OUTG", 1)],
}


SESSION = requests.Session()
SESSION.headers["User-Agent"] = "sovereign-ai-compute-planner data sync (World Bank; weekly, low volume)"
RETRY_STATUS = {429, 500, 502, 503, 504}
PAUSE_S = 1.0          # between successful calls, to stay under the API's rate limit
MAX_ATTEMPTS = 7       # waits 15, 30, 60, 120, 240, 300 s: about 13 minutes in total before giving up


def fetch(url: str, params: dict, sleep=time.sleep) -> requests.Response:
    """GET with retries on rate limits (429), server errors and timeouts.

    Honours the Retry-After header when the API sends one; otherwise backs off exponentially.
    """
    last = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            r = SESSION.get(url, params=params, timeout=180)
            if r.status_code in RETRY_STATUS:
                raise requests.HTTPError(f"{r.status_code} for {r.url}", response=r)
            r.raise_for_status()
            sleep(PAUSE_S)
            return r
        except (requests.HTTPError, requests.ConnectionError, requests.Timeout) as e:
            code = getattr(getattr(e, "response", None), "status_code", None)
            if code is not None and code not in RETRY_STATUS:
                raise                                   # 404 and the like: retrying will not help
            last = e
            if attempt == MAX_ATTEMPTS - 1:
                break
            ra = getattr(getattr(e, "response", None), "headers", {}).get("Retry-After") if code else None
            wait = float(ra) if ra and str(ra).isdigit() else min(300, 15 * 2 ** attempt)
            print(f"  {code or type(e).__name__} on {url}: retry {attempt + 1}/{MAX_ATTEMPTS - 1} in {wait:.0f}s", flush=True)
            sleep(wait)
    raise last


def get(path: str, **params) -> list:
    params = {"format": "json", "per_page": 20000, **params}
    data = fetch(f"{API}/{path}", params).json()
    if not isinstance(data, list) or len(data) < 2 or data[1] is None:
        raise ValueError(f"no data for {path}: {str(data)[:200]}")
    return data[1]


ISO2 = {}                               # ISO 3166 alpha-2 -> alpha-3, filled by countries()


def countries() -> dict:
    out = {}
    for c in get("country"):
        if c["region"]["id"] == "NA":  # aggregates
            continue
        out[c["id"]] = {"name": c["name"], "region": c["region"]["value"], "income": c["incomeLevel"]["value"]}
        ISO2[c["iso2Code"]] = c["id"]
    return out


def latest(code: str, source: int | None) -> dict:
    params = {"mrnev": 1}
    if source:
        params["source"] = source
    vals = {}
    for row in get(f"country/all/indicator/{code}", **params):
        if row["value"] is not None:
            vals[row["countryiso3code"]] = (row["value"], row["date"])
    return vals


def check_metadata(code: str, payload, pattern: str) -> dict:
    """Parse the API's /indicator/{code} response and confirm the name. Raises ValueError if it does not match."""
    import re
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        raise ValueError(f"{code}: not found in API metadata")
    m = payload[1][0]
    name = m.get("name", "")
    if m.get("id") != code or not re.search(pattern, name, re.I):
        raise ValueError(f"{code}: API name '{name}' does not match the expected indicator")
    return {"code": code, "name": name, "source_id": int(m["source"]["id"]), "source": m["source"]["value"]}


def verify(code: str, pattern: str) -> dict:
    r = fetch(f"{API}/indicator/{code}", {"format": "json"})
    return check_metadata(code, r.json(), pattern)


def store(data: dict, field: str, code: str, vals: dict, f) -> None:
    """Store latest values with indicator code and year."""
    for iso, (v, year) in vals.items():
        if iso in data:
            data[iso][field] = f(v)
            data[iso]["_sources"][field] = f"World Bank API {code}, {year}"


def year_of(src: str) -> int | None:
    import re
    y = re.findall(r"\b(19\d\d|20\d\d)\b", src or "")
    return int(y[-1]) if y else None


def derive_agri(c: dict) -> None:
    """agri_workers_est = employed labour force x agriculture share of employment.

    The ILO share is a share of EMPLOYMENT, so it is applied to labour force x (1 - unemployment) when unemployment
    is known (labour force alone otherwise). Missing data or a share older than 2015: unknown, no value stored.
    """
    s, lf = c.get("agri_employment_share"), c.get("labour_force")
    y = year_of(c.get("_sources", {}).get("agri_employment_share", ""))
    if s is None or lf is None or y is None or y < AGRI_MIN_YEAR:
        c.pop("agri_workers_est", None)
        c.get("_sources", {}).pop("agri_workers_est", None)
        return
    employed = lf * (1 - c.get("unemployment_share", 0))
    c["agri_workers_est"] = employed * s
    c["_sources"]["agri_workers_est"] = f"derived: employed labour force x ILO modeled agriculture share of employment, {y}"


def read_csv(name: str, field: str) -> dict:
    p = ROOT / "data" / name
    if not p.exists():
        return {}
    rows = [l for l in p.read_text().splitlines() if l and not l.startswith("#")]
    return {r["iso3"]: (float(r[field]), r.get("year", "")) for r in csv.DictReader(rows) if r.get(field)}


# ---- Electricity tariff for a data centre (v0.9.20): layers, first match wins ----------------------------------
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205"
EUROSTAT_BAND = "MWH2000-19999"        # band ID, 2-20 GWh a year: a 0.3-2 MW data centre
EUROSTAT_GEO = {"EL": "GRC", "UK": "GBR", "XK": "XKX"}   # Eurostat codes that differ from ISO 3166 alpha-2
DB_PRICE_PATTERN = r"^getting electricity: price of electricity \(us cents per kwh\)"


def read_tariffs() -> dict:
    """Curated tariffs: iso3 -> (usd_kwh, year, source)."""
    p = ROOT / "data" / "electricity.csv"
    if not p.exists():
        return {}
    rows = [l for l in p.read_text().splitlines() if l and not l.startswith("#")]
    return {r["iso3"]: (float(r["usd_kwh"]), r.get("year", ""), r.get("source", "curated tariff table"))
            for r in csv.DictReader(rows) if r.get("usd_kwh")}


def parse_eurostat(payload: dict, iso2_to_3: dict, usd_per_eur: float) -> dict:
    """JSON-stat 2.0 from nrg_pc_205 (one band, one tax level, EUR) -> iso3 -> (usd_kwh, period).

    Takes the latest half-year with a value for each country."""
    dims = payload["id"]
    size = payload["size"]
    idx = {d: payload["dimension"][d]["category"]["index"] for d in dims}
    pos = {d: {i: k for k, i in idx[d].items()} if isinstance(idx[d], dict) else dict(enumerate(idx[d])) for d in dims}
    vals = payload.get("value", {})
    vals = {int(k): v for k, v in vals.items()} if isinstance(vals, dict) else dict(enumerate(vals))
    out = {}
    for flat, v in vals.items():
        if v is None:
            continue
        coords, rem = {}, flat
        for d, n in zip(reversed(dims), reversed(size)):
            coords[d] = pos[d][rem % n]
            rem //= n
        want = {"product": "6000", "unit": "KWH", "tax": "X_VAT", "currency": "EUR", "nrg_cons": EUROSTAT_BAND}
        if any(k in coords and coords[k] != v for k, v in want.items()):
            continue                                  # a filter the API did not apply
        geo, t = coords["geo"], coords["time"]
        iso3 = EUROSTAT_GEO.get(geo) or iso2_to_3.get(geo)
        if iso3 and (iso3 not in out or t > out[iso3][1]):
            out[iso3] = (v * usd_per_eur, t)
    return out


def fetch_eurostat(iso2_to_3: dict, usd_per_eur: float) -> dict:
    """Half-yearly data: the time filter takes periods such as 2023-S1, so ask for the last 6 periods instead.

    If the API rejects a filter (HTTP 400), retry with fewer filters: the parser takes the latest value per country."""
    base = {"format": "JSON", "lang": "EN", "nrg_cons": EUROSTAT_BAND, "tax": "X_VAT", "currency": "EUR"}
    tries = [{**base, "product": "6000", "unit": "KWH", "lastTimePeriod": "6"}, {**base, "lastTimePeriod": "6"}, base]
    err = None
    for params in tries:
        try:
            return parse_eurostat(fetch(EUROSTAT, params).json(), iso2_to_3, usd_per_eur)
        except requests.HTTPError as e:
            body = getattr(e.response, "text", "")[:300] if getattr(e, "response", None) is not None else ""
            err = requests.HTTPError(f"{e} :: {body}", response=getattr(e, "response", None))
    raise err


def apply_tariffs(data: dict, curated: dict, eurostat: dict, db: dict, eur_note: str = "") -> dict:
    """Set electricity_usd_kwh per country: curated, then Eurostat, then Doing Business 2019, then regional median.

    Returns counts per layer. Each value keeps its source and year in _sources."""
    n = {"curated": 0, "eurostat": 0, "doing_business": 0, "regional_median": 0}
    for iso, c in data.items():
        if iso.startswith("_") or iso == "XEX":
            continue
        c.pop("electricity_usd_kwh", None)
        c["_sources"].pop("electricity_usd_kwh", None)
        if iso in curated:
            v, y, src = curated[iso]
            c["electricity_usd_kwh"], c["_sources"]["electricity_usd_kwh"] = v, f"{src}, {y}"
            n["curated"] += 1
        elif iso in eurostat:
            v, t = eurostat[iso]
            c["electricity_usd_kwh"] = v
            c["_sources"]["electricity_usd_kwh"] = (f"Eurostat nrg_pc_205, non-household 2-20 GWh a year, excl. VAT, "
                                                    f"{t}{eur_note} (S125)")
            n["eurostat"] += 1
        elif iso in db:
            v, y = db[iso]
            c["electricity_usd_kwh"] = v / 100
            c["_sources"]["electricity_usd_kwh"] = (f"Doing Business price of electricity, small commercial customer, "
                                                    f"{y}: old, likely high for a data centre (S128)")
            n["doing_business"] += 1
    by_region = {}
    for iso, c in data.items():
        if not iso.startswith("_") and iso != "XEX" and c.get("electricity_usd_kwh"):
            by_region.setdefault(c.get("region"), []).append(c["electricity_usd_kwh"])
    for iso, c in data.items():
        if iso.startswith("_") or iso == "XEX" or c.get("electricity_usd_kwh"):
            continue
        vals = sorted(by_region.get(c.get("region"), []))
        if len(vals) >= 3:
            m = len(vals) // 2
            c["electricity_usd_kwh"] = vals[m] if len(vals) % 2 else (vals[m - 1] + vals[m]) / 2
            c["_sources"]["electricity_usd_kwh"] = f"regional median of {len(vals)} countries ({(c.get('region') or '').strip()})"
            n["regional_median"] += 1
    return n


def discover(pattern: str) -> list[tuple[str, int | None]]:
    """Find indicator codes and their API source by name, across all World Bank databases.

    Used when a known code has been archived or moved (e.g. Enterprise Surveys outages left WDI in 2026).
    """
    import re
    found = []
    page, pages = 1, 1
    while page <= pages and page <= 40:
        r = fetch(f"{API}/indicator", {"format": "json", "per_page": 1000, "page": page})
        head, rows = r.json()
        pages = head.get("pages", 1)
        for x in rows or []:
            if re.search(pattern, x.get("name", ""), re.I):
                found.append((x["id"], int(x["source"]["id"]) if x.get("source", {}).get("id") else None))
        page += 1
    return found


def main() -> int:
    meta = countries()
    data = {k: {**v, "_sources": {}} for k, v in meta.items()}
    log = []
    checked = {}
    for field, (code, src, f) in INDICATORS.items():
        vals = None
        if field in VERIFY:
            try:
                checked[code] = verify(code, VERIFY[field])
                log.append(f"{field}: confirmed {code} = '{checked[code]['name']}' (source {checked[code]['source_id']})")
            except Exception as e:  # noqa: BLE001
                log.append(f"{field}: STOPPED, not stored. {str(e)[:200]}")
                continue
        cands = [(code, src)] + CANDIDATES.get(field, [])
        if field == "outages_per_month":
            try:
                cands += [x for x in discover(r"outages in a typical month") if not x[0].endswith(".ZS")]
                log.append(f"outages: discovered {cands[len(CANDIDATES.get(field, [])) + 1:]}")
            except Exception as e:  # noqa: BLE001
                log.append(f"outages: discovery FAILED {str(e)[:120]}")
        for c, s_ in cands:
            try:
                vals = latest(c, s_)
                code = c
                break
            except Exception as e:  # noqa: BLE001
                log.append(f"{field} ({c}, source {s_}): FAILED {str(e)[:160]}")
        if vals is None:
            continue
        store(data, field, code, vals, f)
        log.append(f"{field} ({code}): {len(vals)} countries")

    # Derived: civil servants = labour force x (1 - unemployment) x public employment share
    for iso, c in data.items():
        if all(k in c for k in ("labour_force", "unemployment_share", "public_employment_share")):
            c["civil_servants"] = c["labour_force"] * (1 - c["unemployment_share"]) * c["public_employment_share"]
            c["_sources"]["civil_servants"] = "derived: labour force x (1 - unemployment) x WWBI public employment share"

    for c in data.values():
        derive_agri(c)

    # Electricity tariff (v0.9.20): curated > Eurostat > Doing Business 2019 > regional median.
    eurostat, db, eur_note = {}, {}, ""
    try:
        fx = latest("PA.NUS.FCRF", None)                  # LCU per USD; EMU = euros per dollar
        eur_per_usd, fx_year = fx["EMU"]
        eur_note = f", converted at {eur_per_usd:.3f} EUR per USD ({fx_year})"
        eurostat = fetch_eurostat(ISO2, 1 / eur_per_usd)
        log.append(f"electricity: Eurostat {EUROSTAT_BAND} excl. VAT, {len(eurostat)} countries{eur_note}")
    except Exception as e:  # noqa: BLE001
        log.append(f"electricity: Eurostat FAILED {str(e)[:600]}")
    try:
        cands = discover(DB_PRICE_PATTERN)
        for code, src in cands:
            try:
                db = latest(code, src)
                log.append(f"electricity: Doing Business {code} (source {src}), {len(db)} countries")
                break
            except Exception as e:  # noqa: BLE001
                log.append(f"electricity: Doing Business {code} FAILED {str(e)[:120]}")
        if not cands:
            log.append("electricity: Doing Business price indicator not found")
    except Exception as e:  # noqa: BLE001
        log.append(f"electricity: Doing Business discovery FAILED {str(e)[:160]}")
    counts = apply_tariffs(data, read_tariffs(), eurostat, db, eur_note)
    log.append(f"electricity: {counts}")

    # Curated files (no free API): EGDI (UN, biennial).
    for field, fname, col, label in [("egdi", "egdi.csv", "egdi", "UN E-Government Survey")]:
        for iso, (v, year) in read_csv(fname, col).items():
            if iso in data:
                data[iso][field] = v
                data[iso]["_sources"][field] = f"{label} {year}".strip()

    # Keep the fictional test country.
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    if "XEX" in old:
        data["XEX"] = old["XEX"]

    data = {"_meta": {"synced_at": dt.date.today().isoformat(), "log": log, "indicators": checked}, **dict(sorted(data.items()))}
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print("\n".join(log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
