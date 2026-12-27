"""Parser de las tablas 'Resultados por provincia' de es.wikipedia (elecciones legislativas)."""
import re, unicodedata
from bs4 import BeautifulSoup

PROVS = ["Buenos Aires", "CABA", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes", "Entre Ríos", "Formosa",
         "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro", "Salta", "San Juan",
         "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán"]

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()

ALIAS = {norm(p): p for p in PROVS}
ALIAS.update({"provincia de buenos aires": "Buenos Aires", "capital federal": "CABA", "ciudad de buenos aires": "CABA",
              "ciudad autonoma de buenos aires": "CABA", "caba": "CABA",
              "tierra del fuego antartida e islas del atlantico sur": "Tierra del Fuego"})
_AL = sorted(ALIAS, key=len, reverse=True)

def prov_of(text):
    n = norm(text)
    n = re.sub(r"^provincia (de |del |de la )?(?!de buenos)", "", n) if not n.startswith("provincia de buenos aires") else n
    if "tierra del fuego" in n: return "Tierra del Fuego"
    for a in _AL:
        if n == a or n.startswith(a + " "):
            return ALIAS[a]
    return None

def num(s):
    s = re.sub(r"\[[^\]]*\]", "", s).replace("\xa0", "").replace(" ", "").strip()
    if not re.fullmatch(r"[\d\.\,]+", s or "x"): return None
    return int(re.sub(r"[\.,]", "", s))

def pct(s):
    s = re.sub(r"\[[^\]]*\]", "", s).replace("\xa0", "").replace(" ", "").replace("%", "").strip()
    if not re.fullmatch(r"\d+([\.,]\d+)?", s or "x"): return None
    return float(s.replace(",", "."))

def cell_name(c):
    """(nombre, miembros) separando el desplegable 'Ver partidos de la alianza'."""
    full = c.get_text(" ", strip=True)
    full = re.sub(r"\[\s*[\w ]{1,12}\s*\]", "", full)
    m = re.split(r"\s*Ver (?:los )?(?:partidos|integrantes|miembros)[^:]*:?\s*", full, maxsplit=1)
    name = re.sub(r"\s+", " ", m[0]).strip(" :")
    return name, (m[1] if len(m) > 1 else "")

def parse_leg(html, only_dip=True):
    """Devuelve lista de dicts {provincia, fuerza, miembros, votos, pct} + filas resumen (fuerza=_POSITIVOS etc.)."""
    s = BeautifulSoup(html, "lxml")
    out = []; prov = None; camara = None; seen = set()
    for el in s.find_all(["h2", "h3", "h4", "tr"]):
        if el.name != "tr":
            t = norm(el.get_text())
            if "senado" in t: camara = "sen"
            elif "diputad" in t: camara = "dip"
            if el.name == "h2": prov = None; camara = None if "provincia" not in t and "distrito" not in t else camara
            p = prov_of(el.get_text())
            if p and el.name in ("h3", "h4"): prov = p
            continue
        cs = [c for c in el.find_all(["th", "td"]) if c.find_parent("tr") is el]
        if not cs: continue
        txt0 = cs[0].get_text(" ", strip=True)
        if len(cs) == 1 and cs[0].name == "th":
            p = prov_of(txt0)
            if p:
                n = norm(txt0)
                cam = "sen" if ("senador" in n or "elector" in n or camara == "sen") else "dip"
                prov = p; rowcam = cam
                el_table = el.find_parent("table")
                el_table["data-cam"] = cam; el_table["data-prov"] = p
            continue
        if prov is None: continue
        tb = el.find_parent("table")
        cam = tb.get("data-cam") or camara or "dip"
        p = tb.get("data-prov") or prov
        texts = [c.get_text(" ", strip=True) for c in cs]
        # filas resumen
        lab = next((t for t in texts if t), "")
        lab = re.split(r"\s*Ver (?:los )?(?:partidos|integrantes|miembros)", lab)[0].lower().strip()
        key = None
        if re.match(r"(total (de )?)?(votos )?(positivos|v[aá]lidos|afirmativos)", lab): key = "_POSITIVOS"
        elif re.match(r"(total (de )?)?(votos )?(en )?blancos?\b", lab): key = "_BLANCOS"
        elif re.match(r"(total (de )?)?(votos )?(nulos?|anulados|impugnados|recurridos)", lab): key = "_NULOS"
        elif re.match(r"diferencia", lab): key = "_DIF_ACTAS"
        elif re.match(r"participaci", lab) and "registrad" not in lab: key = "_VOTANTES"
        elif re.match(r"(total (de )?)?(votantes registrados|electores|inscriptos|padr[oó]n|votantes habilitados|registrados)", lab): key = "_ELECTORES"
        elif re.match(r"total|votantes|votos emitidos", lab): key = "_TOTAL"
        nums = [(i, num(t)) for i, t in enumerate(texts) if num(t) is not None]
        if key:
            if nums:
                pc = next((pct(t) for t in texts[nums[0][0] + 1:] if "%" in t and pct(t) is not None), None)
                out.append(dict(provincia=p, camara=cam, fuerza=key, miembros="", votos=nums[0][1], pct=pc))
            continue
        if cs[0].name == "th" and all(c.name == "th" for c in cs): continue
        # fila de partido: primer celda con texto no numérico = nombre; siguiente numérica = votos
        ni = next((i for i, t in enumerate(texts) if t and num(t) is None and pct(t) is None), None)
        if ni is None: continue
        vi = next((i for i, v in nums if i > ni), None)
        if vi is None: continue
        name, miembros = cell_name(cs[ni])
        if not name or norm(name) in ("partidos", "partido", "total"): continue
        pc = next((pct(t) for t in texts[vi + 1:vi + 3] if pct(t) is not None and "%" in t), None)
        out.append(dict(provincia=p, camara=cam, fuerza=name, miembros=miembros, votos=num(texts[vi]), pct=pc))
    if only_dip: out = [o for o in out if o["camara"] == "dip"]
    return out

def parse_nacional(html):
    """Tabla nacional de resultados (primera tabla grande con columnas Partido/Votos/%). Lista de (nombre, votos, pct)."""
    s = BeautifulSoup(html, "lxml")
    for t in s.find_all("table"):
        rows = [r for r in t.find_all("tr") if r.find_parent("table") is t]
        if len(rows) < 12: continue
        head = " ".join(c.get_text(" ", strip=True) for r in rows[:3] for c in r.find_all("th")).lower()
        if "votos" not in head or "%" not in head or "partido" not in head and "alianza" not in head and "lista" not in head and "fuerza" not in head: continue
        if any(len(r.find_all(["th", "td"])) == 1 and r.find("th") and prov_of(r.get_text(" ", strip=True)) for r in rows[:2]): continue
        out = []
        for r in rows:
            cs = [c for c in r.find_all(["th", "td"]) if c.find_parent("tr") is r]
            texts = [c.get_text(" ", strip=True) for c in cs]
            ni = next((i for i, t_ in enumerate(texts) if t_ and num(t_) is None and pct(t_) is None), None)
            if ni is None: continue
            vi = next((i for i, t_ in enumerate(texts) if i > ni and num(t_) is not None), None)
            if vi is None: continue
            name, _ = cell_name(cs[ni])
            pc = next((pct(t_) for t_ in texts[vi + 1:vi + 3] if "%" in t_ and pct(t_) is not None), None)
            if pc is None: pc = next((pct(t_) for t_ in texts[vi + 1:vi + 2] if pct(t_) is not None), None)
            out.append((name, num(texts[vi]), pc))
        if len(out) >= 8: return out
    return []

def parse_bloques(html):
    """De la tabla nacional: lista de (bloque, nombre_fila, votos, pct). Las filas agrupadas por una celda de color
    con rowspan pertenecen al bloque cuyo nombre da la fila 'Total ...' que sigue al grupo; las sueltas son su propio bloque."""
    s = BeautifulSoup(html, "lxml")
    for t in s.find_all("table"):
        rows = [r for r in t.find_all("tr") if r.find_parent("table") is t]
        if len(rows) < 12: continue
        head = " ".join(c.get_text(" ", strip=True) for r in rows[:3] for c in r.find_all("th")).lower()
        if "votos" not in head or "%" not in head: continue
        if any(len(r.find_all(["th", "td"])) == 1 and r.find("th") and prov_of(r.get_text(" ", strip=True)) for r in rows[:2]): continue
        out = []; left = 0; cur = []; pend = None
        for r in rows:
            cs = [c for c in r.find_all(["th", "td"]) if c.find_parent("tr") is r]
            if not cs or all(c.name == "th" for c in cs): continue
            texts = [c.get_text(" ", strip=True) for c in cs]
            if left == 0 and cs[0].get("rowspan") and int(cs[0]["rowspan"]) > 1 and not texts[0]:
                left = int(cs[0]["rowspan"]); cur = []; pend = None
            ni = next((i for i, t_ in enumerate(texts) if t_ and num(t_) is None and pct(t_) is None), None)
            vi = None if ni is None else next((i for i, t_ in enumerate(texts) if i > ni and num(t_) is not None), None)
            rec = None
            if vi is not None:
                name, _ = cell_name(cs[ni])
                pc = next((pct(t_) for t_ in texts[vi + 1:vi + 3] if "%" in t_ and pct(t_) is not None), None)
                rec = [None, name, num(texts[vi]), pc]
            if left > 0:
                if rec: cur.append(rec)
                left -= 1
                if left == 0:
                    tot = next((c for c in cur if norm(c[1]).startswith("total")), None)
                    if tot:
                        for c in cur: c[0] = tot[1]
                        out.extend(cur); cur = []
                    else: pend = cur; cur = []
                continue
            if rec:
                if pend is not None:
                    lab = rec[1] if norm(rec[1]).startswith("total") else pend[-1][1]
                    for c in pend: c[0] = lab
                    out.extend(pend)
                    if not norm(rec[1]).startswith("total"): rec[0] = rec[1]; out.append(rec)
                    else: rec[0] = rec[1]; out.append(rec)
                    pend = None
                else:
                    rec[0] = rec[1]; out.append(rec)
        if pend:
            for c in pend: c[0] = pend[-1][1]
            out.extend(pend)
        if len(out) >= 8: return [tuple(o) for o in out]
    return []

def base(name):
    n = re.sub(r"\([^)]*\)", " ", name)
    return norm(n)

def asignar_bloques(prov_rows, bloques):
    """prov_rows: lista de dicts (provincia, fuerza, votos). Devuelve dict idx->bloque usando nombre y suma de votos."""
    import itertools
    res = {}
    by = {}
    for i, r in enumerate(prov_rows):
        if not r["fuerza"].startswith("_"): by.setdefault(base(r["fuerza"]), []).append(i)
    byv = {}
    for i, r in enumerate(prov_rows):
        if not r["fuerza"].startswith("_"): byv.setdefault(r["votos"], []).append(i)
    pend = []
    for bl, name, v, p in bloques:
        if norm(name).startswith("total") or v is None: continue
        C = [i for i in by.get(base(name), []) if i not in res]
        if C and sum(prov_rows[i]["votos"] for i in C) == v:
            for i in C: res[i] = bl
            continue
        done = False
        if C and len(C) <= 16:
            for k in range(1, len(C)):
                for sub in itertools.combinations(C, k):
                    if sum(prov_rows[i]["votos"] for i in sub) == v:
                        for i in sub: res[i] = bl
                        done = True; break
                if done: break
        if not done: pend.append((bl, name, v))
    unres = []
    def combo(v):
        # sumatorias/colectoras: subconjunto de listas aún no asignadas de UNA provincia que sume exactamente v
        provs = {}
        for i, r in enumerate(prov_rows):
            if i not in res and not r["fuerza"].startswith("_"): provs.setdefault(r["provincia"], []).append(i)
        for p, idx in provs.items():
            idx = sorted(idx, key=lambda i: -prov_rows[i]["votos"])[:14]
            for k in range(2, 7):
                for sub in itertools.combinations(idx, k):
                    if sum(prov_rows[i]["votos"] for i in sub) == v: return sub
        return None
    for bl, name, v in pend:
        C = [i for i in byv.get(v, []) if i not in res]
        sub = None
        if len(C) == 1: res[C[0]] = bl
        elif v > 5000 and (sub := combo(v)):
            for i in sub: res[i] = bl
        else:
            C = [i for i in by.get(base(name), []) if i not in res]
            tot = sum(prov_rows[i]["votos"] for i in C)
            if C:
                for i in C: res[i] = bl
                rem = v - tot
                if rem > 5000 and (sub := combo(rem)):
                    for i in sub: res[i] = bl
                elif rem > 5000 and len(R := [i for i in byv.get(rem, []) if i not in res]) == 1:
                    res[R[0]] = bl
                elif abs(rem) / max(v, 1) >= 0.005: unres.append((bl, name + " [suma prov=%d]" % tot, v))
            else: unres.append((bl, name, v))
    return res, unres
