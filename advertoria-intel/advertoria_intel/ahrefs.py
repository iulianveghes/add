"""Ahrefs metrics: direct API v3 (batch-analysis) with a local cache, or import of a
JSON export produced elsewhere (e.g. by running the Ahrefs MCP `batch-analysis` tool)."""
import json
import time
from pathlib import Path

from .http import request_json

API_URL = "https://api.ahrefs.com/v3/batch-analysis/batch-analysis"
SELECT = [
    "url", "domain_rating", "org_traffic", "org_keywords", "org_keywords_1_3",
    "refdomains", "org_cost", "org_traffic_top_by_country",
]
TOP_COUNTRIES = 2
# compact row format: [url, domain_rating, org_traffic, org_keywords, org_keywords_1_3,
#                      refdomains, org_cost, org_traffic_top_by_country]
COMPACT_FIELDS = SELECT
BATCH = 100
CACHE_TTL_DAYS = 30


def _domain_of(url):
    from .advertoria import normalize_domain
    return normalize_domain(url)


def parse_row(row, target_country="RO"):
    """Normalize one batch-analysis row into our metric dict."""
    top = row.get("org_traffic_top_by_country") or []
    traffic = row.get("org_traffic")
    local = None
    for item in top:
        if isinstance(item, (list, tuple)) and len(item) == 2 and str(item[0]).upper() == target_country:
            local = item[1]
    top_country = top[0][0].upper() if top and isinstance(top[0], (list, tuple)) else None
    if local is None and top_country is not None and traffic is not None:
        # target country not among the top countries -> its share is below the last one listed
        local = 0 if traffic == 0 else None
    org_cost = row.get("org_cost")
    return {
        "ahrefs_dr": row.get("domain_rating"),
        "ahrefs_traffic": traffic,
        "ahrefs_traffic_local": local,
        "ahrefs_local_share": (local / traffic) if (local is not None and traffic) else None,
        "ahrefs_top_country": top_country,
        "ahrefs_keywords": row.get("org_keywords"),
        "ahrefs_keywords_top3": row.get("org_keywords_1_3"),
        "ahrefs_refdomains": row.get("refdomains"),
        # Ahrefs returns money in USD cents
        "ahrefs_traffic_value_usd": round(org_cost / 100) if isinstance(org_cost, (int, float)) else None,
    }


class AhrefsCache:
    def __init__(self, path: Path):
        self.path = path
        self.data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def fresh(self, domain):
        item = self.data.get(domain)
        return bool(item) and (time.time() - item.get("_ts", 0)) < CACHE_TTL_DAYS * 86400

    def put(self, domain, raw_row):
        self.data[domain] = {**raw_row, "_ts": time.time()}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")


def fetch_api(domains, api_key, cache: AhrefsCache, log=print):
    """Query Ahrefs API v3 for domains missing from / stale in the cache."""
    todo = [d for d in domains if not cache.fresh(d)]
    log(f"Ahrefs: {len(domains) - len(todo)} din cache, {len(todo)} de interogat "
        f"(~{len(todo) * 50} unitati API)")
    for i in range(0, len(todo), BATCH):
        chunk = todo[i:i + BATCH]
        payload = {
            "select": SELECT,
            "targets": [{"url": d, "mode": "subdomains", "protocol": "both"} for d in chunk],
            "top_countries": TOP_COUNTRIES,
            "output": "json",
        }
        res = request_json(API_URL, method="POST", payload=payload,
                           headers={"Authorization": f"Bearer {api_key}"})
        for row in res.get("targets", []):
            idx = row.get("index")
            dom = chunk[idx] if isinstance(idx, int) and idx < len(chunk) else _domain_of(row.get("url", ""))
            cache.put(dom, row)
        cache.save()
        log(f"  Ahrefs: {min(i + BATCH, len(todo))}/{len(todo)}")


def import_rows(path: Path, cache: AhrefsCache, log=print):
    """Import batch-analysis rows from a JSON file: a list of rows, {"targets": [...]},
    or a list of such responses. Each row must contain `url`."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for block in (data if isinstance(data, list) else [data]):
        if isinstance(block, dict) and "targets" in block:
            rows.extend(block["targets"])
        elif isinstance(block, dict):
            rows.append(block)
        elif isinstance(block, list) and block and isinstance(block[0], str):
            rows.append(dict(zip(COMPACT_FIELDS, block)))
    for row in rows:
        cache.put(_domain_of(row["url"].rstrip("/")), row)
    cache.save()
    log(f"Ahrefs: importate {len(rows)} randuri")
