"""Self-contained HTML dashboard (no external requests): filter, sort, export the shortlist."""
import json
from pathlib import Path

FIELDS = ["domain", "url", "categories", "region", "ahrefs_dr", "ahrefs_traffic", "ahrefs_traffic_local",
          "ahrefs_local_share", "ahrefs_keywords", "ahrefs_refdomains", "native_score", "native_tier",
          "bm_score", "bm_tier", "flags", "native_price", "cost_per_1k_visits_native", "price_brand_mention",
          "cost_per_1k_visits_bm", "price_link_insertion", "price_press_release", "unmarked", "dofollow",
          "avg_publish_minutes", "offers_native_article", "offers_brand_mention", "offers_link_insertion",
          "declared_traffic"]

TEMPLATE = r"""<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Advertoria – publicații verificate Ahrefs</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2330;--mute:#667085;--line:#e4e7ec;--acc:#1f3a5f;
--a:#1a7f37;--b:#4d8b31;--c:#b7791f;--d:#c0392b}
@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--card:#171a21;--ink:#e6e8ee;--mute:#98a2b3;--line:#2a2f3a;--acc:#8fb3e8}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:20px 24px 8px}h1{font-size:20px;margin:0 0 4px}header p{margin:0;color:var(--mute)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;padding:12px 24px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.kpi b{display:block;font-size:22px;font-variant-numeric:tabular-nums}.kpi span{color:var(--mute);font-size:12px}
.filters{display:flex;flex-wrap:wrap;gap:10px;padding:8px 24px 12px;align-items:end}
.filters label{display:flex;flex-direction:column;font-size:12px;color:var(--mute);gap:3px}
input,select,button{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:7px;background:var(--card);color:var(--ink)}
button{cursor:pointer;background:var(--acc);color:#fff;border:0}
.wrap{padding:0 24px 24px;overflow:auto}
table{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--line);border-radius:10px;font-variant-numeric:tabular-nums}
th,td{padding:7px 9px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{position:sticky;top:0;background:var(--card);cursor:pointer;font-size:12px;color:var(--mute);user-select:none}
td.n{text-align:right}a{color:var(--acc);text-decoration:none}
.t{display:inline-block;min-width:22px;text-align:center;border-radius:5px;color:#fff;font-weight:600;font-size:12px}
.tA{background:var(--a)}.tB{background:var(--b)}.tC{background:var(--c)}.tD{background:var(--d)}
.cat{display:inline-block;font-size:11px;border:1px solid var(--line);border-radius:999px;padding:1px 7px;margin-right:3px}
.flag{color:var(--d);font-size:12px;white-space:normal;min-width:180px}
.foot{color:var(--mute);font-size:12px;padding:0 24px 24px}
</style></head><body>
<header><h1>Advertoria – publicații pentru Native Ads &amp; Brand Mentions</h1>
<p>Catalog Advertoria + metrici reale Ahrefs (trafic organic, DR) · generat __GEN__</p></header>
<section class="kpis" id="kpis"></section>
<section class="filters">
<label>Caută<input id="q" placeholder="domeniu…"></label>
<label>Categorie<select id="cat"><option value="">Toate</option></select></label>
<label>Serviciu<select id="svc"><option value="native">Advertorial (Native Ads)</option><option value="bm">Brand Mention</option><option value="li">Link Insertion</option><option value="">Oricare</option></select></label>
<label>Tier minim<select id="tier"><option value="">Oricare</option><option>A</option><option>B</option><option>C</option></select></label>
<label>DR minim<input id="dr" type="number" min="0" max="100" value="0" style="width:80px"></label>
<label>Trafic RO minim<input id="tr" type="number" min="0" value="1000" style="width:110px"></label>
<label>Preț maxim<input id="pmax" type="number" min="0" placeholder="∞" style="width:90px"></label>
<label><span>Ascunde alerte</span><select id="nf"><option value="1">Da</option><option value="0">Nu</option></select></label>
<button id="csv">Export CSV selecție</button>
</section>
<div class="wrap"><table><thead><tr id="hd"></tr></thead><tbody id="tb"></tbody></table></div>
<p class="foot" id="foot"></p>
<script>
const DATA=__DATA__;
const fmt=n=>n==null?"–":Number(n).toLocaleString("ro-RO",{maximumFractionDigits:0});
const fmt2=n=>n==null?"–":Number(n).toLocaleString("ro-RO",{maximumFractionDigits:2});
const pct=n=>n==null?"–":Math.round(n*100)+"%";
const tierRank={A:4,B:3,C:2,D:1};
const COLS=[
 ["domain","Publicație",r=>`<a href="${r.url}" target="_blank" rel="noopener">${r.domain}</a>`],
 ["categories","Categorii",r=>(r.categories||[]).map(c=>`<span class="cat">${c}</span>`).join("")],
 ["ahrefs_dr","DR",r=>fmt(r.ahrefs_dr),1],
 ["ahrefs_traffic_local","Trafic RO/lună",r=>fmt(r.ahrefs_traffic_local),1],
 ["ahrefs_traffic","Trafic total",r=>fmt(r.ahrefs_traffic),1],
 ["ahrefs_local_share","% RO",r=>pct(r.ahrefs_local_share),1],
 ["ahrefs_refdomains","Ref. dom.",r=>fmt(r.ahrefs_refdomains),1],
 ["native_score","Scor NA",r=>r.native_tier?`<span class="t t${r.native_tier}">${r.native_tier}</span> ${fmt2(r.native_score)}`:"–",1],
 ["bm_score","Scor BM",r=>r.bm_tier?`<span class="t t${r.bm_tier}">${r.bm_tier}</span> ${fmt2(r.bm_score)}`:"–",1],
 ["native_price","Preț adv.",r=>fmt2(r.native_price),1],
 ["cost_per_1k_visits_native","Cost/1k viz.",r=>fmt2(r.cost_per_1k_visits_native),1],
 ["price_brand_mention","Preț BM",r=>fmt2(r.price_brand_mention),1],
 ["price_link_insertion","Preț LI",r=>fmt2(r.price_link_insertion),1],
 ["unmarked","Fără marcaj",r=>r.unmarked?"Da":"Nu"],
 ["avg_publish_minutes","Publicare (h)",r=>r.avg_publish_minutes==null?"–":fmt(r.avg_publish_minutes/60),1],
 ["flags","Alerte",r=>`<span class="flag">${(r.flags||[]).join("; ")}</span>`],
];
let sortKey="native_score",sortDir=-1;
const $=id=>document.getElementById(id);
const cats=[...new Set(DATA.flatMap(r=>r.categories||[]))].sort((a,b)=>a.localeCompare(b,"ro"));
cats.forEach(c=>$("cat").insertAdjacentHTML("beforeend",`<option>${c}</option>`));
$("hd").innerHTML=COLS.map(c=>`<th data-k="${c[0]}">${c[1]}</th>`).join("");
document.querySelectorAll("th").forEach(th=>th.onclick=()=>{const k=th.dataset.k;sortDir=k===sortKey?-sortDir:-1;sortKey=k;render()});
["q","cat","svc","tier","dr","tr","pmax","nf"].forEach(id=>$(id).addEventListener("input",render));
function filtered(){
 const q=$("q").value.trim().toLowerCase(),cat=$("cat").value,svc=$("svc").value,tier=$("tier").value,
 dr=+$("dr").value||0,tr=+$("tr").value||0,pmax=$("pmax").value===""?Infinity:+$("pmax").value,nf=$("nf").value==="1";
 return DATA.filter(r=>{
  if(q&&!r.domain.includes(q))return false;
  if(cat&&!(r.categories||[]).includes(cat))return false;
  if(svc==="native"&&!r.offers_native_article)return false;
  if(svc==="bm"&&!r.offers_brand_mention)return false;
  if(svc==="li"&&!r.offers_link_insertion)return false;
  const t=svc==="bm"?r.bm_tier:r.native_tier;
  if(tier&&!(t&&tierRank[t]>=tierRank[tier]))return false;
  if((r.ahrefs_dr||0)<dr)return false;
  if((r.ahrefs_traffic_local??r.ahrefs_traffic??0)<tr)return false;
  const price=svc==="bm"?r.price_brand_mention:svc==="li"?r.price_link_insertion:r.native_price;
  if(pmax!==Infinity&&!(price&&price<=pmax))return false;
  if(nf&&(r.flags||[]).length)return false;
  return true;});
}
function render(){
 const rows=filtered().sort((a,b)=>{let x=a[sortKey],y=b[sortKey];if(Array.isArray(x))x=x.join();if(Array.isArray(y))y=y.join();
  if(x==null)return 1;if(y==null)return -1;return (x>y?1:x<y?-1:0)*sortDir;});
 $("tb").innerHTML=rows.slice(0,1500).map(r=>"<tr>"+COLS.map(c=>`<td class="${c[3]?"n":""}">${c[2](r)}</td>`).join("")+"</tr>").join("");
 const sum=rows.reduce((s,r)=>s+(r.ahrefs_traffic_local||0),0);
 const prices=rows.map(r=>r.native_price).filter(Boolean);
 $("kpis").innerHTML=[
  [fmt(DATA.length),"publicații în catalog"],[fmt(rows.length),"în selecție"],
  [fmt(sum),"trafic organic RO cumulat/lună"],
  [prices.length?fmt2(prices.reduce((a,b)=>a+b,0)/prices.length):"–","preț mediu advertorial"],
  [fmt(DATA.filter(r=>(r.flags||[]).some(f=>f.includes("~0")||f.includes("PBN"))).length),"publicații cu trafic real ~0 / link-farm"]
 ].map(k=>`<div class="kpi"><b>${k[0]}</b><span>${k[1]}</span></div>`).join("");
 $("foot").textContent=rows.length>1500?`Afișate primele 1.500 din ${rows.length}. Rafinează filtrele sau exportă CSV.`:"";
 window._rows=rows;
}
$("csv").onclick=()=>{const keys=["domain","url","categories","ahrefs_dr","ahrefs_traffic_local","ahrefs_traffic","native_score","native_tier","bm_score","bm_tier","native_price","price_brand_mention","price_link_insertion","cost_per_1k_visits_native","flags"];
 const esc=v=>`"${String(Array.isArray(v)?v.join(" | "):v??"").replace(/"/g,'""')}"`;
 const csv="﻿"+keys.join(",")+"\n"+window._rows.map(r=>keys.map(k=>esc(r[k])).join(",")).join("\n");
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));a.download="shortlist_advertoria.csv";a.click();};
render();
</script></body></html>"""


def write_dashboard(records, path: Path, meta):
    data = [{k: r.get(k) for k in FIELDS} for r in records]
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", payload).replace("__GEN__", meta.get("generated_at", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path
