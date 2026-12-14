"""Client for the Advertoria (Publyo white-label) API v1."""
import html
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

from .http import request_json

# pat_id -> short column key used in exports
ARTICLE_TYPE_KEYS = {
    "1": "seo", "2": "branding", "3": "betting", "4": "crypto", "5": "adult",
    "6": "press_release", "7": "political", "8": "ifn", "9": "brand_mention",
    "10": "link_insertion", "11": "brand_mention_special", "12": "link_insertion_special",
}


def _num(v, cast=float):
    try:
        return cast(v)
    except (TypeError, ValueError):
        return None


def strip_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


_RESTRICTION_RE = re.compile(r"[^.]*(restric[tț]i|nu (se )?accept[aă]|se accept[aă] doar|nu public[aă]m|regul[aă] privind|regulile|trebuie scrise|f[aă]r[aă] a folosi|exclusiv pe)[^.]*(\([^)]*\))?[^.]*\.?",
                             re.IGNORECASE)


def extract_restrictions(text):
    return " ".join(m.group(0).strip() for m in _RESTRICTION_RE.finditer(text or ""))[:400]


def normalize_domain(url):
    host = urlparse(url if "//" in url else f"https://{url}").netloc.lower()
    host = host.split("@")[-1].split(":")[0]
    host = host[4:] if host.startswith("www.") else host
    try:  # IDN -> punycode, so "constanțaexpres.ro" == "xn--constanaexpres-mbf.ro"
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        pass
    return host


class AdvertoriaClient:
    def __init__(self, token, base_url, workers=6, log=print):
        if not token:
            raise ValueError("ADVERTORIA_TOKEN is missing (see .env.example)")
        self.base = base_url.rstrip("/") + "/api/v1"
        self.headers = {"Authorization": f"Bearer {token}"}
        self.workers = workers
        self.log = log

    def _get(self, path):
        res = request_json(f"{self.base}/{path.lstrip('/')}", headers=self.headers)
        if str(res.get("error", 0)) not in ("0", "False", "false"):
            raise RuntimeError(f"Advertoria error on {path}: {res.get('message')}")
        return res.get("data")

    def credit(self):
        return self._get("product/credit")

    def total_products(self):
        return int(self._get("product/total-products")["total_products"])

    def article_types(self):
        return self._get("product/product-article-types")

    def products_page(self, page):
        return self._get(f"product/products/{page}") or []

    def prices(self, pid):
        return self._get(f"product/prices/{pid}") or []

    def price_extra(self, pid):
        return self._get(f"product/price-extra/{pid}") or {}

    def list_all_products(self):
        total = self.total_products()
        first = self.products_page(1)
        per_page = max(len(first), 1)
        pages = math.ceil(total / per_page)
        self.log(f"Advertoria: {total} publicatii, {pages} pagini x {per_page}")
        results = {1: first}
        with ThreadPoolExecutor(self.workers) as ex:
            futs = {ex.submit(self.products_page, p): p for p in range(2, pages + 1)}
            for f in as_completed(futs):
                results[futs[f]] = f.result()
        # safety net: keep paging past the expected end in case total is stale
        page = pages + 1
        while True:
            extra = self.products_page(page)
            if not extra:
                break
            results[page] = extra
            page += 1
        seen, out = set(), []
        for p in sorted(results):
            for row in results[p]:
                if row["p_id"] not in seen:
                    seen.add(row["p_id"])
                    out.append(row)
        return out

    PRICE_TTL_DAYS = 7

    def enrich_prices(self, products, cache_path=None, with_extra=True):
        """Fetch per-type prices (+ homepage/Facebook extras) for every product.
        Progress is checkpointed to `cache_path` so an interrupted run resumes."""
        import json
        cache = {}
        if cache_path and cache_path.exists():
            cache = json.loads(cache_path.read_text(encoding="utf-8"))

        import time

        def job(pid):
            prices = self.prices(pid)
            extra = self.price_extra(pid) if with_extra else {}
            return pid, {"prices": prices, "extra": extra, "_ts": time.time()}

        max_age = self.PRICE_TTL_DAYS * 86400
        todo = [r["p_id"] for r in products
                if time.time() - (cache.get(r["p_id"]) or {}).get("_ts", 0) > max_age]
        self.log(f"Preturi: {len(products) - len(todo)} din cache (<{self.PRICE_TTL_DAYS} zile), "
                 f"{len(todo)} de descarcat")
        done = 0
        with ThreadPoolExecutor(self.workers) as ex:
            futs = [ex.submit(job, pid) for pid in todo]
            for f in as_completed(futs):
                try:
                    pid, item = f.result()
                    cache[pid] = item
                except Exception as e:  # keep going; missing ones are retried on the next run
                    self.log(f"  eroare pret: {e}")
                done += 1
                if cache_path and done % 100 == 0:
                    cache_path.write_text(json.dumps(cache), encoding="utf-8")
                    self.log(f"  preturi: {done}/{len(todo)}")
        if cache_path:
            cache_path.write_text(json.dumps(cache), encoding="utf-8")
        for r in products:
            item = cache.get(r["p_id"]) or {}
            r["_prices"] = item.get("prices")
            r["_extra"] = item.get("extra")
        return products

def flatten(row):
    """Turn a raw Advertoria product (+ prices) into a flat publication record."""
    rec = {
        "advertoria_id": int(row["p_id"]),
        "domain": normalize_domain(row["url"]),
        "url": row["url"],
        "title": row.get("title") or "",
        "description": strip_html(row.get("description")),
        "niche_restrictions": extract_restrictions(strip_html(row.get("description"))),
        "advertoria_categories": row.get("categories") or [],
        "city": row.get("city") or "",
        "da": _num(row.get("da"), int),
        "pa": _num(row.get("pa"), int),
        "spam_score": _num(row.get("ss"), int),
        "publyo_score": _num(row.get("publyo_score"), int),
        "avg_publish_minutes": _num(row.get("pub_mins"), int),
        "declared_traffic": _num(row.get("trafic"), int),
        "dofollow": row.get("dofollow") == "1",
        "dofollow_max_links": _num(row.get("dofollow_max"), int),
        "recommended": row.get("recommended") == "1",
        "no_ai_content": row.get("no_ai") == "1",
        "unmarked": row.get("unmarked") == "1",  # no "advertorial/sponsored" label
        "exclusive_price": row.get("exclusive_price") == "1",
        "on_homepage": row.get("on_homepage") == "1",
        "accepts_press_release": str(row.get("is_in_pr_article_type")) == "1",
        "price_base": _num(row.get("price_sale")) or None,
        "price_promo": _num(row.get("price_promo")) or None,
        "price_homepage_extra": None,
        "price_facebook_extra": None,
    }
    for key in ARTICLE_TYPE_KEYS.values():
        rec[f"price_{key}"] = None
    for p in row.get("_prices") or []:
        key = ARTICLE_TYPE_KEYS.get(str(p.get("pat_id")))
        price = _num(p.get("price_sale"))
        promo = _num(p.get("price_promo"))
        if key and price:
            rec[f"price_{key}"] = promo if promo else price
    if not row.get("_prices"):  # prices not fetched: the listing price belongs to its own article type
        key = ARTICLE_TYPE_KEYS.get(str(row.get("pat_id")))
        if key and rec["price_base"]:
            rec[f"price_{key}"] = rec["price_promo"] or rec["price_base"]
    extra = row.get("_extra") or {}
    rec["price_homepage_extra"] = _num(extra.get("price_sale_home")) or None
    rec["price_facebook_extra"] = _num(extra.get("price_sale_fb")) or None
    rec["offers_native_article"] = any(rec[f"price_{k}"] for k in ("seo", "branding"))
    rec["offers_brand_mention"] = bool(rec["price_brand_mention"] or rec["price_brand_mention_special"])
    rec["offers_link_insertion"] = bool(rec["price_link_insertion"] or rec["price_link_insertion_special"])
    return rec
