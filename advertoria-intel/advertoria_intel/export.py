import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# (key, header, width, number_format)
COLUMNS = [
    ("domain", "Publicație", 28, None),
    ("url", "URL", 30, None),
    ("categories_str", "Categorii (2-3)", 44, None),
    ("category_confidence", "Încredere categorie", 12, None),
    ("region", "Regiune/Oraș", 14, None),
    ("ahrefs_dr", "DR Ahrefs", 9, "0"),
    ("ahrefs_traffic", "Trafic organic/lună (Ahrefs)", 14, "#,##0"),
    ("ahrefs_traffic_local", "Trafic organic RO", 13, "#,##0"),
    ("ahrefs_local_share", "% trafic RO", 9, "0%"),
    ("ahrefs_top_country", "Țară top", 8, None),
    ("ahrefs_keywords", "Cuvinte cheie", 11, "#,##0"),
    ("ahrefs_keywords_top3", "KW top 3", 9, "#,##0"),
    ("ahrefs_refdomains", "Ref. domains", 10, "#,##0"),
    ("ahrefs_traffic_value_usd", "Valoare trafic ($)", 11, "#,##0"),
    ("native_score", "Scor Native Ads", 10, "0.0"),
    ("native_tier", "Tier Native", 7, None),
    ("bm_score", "Scor Brand Mentions", 10, "0.0"),
    ("bm_tier", "Tier BM", 7, None),
    ("flags_str", "Alerte calitate", 40, None),
    ("native_price", "Preț advertorial", 11, "#,##0.00"),
    ("cost_per_1k_visits_native", "Cost / 1.000 vizite (adv.)", 12, "#,##0.00"),
    ("price_brand_mention", "Preț Brand Mention", 11, "#,##0.00"),
    ("price_brand_mention_special", "Preț BM domenii speciale", 11, "#,##0.00"),
    ("cost_per_1k_visits_bm", "Cost / 1.000 vizite (BM)", 12, "#,##0.00"),
    ("price_link_insertion", "Preț Link Insertion", 11, "#,##0.00"),
    ("price_press_release", "Preț Comunicat", 11, "#,##0.00"),
    ("price_branding", "Preț Branding", 10, "#,##0.00"),
    ("price_betting", "Preț Betting", 10, "#,##0.00"),
    ("price_crypto", "Preț Crypto", 10, "#,##0.00"),
    ("price_ifn", "Preț IFN", 10, "#,##0.00"),
    ("price_political", "Preț Politic", 10, "#,##0.00"),
    ("price_homepage_extra", "Extra homepage", 10, "#,##0.00"),
    ("price_facebook_extra", "Extra Facebook", 10, "#,##0.00"),
    ("niche_restrictions", "Reguli / restricții publisher", 40, None),
    ("dofollow", "Dofollow", 8, None),
    ("dofollow_max_links", "Max linkuri dofollow", 9, None),
    ("unmarked", "Fără marcaj „advertorial”", 10, None),
    ("no_ai_content", "Nu acceptă conținut AI", 10, None),
    ("avg_publish_minutes", "Timp mediu publicare (min)", 11, "#,##0"),
    ("publyo_score", "Publyo score", 8, None),
    ("da", "DA (Moz)", 7, None),
    ("pa", "PA (Moz)", 7, None),
    ("spam_score", "Spam score", 7, None),
    ("declared_traffic", "Trafic declarat publisher", 13, "#,##0"),
    ("advertoria_categories_str", "Categorii Advertoria", 30, None),
    ("recommended", "Recomandat Advertoria", 9, None),
    ("advertoria_id", "ID Advertoria", 9, None),
    ("description", "Descriere", 60, None),
]

HEADER_FILL = PatternFill("solid", fgColor="1F3A5F")
TIER_FILL = {"A": "C6EFCE", "B": "E2F0D9", "C": "FFF2CC", "D": "F8CBAD"}


def _prep(r):
    r = dict(r)
    r["categories_str"] = " | ".join(r.get("categories") or [])
    r["advertoria_categories_str"] = ", ".join(r.get("advertoria_categories") or [])
    r["flags_str"] = "; ".join(r.get("flags") or [])
    return r


def _cell(v):
    if isinstance(v, bool):
        return "Da" if v else "Nu"
    return v


def _sheet(wb, title, rows, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    for c, (_, header, width, _) in enumerate(COLUMNS, 1):
        cell = ws.cell(row=1, column=c, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.row_dimensions[1].height = 42
    keys = [k for k, *_ in COLUMNS]
    tier_cols = {keys.index("native_tier") + 1, keys.index("bm_tier") + 1}
    for i, r in enumerate(rows, 2):
        for c, (key, _, _, fmt) in enumerate(COLUMNS, 1):
            cell = ws.cell(row=i, column=c, value=_cell(r.get(key)))
            if fmt:
                cell.number_format = fmt
            if c in tier_cols and r.get(key) in TIER_FILL:
                cell.fill = PatternFill("solid", fgColor=TIER_FILL[r[key]])
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{max(len(rows) + 1, 2)}"
    return ws


def _summary_sheet(wb, rows):
    ws = wb.create_sheet("Categorii")
    hdr = ["Categorie", "Nr. publicații", "Cu trafic real ≥1.000", "DR mediu", "Trafic RO total",
           "Preț mediu advertorial", "Top 5 (scor Native Ads)"]
    ws.append(hdr)
    for c in range(1, len(hdr) + 1):
        ws.cell(row=1, column=c).font = Font(bold=True, color="FFFFFF")
        ws.cell(row=1, column=c).fill = HEADER_FILL
    cats = {}
    for r in rows:
        for c in r.get("categories") or []:
            cats.setdefault(c, []).append(r)
    for cat, items in sorted(cats.items(), key=lambda kv: -len(kv[1])):
        drs = [x["ahrefs_dr"] for x in items if x.get("ahrefs_dr") is not None]
        prices = [x["native_price"] for x in items if x.get("native_price")]
        top = sorted([x for x in items if x.get("native_score") is not None],
                     key=lambda x: -x["native_score"])[:5]
        ws.append([cat, len(items), sum(1 for x in items if (x.get("ahrefs_traffic") or 0) >= 1000),
                   round(sum(drs) / len(drs), 1) if drs else None,
                   sum(x.get("ahrefs_traffic_local") or 0 for x in items),
                   round(sum(prices) / len(prices), 2) if prices else None,
                   ", ".join(x["domain"] for x in top)])
    for col, w in zip("ABCDEFG", (30, 12, 14, 9, 16, 14, 80)):
        ws.column_dimensions[col].width = w


def _legend_sheet(wb, meta):
    ws = wb.create_sheet("Metodologie")
    lines = [
        ("Generat", meta.get("generated_at")),
        ("Sursa catalog", meta.get("source")),
        ("Sursa metrici", "Ahrefs (batch-analysis, mode=subdomains): DR, trafic organic estimat/lună, "
                          "trafic pe țări, cuvinte cheie, referring domains, valoare trafic (USD)."),
        ("Scor Native Ads", "0-100, percentile în catalog: 35% reach (trafic RO, log), 15% % trafic RO, "
                            "15% DR, 20% eficiență cost (vizite/preț), 5% fără marcaj advertorial, "
                            "5% viteză publicare, 5% Publyo score."),
        ("Scor Brand Mentions", "0-100: 30% DR, 25% reach, 10% KW top 3, 10% % trafic RO, "
                                "15% eficiență cost BM, 10% referring domains. Relevant și pentru GEO "
                                "(menționări pe site-uri cu autoritate, citate de motoarele AI)."),
        ("Tier", "A: scor ≥75 și ≥5.000 vizite organice RO/lună; B: scor ≥55 și ≥1.000 vizite; C ≥35; "
                 "D <35. Alertele severe (trafic ~0, DR mare/trafic mic, spam) plafonează la C."),
        ("Trafic declarat", "Cifra publisherului (de obicei trafic total, nu doar organic). Alerta apare când "
                            "depășește de peste 10× traficul organic Ahrefs: verificați cu publisherul."),
        ("Cost / 1.000 vizite", "Preț ÷ (trafic organic RO lunar / 1000). Indicator de eficiență, nu CPM real "
                                "(un articol nu primește tot traficul site-ului)."),
        ("Categorii", "2-3 per publicație, din domeniu, titlu, descriere, categoriile Advertoria "
                      "(ponderate mai puțin când site-ul se auto-încadrează în multe) și oraș."),
        ("Monedă prețuri", "Moneda contului Advertoria (preț de vânzare, promo dacă există)."),
    ]
    for k, v in lines:
        ws.append([k, v])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        ws.cell(row=ws.max_row, column=2).alignment = Alignment(wrap_text=True)
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 110


def write_all(records, out_dir: Path, meta):
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [_prep(r) for r in records]
    rows.sort(key=lambda r: (-(r.get("native_score") or -1), -(r.get("ahrefs_traffic") or 0)))

    wb = Workbook()
    _sheet(wb, "Toate publicațiile", rows, first=True)
    native = [r for r in rows if r.get("native_tier") in ("A", "B")]
    _sheet(wb, "Top Native Ads", native)
    bm = sorted([r for r in rows if r.get("bm_tier") in ("A", "B")], key=lambda r: -r["bm_score"])
    _sheet(wb, "Top Brand Mentions", bm)
    _summary_sheet(wb, rows)
    _legend_sheet(wb, meta)
    xlsx = out_dir / "advertoria_publicatii.xlsx"
    wb.save(xlsx)

    csv_path = out_dir / "advertoria_publicatii.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([h for _, h, *_ in COLUMNS])
        for r in rows:
            w.writerow([_cell(r.get(k)) for k, *_ in COLUMNS])

    json_path = out_dir / "advertoria_publicatii.json"
    json_path.write_text(json.dumps({"meta": meta, "publications": records}, ensure_ascii=False, indent=1), encoding="utf-8")
    return xlsx, csv_path, json_path
