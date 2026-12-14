"""Assigns 2-3 relevant categories per publication.

Signals (weighted): domain name, title, description (Romanian, diacritics-insensitive),
Advertoria's own categories (down-weighted when a site self-tags too many) and city.
Ahrefs top keywords could refine this further but are not needed for a solid 2-3 tag fit.
"""
import re
import unicodedata

# label -> keyword stems. "word" = exact word, "stem*" = prefix match.
TAXONOMY = {
    "Știri & Actualitate": ["stiri*", "news", "actualitat*", "breaking", "jurnal*", "cotidian*", "ziar*",
                            "gazet*", "observator*", "monitorul", "curier*", "reporter*",
                            "eveniment*", "editie", "presa", "agerpres", "tribun*", "realitat*"],
    "Știri locale & regionale": ["local*", "regional*", "judet*", "oras*", "municipi*", "comunitat*",
                                 "zonal*"],
    "Politică & Administrație": ["politic*", "guvern*", "parlament*", "alegeri", "electoral*", "partid*",
                                 "administrati*", "primari*", "senat*", "deputat*", "ministr*"],
    "Business & Economie": ["business", "economi*", "afaceri", "companii", "corporat*", "antreprenor*",
                            "startup*", "industri*", "comert*", "retail", "piata", "pietei", "manager*",
                            "forbes", "capital", "profit*", "wall"],
    "Finanțe & Banking": ["financ*", "finant*", "banc*", "credit*", "imprumut*", "asigurar*", "bani",
                          "ifn", "fiscal*", "taxe", "investit*", "bursa", "bursier*", "pensi*", "leasing"],
    "Crypto & Fintech": ["crypto*", "cripto*", "bitcoin*", "blockchain", "fintech", "nft", "web3"],
    "Tehnologie & IT": ["tech*", "tehnolog*", "gadget*", "software", "smartphone*", "telefon*", "digitalizar*",
                        "internet", "inteligenta artificiala", "geek*", "computer*", "laptop*", "inovati*",
                        "electronic*", "hardware"],
    "Gaming & eSports": ["gaming", "gamer*", "jocuri", "esport*", "playstation", "xbox", "nintendo"],
    "Auto & Moto": ["auto*", "masin*", "moto*", "vehicul*", "soferi*", "drive*", "car", "cars", "electric*",
                    "trafic rutier"],
    "Sport": ["sport*", "fotbal*", "tenis*", "liga", "handbal*", "baschet*", "gsp", "golazo", "fitness",
              "atletism", "campionat*", "meci*"],
    "Pariuri & Casino": ["pariur*", "betting", "bet", "casino*", "cazino*", "ponturi", "pacanele", "poker"],
    "Sănătate & Medicină": ["sanat*", "medic*", "health", "stomatolog*", "dentar*", "dentist*", "farmaci*", "boli", "boala", "tratament*", "spital*",
                            "farmac*", "nutriti*", "dieta*", "wellness", "doctor*", "clinic*", "simptom*",
                            "terapi*"],
    "Beauty & Îngrijire": ["beauty", "frumusete", "cosmetic*", "machiaj*", "ingrijire", "skincare", "par",
                           "coafur*", "unghii", "parfum*", "makeup"],
    "Fashion & Stil": ["fashion", "moda", "stil", "vestimentat*", "haine", "tinut*", "trend*", "elle",
                       "accesori*", "bijuteri*"],
    "Lifestyle & Femei": ["lifestyle", "femei*", "femin*", "woman", "women", "relati*", "cuplu*", "viva",
                          "unica", "eva", "avantaje", "psiholog*", "dezvoltare personala"],
    "Parenting & Familie": ["parenting", "parinti*", "copii", "copil*", "mama", "mame", "mamici*", "bebe*",
                            "familie*", "sarcin*", "gravid*", "educatia copiilor"],
    "Casă, Grădină & Amenajări": ["casa", "case", "gradin*", "amenaj*", "design interior", "decor*",
                                  "mobil*", "renovar*", "bricolaj", "diy", "home", "interior*", "acasa",
                                  "povesteacasei"],
    "Imobiliare & Construcții": ["imobiliar*", "apartament*", "rezidential*", "constructi*", "dezvoltator*",
                                 "proprietat*", "chirie", "locuint*", "real estate", "arhitect*"],
    "Culinar & Rețete": ["culinar*", "retet*", "gatit*", "mancare", "food", "bucatari*", "gastronom*",
                         "restaurant*", "deserturi", "vin", "vinuri", "chef"],
    "Turism & Călătorii": ["turism*", "turist*", "calatori*", "vacant*", "travel", "destinati*", "hotel*",
                           "pensiun*", "excursi*", "zbor*", "litoral", "munte"],
    "Divertisment & Showbiz": ["showbiz", "vedet*", "monden*", "celebrit*", "entertainment", "divertisment",
                               "tv", "film*", "cinema*", "seriale", "muzic*", "concert*", "cancan*", "staruri", "starurile",
                               "happy", "cinemagia"],
    "Cultură & Artă": ["cultur*", "arta", "arte", "artist*", "carte", "carti", "literatur*", "teatru*",
                       "istori*", "muzeu*", "expozit*", "poezi*"],
    "Educație & Carieră": ["educati*", "scoal*", "elev*", "student*", "universit*", "bacalaureat",
                           "cariera", "job*", "angajar*", "recrutar*", "hr", "training*", "curs*", "invatamant"],
    "Agricultură & Agribusiness": ["agricultur*", "agricol*", "ferm*", "agro*", "zootehn*", "recolt*",
                                   "cultura mare", "tractor*"],
    "Marketing, PR & Media": ["marketing", "publicitat*", "advertising", "pr", "comunicare", "comunicat*",
                              "media", "seo", "branding", "agenti*", "brand*"],
    "Juridic & Legislație": ["juridic*", "avocat*", "lege", "legi", "legislati*", "drept", "notar*",
                             "instant*", "justiti*", "lex*"],
    "Animale de companie": ["animal*", "caini", "catei", "pisic*", "pet", "pets", "veterinar*"],
    "Energie & Mediu": ["energi*", "mediu", "sustenabil*", "verde", "green", "solar*", "fotovoltai*",
                        "ecolog*", "climat*", "reciclar*"],
    "Horoscop & Spiritualitate": ["horoscop*", "zodi*", "astrolog*", "spiritual*", "religi*", "ortodox*",
                                  "credint*", "biseric*", "rugaciun*"],
}

# Advertoria category -> our taxonomy label
ADVERTORIA_MAP = {
    "stiri": "Știri & Actualitate", "lifestyle": "Lifestyle & Femei", "sport": "Sport",
    "business": "Business & Economie", "parenting": "Parenting & Familie", "auto": "Auto & Moto",
    "casa si gradina": "Casă, Grădină & Amenajări", "beauty": "Beauty & Îngrijire",
    "tehnologie": "Tehnologie & IT", "fashion": "Fashion & Stil", "educatie": "Educație & Carieră",
    "sanatate": "Sănătate & Medicină", "imobiliare": "Imobiliare & Construcții",
    "culinar": "Culinar & Rețete", "agricultura": "Agricultură & Agribusiness",
    "turism": "Turism & Călătorii", "marketing": "Marketing, PR & Media", "generalist": "Generalist",
    "finante": "Finanțe & Banking", "crypto": "Crypto & Fintech", "divertisment": "Divertisment & Showbiz",
    "entertainment": "Divertisment & Showbiz", "juridic": "Juridic & Legislație",
    "gaming": "Gaming & eSports", "animale": "Animale de companie", "politica": "Politică & Administrație",
    "cultura": "Cultură & Artă", "energie": "Energie & Mediu",
}

CITIES = ["bucuresti", "cluj", "iasi", "timisoara", "constanta", "craiova", "brasov", "galati", "ploiesti",
          "oradea", "braila", "arad", "pitesti", "sibiu", "bacau", "targu mures", "baia mare", "buzau",
          "botosani", "satu mare", "ramnicu valcea", "suceava", "piatra neamt", "drobeta", "focsani",
          "targu jiu", "tulcea", "resita", "bistrita", "slatina", "alba iulia", "deva", "hunedoara",
          "zalau", "giurgiu", "slobozia", "calarasi", "alexandria", "vaslui", "targoviste", "miercurea ciuc",
          "sfantu gheorghe", "mures", "neamt", "dolj", "bihor", "prahova", "arges", "dambovita", "olt",
          "teleorman", "maramures", "harghita", "covasna", "salaj", "gorj", "mehedinti", "caras", "valcea",
          "vrancea", "ialomita", "ilfov", "dobrogea", "moldova", "transilvania", "ardeal", "banat",
          "oltenia", "muntenia", "bucovina", "chisinau", "brasovului", "clujului", "iasului", "sucevei",
          "timisoarei", "craiovei", "galatiului", "aradului", "sibiului", "prahovei", "vasluiului", "doljului",
          "muscel", "bistritei", "zalaului", "sloboziei", "bihorului", "argesului", "olteniei", "romanului"]

GENERIC_FALLBACK = "Generalist"
REGION_CANON = {"brasovului": "Brasov", "clujului": "Cluj", "iasului": "Iasi", "sucevei": "Suceava",
                "timisoarei": "Timisoara", "craiovei": "Craiova", "galatiului": "Galati", "aradului": "Arad",
                "sibiului": "Sibiu", "prahovei": "Prahova", "vasluiului": "Vaslui", "doljului": "Dolj",
                "bistritei": "Bistrita", "zalaului": "Zalau", "sloboziei": "Slobozia", "bihorului": "Bihor",
                "argesului": "Arges", "olteniei": "Oltenia", "romanului": "Roman"}
_BOILERPLATE_RE = re.compile(r"publicam articolele[^.]*\.?|fara marcaj[^.]*\.?")
_GENERALIST_RE = re.compile(r"generalist|domenii diverse|diverse domenii|interes general|subiecte diverse|"
                            r"teme diverse|nisa generala|articole diverse")


def fold(text):
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _compile(terms):
    pats = []
    for t in terms:
        t = fold(t)
        if t.endswith("*"):
            pats.append((t[:-1], re.compile(r"\b" + re.escape(t[:-1]) + r"\w*")))
        else:
            pats.append((t, re.compile(r"\b" + re.escape(t) + r"\b")))
    return pats


_PATTERNS = {label: _compile(terms) for label, terms in TAXONOMY.items()}
_CITY_RE = re.compile(r"\b(" + "|".join(re.escape(c) for c in CITIES) + r")\w*")


def _domain_hits(domain_label, stems):
    """Substring match on the concatenated domain label (e.g. 'automarket'), stems >= 4 chars."""
    return sum(1 for stem, _ in stems
               if len(stem) >= 4 and stem not in _WEAK_DOMAIN_STEMS and stem.replace(" ", "") in domain_label)


# words that appear in many news-site names without meaning the topic (g4media, spotmedia, ...)
_WEAK_DOMAIN_STEMS = {"media", "info", "star", "home", "drive", "casa"}


def categorize(rec, max_cats=3, min_cats=2):
    domain_label = fold(rec["domain"].split(".")[0] if rec["domain"].count(".") <= 1
                        else "".join(rec["domain"].split(".")[:-1]))
    title = fold(rec.get("title"))
    desc = rec.get("description") or ""
    if rec.get("niche_restrictions"):  # "does NOT accept betting/casino..." must not count as a topic
        desc = desc.replace(rec["niche_restrictions"], " ")
    desc = _BOILERPLATE_RE.sub(" ", fold(desc))
    adv = [fold(c) for c in rec.get("advertoria_categories") or []]
    adv_weight = 2.5 if len(adv) <= 3 else (1.0 if len(adv) <= 6 else 0.2)

    title = title.rsplit(".", 1)[0] if re.fullmatch(r"[\w.-]+\.[a-z]{2,}", title) else title
    desc_hits = {label: sum(1 for _, rx in stems if rx.search(desc)) for label, stems in _PATTERNS.items()}
    # descriptions that enumerate many topics ("articole despre sanatate, tehnologie, lifestyle...")
    # describe a generalist site: their topic mentions are weak signals
    n_desc_topics = sum(1 for v in desc_hits.values() if v)
    desc_weight = 0.4 if n_desc_topics >= 4 else 1.0
    scores = {}
    for label, stems in _PATTERNS.items():
        s = 3.0 * _domain_hits(domain_label, stems)
        s += 2.0 * sum(1 for _, rx in stems if rx.search(title))
        s += desc_weight * min(4.0, desc_hits[label])
        if s:
            scores[label] = s
    if _GENERALIST_RE.search(desc) or (n_desc_topics >= 6 and not any(
            3.0 * _domain_hits(domain_label, st) for st in _PATTERNS.values())):
        scores[GENERIC_FALLBACK] = scores.get(GENERIC_FALLBACK, 0) + 2.5
    for c in adv:
        label = ADVERTORIA_MAP.get(c)
        if label and label != GENERIC_FALLBACK:
            scores[label] = scores.get(label, 0) + adv_weight

    city_match = _CITY_RE.search(" ".join([title, desc[:400], fold(rec.get("city"))])) or next(
        (m for m in (_CITY_RE.search(domain_label[i:]) for i in range(len(domain_label))) if m), None)
    if rec.get("city") or (city_match and scores.get("Știri & Actualitate")):
        scores["Știri locale & regionale"] = scores.get("Știri locale & regionale", 0) + 3.0

    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    top = ranked[0][1] if ranked else 0
    picked = [label for label, s in ranked if s >= max(1.5, top * 0.3)][:max_cats]
    for label, _ in ranked:  # fill up to the minimum with the next best signal
        if len(picked) >= min_cats:
            break
        if label not in picked:
            picked.append(label)
    if len(picked) < min_cats:
        for fallback in ("Știri & Actualitate" if "Știri & Actualitate" not in picked else None,
                         GENERIC_FALLBACK):
            if fallback and fallback not in picked and len(picked) < min_cats:
                picked.append(fallback)
    confidence = "ridicata" if top >= 6 else ("medie" if top >= 3 else "scazuta")
    region = (rec.get("city") or (REGION_CANON.get(city_match.group(1), city_match.group(1).title()) if city_match else "")) \
        if "Știri locale & regionale" in picked else ""
    return picked, confidence, region
