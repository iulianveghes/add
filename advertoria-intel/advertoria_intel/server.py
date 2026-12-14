"""Local web app: http://127.0.0.1:8765

Control panel (settings, run jobs, live log) + the generated dashboard and downloads.
Standard library only; listens on localhost only."""
import json
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

from . import cli
from .advertoria import normalize_domain
from .ahrefs import AhrefsCache
from .config import get_settings

ROOT = cli.ROOT
ENV_PATH = ROOT / ".env"
ENV_KEYS = ["ADVERTORIA_TOKEN", "ADVERTORIA_BASE_URL", "AHREFS_API_KEY", "TARGET_COUNTRY"]
DOWNLOADS = {
    "xlsx": "advertoria_publicatii.xlsx",
    "csv": "advertoria_publicatii.csv",
    "json": "advertoria_publicatii.json",
}


class Jobs:
    def __init__(self):
        self.lock = threading.Lock()
        self.running = None
        self.log = []
        self.last_error = None

    def append(self, msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        try:
            print(line, flush=True)
        except UnicodeEncodeError:  # legacy Windows consoles
            print(line.encode("ascii", "replace").decode(), flush=True)
        with self.lock:
            self.log.append(line)
            del self.log[:-400]

    def start(self, name, fn):
        with self.lock:
            if self.running:
                return False
            self.running = name
            self.last_error = None
        threading.Thread(target=self._run, args=(name, fn), daemon=True).start()
        return True

    def _run(self, name, fn):
        self.append(f"▶ Pornit: {name}")
        try:
            fn()
            self.append(f"✔ Gata: {name}")
        except SystemExit as e:
            self.last_error = str(e)
            self.append(f"✖ {e}")
        except Exception as e:  # surface any failure in the UI
            self.last_error = str(e)
            self.append(f"✖ Eroare: {e}")
            for line in traceback.format_exc().splitlines()[-6:]:
                self.append("   " + line)
        finally:
            with self.lock:
                self.running = None


JOBS = Jobs()
cli.log = lambda msg: JOBS.append(msg)  # route CLI logging into the UI


def read_env():
    values = {k: "" for k in ENV_KEYS}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, _, v = line.partition("=")
                if k.strip() in values:
                    values[k.strip()] = v.strip()
    values["ADVERTORIA_BASE_URL"] = values["ADVERTORIA_BASE_URL"] or "https://app.advertoria.ro"
    values["TARGET_COUNTRY"] = values["TARGET_COUNTRY"] or "RO"
    return values


def write_env(updates):
    values = read_env()
    for k, v in updates.items():
        if k in ENV_KEYS and v is not None:
            values[k] = str(v).strip().replace("\n", "")
    ENV_PATH.write_text("".join(f"{k}={values[k]}\n" for k in ENV_KEYS), encoding="utf-8")
    try:
        ENV_PATH.chmod(0o600)
    except OSError:
        pass
    import os
    for k in ENV_KEYS:  # get_settings() does not override existing env vars
        os.environ.pop(k, None)


def mask(v):
    return (v[:4] + "…" + v[-4:]) if len(v) > 10 else ("setat" if v else "")


def status():
    s = get_settings(ROOT)
    raw = s.data_dir / "advertoria_raw.json"
    out = s.output_dir / "dashboard.html"
    publications = domains = cached = 0
    if raw.exists():
        rows = json.loads(raw.read_text(encoding="utf-8"))
        publications = len(rows)
        doms = {normalize_domain(r["url"]) for r in rows}
        domains = len(doms)
        cache = AhrefsCache(s.data_dir / "ahrefs_cache.json")
        cached = sum(1 for d in doms if cache.fresh(d))
    env = read_env()
    with JOBS.lock:
        log, running, err = list(JOBS.log[-200:]), JOBS.running, JOBS.last_error
    return {
        "running": running,
        "last_error": err,
        "log": log,
        "publications": publications,
        "catalog_updated": time.strftime("%Y-%m-%d %H:%M", time.localtime(raw.stat().st_mtime)) if raw.exists() else None,
        "domains": domains,
        "ahrefs_fresh": cached,
        "ahrefs_todo": domains - cached,
        "ahrefs_units_estimate": (domains - cached) * 50,
        "report_updated": time.strftime("%Y-%m-%d %H:%M", time.localtime(out.stat().st_mtime)) if out.exists() else None,
        "settings": {
            "ADVERTORIA_TOKEN": mask(env["ADVERTORIA_TOKEN"]),
            "AHREFS_API_KEY": mask(env["AHREFS_API_KEY"]),
            "ADVERTORIA_BASE_URL": env["ADVERTORIA_BASE_URL"],
            "TARGET_COUNTRY": env["TARGET_COUNTRY"],
        },
    }


def job_fetch(sandbox=False):
    args = SimpleNamespace(sandbox=sandbox, no_prices=False, refresh_prices=False, workers=8)
    return lambda: cli.cmd_fetch(get_settings(ROOT), args)


def job_ahrefs():
    return lambda: cli.cmd_ahrefs(get_settings(ROOT), SimpleNamespace(import_files=None))


def job_import(pattern):
    return lambda: cli.cmd_ahrefs(get_settings(ROOT), SimpleNamespace(import_files=[pattern]))


def job_build():
    return lambda: cli.cmd_build(get_settings(ROOT), None)


def job_all():
    def run():
        job_fetch()()
        s = get_settings(ROOT)
        if s.ahrefs_api_key:
            job_ahrefs()()
        else:
            JOBS.append("Fără AHREFS_API_KEY: sar peste Ahrefs, folosesc datele din cache.")
        job_build()()
    return run


PAGE = r"""<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Advertoria Intel – local</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2330;--mute:#667085;--line:#e4e7ec;--acc:#1f3a5f;--ok:#1a7f37;--bad:#c0392b}
@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--card:#171a21;--ink:#e6e8ee;--mute:#98a2b3;--line:#2a2f3a;--acc:#8fb3e8}}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
main{max-width:1100px;margin:0 auto;padding:24px}h1{font-size:20px;margin:0 0 4px}p.sub{color:var(--mute);margin:0 0 18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}
.card h2{font-size:14px;margin:0 0 8px}.big{font-size:24px;font-weight:600;font-variant-numeric:tabular-nums}
.mute{color:var(--mute);font-size:12px}
button,.btn{font:inherit;padding:8px 12px;border-radius:8px;border:0;background:var(--acc);color:#fff;cursor:pointer;text-decoration:none;display:inline-block;margin:4px 4px 0 0}
button.sec,.btn.sec{background:transparent;color:var(--ink);border:1px solid var(--line)}
button:disabled{opacity:.5;cursor:not-allowed}
label{display:block;font-size:12px;color:var(--mute);margin-top:8px}
input{width:100%;font:inherit;padding:7px 9px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}
pre{background:#0d1117;color:#d1e4ff;border-radius:10px;padding:12px;height:260px;overflow:auto;font-size:12px;margin:0;white-space:pre-wrap}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;border:1px solid var(--line)}
.run{color:var(--acc)}.err{color:var(--bad)}
</style></head><body><main>
<h1>Advertoria Intel</h1><p class="sub">Publicații Advertoria + trafic organic real Ahrefs · rulează local pe acest calculator</p>
<div class="grid">
 <div class="card"><h2>Catalog Advertoria</h2><div class="big" id="pubs">–</div><div class="mute" id="catupd"></div>
  <button data-job="fetch">Actualizează catalog + prețuri</button></div>
 <div class="card"><h2>Ahrefs</h2><div class="big"><span id="fresh">–</span><span class="mute"> / <span id="doms">–</span> domenii la zi</span></div>
  <div class="mute" id="cost"></div>
  <button data-job="ahrefs" id="ahrefsBtn">Interoghează Ahrefs (API)</button></div>
 <div class="card"><h2>Raport</h2><div class="big" id="rep">–</div><div class="mute">ultima generare</div>
  <button data-job="build">Regenerează raport</button>
  <a class="btn sec" href="/dashboard" target="_blank">Deschide dashboard</a>
  <a class="btn sec" href="/download/xlsx">XLSX</a><a class="btn sec" href="/download/csv">CSV</a></div>
</div>
<div class="grid" style="margin-top:14px">
 <div class="card"><h2>Setări (.env local)</h2>
  <label>Token Advertoria <span id="tokState"></span><input id="ADVERTORIA_TOKEN" type="password" placeholder="lasă gol ca să nu schimbi"></label>
  <label>Cheie API Ahrefs <span id="ahState"></span><input id="AHREFS_API_KEY" type="password" placeholder="opțional – Ahrefs › Account settings › API keys"></label>
  <label>Endpoint<input id="ADVERTORIA_BASE_URL"></label>
  <label>Țara țintă (trafic local)<input id="TARGET_COUNTRY" maxlength="2"></label>
  <button id="save">Salvează</button></div>
 <div class="card" style="grid-column:span 2"><h2>Jurnal <span class="pill" id="state">inactiv</span></h2><pre id="log"></pre>
  <button data-job="all" class="sec">Rulează tot (catalog → Ahrefs → raport)</button></div>
</div></main>
<script>
const $=id=>document.getElementById(id), nf=n=>Number(n).toLocaleString("ro-RO");
async function post(url,body){const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body||{})});return r.json();}
let first=true;
async function refresh(){
 const s=await (await fetch("/api/status")).json();
 $("pubs").textContent=s.publications?nf(s.publications)+" publicații":"fără date";
 $("catupd").textContent=s.catalog_updated?"actualizat "+s.catalog_updated:"rulează „Actualizează catalog”";
 $("fresh").textContent=nf(s.ahrefs_fresh);$("doms").textContent=nf(s.domains);
 $("cost").textContent=s.ahrefs_todo?`${nf(s.ahrefs_todo)} de interogat · ~${nf(s.ahrefs_units_estimate)} unități Ahrefs`:"toate domeniile au date Ahrefs (<30 zile)";
 $("rep").textContent=s.report_updated||"–";
 $("tokState").textContent=s.settings.ADVERTORIA_TOKEN?"("+s.settings.ADVERTORIA_TOKEN+")":"(nesetat)";
 $("ahState").textContent=s.settings.AHREFS_API_KEY?"("+s.settings.AHREFS_API_KEY+")":"(nesetată)";
 if(first){$("ADVERTORIA_BASE_URL").value=s.settings.ADVERTORIA_BASE_URL;$("TARGET_COUNTRY").value=s.settings.TARGET_COUNTRY;first=false;}
 $("state").textContent=s.running?"rulează: "+s.running:(s.last_error?"eroare":"inactiv");
 $("state").className="pill "+(s.running?"run":(s.last_error?"err":""));
 document.querySelectorAll("[data-job]").forEach(b=>b.disabled=!!s.running);
 const pre=$("log"),atEnd=pre.scrollTop+pre.clientHeight>=pre.scrollHeight-20;
 pre.textContent=s.log.join("\n");if(atEnd)pre.scrollTop=pre.scrollHeight;
 window._s=s;
}
document.querySelectorAll("[data-job]").forEach(b=>b.onclick=async()=>{
 const job=b.dataset.job,s=window._s||{};
 if(job==="ahrefs"&&s.ahrefs_todo&&!confirm(`Se vor interoga ${s.ahrefs_todo} domenii (~${s.ahrefs_units_estimate} unități Ahrefs). Continui?`))return;
 const r=await post("/api/run",{job});if(!r.ok)alert(r.error);refresh();});
$("save").onclick=async()=>{const body={};["ADVERTORIA_TOKEN","AHREFS_API_KEY","ADVERTORIA_BASE_URL","TARGET_COUNTRY"].forEach(k=>{const v=$(k).value.trim();if(v)body[k]=v;});
 await post("/api/settings",body);$("ADVERTORIA_TOKEN").value="";$("AHREFS_API_KEY").value="";refresh();};
refresh();setInterval(refresh,2000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _local_origin(self):
        """Reject cross-site requests (another website can't trigger jobs or change settings)."""
        origin = self.headers.get("Origin") or self.headers.get("Referer") or ""
        host = urlparse(origin).hostname if origin else None
        return host in (None, "127.0.0.1", "localhost")

    def do_GET(self):
        path = urlparse(self.path).path
        out = get_settings(ROOT).output_dir
        if path == "/":
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif path == "/api/status":
            self._json(status())
        elif path == "/dashboard":
            f = out / "dashboard.html"
            if f.exists():
                self._send(200, f.read_bytes(), "text/html; charset=utf-8")
            else:
                self._send(404, "Raportul nu a fost generat inca. Apasa „Regenereaza raport”.", "text/plain; charset=utf-8")
        elif path.startswith("/download/") and path.split("/")[-1] in DOWNLOADS:
            f = out / DOWNLOADS[path.split("/")[-1]]
            if f.exists():
                self._send(200, f.read_bytes(), "application/octet-stream",
                           {"Content-Disposition": f'attachment; filename="{f.name}"'})
            else:
                self._send(404, "Fisierul nu exista inca.", "text/plain; charset=utf-8")
        else:
            self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if not self._local_origin():
            return self._json({"ok": False, "error": "origin refuzat"}, 403)
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._json({"ok": False, "error": "JSON invalid"}, 400)
        path = urlparse(self.path).path
        if path == "/api/settings":
            write_env(body)
            JOBS.append("Setări salvate în .env")
            return self._json({"ok": True})
        if path == "/api/run":
            jobs = {"fetch": ("Catalog + prețuri Advertoria", job_fetch()),
                    "ahrefs": ("Ahrefs API", job_ahrefs()),
                    "build": ("Generare raport", job_build()),
                    "all": ("Rulare completă", job_all())}
            name = body.get("job")
            if name not in jobs:
                return self._json({"ok": False, "error": "job necunoscut"}, 400)
            started = JOBS.start(*jobs[name])
            return self._json({"ok": started, "error": None if started else "Alt job rulează deja."})
        self._json({"ok": False, "error": "not found"}, 404)


def serve(port=8765, open_browser=True):
    httpd = None
    for candidate in range(port, port + 20):  # port busy -> try the next ones
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            port = candidate
            break
        except OSError:
            continue
    if httpd is None:
        raise SystemExit(f"Nu am gasit niciun port liber intre {port} si {port + 19}.")
    url = f"http://127.0.0.1:{port}/"
    banner = "=" * 64
    print(f"\n{banner}\n  Advertoria Intel ruleaza la:  {url}\n"
          f"  Lasa aceasta fereastra DESCHISA cat folosesti aplicatia.\n"
          f"  Oprire: Ctrl+C sau inchide fereastra.\n{banner}\n", flush=True)
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nOprit.")
