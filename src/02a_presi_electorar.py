"""Presidenciales 1983-2019 (1ra vuelta) por provincia, desde escrutinios definitivos de electorAr
(PoliticaArgentina/data_warehouse, copiados a data/raw/electorar_definitivos/).
Salida: data/interim/presi_1983_2019.csv (+ totales por provincia)."""
import os, re, glob, unicodedata
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "electorar_definitivos")
SRC = "https://github.com/PoliticaArgentina/data_warehouse/blob/master/electorAr/data/escrutinios_definitivos"
PRE = {"caba": "CABA", "pba": "Buenos Aires", "catamarca": "Catamarca", "chaco": "Chaco", "chubut": "Chubut", "cordoba": "Córdoba",
       "corrientes": "Corrientes", "erios": "Entre Ríos", "formosa": "Formosa", "jujuy": "Jujuy", "pampa": "La Pampa", "rioja": "La Rioja",
       "mendoza": "Mendoza", "misiones": "Misiones", "neuquen": "Neuquén", "rnegro": "Río Negro", "salta": "Salta", "sjuan": "San Juan",
       "sanluis": "San Luis", "scruz": "Santa Cruz", "sfe": "Santa Fe", "santiago": "Santiago del Estero", "tdf": "Tierra del Fuego", "tucuman": "Tucumán"}
FECHA = {1983: "1983-10-30", 1989: "1989-05-14", 1995: "1995-05-14", 1999: "1999-10-24", 2003: "2003-04-27", 2007: "2007-10-28",
         2011: "2011-10-23", 2015: "2015-10-25", 2019: "2019-10-27"}

def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()

# (regex oficialismo, regex oposición principal, nota oficialismo)
A95 = r"justicialista|frente de la esperanza|frente para el cambio|union de centro democratico|recuperacion etica|frente de los jubilados|renovador de salta|^federal$|accion chaquena|bloquista|movimiento popular jujeno"
RULES = {
    1983: (None, None),
    1989: (r"radical|confederacion federalista independiente", r"justicialista"),
    1995: (A95, r"solidario|frepaso|frente pais|frente grande|movimiento de izquierda"),
    1999: (r"duhalde", r"de la rua"),
    2003: (r"kirchner", r"menem"),
    2007: (r"kirchner", r"carrio"),
    2011: (r"kirchner", r"binner"),
    2015: (r"scioli", r"macri"),
    2019: (r"macri", r"fernandez"),
}
NOTA = {
    1989: {"confederacion federalista independiente": "Boleta CFI con Angeloz presidente (fórmula Angeloz-Guzmán); se suma al oficialismo UCR"},
    1995: {r"union de centro democratico|recuperacion etica|frente de los jubilados|renovador de salta|^federal$|accion chaquena|bloquista|movimiento popular jujeno":
           "Boleta aliada que llevó la fórmula Menem-Ruckauf (verificado: la suma de estas listas reproduce el total nacional de Menem con dif. <0,03%)"},
    2003: {"kirchner": "PJ sin candidato único; se toma a Kirchner (apoyado por el presidente Duhalde) como oficialismo"},
}

# --- Reparación 2011: en algunos archivos provinciales de electorAr los valores que terminaban en 0
# perdieron el/los cero(s) finales (p.ej. 107.710 -> 10771). Se detecta contra el escrutinio provisorio
# (data/processed/votos_depto_2003_2019.csv.gz) y se restituye el cero.
COD = {1: "CABA", 2: "Buenos Aires", 3: "Catamarca", 4: "Córdoba", 5: "Corrientes", 6: "Chaco", 7: "Chubut", 8: "Entre Ríos", 9: "Formosa",
       10: "Jujuy", 11: "La Pampa", 12: "La Rioja", 13: "Mendoza", 14: "Misiones", 15: "Neuquén", 16: "Río Negro", 17: "Salta", 18: "San Juan",
       19: "San Luis", 20: "Santa Cruz", 21: "Santa Fe", 22: "Santiago del Estero", 23: "Tucumán", 24: "Tierra del Fuego"}
KEY11 = ["victoria", "progresista", "desarrollo social", "compromiso federal", "frente popular", "izquierda", "coalicion civica"]
_dp = pd.read_csv(os.path.join(ROOT, "data", "processed", "votos_depto_2003_2019.csv.gz"), dtype={"lista": str})
_dp = _dp[(_dp.anio == 2011) & (_dp.categoria == "presi") & (_dp.turno == "gral")]
PROV11 = {}
for (c, nl), v in _dp.groupby(["codprov", "nombre_lista"]).votos.sum().items():
    k = next(k for k in KEY11 if k in norm(nl)); PROV11[(COD[int(c)], k)] = v
_bl = _dp.drop_duplicates(["codprov", "coddepto"]).groupby("codprov")[["blancos", "nulos"]].sum()
for c, r_ in _bl.iterrows():
    PROV11[(COD[int(c)], "blanco")] = r_.blancos; PROV11[(COD[int(c)], "nulo")] = r_.nulos
FIXED = []
def fix2011(prov, lista_norm, v):
    k = next((k for k in KEY11 + ["blanco", "nulo"] if k in lista_norm), None)
    p = PROV11.get((prov, k))
    if not p: return v
    for m in (10, 100, 1000):
        if abs(v - p) / p > 0.3 and abs(v * m - p) / p < 0.06:
            FIXED.append((prov, lista_norm[-30:], int(v), int(v * m), int(p))); return v * m
    return v

rows, tots = [], []
for y in FECHA:
    for f in sorted(glob.glob(os.path.join(RAW, f"*_presi_gral{y}.csv"))):
        pre = os.path.basename(f).split("_")[0]
        if pre in ("arg", "listas"): continue
        d = pd.read_csv(f); d = d[d.votos.notna() & d.lista.notna()]
        d["lista"] = d["lista"].astype(str).str.replace(".", " ", regex=False).str.replace(r"\s+", " ", regex=True).str.strip()
        n = d.lista.map(norm)
        if y == 2011:
            d["votos"] = [fix2011(PRE[pre], a, b) for a, b in zip(n, d.votos)]
        esp = n.str.contains(r"^votos? (?:en )?blancos?|^votos? nulos?|^votos? (?:recurridos|impugnados)")
        pos = d.loc[~esp, "votos"].sum()
        tots.append(dict(anio=y, categoria="presi", provincia=PRE[pre], positivos=int(pos),
                         blancos=int(d.loc[n.str.contains("blanco") & esp, "votos"].sum()),
                         nulos=int(d.loc[n.str.contains("nulo") & esp, "votos"].sum()),
                         electores=int(d.electores.iloc[0]) if "electores" in d else None))
        ofi, opo = RULES[y]
        for lista, nn, v in zip(d.lista[~esp], n[~esp], d.votos[~esp]):
            if y == 1983:
                b = "UCR" if "radical" in nn else "PJ" if "justicialista" in nn else "OTROS"
            else:
                b = "OFICIALISMO_NAC" if re.search(ofi, nn) else "OPOSICION_PRINCIPAL" if re.search(opo, nn) else "OTROS"
            nota = "voto corregido: cero final restituido (error de transcripción en la fuente)" if y == 2011 and any(
                fx[0] == PRE[pre] and fx[3] == int(v) for fx in FIXED) else ""
            for rx, t in NOTA.get(y, {}).items():
                if re.search(rx, nn) and b == "OFICIALISMO_NAC": nota = t
            rows.append(dict(anio=y, fecha=FECHA[y], categoria="presi", provincia=PRE[pre], fuerza=lista, bloque=b,
                             votos=int(v), pct=round(v / pos * 100, 2), fuente_url=f"{SRC}/{os.path.basename(f)}", nota=nota))
r = pd.DataFrame(rows)
os.makedirs(os.path.join(ROOT, "data", "interim"), exist_ok=True)
r.to_csv(os.path.join(ROOT, "data", "interim", "presi_1983_2019.csv"), index=False)
pd.DataFrame(tots).to_csv(os.path.join(ROOT, "data", "interim", "presi_1983_2019_totales.csv"), index=False)
if __name__ == "__main__":
    print("correcciones 2011:", FIXED)
    g = r.groupby(["anio", "bloque"]).votos.sum().unstack()
    print((g.div(g.sum(axis=1), axis=0) * 100).round(2))
    print(r.groupby("anio").provincia.nunique())
