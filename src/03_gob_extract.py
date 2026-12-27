"""Extrae de los wikitext cacheados la ficha de cada eleccion provincial (candidatos, %, predecesor, sucesor).
Salida intermedia: data/raw/wiki_cache_gob/_extract.json"""
import sys, re, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib; w = importlib.import_module("02_gob_wiki")

def infobox(txt, name="Ficha de elección"):
    i = txt.find("{{" + name)
    if i < 0:
        m = re.search(r"\{\{\s*[Ff]icha de elecci", txt)
        if not m: return {}
        i = m.start()
    depth, j, parts, cur, lk = 0, i, [], "", 0
    while j < len(txt):
        two = txt[j:j+2]
        if two == "{{": depth += 1; cur += two; j += 2; continue
        if two == "}}":
            depth -= 1; cur += two; j += 2
            if depth == 0: break
            continue
        if two == "[[": lk += 1; cur += two; j += 2; continue
        if two == "]]": lk = max(0, lk-1); cur += two; j += 2; continue
        c = txt[j]
        if c == "|" and depth == 1 and lk == 0: parts.append(cur); cur = ""
        else: cur += c
        j += 1
    parts.append(cur[:-2])
    d = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1); d[k.strip()] = v.strip()
    return d

def clean(s):
    if s is None: return ""
    s = re.sub(r"<ref[^>]*/>", "", s); s = re.sub(r"<ref.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\[\[(?:Archivo|File|Imagen|Image):[^\]]*\]\]", "", s)
    s = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", s); s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<br\s*/?>", " / ", s); s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\{\{(?:nowrap|small|abbr)\|([^}|]*)[^}]*\}\}", r"\1", s)
    s = re.sub(r"'{2,}", "", s)
    return re.sub(r"\s+", " ", s).strip()

def num(s):
    s = clean(s).replace("%", "").replace(",", ".").strip()
    m = re.match(r"^\d+(\.\d+)?", s)
    return float(m.group(0)) if m else None

MES = dict(enero=1, febrero=2, marzo=3, abril=4, mayo=5, junio=6, julio=7, agosto=8, septiembre=9, setiembre=9, octubre=10, noviembre=11, diciembre=12)
def fechas(s):
    s = clean(s).lower()
    out = [(int(a), MES[m], int(y)) for a, m, y in re.findall(r"(\d{1,2})º?°? de (\w+) (?:de |del )?(\d{4})", s) if m in MES]
    for a, m, y in re.findall(r"\{\{(?:fecha|dts)\|(\d+)\|(\w+)\|(\d{4})", s):
        mm = MES.get(m) or (int(m) if m.isdigit() else None)
        if mm: out.append((int(a), mm, int(y)))
    return ["%04d-%02d-%02d" % (y, m, d) for d, m, y in out]

def main():
    sel = json.load(open(sys.argv[1]))
    res = w.fetch(sel)
    out = []
    for t in sel:
        f, txt = res[t]
        if not txt: continue
        ib = infobox(txt)
        cands = []
        for i in range(1, 9):
            c = ib.get(f"candidato{i}") or ib.get(f"líder{i}") or ib.get(f"lider{i}")
            if not c and not ib.get(f"partido{i}"): continue
            cands.append(dict(n=clean(c), p=clean(ib.get(f"partido{i}")), co=clean(ib.get(f"coalición{i}") or ib.get(f"coalicion{i}")),
                              pct=num(ib.get(f"porcentaje{i}")), v=clean(ib.get(f"votos{i}"))))
        fe = ib.get("fecha_elección") or ib.get("fecha") or ""
        out.append(dict(title=f, endisputa=clean(ib.get("endisputa")), fecha_raw=clean(fe), fechas=fechas(fe), cands=cands,
                        pred=clean(ib.get("predecesor")), ppred=clean(ib.get("partido_predecesor")),
                        suc=clean(ib.get("sucesor")), psuc=clean(ib.get("partido_sucesor")), cargo=clean(ib.get("cargo")),
                        n_ib=len(re.findall(r"\{\{\s*[Ff]icha de elecci", txt)), len=len(txt)))
    json.dump(out, open(os.path.join(w.CACHE, "_extract.json"), "w"), ensure_ascii=False, indent=0)
    for o in out:
        print("\n##", o["title"], "|", o["fecha_raw"][:60], o["fechas"], "| ib:", o["n_ib"], "|", o["endisputa"][:70])
        print("   pred:", o["pred"], "[", o["ppred"], "] -> suc:", o["suc"], "[", o["psuc"], "]")
        for c in o["cands"]: print("   ", c["pct"], "|", c["n"], "|", c["p"], "|", c["co"])

if __name__ == "__main__":
    main()
