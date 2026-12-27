"""Utilidades para bajar wikitext de Wikipedia (API, con cache en disco) para elecciones a gobernador.
Se usan consultas en lote (action=query, 50 titulos por request) para minimizar requests: la IP es
compartida y Wikipedia devuelve 429 con frecuencia."""
import json, os, time, urllib.parse, urllib.request, hashlib, re

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw", "wiki_cache_gob")
UA = {"User-Agent": "research-script/1.0"}
os.makedirs(CACHE, exist_ok=True)

def _get(url):
    back = 4
    for i in range(40):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = r.read().decode("utf-8")
            time.sleep(2)
            return json.loads(txt)
        except Exception as e:
            print("  retry", i, str(e)[:80], flush=True)
            time.sleep(back); back = min(back * 1.6, 60)
    raise RuntimeError("fallo " + url)

def _fn(lang, title):
    safe = re.sub(r"[^A-Za-z0-9_\-]", "_", title)[:80]
    h = hashlib.md5(title.encode()).hexdigest()[:8]
    return os.path.join(CACHE, f"{lang}_{safe}_{h}.json")

def raw_api(lang, params):
    return _get(f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params))

def allpages(prefix, lang="es", ns=0):
    fn = _fn(lang, f"ALLPAGES_{ns}_{prefix}")
    if os.path.exists(fn):
        return json.load(open(fn))
    out, cont = [], {}
    while True:
        d = raw_api(lang, dict(action="query", list="allpages", apprefix=prefix, apnamespace=ns, aplimit=500,
                               apfilterredir="all", format="json", **cont))
        out += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d: break
        cont = d["continue"]
    json.dump(out, open(fn, "w"), ensure_ascii=False)
    return out

def fetch(titles, lang="es"):
    """Baja (y cachea) el wikitext de una lista de titulos. Devuelve dict titulo_pedido -> (titulo_final, texto|None)."""
    res, todo = {}, []
    for t in titles:
        fn = _fn(lang, t)
        if os.path.exists(fn):
            d = json.load(open(fn)); res[t] = (d["title"], d["text"])
        else:
            todo.append(t)
    for i in range(0, len(todo), 40):
        chunk = todo[i:i + 40]
        got, cont = {}, {}
        norm, redir = {}, {}
        while True:
            d = raw_api(lang, dict(action="query", prop="revisions", rvprop="content", rvslots="main", redirects=1,
                                   titles="|".join(chunk), format="json", formatversion=2, **cont))
            q = d.get("query", {})
            for n in q.get("normalized", []): norm[n["from"]] = n["to"]
            for n in q.get("redirects", []): redir[n["from"]] = n["to"]
            for p in q.get("pages", []):
                if p.get("revisions"):
                    got[p["title"]] = p["revisions"][0]["slots"]["main"]["content"]
                elif p.get("missing") or p.get("invalid"):
                    got.setdefault(p["title"], None)
            if "continue" not in d: break
            cont = d["continue"]
        for t in chunk:
            f = norm.get(t, t); f = redir.get(f, f)
            txt = got.get(f)
            json.dump({"title": f, "text": txt}, open(_fn(lang, t), "w"), ensure_ascii=False)
            res[t] = (f, txt)
        print("fetched", i + len(chunk), "/", len(todo), flush=True)
    return res

if __name__ == "__main__":
    import sys
    r = fetch([sys.argv[1]], sys.argv[3] if len(sys.argv) > 3 else "es")
    t, w = r[sys.argv[1]]
    print(t); print((w or "NO EXISTE")[: int(sys.argv[2]) if len(sys.argv) > 2 else 6000])
