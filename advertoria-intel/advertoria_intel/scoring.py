"""Scoring for Native Ads (advertorials) and Brand Mentions + quality red flags.

All scores are 0-100, based on percentile ranks inside the current catalog, so they compare
publications against each other (not against an absolute scale)."""
import math
from bisect import bisect_left, bisect_right


def _pct_ranker(values):
    vals = sorted(v for v in values if v is not None)

    def rank(v):
        if v is None or not vals:
            return 0.0
        lo, hi = bisect_left(vals, v), bisect_right(vals, v)
        return ((lo + hi) / 2) / len(vals)
    return rank


def _cost_per_1k(price, visits):
    if not price or not visits:
        return None
    return round(price / (visits / 1000.0), 2)


def flags_for(r):
    flags = []
    t, dr = r.get("ahrefs_traffic"), r.get("ahrefs_dr")
    if t is None:
        flags.append("Fără date Ahrefs")
        return flags
    if t < 100:
        flags.append("Trafic organic ~0")
    if dr is not None and dr >= 25 and t < 500:
        flags.append("DR mare / trafic mic (posibil link-farm/PBN)")
    share = r.get("ahrefs_local_share")
    if share is not None and t >= 500 and share < 0.5:
        flags.append("Trafic majoritar din afara RO")
    declared = r.get("declared_traffic") or 0
    if declared >= 10000 and declared > 10 * max(t, 1):
        flags.append("Trafic declarat ≫ trafic organic real")
    if (r.get("spam_score") or 0) >= 30:
        flags.append("Spam score ridicat")
    return flags


HARD_FLAGS = {"Trafic organic ~0", "DR mare / trafic mic (posibil link-farm/PBN)", "Spam score ridicat"}


# absolute reach floors (monthly organic visits from the target country): percentiles alone are too
# generous in a catalog where most sites have ~0 organic traffic
TIER_MIN_REACH = {"A": 5000, "B": 1000}


def tier(score, flags, reach=None):
    t = "A" if score >= 75 else "B" if score >= 55 else "C" if score >= 35 else "D"
    reach = reach or 0
    if t == "A" and reach < TIER_MIN_REACH["A"]:
        t = "B"
    if t == "B" and reach < TIER_MIN_REACH["B"]:
        t = "C"
    if HARD_FLAGS & set(flags) and t in ("A", "B"):
        t = "C"
    return t


def score_all(records):
    for r in records:
        local = r.get("ahrefs_traffic_local")
        reach = local if local is not None else r.get("ahrefs_traffic")
        r["reach_visits"] = reach
        r["native_price"] = r.get("price_seo") or r.get("price_branding") or r.get("price_base")
        r["bm_price"] = r.get("price_brand_mention") or r.get("price_brand_mention_special")
        r["cost_per_1k_visits_native"] = _cost_per_1k(r["native_price"], reach)
        r["cost_per_1k_visits_bm"] = _cost_per_1k(r["bm_price"], reach)
        r["flags"] = flags_for(r)

    log_reach = _pct_ranker([math.log1p(r["reach_visits"]) for r in records if r["reach_visits"] is not None])
    dr = _pct_ranker([r.get("ahrefs_dr") for r in records])
    kw3 = _pct_ranker([r.get("ahrefs_keywords_top3") for r in records])
    rd = _pct_ranker([r.get("ahrefs_refdomains") for r in records])
    speed = _pct_ranker([-(r["avg_publish_minutes"]) for r in records if r.get("avg_publish_minutes") is not None])
    pscore = _pct_ranker([r.get("publyo_score") for r in records])
    # efficiency = visits per currency unit (higher = better)
    eff_n = _pct_ranker([(r["reach_visits"] or 0) / r["native_price"] for r in records
                         if r["native_price"] and r["reach_visits"] is not None])
    eff_b = _pct_ranker([(r["reach_visits"] or 0) / r["bm_price"] for r in records
                         if r["bm_price"] and r["reach_visits"] is not None])

    for r in records:
        has_ahrefs = r.get("ahrefs_traffic") is not None
        reach = r["reach_visits"]
        share = r.get("ahrefs_local_share")
        share = share if share is not None else 0.5
        lr = log_reach(math.log1p(reach)) if reach is not None else 0
        spd = speed(-(r["avg_publish_minutes"])) if r.get("avg_publish_minutes") is not None else 0.5

        if r["offers_native_article"] and has_ahrefs:
            en = eff_n((reach or 0) / r["native_price"]) if r["native_price"] else 0
            s = (0.35 * lr + 0.15 * share + 0.15 * dr(r.get("ahrefs_dr")) + 0.20 * en
                 + 0.05 * (1 if r.get("unmarked") else 0) + 0.05 * spd + 0.05 * pscore(r.get("publyo_score")))
            r["native_score"] = round(100 * s, 1)
            r["native_tier"] = tier(r["native_score"], r["flags"], reach)
        else:
            r["native_score"], r["native_tier"] = None, None

        if r["offers_brand_mention"] and has_ahrefs:
            eb = eff_b((reach or 0) / r["bm_price"]) if r["bm_price"] else 0
            s = (0.30 * dr(r.get("ahrefs_dr")) + 0.25 * lr + 0.10 * kw3(r.get("ahrefs_keywords_top3"))
                 + 0.10 * share + 0.15 * eb + 0.10 * rd(r.get("ahrefs_refdomains")))
            r["bm_score"] = round(100 * s, 1)
            r["bm_tier"] = tier(r["bm_score"], r["flags"], reach)
        else:
            r["bm_score"], r["bm_tier"] = None, None
    return records
