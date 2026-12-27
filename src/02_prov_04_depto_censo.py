#!/usr/bin/env python3
"""Indicadores sociales por departamento/partido/comuna -> data/processed/depto_censo.csv

Base: shapefile INDEC Censo 2010 (pxdptodatosok.dbf; link = provincia 2 díg. + depto 3 díg.; 527 unidades).
Se agregan:
  - Censo 2010, cuadros definitivos por provincia (P1, P4, P7, H3, H4, H22, V2) -> se cruzan por NOMBRE (no traen código)
  - Censo 2022, cuadros por provincia con apertura por departamento (traen código 2022) -> se cruzan por nombre
    normalizado dentro de la provincia (los códigos 2022 difieren en CABA y algunos departamentos)
  - NBI Censo 2022 por departamento (Argendata/Fundar, extracción REDATAM)
Uso: python3 src/02_prov_04_depto_censo.py [ruta_al_dbf]
"""
import glob, os, re, sys, unicodedata
import numpy as np
import pandas as pd
import xlrd, openpyxl
from dbfread import DBF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "prov")
OUT = os.path.join(ROOT, "data", "processed")
DBF_DEFAULT = "/tmp/claude-0/s/102850938462/scratchpad/ext/indec/pxdptodatosok.dbf"
DBF_LOCAL = os.path.join(RAW, "indec", "pxdptodatosok.dbf")

COD2PROV = {"02": "CABA", "06": "Buenos Aires", "10": "Catamarca", "14": "Córdoba", "18": "Corrientes", "22": "Chaco",
            "26": "Chubut", "30": "Entre Ríos", "34": "Formosa", "38": "Jujuy", "42": "La Pampa", "46": "La Rioja",
            "50": "Mendoza", "54": "Misiones", "58": "Neuquén", "62": "Río Negro", "66": "Salta", "70": "San Juan",
            "74": "San Luis", "78": "Santa Cruz", "82": "Santa Fe", "86": "Santiago del Estero", "90": "Tucumán",
            "94": "Tierra del Fuego"}
F10 = {"CABA": "Caba", "Buenos Aires": "Buenos_Aires", "Córdoba": "Cordoba", "Entre Ríos": "Entre_Rios", "Neuquén": "Neuquen",
       "Río Negro": "Rio_Negro", "Tucumán": "Tucuman"}
F22 = {"CABA": "caba", "Buenos Aires": "bsas", "Catamarca": "catamarca", "Chaco": "chaco", "Chubut": "chubut", "Córdoba": "cordoba",
       "Corrientes": "corrientes", "Entre Ríos": "entrerios", "Formosa": "formosa", "Jujuy": "jujuy", "La Pampa": "lapampa",
       "La Rioja": "larioja", "Mendoza": "mendoza", "Misiones": "misiones", "Neuquén": "neuquen", "Río Negro": "rionegro",
       "Salta": "salta", "San Juan": "sanjuan", "San Luis": "sanluis", "Santa Cruz": "santacruz", "Santa Fe": "santafe",
       "Santiago del Estero": "santiago", "Tierra del Fuego": "tdf", "Tucumán": "tucuman"}

# equivalencias de nombre (normalizado) -> nombre normalizado en el dbf 2010, por provincia
ALIAS = {
    ("Buenos Aires", "coronel de marina l rosales"): "coronel de marina leonardo rosales",
    ("Buenos Aires", "coronel de marina leonardo rosales"): "coronel de marina leonardo rosales",
    ("Buenos Aires", "leandro n alem"): "leandro n alem",
    ("Chaco", "1 de mayo"): "1 de mayo", ("Chaco", "primero de mayo"): "1 de mayo",
    ("Chaco", "o higgins"): "o higgins", ("Chaco", "ohiggins"): "o higgins",
    ("Chaco", "mayor luis j fontana"): "mayor luis j fontana",
    ("Chaco", "12 de octubre"): "12 de octubre", ("Chaco", "doce de octubre"): "12 de octubre",
    ("Chaco", "2 de abril"): "2 de abril", ("Chaco", "dos de abril"): "2 de abril",
    ("Chaco", "25 de mayo"): "25 de mayo", ("Chaco", "9 de julio"): "9 de julio",
    ("Tierra del Fuego", "antartida argentina"): "antartida argentina",
    ("Río Negro", "norquinco"): "norquinco",
    ("La Rioja", "general juan f quiroga"): "general juan f quiroga",
    ("La Rioja", "general juan facundo quiroga"): "general juan f quiroga",
    ("La Rioja", "general angel v penaloza"): "general angel v penaloza",
    ("La Rioja", "angel vicente penaloza"): "general angel v penaloza",
    ("La Rioja", "coronel felipe varela"): "coronel felipe varela",
    ("Santiago del Estero", "juan f ibarra"): "juan f ibarra", ("Santiago del Estero", "juan felipe ibarra"): "juan f ibarra",
    ("San Luis", "libertador general san martin"): "libertador general san martin",
    ("San Luis", "juan martin de pueyrredon"): "la capital", ("San Luis", "la capital"): "la capital",
    ("Córdoba", "presidente roque saenz pena"): "presidente roque saenz pena",
    ("Jujuy", "doctor manuel belgrano"): "dr manuel belgrano", ("Jujuy", "dr manuel belgrano"): "dr manuel belgrano",
    ("Salta", "general jose de san martin"): "general jose de san martin",
    ("Tucumán", "juan bautista alberdi"): "juan b alberdi", ("Tucumán", "juan b alberdi"): "juan b alberdi",
    ("La Rioja", "general felipe varela"): "coronel felipe varela",
    ("La Rioja", "general ortiz de ocampo"): "general ocampo",
    ("Buenos Aires", "coronel de marina l rosales"): "coronel de marina leonardo rosales",
}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(\d+\)|\*", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def key(prov, name):
    n = norm(name)
    if prov == "CABA":
        m = re.search(r"(\d+)", n)
        if m:
            return f"comuna {int(m.group(1))}"
    return ALIAS.get((prov, n), n)


def num(x):
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace("\xa0", "")
    if s in ("", "-", "///", "///.", "."):
        return 0.0 if s == "-" else np.nan
    try:
        return float(s.replace(".", "").replace(",", ".")) if re.fullmatch(r"-?[\d.]+,\d+", s) else float(s)
    except ValueError:
        return np.nan


# ------------------------------------------------------------------ base 2010
dbf = DBF_LOCAL if os.path.exists(DBF_LOCAL) else (sys.argv[1] if len(sys.argv) > 1 else DBF_DEFAULT)
base = pd.DataFrame([dict(r) for r in DBF(dbf, encoding="utf-8")])
base["codprov"] = base.link.str[:2]
base["coddepto"] = base.link.str[2:]
base["provincia"] = base.codprov.map(COD2PROV)
base["nombre"] = base.departamen
base["k"] = [key(p, n) for p, n in zip(base.provincia, base.nombre)]
assert not base.duplicated(["provincia", "k"]).any(), base[base.duplicated(["provincia", "k"], keep=False)]
for c in ["personas", "hogares", "viv_part_h"]:
    base[c] = pd.to_numeric(base[c])
base = base.rename(columns={"personas": "pob_2010", "hogares": "hogares_2010"})[
    ["link", "codprov", "coddepto", "provincia", "nombre", "k", "pob_2010", "hogares_2010"]]
no_match = []


def filas_2010(cuadro, prov):
    f = os.path.join(RAW, "censo2010", f"{cuadro}-P_{F10.get(prov, prov.replace(' ', '_'))}.xls")
    sh = xlrd.open_workbook(f).sheet_by_index(0)
    return [sh.row_values(r) for r in range(sh.nrows)]


def tabla_simple(cuadro, cols):
    """cuadros con una fila por departamento. cols = {nombre: índice de columna}"""
    out = []
    for prov in COD2PROV.values():
        for r in filas_2010(cuadro, prov):
            n = r[0]
            if isinstance(n, float):
                n = str(int(n))
            n = str(n).strip()
            if not n or norm(n) in ("total",) or len(r) <= max(cols.values()):
                continue
            vals = [r[i] for i in cols.values()]
            if not all(isinstance(v, (int, float)) for v in vals[:1]):
                continue
            if n.startswith(("Cuadro", "Fuente", "Nota", "(")) or re.match(r"^(Departamento|Partido|Comuna)$", n):
                continue
            out.append({"provincia": prov, "k": key(prov, n), "_n": n, **{c: num(v) for c, v in zip(cols, vals)}})
    d = pd.DataFrame(out)
    assert not d.duplicated(["provincia", "k"]).any(), (cuadro, d[d.duplicated(["provincia", "k"], keep=False)])
    m = d.merge(base[["provincia", "k"]], how="left", indicator=True)
    for _, x in m[m._merge == "left_only"].iterrows():
        no_match.append((cuadro, x.provincia, x._n))
    return d.drop(columns="_n")


p1 = tabla_simple("P1", {"pob_2001": 1, "pob_2010_p1": 2})
p7 = tabla_simple("P7", {"pob10mas_2010": 1, "analfabetos_2010": 5})
h3 = tabla_simple("H3", {"hog_h3": 1, "hog_sin_descarga": 3})
h4 = tabla_simple("H4", {"hog_h4": 1, "heladera_si": 2, "compu_si": 4, "celular_si": 6, "tel_linea_si": 8})
# H22 tiene dos diseños de columnas según la provincia (Sí/No vs Sí/No/columna vacía): se ubican por el encabezado.
h22 = []
for prov in COD2PROV.values():
    rows = filas_2010("H22", prov)
    hdr = next(r for r in rows if any(str(x).startswith("Pavimento") for x in r))
    ix = {n: next(i for i, x in enumerate(hdr) if str(x).startswith(t)) for n, t in
          {"recoleccion_si": "Recolección", "transporte_si": "Transporte", "pavimento_si": "Pavimento", "alumbrado_si": "Alumbrado"}.items()}
    sub = rows[rows.index(hdr) + 1]
    assert all(str(sub[i]).strip() == "Sí" for i in ix.values()), (prov, sub)
    for r in rows[rows.index(hdr) + 2:]:
        n = str(int(r[0])) if isinstance(r[0], float) else str(r[0]).strip()
        if n and norm(n) != "total" and isinstance(r[1], (int, float)):
            h22.append({"provincia": prov, "k": key(prov, n), "hog_h22": num(r[1]), **{c: num(r[i]) for c, i in ix.items()}})
h22 = pd.DataFrame(h22)
assert not h22.duplicated(["provincia", "k"]).any()

# V2: bloque de 3 filas (Viviendas / Hogares / Población) por departamento
v2 = []
for prov in COD2PROV.values():
    rows = filas_2010("V2", prov)
    for i, r in enumerate(rows[:-2]):
        n = r[0]
        if isinstance(n, float):
            n = str(int(n))
        n = str(n).strip()
        if n and norm(n) != "total" and str(rows[i + 1][0]).strip() == "Viviendas" and str(rows[i + 2][0]).strip() == "Hogares":
            h = rows[i + 2]
            v2.append({"provincia": prov, "k": key(prov, n), "hog_v2": num(h[1]), "hog_rancho": num(h[3]), "hog_casilla": num(h[4]),
                       "hog_depto": num(h[5])})
v2 = pd.DataFrame(v2)

d = base.copy()
for t in (p1, p7, h3, h4, h22, v2):
    d = d.merge(t, how="left", on=["provincia", "k"])
d["pob_var_2001_2010_pct"] = (d.pob_2010 / d.pob_2001 - 1) * 100
d["c2010_pct_analfabetos_10mas"] = d.analfabetos_2010 / d.pob10mas_2010 * 100
d["c2010_pct_hog_sin_descarga_agua"] = d.hog_sin_descarga / d.hog_h3 * 100
d["c2010_pct_hog_computadora"] = d.compu_si / d.hog_h4 * 100
d["c2010_pct_hog_sin_heladera"] = (1 - d.heladera_si / d.hog_h4) * 100
d["c2010_pct_hog_celular"] = d.celular_si / d.hog_h4 * 100
d["c2010_pct_hog_tel_linea"] = d.tel_linea_si / d.hog_h4 * 100
d["c2010_pct_hog_pavimento"] = d.pavimento_si / d.hog_h22 * 100
d["c2010_pct_hog_recoleccion_residuos"] = d.recoleccion_si / d.hog_h22 * 100
d["c2010_pct_hog_transporte_publico"] = d.transporte_si / d.hog_h22 * 100
d["c2010_pct_hog_alumbrado_publico"] = d.alumbrado_si / d.hog_h22 * 100
d["c2010_pct_hog_rancho_casilla"] = (d.hog_rancho + d.hog_casilla) / d.hog_v2 * 100
d["c2010_pct_hog_en_departamento"] = d.hog_depto / d.hog_v2 * 100

# ------------------------------------------------------------------ Censo 2022
def f22(prov, tema):
    g = glob.glob(os.path.join(RAW, "censo2022", f"c2022_{F22[prov]}_{tema}_*.xlsx"))
    assert len(g) == 1, (prov, tema, g)
    return openpyxl.load_workbook(g[0], read_only=True, data_only=True)


def hoja_datos(wb):
    return [ws for ws in wb.worksheets if not norm(ws.title).startswith(("caratula", "indice"))]


def tabla_cod(tema, cols):
    """cuadros 2022 con una fila por departamento y código en la primera columna."""
    out = []
    for prov in COD2PROV.values():
        ws = hoja_datos(f22(prov, tema))[0]
        for r in ws.iter_rows(values_only=True):
            c = str(r[0]).strip() if r[0] is not None else ""
            if re.fullmatch(r"\d{4,5}", c):
                c = c.zfill(5)
                out.append({"provincia": prov, "link_2022": c, "nombre_2022": str(r[1]).strip(), "k": key(prov, r[1]),
                            **{n: num(r[i]) for n, i in cols.items()}})
    return pd.DataFrame(out)


e2 = tabla_cod("est_c2", {"superficie_km2": 2, "pob_2022": 3})
sal = tabla_cod("salud_c1", {"pobvp_2022": 2, "con_os_prepaga": 3, "sin_cobertura": 5})
act = tabla_cod("actividad_economica_c1", {"pob14mas": 2, "pea": 3, "ocupados": 4, "desocupados": 5})
c22 = e2.merge(sal.drop(columns=["nombre_2022", "k"]), on=["provincia", "link_2022"], how="outer").merge(
    act.drop(columns=["nombre_2022", "k"]), on=["provincia", "link_2022"], how="outer")


def titulo_depto(ws_rows):
    t = " ".join(str(x) for x in ws_rows[1] if x) if len(ws_rows) > 1 else ""
    t = t.replace("\xa0", " ")
    m = re.search(r",\s*(?:departamento|partido|comuna)\s+(.+?)\.\s+(?:Poblaci|Total|Hogares|Viviendas)", t, flags=re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r",\s*(Comuna\s+\d+)\.", t, flags=re.I)
    return m.group(1) if m else None


ORDEN22 = {p: e2[e2.provincia == p].k.tolist() for p in COD2PROV.values()}
titulo_distinto = []


def hojas_depto(prov, tema):
    """Devuelve [(k_depto, nombre_en_titulo, filas)] para las hojas por departamento, asignadas por el NOMBRE del título.
    Si un título está repetido (errata de INDEC, p.ej. 'Tres de Febrero' dos veces en Buenos Aires), la primera aparición
    conserva el nombre y la segunda se asigna al único departamento de la provincia que quedó sin hoja."""
    hs = []
    for ws in hoja_datos(f22(prov, tema)):
        R = list(ws.iter_rows(values_only=True))
        dep = titulo_depto(R)
        if dep is not None:
            hs.append((dep, R))
    orden = ORDEN22[prov]
    ks = [key(prov, dep) for dep, _ in hs]
    desconocidos = [k for k in ks if k not in orden]
    assert not desconocidos, (prov, tema, desconocidos)
    vistos, rep = set(), []
    for i, k in enumerate(ks):
        if k in vistos:
            rep.append(i)
        vistos.add(k)
    libres = [k for k in orden if k not in vistos]
    if rep:
        assert len(rep) == 1 and len(libres) == 1, (prov, tema, [ks[i] for i in rep], libres)
        titulo_distinto.append((tema, prov, hs[rep[0]][0], libres[0]))
        ks[rep[0]] = libres[0]
    return [(k, dep, R) for k, (dep, R) in zip(ks, hs)]


edu, hog, ram = [], [], []
EDADES25 = {"25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70-74", "75-79", "80-84", "85-89",
            "90-94", "95-99", "100 y más", "80 y más", "85 y más", "90 y más", "95 y más"}
for prov in COD2PROV.values():
    # --- educación (cuadro 3): máximo nivel alcanzado, población 25+
    for kdep, dep, R in hojas_depto(prov, "educacion_c3"):
        h3_ = [str(x).strip() if x else "" for x in R[3]]
        ix = {n: next(i for i, x in enumerate(h3_) if x.startswith(n)) for n in
              ["Sin instrucción", "Primario", "EGB", "Secundario", "Polimodal", "Terciario", "Universitario", "Posgrado"]}
        a = dict(pob25=0, sec_comp_omas=0, sup_comp=0, univ_comp=0)
        n_ed = 0
        for r in R[5:]:
            if r[0] and norm(r[0]).startswith(("mujer", "varon")):
                break           # solo bloque "Total" de sexo
            ed = str(r[1]).strip() if r[1] is not None else ""
            if ed in EDADES25:
                n_ed += 1
                v = lambda i: (num(r[i]) if not np.isnan(num(r[i])) else 0.0)
                a["pob25"] += v(2)
                a["sec_comp_omas"] += v(ix["Secundario"] + 2) + v(ix["Polimodal"] + 2) + v(ix["Terciario"]) + v(ix["Universitario"]) + v(ix["Posgrado"])
                a["sup_comp"] += v(ix["Terciario"] + 2) + v(ix["Universitario"] + 2) + v(ix["Posgrado"])
                a["univ_comp"] += v(ix["Universitario"] + 2) + v(ix["Posgrado"])
        assert n_ed >= 12, (prov, dep, n_ed)
        edu.append({"provincia": prov, "k": kdep, **a})
    # --- hogares (cuadro 7): internet y computadora
    for kdep, dep, R in hojas_depto(prov, "hogares_c7"):
        t = next(r for r in R if r[0] and str(r[0]).strip() == "Total")
        hog.append({"provincia": prov, "k": kdep, "hog22": num(t[1]), "hog22_internet": num(t[2]),
                    "hog22_compu": num(t[3]) + num(t[6])})
    # --- ocupados por rama (cuadro 6)
    for kdep, dep, R in hojas_depto(prov, "actividad_economica_c6"):
        a = {"ocup_tot": np.nan, "ocup_agro": 0.0, "ocup_minas": 0.0, "ocup_industria": 0.0, "ocup_admpub": 0.0, "ocup_ens_salud": 0.0}
        for r in R[4:]:
            if r[0] and str(r[0]).strip() == "Total":
                a["ocup_tot"] = num(r[2])
                continue
            if r[0] and norm(r[0]).startswith(("mujer", "varon")):
                break
            rama = norm(r[1]) if r[1] else ""
            v = num(r[2]) if r[1] else np.nan
            if np.isnan(v):
                continue
            if rama.startswith("agricultura"): a["ocup_agro"] += v
            elif rama.startswith("explotacion de minas"): a["ocup_minas"] += v
            elif rama.startswith("industria manufacturera"): a["ocup_industria"] += v
            elif rama.startswith("administracion publica"): a["ocup_admpub"] += v
            elif rama.startswith(("ensenanza", "salud humana", "servicios de salud", "servicios sociales y de salud")): a["ocup_ens_salud"] += v
        ram.append({"provincia": prov, "k": kdep, **a})

edu, hog, ram = pd.DataFrame(edu), pd.DataFrame(hog), pd.DataFrame(ram)
for t, n in ((edu, "edu"), (hog, "hog"), (ram, "ram")):
    assert not t.duplicated(["provincia", "k"]).any(), (n, t[t.duplicated(["provincia", "k"], keep=False)])
c22 = c22.merge(edu, how="left", on=["provincia", "k"]).merge(hog, how="left", on=["provincia", "k"]).merge(ram, how="left", on=["provincia", "k"])
c22["densidad_2022_hab_km2"] = c22.pob_2022 / c22.superficie_km2
c22["c2022_pct_pob_sin_cobertura_salud"] = c22.sin_cobertura / c22.pobvp_2022 * 100
c22["c2022_tasa_actividad_14mas"] = c22.pea / c22.pob14mas * 100
c22["c2022_tasa_desocup"] = c22.desocupados / c22.pea * 100
c22["c2022_pct_25mas_secundario_completo_omas"] = c22.sec_comp_omas / c22.pob25 * 100
c22["c2022_pct_25mas_superior_completo"] = c22.sup_comp / c22.pob25 * 100
c22["c2022_pct_25mas_universitario_completo"] = c22.univ_comp / c22.pob25 * 100
c22["c2022_pct_hog_internet"] = c22.hog22_internet / c22.hog22 * 100
c22["c2022_pct_hog_computadora"] = c22.hog22_compu / c22.hog22 * 100
for s in ["agro", "minas", "industria", "admpub", "ens_salud"]:
    c22[f"c2022_pct_ocup_{s}"] = c22[f"ocup_{s}"] / c22.ocup_tot * 100

# NBI 2022 (Argendata/Fundar, REDATAM) -- viene con código 2022
nbi = pd.read_csv(os.path.join(RAW, "argendata", "ESTPRO__densidad_nbi.csv"))
nbi["link_2022"] = nbi.id_depto.astype(int).astype(str).str.zfill(5)
c22 = c22.merge(nbi[["link_2022", "porcentaje_hogares_con_nbi"]].rename(columns={"porcentaje_hogares_con_nbi": "c2022_pct_nbi"}),
                how="left", on="link_2022")

# agregado provincial de conteos del Censo 2022 (insumo de provincia_estructura.csv)
agg = c22.groupby("provincia")[["pob_2022", "superficie_km2", "pobvp_2022", "sin_cobertura", "pob14mas", "pea", "ocupados", "desocupados",
                                "pob25", "sec_comp_omas", "sup_comp", "univ_comp", "hog22", "hog22_internet", "hog22_compu",
                                "ocup_tot", "ocup_agro", "ocup_minas", "ocup_industria", "ocup_admpub", "ocup_ens_salud"]].sum(min_count=1)
agg.reset_index().to_csv(os.path.join(OUT, "censo2022_provincia_conteos.csv"), index=False)

keep22 = ["provincia", "k", "link_2022", "nombre_2022", "pob_2022", "superficie_km2", "densidad_2022_hab_km2"] + \
         [c for c in c22.columns if c.startswith("c2022_")]
m = c22[keep22].merge(base[["provincia", "k"]], how="left", on=["provincia", "k"], indicator=True)
sin_2010 = m[m._merge == "left_only"][["provincia", "link_2022", "nombre_2022", "pob_2022"]]
d = d.merge(c22[keep22], how="left", on=["provincia", "k"])
d["densidad_2010_hab_km2"] = d.pob_2010 / d.superficie_km2

cols = ["codprov", "coddepto", "link", "provincia", "nombre", "pob_2001", "pob_2010", "hogares_2010", "pob_var_2001_2010_pct",
        "superficie_km2", "densidad_2010_hab_km2"] + [c for c in d.columns if c.startswith("c2010_")] + \
       ["link_2022", "nombre_2022", "pob_2022", "densidad_2022_hab_km2"] + [c for c in d.columns if c.startswith("c2022_")]
out = d[cols].sort_values("link")
num_c = out.select_dtypes("number").columns
out[num_c] = out[num_c].round(3)
out.to_csv(os.path.join(OUT, "depto_censo.csv"), index=False)

print("filas:", len(out))
print("títulos 2022 repetidos, reasignados al departamento sin hoja:", sorted(set(titulo_distinto)))
print("no-match cuadros 2010:", sorted(set(no_match)))
print("deptos 2022 sin equivalente 2010:\n", sin_2010.to_string(index=False))
print("deptos 2010 sin datos 2022:\n", out[out.link_2022.isna()][["link", "provincia", "nombre"]].to_string(index=False))
print(out.notna().sum().to_string())
