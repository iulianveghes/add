# Advertoria Intel

Extracts **all publications** from Advertoria.ro (Publyo API v1). It checks each one in **Ahrefs** for real organic traffic, DR, traffic by country, keywords and referring domains. It then gives each publication **2-3 relevant categories** and **scores** it for:

- **Native Ads** (advertorials / sponsored articles) – reach, the share of traffic from Romania, DR, cost per 1,000 visits, no "advertorial" label, publishing speed;
- **Brand Mentions** – authority (DR), reach, top-3 keywords, referring domains, BM cost. This is also relevant for GEO: mentions on authoritative sites are what AI answer engines tend to cite.

Every publication also gets **quality alerts**: organic traffic ~0, high DR with low traffic (possible PBN / link farm), traffic mostly from outside Romania, declared traffic ≫ real traffic, high spam score.

## Running locally (web app on your computer)

Requires **Python 3.9+** ([python.org/downloads](https://www.python.org/downloads/); on Windows, tick "Add python.exe to PATH" during install).

1. Download the code: `git clone https://github.com/iulianveghes/add.git` and switch to the `claude/friendly-bell-9jl1iz` branch, or download the branch as a ZIP from GitHub.
2. *(optional, to skip the first ~20-minute fetch)* unzip `advertoria-data.zip` into `advertoria-intel/data/`.
3. Start it:
   - **Windows**: double-click `start.bat`
   - **macOS**: double-click `start.command` (or `./start.sh` in Terminal)
   - **Linux**: `./start.sh`

   The first run creates a virtual environment (`.venv`) and installs the dependencies. The browser then opens **http://127.0.0.1:8765** (or the next free port, shown in the window).
   **The black window must stay open** while you use the app: 127.0.0.1 is your own computer, and closing the window stops the app.
4. In the **Settings** panel, enter the Advertoria token (and optionally the Ahrefs API key) and press **Save**. They are saved to `.env`, only on your computer.
5. Buttons: **Refresh catalog + prices** → **Query Ahrefs** (asks for confirmation with an estimate of the units) → **Regenerate report** → **Open dashboard** / XLSX / CSV.

The app listens only on `127.0.0.1` (not reachable from the network) and refuses requests that come from other sites. Caches: prices 7 days, Ahrefs 30 days, so later runs query only what has changed.

### "127.0.0.1 refused to connect"
- The app isn't running: start `start.bat` / `start.command` again and leave the window open.
- Check the address shown in the window (if port 8765 is busy, the app picks 8766, 8767…).
- If the window shows `[ERROR]`, it says exactly what is missing (Python not installed / not in PATH, `pip install` with no internet).
- macOS: if double-clicking `start.command` is blocked, right-click → Open, or run `./start.sh` in Terminal.

## Installation (command line)

```bash
cd advertoria-intel
python3 -m pip install -r requirements.txt   # just openpyxl
cp .env.example .env                          # fill in ADVERTORIA_TOKEN (and optionally AHREFS_API_KEY)
```

`.env` is in `.gitignore`. Never commit the token.

## Usage

```bash
python3 -m advertoria_intel all          # fetch + ahrefs (API) + build
```

Or step by step:

```bash
python3 -m advertoria_intel fetch                 # catalog + prices per service type (resumable cache)
python3 -m advertoria_intel fetch --sandbox       # against sandbox.advertoria.ro
python3 -m advertoria_intel ahrefs                # Ahrefs API v3 (needs AHREFS_API_KEY), 30-day cache
python3 -m advertoria_intel ahrefs --import 'data/ahrefs_raw/*.json'   # import from Ahrefs MCP / export
python3 -m advertoria_intel build                 # categories + scores + exports
```

### Ahrefs: API or MCP

- **API v3** (`AHREFS_API_KEY`): `batch-analysis`, 100 domains per call, about 41 units per domain. The results are cached in `data/ahrefs_cache.json` for 30 days, so reruns only query new domains.
- **MCP** (Claude + the Ahrefs connector): run the `batch-analysis` tool with the same parameters, `mode=subdomains`, `top_countries=2`, and save the result. The `--import` command accepts the raw response (`{"targets":[...]}`), a list of rows, or compact rows `[url, domain_rating, org_traffic, org_keywords, org_keywords_1_3, refdomains, org_cost, org_traffic_top_by_country]`.

## Output (`output/`)

| File | Contents |
|---|---|
| `advertoria_publicatii.xlsx` | Sheets: All publications, Top Native Ads (tier A/B), Top Brand Mentions (tier A/B), Categories (summary), Methodology |
| `advertoria_publicatii.csv` | Same columns, UTF-8 with BOM (opens correctly in Excel) |
| `advertoria_publicatii.json` | Full records, for integrations |
| `dashboard.html` | Interactive dashboard, no external dependencies: filter by category, service, tier, DR, RO traffic, price; sorting; export the shortlist as CSV |

## Main columns

- **DR, organic traffic/month, RO traffic, % RO** – Ahrefs estimates (organic Google traffic, not total traffic).
- **Cost per 1,000 visits** = price ÷ (monthly RO organic traffic / 1000). It compares efficiency between sites. It is not a real CPM.
- **Prices per type**: SEO article, Branding, Brand Mention (+ special domains), Link Insertion, Press release, Betting, Crypto, IFN, Political, extra homepage / Facebook. Prices are in the Advertoria account's currency (the promo price when there is one).
- **No "advertorial" label**, **dofollow / max links**, **doesn't accept AI content**, **average publishing time**, **Publyo score**, **DA/PA/Spam (Moz)**, **publisher-declared traffic**.

## Architecture

```
advertoria_intel/
  advertoria.py   API client (paginated listing, prices/{id}, price-extra/{id}, retry/backoff, concurrency)
  ahrefs.py       Ahrefs API v3 client + cache + MCP import
  categorize.py   2-3 category taxonomy (domain, title, description, Advertoria categories, city)
  scoring.py      Native Ads / Brand Mentions scores, tiers, quality alerts
  export.py       XLSX / CSV / JSON
  dashboard.py    HTML dashboard
  cli.py          commands fetch / ahrefs / build / all
```

Advertoria endpoints used: `GET /api/v1/product/total-products`, `/product/products/{page}`, `/product/prices/{id}`, `/product/price-extra/{id}`, `/product/credit`, with `Authorization: Bearer <token>`.
