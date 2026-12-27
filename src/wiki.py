"""Helper: baja páginas de Wikipedia vía API (action=parse) con caché en disco (data/raw/wiki_cache).

User-Agent propio, >=2 s entre requests, reintento con espera ante 429 (IP compartida).
"""
import os, re, json, time, random, requests, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "raw", "wiki_cache")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "research-script/1.0"}
_last = [0.0]

def _fn(lang, title, prop):
    safe = re.sub(r"[^\w\-]+", "_", title)[:150]
    return os.path.join(CACHE, f"{lang}__{safe}__{prop}.json")

def _get(lang, params, tries=600):
    url = f"https://{lang}.wikipedia.org/w/api.php"
    for i in range(tries):
        dt = time.time() - _last[0]
        if dt < 2: time.sleep(2 - dt)
        try:
            r = requests.get(url, params=params, headers=UA, timeout=90)
            _last[0] = time.time()
            if r.status_code == 200 and r.text.lstrip().startswith("{"):
                return r.json()
            ra = r.headers.get("retry-after")
            time.sleep((float(ra) if ra and ra.isdigit() else 1) + 1 + 3 * random.random())
        except Exception:
            _last[0] = time.time()
            time.sleep(5)
    raise RuntimeError(f"fallo {params}")

def page(title, lang="es", prop="text", offline=False):
    """Devuelve html (prop=text) o wikitext; None si no existe."""
    fn = _fn(lang, title, prop)
    if os.path.exists(fn):
        j = json.load(open(fn))
    elif offline or os.environ.get("WIKI_OFFLINE"):
        raise FileNotFoundError(fn)
    else:
        j = _get(lang, {"action": "parse", "page": title, "prop": prop, "format": "json", "redirects": 1, "formatversion": 2})
        json.dump(j, open(fn, "w"), ensure_ascii=False)
    if "error" in j: return None
    return j["parse"][prop]

def url(title, lang="es"):
    return f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
