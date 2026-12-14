"""Command line:  python -m advertoria_intel <command>

  fetch     download the full Advertoria catalog + per-service prices
  ahrefs    enrich with Ahrefs (API v3 if AHREFS_API_KEY is set; or --import FILE...)
  build     categorize + score + export XLSX / CSV / JSON / HTML dashboard
  all       fetch + ahrefs + build
  serve     local web app (http://127.0.0.1:8765) with buttons, settings and live log
"""
import argparse
import glob
import json
import sys
import time
from pathlib import Path

from .advertoria import AdvertoriaClient, flatten, normalize_domain
from .ahrefs import AhrefsCache, fetch_api, import_rows, parse_row
from .categorize import categorize
from .config import get_settings
from .dashboard import write_dashboard
from .export import write_all
from .scoring import score_all

ROOT = Path(__file__).resolve().parent.parent


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def cmd_fetch(s, args):
    base = "https://sandbox.advertoria.ro" if args.sandbox else s.advertoria_base_url
    client = AdvertoriaClient(s.advertoria_token, base, workers=args.workers, log=log)
    s.data_dir.mkdir(parents=True, exist_ok=True)
    log(f"Credit disponibil: {client.credit()}")
    rows = client.list_all_products()
    if not args.no_prices:
        cache = s.data_dir / "prices_cache.json"
        if args.refresh_prices and cache.exists():
            cache.unlink()
        client.enrich_prices(rows, cache_path=cache)
    (s.data_dir / "advertoria_raw.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    log(f"Salvat {len(rows)} publicatii in data/advertoria_raw.json")


def _domains(s):
    path = s.data_dir / "advertoria_raw.json"
    if not path.exists():
        return []
    rows = json.loads(path.read_text(encoding="utf-8"))
    return sorted({normalize_domain(r["url"]) for r in rows})


def cmd_ahrefs(s, args):
    cache = AhrefsCache(s.data_dir / "ahrefs_cache.json")
    files = [f for pattern in (args.import_files or []) for f in sorted(glob.glob(pattern))]
    for f in files:
        import_rows(Path(f), cache, log=log)
    todo = [d for d in _domains(s) if not cache.fresh(d)]
    if not files and not todo:
        log("Ahrefs: toate domeniile au date mai noi de 30 de zile, nimic de interogat")
    elif not files:
        if not s.ahrefs_api_key:
            raise SystemExit("AHREFS_API_KEY lipseste. Seteaza-l in .env sau foloseste --import <fisiere JSON>.")
        fetch_api(_domains(s), s.ahrefs_api_key, cache, log=log)
    missing = [d for d in _domains(s) if d not in cache.data]
    log(f"Ahrefs: {len(cache.data)} domenii in cache, {len(missing)} fara date")


def cmd_build(s, args):
    raw = json.loads((s.data_dir / "advertoria_raw.json").read_text(encoding="utf-8"))
    cache = AhrefsCache(s.data_dir / "ahrefs_cache.json")
    records = []
    for row in raw:
        rec = flatten(row)
        ah = cache.data.get(rec["domain"])
        rec.update(parse_row(ah, s.target_country) if ah else parse_row({}, s.target_country))
        rec["categories"], rec["category_confidence"], rec["region"] = categorize(rec)
        records.append(rec)
    score_all(records)
    meta = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "source": s.advertoria_base_url,
        "publications": len(records),
        "with_ahrefs": sum(1 for r in records if r.get("ahrefs_traffic") is not None),
        "target_country": s.target_country,
    }
    paths = write_all(records, s.output_dir, meta)
    html = write_dashboard(records, s.output_dir / "dashboard.html", meta)
    for p in (*paths, html):
        log(f"Scris: {p.relative_to(ROOT)}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="advertoria_intel", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--sandbox", action="store_true", help="foloseste sandbox.advertoria.ro")
    f.add_argument("--no-prices", action="store_true", help="doar lista, fara preturi pe tip serviciu")
    f.add_argument("--refresh-prices", action="store_true", help="ignora cache-ul de preturi")
    f.add_argument("--workers", type=int, default=8)
    a = sub.add_parser("ahrefs")
    a.add_argument("--import", dest="import_files", nargs="*", metavar="GLOB",
                   help="importa randuri batch-analysis (ex. din Ahrefs MCP), ex: 'data/ahrefs_raw/*.json'")
    sub.add_parser("build")
    al = sub.add_parser("all")
    al.add_argument("--sandbox", action="store_true")
    al.add_argument("--workers", type=int, default=8)
    sv = sub.add_parser("serve")
    sv.add_argument("--port", type=int, default=8765)
    sv.add_argument("--no-browser", action="store_true")
    args = p.parse_args(argv)
    if args.cmd == "serve":
        from .server import serve
        return serve(args.port, open_browser=not args.no_browser)
    s = get_settings(ROOT)

    if args.cmd == "fetch":
        cmd_fetch(s, args)
    elif args.cmd == "ahrefs":
        cmd_ahrefs(s, args)
    elif args.cmd == "build":
        cmd_build(s, args)
    else:
        args.no_prices, args.refresh_prices, args.import_files = False, False, None
        cmd_fetch(s, args)
        cmd_ahrefs(s, args)
        cmd_build(s, args)


if __name__ == "__main__":
    main()
