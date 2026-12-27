"""Arma el dataset de resultados electorales nacionales por provincia 1983-2025.

Entradas
  - data/interim/presi_1983_2019.csv           (src/02a_presi_electorar.py; escrutinios definitivos electorAr)
  - data/raw/wiki_cache/*.json                 (es.wikipedia, bajado con src/wiki.py)
Salidas
  - data/raw/elecciones_nac_provincia.csv      una fila por (anio, categoria, provincia, fuerza)
  - data/raw/elecciones_nac_total.csv          una fila por (anio, categoria)
  - data/raw/elecciones_nac_provincia_totales.csv  positivos/blancos/nulos/electores por provincia (extra)

Clasificación de 'bloque' en diputados (ver docstring de clasificar()):
  1) agrupación de la tabla nacional de Wikipedia ("Total X y aliados" / "alianzas ligadas a X"),
     trasladada a cada lista provincial por nombre + suma exacta de votos;
  2) si la lista no quedó agrupada: regex sobre el nombre / partidos miembros;
  3) correcciones manuales (OVERRIDES) para casos conocidos.
"""
import os, re, sys, subprocess
import pandas as pd
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("WIKI_OFFLINE", "1")   # sólo caché; para bajar páginas faltantes: WIKI_OFFLINE= python ...
import wiki, wikiparse
from wikiparse import norm, base, PROVS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "raw")

MES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
FECHA_DIP = {1983: "1983-10-30", 1985: "1985-11-03", 1987: "1987-09-06", 1989: "1989-05-14", 1991: "1991-09-08", 1993: "1993-10-03",
             1995: "1995-05-14", 1997: "1997-10-26", 1999: "1999-10-24", 2001: "2001-10-14", 2003: "2003-10-26", 2005: "2005-10-23",
             2007: "2007-10-28", 2009: "2009-06-28", 2011: "2011-10-23", 2013: "2013-10-27", 2015: "2015-10-25", 2017: "2017-10-22",
             2019: "2019-10-27", 2021: "2021-11-14", 2023: "2023-10-22", 2025: "2025-10-26"}
PRESIDENTE = {1983: ("(gobierno militar: Bignone)", "sin oficialismo"), 1985: ("Raúl Alfonsín", "UCR"), 1987: ("Raúl Alfonsín", "UCR"),
              1989: ("Raúl Alfonsín", "UCR (candidato Angeloz)"), 1991: ("Carlos Menem", "PJ"), 1993: ("Carlos Menem", "PJ"),
              1995: ("Carlos Menem", "PJ"), 1997: ("Carlos Menem", "PJ"), 1999: ("Carlos Menem", "PJ (candidato Duhalde)"),
              2001: ("Fernando de la Rúa", "Alianza UCR-Frepaso"), 2003: ("Eduardo Duhalde (presi) / Néstor Kirchner (dip, desde 25-05-2003)", "PJ / FPV (Kirchner)"),
              2005: ("Néstor Kirchner", "FPV"), 2007: ("Néstor Kirchner", "FPV (candidata C. Fernández de Kirchner)"),
              2009: ("Cristina Fernández de Kirchner", "FPV"), 2011: ("Cristina Fernández de Kirchner", "FPV"),
              2013: ("Cristina Fernández de Kirchner", "FPV"), 2015: ("Cristina Fernández de Kirchner", "FPV (candidato Scioli)"),
              2017: ("Mauricio Macri", "Cambiemos"), 2019: ("Mauricio Macri", "Juntos por el Cambio"),
              2021: ("Alberto Fernández", "Frente de Todos"), 2023: ("Alberto Fernández", "Unión por la Patria (candidato Massa)"),
              2025: ("Javier Milei", "La Libertad Avanza")}

# ---------------------------------------------------------------- reglas de clasificación (diputados)
UCR_ = r"union civica radical|\bucr\b"
PJ_ = r"justicialista|\bpj\b|frejupo|frejufe|frejubo|frejuli"
ALI_ = r"alianza para el trabajo|union civica radical|pais solidario|frepaso"
FPV_ = r"victoria|\bfpv\b"
CAMB_ = r"cambiemos|juntos por el cambio"
R = {  # anio: (gob_bloque_wiki, gob_fallback(nombre), nucleo(nombre+miembros), opo_bloque_wiki, opo_fallback(nombre))
    1985: (r"union civica radical", UCR_, UCR_, r"justicialista|peronismo renovador", PJ_),
    1987: (r"union civica radical", UCR_, UCR_, r"justicialista", PJ_),
    1989: (r"union civica radical", UCR_, UCR_, r"justicialista", PJ_),
    1991: (r"justicialista", PJ_, PJ_, r"union civica radical", UCR_),
    1993: (r"justicialista", PJ_, PJ_, r"union civica radical", UCR_),
    1995: (r"justicialista", PJ_, PJ_, r"pais solidario", r"pais solidario|frepaso|frente grande"),
    1997: (r"justicialista", PJ_, PJ_, r"alianza para el trabajo", ALI_),
    1999: (r"justicialista", PJ_, PJ_, r"alianza para el trabajo", ALI_),
    2001: (r"alianza para el trabajo", ALI_, ALI_ + r"|^alianza", r"justicialista", PJ_),
    2003: (r"partido justicialista", PJ_ + "|" + FPV_, PJ_ + "|" + FPV_, r"union civica radical", UCR_),
    2005: (r"frente para la v", FPV_, FPV_ + "|" + PJ_, r"union civica radical", UCR_),
    2007: (r"frente para la v", FPV_, FPV_ + "|" + PJ_, r"coalicion civica", r"coalicion civica"),
    2009: (r"frente para la v", FPV_, FPV_ + "|" + PJ_, r"acuerdo civico", r"acuerdo civico"),
    2011: (r"frente para la v", FPV_, FPV_ + "|" + PJ_, r"frente amplio progresista", r"frente amplio progresista"),
    2013: (r"frente para la v", FPV_, FPV_ + "|" + PJ_, r"frente progresista", r"frente progresista|unen"),
    2015: (r"frente para la v", FPV_, FPV_ + "|" + PJ_, r"cambiemos", r"cambiemos"),
    2017: (r"cambiemos", CAMB_, CAMB_, r"unidad ciudadana", r"unidad ciudadana"),
    2019: (r"juntos por el cambio", CAMB_, CAMB_, r"frente de todos", r"frente de todos"),
    2021: (r"frente de todos", r"frente de todos", r"frente de todos", r"juntos por el cambio", r"juntos por el cambio"),
    2023: (r"union por la patria", r"union por la patria", r"union por la patria", r"libertad avanza", r"libertad avanza"),
    2025: (r"libertad avanza", r"libertad avanza", r"libertad avanza", r"fuerza patria", r"fuerza patria"),
}
OPO_NOMBRE = {1985: "PJ (todas sus listas)", 1987: "PJ", 1989: "PJ (FREJUPO)", 1991: "UCR", 1993: "UCR", 1995: "Frepaso", 1997: "Alianza UCR-Frepaso",
              1999: "Alianza UCR-Frepaso", 2001: "PJ", 2003: "UCR", 2005: "UCR y aliados", 2007: "Coalición Cívica", 2009: "Acuerdo Cívico y Social",
              2011: "Frente Amplio Progresista", 2013: "Frente Progresista / UCR-PS-CC", 2015: "Cambiemos", 2017: "Unidad Ciudadana / FPV",
              2019: "Frente de Todos", 2021: "Juntos por el Cambio", 2023: "La Libertad Avanza", 2025: "Fuerza Patria"}
OFI, OPO, OTR = "OFICIALISMO_NAC", "OPOSICION_PRINCIPAL", "OTROS"
# (anio, provincia | None, regex nombre) -> (bloque, tipo, nota)
OVERRIDES = [
    # --- aliados provinciales formales del FPV con sello propio
    ((2005, 2007, 2009, 2013), "Misiones", r"frente renovador de la concordia", OFI, "aliado",
     "Frente Renovador de la Concordia (Rovira/Closs): aliado formal del FPV con sello propio; Wikipedia lo lista fuera del total FPV"),
    ((2007,), "Mendoza", r"concertacion ciudadana|concertacion plural", OFI, "aliado",
     "Radicales K de Cobos (Concertación Plural): colectoras de la fórmula Fernández de Kirchner-Cobos"),
    ((2009,), "Corrientes", r"^partido justicialista", OFI, "nucleo", "PJ Corrientes alineado con el FPV (no agrupado por nombre en la tabla nacional)"),
    ((2009,), "Mendoza", r"^partido justicialista", OFI, "nucleo", "PJ Mendoza (gob. Jaque) = lista del FPV en la provincia"),
    ((2009,), "La Rioja", r"frente justicialista del pueblo", OFI, "nucleo", "PJ La Rioja (Beder Herrera), alineado con el FPV en 2009"),
    ((2009,), "Misiones", r"frente justicialista de la dignidad", OFI, "nucleo", "Lista PJ + Partido de la Victoria (kirchnerismo misionero)"),
    ((2009,), "CABA", r"encuentro popular para la victoria", OFI, "nucleo", "Lista kirchnerista porteña (Heller)"),
    ((2009,), "Córdoba", r"^partido justicialista", OTR, "", "PJ Córdoba (Unión por Córdoba, Schiaretti): peronismo no kirchnerista en 2009"),
    ((2009,), "San Luis", r"frente justicialista es posible", OTR, "", "PJ de los Rodríguez Saá: peronismo federal opositor"),
    ((2013,), "La Pampa", r"^partido justicialista", OTR, "", "DUDOSO: PJ pampeano (Verna) compitió sin sello FPV; Wikipedia no lo suma al FPV. Si se lo considera oficialismo, sumar"),
    ((2013,), "Santa Cruz", r"^partido justicialista", OTR, "", "PJ de Peralta, enfrentado al FPV en 2013"),
    ((2013,), "Córdoba", r"union por cordoba", OTR, "", "PJ cordobés (De la Sota), opositor al gobierno nacional"),
    # --- 2003: PJ dividido. Wikipedia suma todo el PJ; se excluyen listas PJ enfrentadas a Kirchner/Duhalde
    ((2003,), "San Luis", r"frente movimiento popular", OTR, "", "PJ de Rodríguez Saá (candidato presidencial opositor a Kirchner); Wikipedia lo cuenta en 'PJ y aliados'"),
    ((2003,), "La Rioja", r"^partido justicialista", OTR, "", "PJ riojano menemista (elección del 27-04-2003 junto a la presidencial); Wikipedia lo cuenta en 'PJ y aliados'"),
    ((2003,), "Santiago del Estero", r"frente por la lealtad", OTR, "", "Lista menemista; Wikipedia la cuenta en 'PJ y aliados'"),
    ((2003,), "Misiones", r"frente justicialista para el cambio", OTR, "", "DUDOSO: PJ oficial de Puerta, enfrentado al Frente Renovador (Rovira) que apoyaba Kirchner; Wikipedia lo cuenta en 'PJ y aliados'"),
    ((2003,), "San Juan", r"vida y compromiso", OTR, "", "DUDOSO: peronismo disidente de Basualdo, enfrentado al FPV de Gioja; Wikipedia lo cuenta en 'PJ y aliados'"),
    ((2003,), "Misiones", r"^frente renovador", OFI, "aliado", "Frente Renovador (Rovira), apoyado por Kirchner"),
    ((2003,), "Santiago del Estero", r"^partido justicialista", OFI, "nucleo", "DUDOSO: PJ juarista (elección del 27-04-2003, presidente Duhalde); se sigue a Wikipedia"),
    ((2003,), "Salta", r"frente justicialista para la victoria", OFI, "nucleo", "DUDOSO: PJ de Romero (ex compañero de fórmula de Menem); elección 16-11-2003 ya con Kirchner; se sigue a Wikipedia"),
    ((2003,), "CABA", r"compromiso para el cambio", OTR, "", "Lista de Macri (incluía al PJ porteño); no oficialista"),
    ((2003,), "CABA", r"fuerza portena", OTR, "", "DUDOSO: lista de Ibarra, apoyada por Kirchner en CABA, pero no PJ/FPV; no se suma"),
    ((2005,), "Corrientes", r"^union civica radical|^partido justicialista|^frente de todos|partido popular de corrientes|^accion por la republica|corriente patria libre|partido de la victoria|^frente grande|^partido socialista$",
     OFI, "aliado", "DUDOSO: sublema/boleta del Frente de Todos correntino (UCR de Colombi + PJ + Partido de la Victoria), alianza provincial aliada de Kirchner sin lista FPV separada; Wikipedia la cuenta en 'UCR y aliados'"),
    ((2003,), "Corrientes", r"^frente de todos", OFI, "aliado",
     "DUDOSO: Frente de Todos correntino (UCR + PJ + Partido de la Victoria, gob. Colombi), aliado de Kirchner; Wikipedia lo lista aparte del 'PJ y aliados'"),
    # --- oposición principal: sellos locales
    ((2007,), "Santa Fe", r"frente progresista civico y social", OPO, "", "FPCyS (PS-ARI-UCR): integró la fórmula presidencial Carrió-Giustiniani de la Coalición Cívica"),
    ((2015,), "Santa Cruz", r"union para vivir mejor", OPO, "", "Sello santacruceño de Cambiemos (UCR-PRO-CC)"),
    ((2009,), "Corrientes", r"^union civica radical", OPO, "", "UCR correntina, parte del Acuerdo Cívico y Social"),
    ((2009,), ("Catamarca", "La Rioja"), r"frente civico y social", OPO, "", "Sello provincial del Acuerdo Cívico y Social (UCR)"),
    # --- 1989/1995: aliados presidenciales con lista propia de diputados
    ((1989,), "Córdoba", r"^confederacion federalista independiente", OFI, "aliado", "Lista CFI-Partido Federal en sumatoria con la UCR cordobesa (Wikipedia: 'UCR - CFI - Federal')"),
    ((1989,), None, r"^confederacion federalista independiente", OTR, "", "CFI: llevó a Angeloz como candidato presidencial pero lista propia de diputados; no se suma al oficialismo en diputados"),
    ((1993,), "San Juan", r"^frente de la esperanza", OFI, "aliado", "DUDOSO: lista del ex gobernador Escobar por fuera del PJ oficial (FREJUPO, que también compitió); Wikipedia la cuenta en 'PJ y aliados'"),
    ((1995,), "Santiago del Estero", r"union del centro democratico", OFI, "aliado",
     "DUDOSO: Wikipedia da 37% a la UCeDé en Santiago 1995 (no verificado contra otra fuente); se sigue la agrupación 'PJ y aliados' de Wikipedia"),
    # --- Frente Renovador de la Concordia fuera del período FPV
    ((2017, 2019, 2021, 2025), "Misiones", r"frente renovador de la concordia", OTR, "", "Oficialismo provincial misionero; lista propia separada del oficialismo nacional"),
]
# Erratas de la tabla provincial de Wikipedia: la cifra no cierra ni con la fila nacional de la misma página ni con el
# total de votos positivos de la provincia; con la corrección cierran ambos exactamente. (anio, provincia, regex, delta)
ERRATAS = [
    (1993, "Buenos Aires", r"^frente justicialista federal", +200000),
    (1993, "Buenos Aires", r"^union civica radical", -200000),
    (2001, "Buenos Aires", r"^partido justicialista", +200000),
    (2007, "Buenos Aires", r"^frente para la victoria", +100000),
    (2007, "Buenos Aires", r"^coalicion civica", -400000),
    (2007, "Buenos Aires", r"^union pro", -30000),
]
NOTA_BLOQUE = {  # notas automáticas para aliados que Wikipedia agrupa con el oficialismo
    1995: "Aliado del PJ en 1995 (apoyó la reelección de Menem) con lista propia de diputados; incluido en 'PJ y aliados' de Wikipedia",
}


def clasificar(y, prov, nombre, miembros, bl):
    """Devuelve (bloque, tipo_oficialismo, nota)."""
    n = norm(nombre); nm = norm(nombre + " " + miembros); b = norm(bl) if isinstance(bl, str) else ""
    if y == 1983:
        return ("UCR" if re.search(r"^union civica radical", n) else "PJ" if re.search(r"^partido justicialista", n) else OTR), "", ""
    for ys, p, rx, blq, tipo, nota in OVERRIDES:
        if y in ys and (p is None or p == prov or (isinstance(p, tuple) and prov in p)) and re.search(rx, n):
            return blq, tipo, nota
    gb, gf, nuc, ob, of = R[y]
    agrupada = bool(b) and base(bl) != base(nombre)        # pertenece a un "Total ..." de Wikipedia
    propia = bool(b) and base(bl) == base(nombre)          # fila suelta en la tabla nacional
    if (b and re.search(gb, b)) or (not agrupada and re.search(gf, n)) or \
            (not b and y in range(1991, 2000) and "partido justicialista" in norm(miembros)):
        tipo = "nucleo" if re.search(nuc, nm) else "aliado"
        nota = ""
        if tipo == "aliado":
            nota = NOTA_BLOQUE.get(y, "Sello local/aliado agrupado con el oficialismo en la tabla nacional de Wikipedia (%s)" % re.sub(r"\s+", " ", bl).strip()
                                   if b else "Aliado del oficialismo")
        return OFI, tipo, nota
    if (b and re.search(ob, b)) or (not agrupada and re.search(of, n)) or \
            (not b and y in (1997, 1999) and "union civica radical" in norm(miembros)):
        return OPO, "", ""
    return OTR, "", ""


# ---------------------------------------------------------------- diputados (Wikipedia)
def fechas_prov(html, y):
    """Tabla 'Provincia | Fecha | ...' de los años con elecciones desdobladas."""
    s = BeautifulSoup(html, "lxml"); out = {}
    for t in s.find_all("table"):
        hd = [c.get_text(" ", strip=True) for c in t.find_all("th")[:6]]
        if "Fecha" not in hd or "Provincia" not in hd: continue
        for r in t.find_all("tr"):
            cs = [c.get_text(" ", strip=True) for c in r.find_all(["th", "td"])]
            if len(cs) < 2: continue
            p = wikiparse.prov_of(cs[0])
            m = re.search(r"(\d{1,2}) de (\w+)(?: de (\d{4}))?", " ".join(cs[1:3]))
            if p and m and m.group(2).lower() in MES:
                out[p] = "%04d-%02d-%02d" % (int(m.group(3) or y), MES[m.group(2).lower()], int(m.group(1)))
        if out: return out
    return out


def dip(y):
    titulo = f"Elecciones legislativas de Argentina de {y}"
    html = wiki.page(titulo)
    rows = wikiparse.parse_leg(html)
    bloques = wikiparse.parse_bloques(html)
    errata = {}
    for i, r in enumerate(rows):
        for ey, ep, rx, delta in ERRATAS:
            if ey == y and ep == r["provincia"] and r["camara"] == "dip" and re.search(rx, norm(r["fuerza"])):
                errata[i] = (r["votos"], delta); r["votos"] += delta
    res, unres = wikiparse.asignar_bloques(rows, bloques)
    fp = fechas_prov(html, y)
    d = pd.DataFrame(rows); d["bl"] = pd.Series(res)
    esp = d.fuerza.str.startswith("_")
    f = d[~esp].copy()
    f["pos"] = f.groupby("provincia").votos.transform("sum")
    url = wiki.url(titulo) + "#Resultados_por_provincia"
    out = []
    for r in f.itertuples():
        blq, tipo, nota = clasificar(y, r.provincia, r.fuerza, r.miembros, r.bl)
        if r.Index in errata:
            nota = (nota + " | " if nota else "") + "votos corregidos (%d -> %d): errata de la tabla provincial de Wikipedia; el valor corregido cierra con la tabla nacional y con los votos positivos" % (
                errata[r.Index][0], errata[r.Index][0] + errata[r.Index][1])
        out.append(dict(anio=y, fecha=fp.get(r.provincia, FECHA_DIP[y]), categoria="dip", provincia=r.provincia, fuerza=r.fuerza, bloque=blq,
                        votos=int(r.votos), pct=round(r.votos / r.pos * 100, 2), fuente_url=url, nota=nota, oficialismo_tipo=tipo,
                        agrupacion_wiki=re.sub(r"\s+", " ", re.sub(r"[\u200b]", "", r.bl)).strip() if isinstance(r.bl, str) else ""))
    tot = []
    for p, g in d.groupby("provincia"):
        s = g[g.fuerza.str.startswith("_")].drop_duplicates("fuerza").set_index("fuerza").votos
        suma = int(g[~g.fuerza.str.startswith("_")].votos.sum())
        nota = ""
        if "_POSITIVOS" in s and abs(suma - s["_POSITIVOS"]) / suma > 0.005:
            nota = "suma de listas (%d) difiere de 'votos positivos' de Wikipedia (%d); pct calculado sobre la suma de listas" % (suma, s["_POSITIVOS"])
        tot.append(dict(anio=y, categoria="dip", provincia=p, positivos=suma, blancos=s.get("_BLANCOS"), nulos=s.get("_NULOS"),
                        electores=s.get("_ELECTORES"), nota=nota))
    # referencia nacional de Wikipedia
    nac = {norm(n): (v, p) for _, n, v, p in bloques}
    ref = None
    if y in R:
        ref = next(((n, v, p) for _, n, v, p in bloques if norm(n).startswith("total") and re.search(R[y][0], norm(n))), None)
        if ref is None:
            ref = next(((n, v, p) for _, n, v, p in bloques if re.search(R[y][0], norm(n))), None)
    part = next((p for _, n, v, p in bloques if re.match(r"participacion|votantes registrados participacion|votantes registrados|total de votantes", norm(n)) and p and p < 100), None)
    if part is None:
        el = next((v for _, n, v, p in bloques if re.match(r"electores registrados|votantes registrados", norm(n))), None)
        bn = sum(v for _, n, v, p in bloques if re.match(r"votos (en blanco|nulos|anulados|impugnados|recurridos)", norm(n)))
        if el: part = round((int(f.votos.sum()) + bn) / el * 100, 2)
    return out, tot, dict(ref=ref, part=part, unres=[u for u in unres if not re.match(r"voto|partici|elector|votantes|diferencia|total", norm(u[1]))])


# ---------------------------------------------------------------- presidencial 2023 (Wikipedia)
def presi2023():
    titulo = "Elecciones presidenciales de Argentina de 2023"
    s = BeautifulSoup(wiki.page(titulo), "lxml")
    cands = [("Massa - Rossi (Unión por la Patria)", OFI, "nucleo"), ("Milei - Villarruel (La Libertad Avanza)", OPO, ""),
             ("Bullrich - Petri (Juntos por el Cambio)", OTR, ""), ("Schiaretti - Randazzo (Hacemos por Nuestro País)", OTR, ""),
             ("Bregman - Del Caño (Frente de Izquierda y de Trabajadores - Unidad)", OTR, "")]
    val = lambda t: wikiparse.num(t.split("!")[-1])
    for t in s.find_all("table"):
        rows = [r for r in t.find_all("tr") if r.find_parent("table") is t]
        hd = " ".join(c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"]))
        if not ("Massa" in hd and "Bullrich" in hd and "Provincia" in hd): continue
        out, tot, part = [], [], None
        for r in rows:
            cs = [c.get_text(" ", strip=True) for c in r.find_all(["th", "td"])]
            if len(cs) < 15: continue
            p = wikiparse.prov_of(cs[0])
            v = [val(cs[i]) for i in (1, 3, 5, 7, 9)]
            if p is None:
                if norm(cs[0]).startswith("total"): part = wikiparse.pct(cs[14])
                continue
            pos = sum(v)
            for (nom, blq, tipo), vv in zip(cands, v):
                out.append(dict(anio=2023, fecha="2023-10-22", categoria="presi", provincia=p, fuerza=nom, bloque=blq, votos=vv,
                                pct=round(vv / pos * 100, 2), fuente_url=wiki.url(titulo) + "#Resultados_por_distritos", nota="",
                                oficialismo_tipo=tipo, agrupacion_wiki=""))
            tot.append(dict(anio=2023, categoria="presi", provincia=p, positivos=pos, blancos=None, nulos=None, electores=None,
                            nota="blancos+nulos=%s; participación %s%%" % (val(cs[11]), cs[14])))
        return out, tot, part
    raise RuntimeError("no encontré la tabla por distrito de 2023")


def main():
    subprocess.run([sys.executable, os.path.join(ROOT, "src", "02a_presi_electorar.py")], check=True, stdout=subprocess.DEVNULL)
    pr = pd.read_csv(os.path.join(ROOT, "data", "interim", "presi_1983_2019.csv")).fillna("")
    pr["oficialismo_tipo"] = [("aliado" if "Boleta" in n else "nucleo") if b == OFI else "" for b, n in zip(pr.bloque, pr.nota)]
    pr["agrupacion_wiki"] = ""
    prt = pd.read_csv(os.path.join(ROOT, "data", "interim", "presi_1983_2019_totales.csv")); prt["nota"] = ""
    rows, tots, meta = [pr], [prt], {}
    o, t, part23 = presi2023(); rows.append(pd.DataFrame(o)); tots.append(pd.DataFrame(t))
    for y in sorted(FECHA_DIP):
        o, t, m = dip(y); rows.append(pd.DataFrame(o)); tots.append(pd.DataFrame(t)); meta[y] = m
    df = pd.concat(rows, ignore_index=True)
    df["provincia"] = pd.Categorical(df.provincia, PROVS)
    df = df.sort_values(["categoria", "anio", "provincia", "votos"], ascending=[False, True, True, False])
    cols = ["anio", "fecha", "categoria", "provincia", "fuerza", "bloque", "votos", "pct", "fuente_url", "nota", "oficialismo_tipo", "agrupacion_wiki"]
    df[cols].to_csv(os.path.join(OUT, "elecciones_nac_provincia.csv"), index=False)
    tt = pd.concat(tots, ignore_index=True)
    for c in ("blancos", "nulos", "electores"): tt[c] = pd.to_numeric(tt[c], errors="coerce").astype("Int64")
    tt.to_csv(os.path.join(OUT, "elecciones_nac_provincia_totales.csv"), index=False)

    # ------------------------------------------------------------ total país
    T = []
    arg = os.path.join(OUT, "electorar_definitivos", "arg_presi_gral%d.csv")
    for (cat, y), g in df.groupby(["categoria", "anio"], observed=True):
        tot = g.votos.sum()
        sh = lambda mask: round(g[mask].votos.sum() / tot * 100, 2)
        rec = dict(anio=y, fecha=(g.fecha.mode()[0] if cat == "dip" else g.fecha.iloc[0]), categoria=cat,
                   pct_oficialismo_nacional=sh(g.bloque == OFI) if y != 1983 else None,
                   pct_oficialismo_nucleo=sh((g.bloque == OFI) & (g.oficialismo_tipo == "nucleo")) if y != 1983 else None,
                   pct_principal_oposicion=sh(g.bloque == OPO) if y != 1983 else None,
                   pct_ucr_1983=sh(g.bloque == "UCR") if y == 1983 else None, pct_pj_1983=sh(g.bloque == "PJ") if y == 1983 else None,
                   nombre_oficialismo=PRESIDENTE[y][1], presidente_en_ejercicio=PRESIDENTE[y][0],
                   nombre_principal_oposicion="", participacion_pct=None, pct_oficialismo_wikipedia=None, n_provincias=g.provincia.nunique(),
                   fuente_url=g.fuente_url.iloc[0].split("#")[0].rsplit("/", 1)[0] if cat == "presi" and y < 2023 else g.fuente_url.iloc[0].split("#")[0], nota="")
        if cat == "presi":
            rec["nombre_principal_oposicion"] = {1989: "PJ-FREJUPO (Menem)", 1995: "Frepaso (Bordón)", 1999: "Alianza (De la Rúa)", 2003: "Menem (Frente por la Lealtad)",
                                                 2007: "Coalición Cívica (Carrió)", 2011: "FAP (Binner)", 2015: "Cambiemos (Macri)",
                                                 2019: "Frente de Todos (A. Fernández)", 2023: "La Libertad Avanza (Milei)"}.get(y, "")
            if y < 2023:
                a = pd.read_csv(arg % y); rec["participacion_pct"] = round(a.votos.sum() / a.electores.iloc[0] * 100, 2)
            else:
                rec["participacion_pct"] = part23
            if y == 1989: rec["nota"] = "Oficialismo = boletas UCR (32,4%) + CFI (4,6%), ambas con Angeloz presidente"
            if y == 1995: rec["nota"] = "Oficialismo = todas las boletas que llevaron Menem-Ruckauf (PJ + UCeDé y partidos provinciales)"
            if y == 2003: rec["nota"] = "PJ sin candidato único; oficialismo = Kirchner (apoyado por Duhalde). Oposición principal = Menem (más votado)"
        else:
            rec["nombre_principal_oposicion"] = OPO_NOMBRE.get(y, "")
            m = meta[y]
            rec["participacion_pct"] = m["part"]
            if m["ref"]: rec["pct_oficialismo_wikipedia"] = m["ref"][2]; rec["nota"] = "Ref. Wikipedia: '%s' = %s%%" % (re.sub(r"[\u200b]", "", m["ref"][0]).strip(), m["ref"][2])
            if g.fecha.nunique() > 1: rec["nota"] += " | Elecciones desdobladas: fechas por provincia entre %s y %s (ver columna fecha del archivo provincial)" % (g.fecha.min(), g.fecha.max())
        T.append(rec)
    T = pd.DataFrame(T).sort_values(["categoria", "anio"], ascending=[False, True])
    T.to_csv(os.path.join(OUT, "elecciones_nac_total.csv"), index=False)
    return df, T, meta


if __name__ == "__main__":
    df, T, meta = main()
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    print(T[["anio", "categoria", "pct_oficialismo_nacional", "pct_oficialismo_nucleo", "pct_principal_oposicion", "pct_oficialismo_wikipedia",
             "participacion_pct", "n_provincias"]].to_string(index=False))
