#!/usr/bin/env python3
"""Arma data/processed/panel_provincia_anual.csv (provincia x año, 1983-2026) y archivos auxiliares.

Insumos (ver 02_prov_01_descarga_series.py y 02_prov_02_descarga_indec.py):
  - CEPAL-MECON VAB provincial base 2004 (2004-2024)            -> crecimiento real del PBG
  - Argendata/Fundar benchmarks VAB provincial (1975/86/93/2004) -> tasa media anualizada entre benchmarks
  - EPH puntual 1974-2003 y continua 2003+ por aglomerado        -> desocupación / empleo
  - Pobreza EPH por aglomerado (puntual 2001-2003, continua 2003+)
  - SIPA asalariados registrados privados por provincia 2009+; INDEC puestos/remuneraciones 2006-2014
  - IPC provinciales (CABA, Córdoba, Mendoza, Neuquén, San Luis, Santa Fe, Tucumán)
  - Exportaciones por provincia 1993-2024

Salidas:
  data/processed/panel_provincia_anual.csv
  data/processed/eph_provincia_semestral.csv   (provincia x año x semestre; para alinear con fechas electorales)
  data/processed/eph_aglomerado_semestral.csv  (aglomerado x año x semestre)
  data/processed/ipc_provincial_anual.csv
  data/processed/pbg_sectores_provincia_anual.csv (VAB por gran sector, 2004-2024)
"""
import glob, os
import numpy as np
import pandas as pd
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "prov")
OUT = os.path.join(ROOT, "data", "processed")
os.makedirs(OUT, exist_ok=True)

PROVS = ["Buenos Aires", "CABA", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes", "Entre Ríos", "Formosa",
         "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro", "Salta", "San Juan",
         "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán"]
ANIOS = list(range(1983, 2027))


def sspm(k):
    f = glob.glob(os.path.join(RAW, "sspm", f"{k}__*.csv"))[0]
    d = pd.read_csv(f)
    d["indice_tiempo"] = pd.to_datetime(d["indice_tiempo"])
    return d.set_index("indice_tiempo")


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return " ".join(s.replace("_", " ").replace("-", " ").split())


SLUG = {norm(p): p for p in PROVS}
SLUG.update({"ciudad de buenos aires": "CABA", "ciudad autonoma de buenos aires": "CABA", "capital federal": "CABA",
             "provincia buenos aires": "Buenos Aires", "santiago estero": "Santiago del Estero",
             "tierra fuego": "Tierra del Fuego", "tierra del fuego, antartida e islas del atlantico sur": "Tierra del Fuego"})

# ---------------------------------------------------------------- A. PBG (CEPAL)
SHEET2PROV = {"Ciudad_de_Buenos_Aires": "CABA", "Buenos_Aires": "Buenos Aires", "Catamarca": "Catamarca", "Cordoba": "Córdoba",
              "Corrientes": "Corrientes", "Chaco": "Chaco", "Chubut": "Chubut", "Entre_Rios": "Entre Ríos", "Formosa": "Formosa",
              "Jujuy": "Jujuy", "La_Pampa": "La Pampa", "La_Rioja": "La Rioja", "Mendoza": "Mendoza", "Misiones": "Misiones",
              "Neuquen": "Neuquén", "Rio_Negro": "Río Negro", "Salta": "Salta", "San_Juan": "San Juan", "San_Luis": "San Luis",
              "Santa_Cruz": "Santa Cruz", "Santa_Fe": "Santa Fe", "Santiago_del_Estero": "Santiago del Estero",
              "Tucuman": "Tucumán", "Tierra_del_Fuego": "Tierra del Fuego"}


def gran_sector(i):
    """i = posición (0-51) de la rama en la hoja provincial del anexo CEPAL."""
    if i <= 2: return "agro_pesca"            # agricultura/ganadería, silvicultura, pesca
    if i == 3: return "hidrocarburos"         # extracción de carbón, petróleo crudo y gas natural
    if i == 4: return "mineria"               # minerales metalíferos y otras minas y canteras
    if i <= 28: return "industria"            # 24 ramas manufactureras
    if i <= 31: return "egas"                 # electricidad, gas y agua
    if i == 32: return "construccion"
    if i <= 35: return "comercio_hoteles"
    if i <= 37: return "transporte_comunic"
    if i <= 42: return "finanzas_inmob"
    if i in (43, 44, 46): return "sector_publico"   # adm. pública y defensa, enseñanza pública, salud pública
    return "serv_privados_soc"                # enseñanza/salud privadas, otros servicios, serv. doméstico


def leer_cepal():
    wb = openpyxl.load_workbook(os.path.join(RAW, "cepal", "Jurisdiccion_52sectores.xlsx"), read_only=True, data_only=True)
    rows = []
    for sh, prov in SHEET2PROV.items():
        r = list(wb[sh].iter_rows(values_only=True))
        hdr = next(i for i, x in enumerate(r) if x[1] and str(x[1]).startswith("Sector de actividad"))
        years = [int(str(y)[:4]) for y in r[hdr][2:] if y is not None]
        body = r[hdr + 1: hdr + 53]
        assert str(r[hdr + 53][1]).startswith("VAB a precios"), (sh, r[hdr + 53][1])
        assert str(body[0][1]).startswith("Agricultura") and str(body[3][1]).startswith("Extracción de carbón") \
            and str(body[43][1]).startswith("Administración pública") and str(body[44][1]).startswith("Enseñanza pública") \
            and str(body[46][1]).startswith("Salud pública") and str(body[32][1]).startswith("Construcción"), sh
        for i, x in enumerate(body):
            for y, v in zip(years, x[2:2 + len(years)]):
                rows.append((prov, y, i, str(x[1]).strip(), gran_sector(i), float(v or 0)))
        tot = r[hdr + 53]
        for y, v in zip(years, tot[2:2 + len(years)]):
            rows.append((prov, y, 99, "TOTAL", "total", float(v)))
    return pd.DataFrame(rows, columns=["provincia", "anio", "i", "rama", "gran_sector", "vab"])


cep = leer_cepal()
sec = cep[cep.i < 99].groupby(["provincia", "anio", "gran_sector"]).vab.sum().unstack()
tot = cep[cep.i == 99].set_index(["provincia", "anio"]).vab
assert np.allclose(sec.sum(axis=1), tot.reindex(sec.index), rtol=1e-6)
sec.columns = ["vab_" + c for c in sec.columns]
sec["vab_total"] = tot
sec.reset_index().round(4).to_csv(os.path.join(OUT, "pbg_sectores_provincia_anual.csv"), index=False)

panel = pd.MultiIndex.from_product([PROVS, ANIOS], names=["provincia", "anio"]).to_frame(index=False).set_index(["provincia", "anio"])
panel["pbg_real_mill_2004"] = tot
g = tot.groupby(level=0).pct_change() * 100
panel["pbg_var_real"] = g
panel["pbg_fuente"] = np.where(panel.pbg_real_mill_2004.notna(), "CEPAL-MECON base 2004 (espejo GitHub)", "")
panel["pbg_dato_preliminar"] = np.where(panel.index.get_level_values("anio") >= 2023, 1, 0) * panel.pbg_real_mill_2004.notna()
# crecimiento del VAB excluyendo hidrocarburos y minería (más cercano a la actividad que percibe el votante)
nx = (sec.vab_total - sec.vab_hidrocarburos - sec.vab_mineria)
panel["pbg_var_real_sin_mineria_hidrocarb"] = nx.groupby(level=0).pct_change() * 100
panel["pbg_part_nacional_pct"] = (tot / tot.groupby(level=1).transform("sum") * 100)

# benchmarks históricos (Argendata/Fundar): tasa media anualizada entre años benchmark -- NO es dato anual
bm = pd.read_csv(os.path.join(RAW, "argendata", "CRECIM__provincia_part_vab.csv"))
bm = bm[bm.anio.isin([1975, 1986, 1993, 2004])].pivot(index="geonombreFundar", columns="anio", values="vab")
assert set(bm.index) == set(PROVS)
for a, b in [(1975, 1986), (1986, 1993), (1993, 2004)]:
    r = ((bm[b] / bm[a]) ** (1 / (b - a)) - 1) * 100
    for y in range(max(a + 1, 1983), b + 1):
        if y <= 2004:
            panel.loc[[(p, y) for p in PROVS], "pbg_var_media_benchmark"] = r.reindex(PROVS).values
            panel.loc[[(p, y) for p in PROVS], "pbg_benchmark_tramo"] = f"{a}-{b}"

# ---------------------------------------------------------------- B. EPH desocupación / empleo
# (provincia, es_principal) por columna-aglomerado
AGLO_PUNTUAL = {
    "ciudad_buenos_aires": ("CABA", 1), "partidos_del_conurbano": ("Buenos Aires", 1),
    "provincia_buenos_aires_gran_la_plata": ("Buenos Aires", 0), "provincia_buenos_aires_bahia_blanca_cerri": ("Buenos Aires", 0),
    "provincia_buenos_aires_mar_del_plata_batan": ("Buenos Aires", 0),
    "buenos_aires_santa_fe_san_nicolas_villa_constitucion": ("Buenos Aires", 0),
    "provincia_catamarca_gran_catamarca": ("Catamarca", 1), "provincia_cordoba_gran_cordoba": ("Córdoba", 1),
    "provincia_cordoba_rio_cuarto": ("Córdoba", 0), "provincia_corrientes_corrientes": ("Corrientes", 1),
    "provincia_chaco_gran_resistencia": ("Chaco", 1), "provincia_chubut_comodoro_rivadavia_rada_tilly": ("Chubut", 1),
    "chubut_rawson_trelew": ("Chubut", 0), "provincia_entre_rios_gran_parana": ("Entre Ríos", 1),
    "provincia_entre_rios_concordia": ("Entre Ríos", 0), "provincia_formosa_formosa": ("Formosa", 1),
    "provincia_jujuy_san_salvador_jujuy_palpala": ("Jujuy", 1), "provincia_la_pampa_santa_rosa_toay": ("La Pampa", 1),
    "provincia_la_rioja_la_rioja": ("La Rioja", 1), "provincia_mendoza_gran_mendoza": ("Mendoza", 1),
    "provincia_misiones_posadas": ("Misiones", 1), "provincia_neuquen_nuequen_plottier": ("Neuquén", 1),
    "rio_negro_buenos_aires_viedma_carmen_patagones": ("Río Negro", 1), "provincia_salta_salta": ("Salta", 1),
    "provincia_san_juan_gran_san_juan": ("San Juan", 1), "provincia_san_luis_san_luis_el_chorrillo": ("San Luis", 1),
    "provincia_santa_cruz_rio_gallegos": ("Santa Cruz", 1), "provincia_santa_fe_gran_rosario": ("Santa Fe", 1),
    "provincia_santa_fe_gran_santa_fe": ("Santa Fe", 0),
    "provincia_santiago_del_estero_santiago_del_estero_la_banda": ("Santiago del Estero", 1),
    "provincia_tierra_del_fuego_ushuaia_rio_grande": ("Tierra del Fuego", 1),
    "provincia_tucuman_gran_san_martin_tucuman_tafi_viejo": ("Tucumán", 1),
}
AGLO_CONT = {  # sufijo de columna en EPH continua / pobreza (clave normalizada por prefijo)
    "caba": ("CABA", 1), "partidos_gba": ("Buenos Aires", 1), "gran_la_plata": ("Buenos Aires", 0),
    "bahia_blanca": ("Buenos Aires", 0), "mar_del_plata": ("Buenos Aires", 0), "san_nicolas": ("Buenos Aires", 0),
    "gran_catamarca": ("Catamarca", 1), "gran_cordoba": ("Córdoba", 1), "rio_cuarto": ("Córdoba", 0),
    "corrientes": ("Corrientes", 1), "gran_resistencia": ("Chaco", 1), "comodoro_rivadavia": ("Chubut", 1),
    "rawson_trelew": ("Chubut", 0), "gran_parana": ("Entre Ríos", 1), "concordia": ("Entre Ríos", 0),
    "formosa": ("Formosa", 1), "jujuy": ("Jujuy", 1), "santa_rosa": ("La Pampa", 1), "la_rioja": ("La Rioja", 1),
    "gran_mendoza": ("Mendoza", 1), "posadas": ("Misiones", 1), "neuquen": ("Neuquén", 1),
    "viedma_carmen_patagones": ("Río Negro", 1), "salta": ("Salta", 1), "gran_san_juan": ("San Juan", 1),
    "san_luis": ("San Luis", 1), "rio_gallegos": ("Santa Cruz", 1), "gran_rosario": ("Santa Fe", 1),
    "gran_santa_fe": ("Santa Fe", 0), "santiago_del_estero": ("Santiago del Estero", 1),
    "ushuaia_rio_grande": ("Tierra del Fuego", 1), "gran_tucuman": ("Tucumán", 1),
}
POB_ALIAS = {"partidos_gran_buenos_aires": "partidos_gba", "san_luis_el_chorrillo": "san_luis",
             "gran_tucuman_tafi_viejo": "gran_tucuman", "jujuy_palpala": "jujuy", "santiago_estero_la_banda": "santiago_del_estero",
             "mar_plata_batan": "mar_del_plata", "bahia_blanca_cerri": "bahia_blanca", "santa_rosa_toay": "santa_rosa",
             "san_nicolas_villa_constitucion": "san_nicolas", "comodoro_rivadavia_rada_tilly": "comodoro_rivadavia",
             "neuquen_plottier": "neuquen"}


def largo_puntual(k, var):
    d = sspm(k).replace(0, np.nan)
    d = d[[c for c in d.columns if c in AGLO_PUNTUAL]]
    assert len(d.columns) == len(AGLO_PUNTUAL), set(AGLO_PUNTUAL) - set(d.columns)
    l = d.stack().dropna().rename(var).reset_index()
    l.columns = ["fecha", "aglomerado", var]
    l["anio"] = l.fecha.dt.year
    l["semestre"] = np.where(l.fecha.dt.month <= 6, 1, 2)     # onda mayo = 1, onda octubre = 2
    l["provincia"] = l.aglomerado.map(lambda a: AGLO_PUNTUAL[a][0])
    l["principal"] = l.aglomerado.map(lambda a: AGLO_PUNTUAL[a][1])
    l["aglomerado"] = l.aglomerado.str.replace("provincia_", "")
    return l.drop(columns="fecha")


def largo_continua(k, var, prefijo):
    d = sspm(k).replace(0, np.nan)
    cols = {c: c.replace(prefijo, "") for c in d.columns if c.replace(prefijo, "") in AGLO_CONT}
    assert len(cols) == len(AGLO_CONT), set(AGLO_CONT) - set(cols.values())
    d = d[list(cols)].rename(columns=cols)
    l = d.stack().dropna().rename(var).reset_index()
    l.columns = ["fecha", "aglomerado", var]
    l["anio"] = l.fecha.dt.year
    l["trimestre"] = l.fecha.dt.quarter
    l["semestre"] = np.where(l.trimestre <= 2, 1, 2)
    l["provincia"] = l.aglomerado.map(lambda a: AGLO_CONT[a][0])
    l["principal"] = l.aglomerado.map(lambda a: AGLO_CONT[a][1])
    return l.drop(columns="fecha")


pu = largo_puntual("343.1", "desocup").merge(largo_puntual("342.1", "empleo"), how="outer",
                                             on=["aglomerado", "anio", "semestre", "provincia", "principal"])
pu = pu[(pu.anio <= 2002)]          # 2003 se toma de la EPH continua (onda mayo 2003 queda en el raw)
pu["eph_fuente"] = "puntual"
pu["n_trim"] = 1
co = largo_continua("45.2", "desocup", "eph_continua_tasa_desempleo_total_").merge(
    largo_continua("44.2", "empleo", "eph_continua_tasa_empleo_total_"), how="outer",
    on=["aglomerado", "anio", "trimestre", "semestre", "provincia", "principal"])
co_s = co.groupby(["aglomerado", "provincia", "principal", "anio", "semestre"]).agg(
    desocup=("desocup", "mean"), empleo=("empleo", "mean"), n_trim=("desocup", "count")).reset_index()
co_s["eph_fuente"] = "continua"
ag = pd.concat([pu, co_s], ignore_index=True)
ag[["desocup", "empleo"]] *= 100
ag = ag[ag.anio.between(1974, 2026)].sort_values(["provincia", "aglomerado", "anio", "semestre"])
ag["flag_indec_intervenido"] = ag.anio.between(2007, 2015).astype(int)
ag.round(3).to_csv(os.path.join(OUT, "eph_aglomerado_semestral.csv"), index=False)


def a_provincia(df, keys):
    pr = df[df.principal == 1].groupby(keys).agg(desocup_princ=("desocup", "mean"), empleo_princ=("empleo", "mean"))
    me = df.groupby(keys).agg(desocup_media=("desocup", "mean"), empleo_media=("empleo", "mean"),
                              eph_n_aglomerados=("aglomerado", "nunique"), eph_fuente=("eph_fuente", "first"))
    return me.join(pr)


sem = a_provincia(ag, ["provincia", "anio", "semestre"]).reset_index()
sem["flag_indec_intervenido"] = sem.anio.between(2007, 2015).astype(int)
sem.round(3).to_csv(os.path.join(OUT, "eph_provincia_semestral.csv"), index=False)
# anual = promedio de semestres disponibles
an = sem.groupby(["provincia", "anio"]).agg(
    desocup_princ=("desocup_princ", "mean"), empleo_princ=("empleo_princ", "mean"),
    desocup_media=("desocup_media", "mean"), empleo_media=("empleo_media", "mean"),
    eph_n_aglomerados=("eph_n_aglomerados", "max"), eph_n_semestres=("semestre", "nunique"),
    eph_fuente=("eph_fuente", "first"))
panel = panel.join(an)
# Si el aglomerado principal no tiene dato pero otro sí, desocup_princ queda NaN (usar *_media).
panel["eph_flag_cuestionada"] = np.where(panel.index.get_level_values("anio").isin(range(2007, 2016)) & panel.desocup_media.notna(), 1, 0)
panel["eph_flag_incompleto"] = np.where(panel.eph_n_semestres.fillna(0).eq(1) | panel.index.get_level_values("anio").isin([2015, 2016]), 1, 0) * panel.desocup_media.notna()

# ---------------------------------------------------------------- C. Pobreza (personas)
def largo_pobreza(k, suf, fuente):
    d = sspm(k).replace(0, np.nan)
    ren = {}
    for c in d.columns:
        a = c.replace("poblacion_pobre_pct_", "").replace("_" + suf, "")
        a = POB_ALIAS.get(a, a)
        if a in AGLO_CONT:
            ren[c] = a
    assert len(ren) == len(AGLO_CONT), set(AGLO_CONT) - set(ren.values())
    l = d[list(ren)].rename(columns=ren).stack().dropna().rename("pobreza").reset_index()
    l.columns = ["fecha", "aglomerado", "pobreza"]
    l["anio"] = l.fecha.dt.year
    l["semestre"] = np.where(l.fecha.dt.month <= 6, 1, 2)
    l["provincia"] = l.aglomerado.map(lambda a: AGLO_CONT[a][0])
    l["principal"] = l.aglomerado.map(lambda a: AGLO_CONT[a][1])
    l["pobreza_fuente"] = fuente
    return l.drop(columns="fecha")


pb = pd.concat([largo_pobreza("64.1", "puntual", "EPH puntual (mayo/octubre)"),
                largo_pobreza("64.2", "continua", "EPH continua (semestral)")], ignore_index=True)
pb["pobreza"] *= 100
# 2003: hay onda mayo (puntual) y 1S/2S (continua). Se prioriza continua; la puntual de mayo-2003 se descarta en el anual.
pb = pb[~((pb.anio == 2003) & pb.pobreza_fuente.str.startswith("EPH puntual"))]
pb.loc[(pb.anio == 2016) & (pb.semestre == 1), "pobreza_fuente"] = "EPH continua (solo 2T2016)"
pb.round(3).to_csv(os.path.join(OUT, "pobreza_aglomerado_semestral.csv"), index=False)
pbs_pr = pb[pb.principal == 1].groupby(["provincia", "anio", "semestre"]).pobreza.mean().rename("pobreza_princ")
pbs_me = pb.groupby(["provincia", "anio", "semestre"]).pobreza.mean().rename("pobreza_media")
pbs = pd.concat([pbs_pr, pbs_me], axis=1).reset_index()
sem2 = sem.merge(pbs, how="outer", on=["provincia", "anio", "semestre"]).sort_values(["provincia", "anio", "semestre"])
sem2["flag_indec_intervenido"] = sem2.anio.between(2007, 2015).astype(int)
sem2.round(3).to_csv(os.path.join(OUT, "eph_provincia_semestral.csv"), index=False)
pba = pbs.groupby(["provincia", "anio"]).agg(pobreza_princ=("pobreza_princ", "mean"), pobreza_media=("pobreza_media", "mean"),
                                             pobreza_n_semestres=("semestre", "nunique"))
panel = panel.join(pba)
yrs = panel.index.get_level_values("anio")
panel["pobreza_metodologia"] = np.where(panel.pobreza_media.isna(), "",
                                        np.where(yrs <= 2002, "puntual_CBT1988", np.where(yrs <= 2006, "continua_CBT1988", "continua_CBT2016")))

# ---------------------------------------------------------------- D. Empleo registrado privado y salarios
sipa = sspm("154.1")
sipa.columns = [SLUG[norm(c.replace("asalariados_priv_", ""))] for c in sipa.columns]
full = sipa.groupby(sipa.index.year).count().iloc[:, 0] == 12
sa = sipa.groupby(sipa.index.year).mean().loc[full[full].index]           # solo años con 12 meses
sa_l = sa.stack().dropna().rename("asal_priv_sipa_miles"); sa_l.index.names = ["anio", "provincia"]
panel = panel.join(sa_l.swaplevel())
panel["asal_priv_sipa_var"] = panel.asal_priv_sipa_miles.groupby(level=0).pct_change() * 100
# último año parcial: variación interanual del promedio de los meses disponibles vs mismos meses del año previo
ult = sipa.index.max()
if ult.month < 12:
    m = sipa[(sipa.index.year == ult.year)].mean() / sipa[(sipa.index.year == ult.year - 1) & (sipa.index.month <= ult.month)].mean()
    for p in PROVS:
        panel.loc[(p, ult.year), "asal_priv_sipa_var"] = (m[p] - 1) * 100
        panel.loc[(p, ult.year), "asal_priv_sipa_miles"] = sipa.loc[sipa.index.year == ult.year, p].mean()
    panel["asal_priv_sipa_anio_parcial_hasta_mes"] = np.where(yrs == ult.year, ult.month, np.nan)


def indec_prov(k, var):
    d = sspm(k)
    d = d[[c for c in d.columns if norm(c) in SLUG]]
    d.columns = [SLUG[norm(c)] for c in d.columns]
    assert len(d.columns) == 24, d.columns
    l = d.set_index(d.index.year).stack().dropna().rename(var); l.index.names = ["anio", "provincia"]
    return l.swaplevel()


panel = panel.join(indec_prov("70.1", "puestos_priv_indec_miles")).join(indec_prov("71.1", "remun_total_priv_indec_pesos"))
panel = panel.join(indec_prov("72.1", "remun_neta_priv_indec_pesos"))
panel["puestos_priv_indec_var"] = panel.puestos_priv_indec_miles.groupby(level=0).pct_change() * 100
panel["remun_total_priv_indec_var_nominal"] = panel.remun_total_priv_indec_pesos.groupby(level=0).pct_change() * 100
# variación empalmada del empleo registrado privado: SIPA (2010+), INDEC puestos (2007-2009)
panel["empleo_reg_priv_var"] = panel.asal_priv_sipa_var.where(panel.asal_priv_sipa_var.notna(), panel.puestos_priv_indec_var)
panel["empleo_reg_priv_fuente"] = np.where(panel.asal_priv_sipa_var.notna(), "SIPA-MTEySS asalariados (154.1)",
                                           np.where(panel.puestos_priv_indec_var.notna(), "INDEC puestos declarados SIPA (70.1)", ""))

# ---------------------------------------------------------------- E. IPC provinciales
ipc_src = {"Mendoza": ["195.1"], "Tucumán": ["199.1"], "Neuquén": ["196.1"], "San Luis": ["197.1"], "Santa Fe": ["198.1"],
           "Córdoba": ["194.1"], "CABA": ["193.1", "193.2"]}
ipc_rows = []
for p, ks in ipc_src.items():
    ss = [sspm(k)["nivel_general"].replace(0, np.nan).dropna() for k in ks]
    s = ss[0]
    for s2 in ss[1:]:                       # empalme por el mes de solapamiento
        ov = s.index.intersection(s2.index)
        s = pd.concat([s, s2[s2.index > s.index.max()] * (s[ov[-1]] / s2[ov[-1]])])
    dic = s[s.index.month == 12]
    dic.index = dic.index.year
    v_dic = dic.pct_change() * 100
    v_dic = v_dic[[y for y in v_dic.index if (y - 1) in dic.index]]
    cnt = s.groupby(s.index.year).count()
    prom = s.groupby(s.index.year).mean()[cnt == 12]
    v_prom = prom.pct_change() * 100
    v_prom = v_prom[[y for y in v_prom.index if (y - 1) in prom.index]]
    for y in sorted(set(v_dic.dropna().index) | set(v_prom.dropna().index)):
        ipc_rows.append((p, y, v_dic.get(y, np.nan), v_prom.get(y, np.nan), "+".join(ks)))
ipc = pd.DataFrame(ipc_rows, columns=["provincia", "anio", "ipc_prov_var_dic", "ipc_prov_var_prom", "ipc_prov_distribucion"])
ipc.round(3).to_csv(os.path.join(OUT, "ipc_provincial_anual.csv"), index=False)
panel = panel.join(ipc.set_index(["provincia", "anio"])[["ipc_prov_var_dic", "ipc_prov_var_prom"]])

# ---------------------------------------------------------------- F. Exportaciones por provincia (millones USD)
ex = sspm("350.1")
cols = {}
for c in ex.columns:
    if "_total_" in c:
        k = norm(c.split("_total_")[1])
        if k in SLUG:
            cols[c] = SLUG[k]
assert len(cols) == 24, cols
ex = ex[list(cols)].rename(columns=cols)
el = ex.set_index(ex.index.year).stack().dropna().rename("expo_mill_usd"); el.index.names = ["anio", "provincia"]
panel = panel.join(el.swaplevel())
panel["expo_var_usd"] = panel.expo_mill_usd.groupby(level=0).pct_change() * 100

# ---------------------------------------------------------------- flags generales
panel["flag_indec_intervenido"] = np.where(yrs.isin(range(2007, 2016)), 1, 0)
panel = panel.reset_index()
num = panel.select_dtypes("number").columns
panel[num] = panel[num].round(4)
panel.to_csv(os.path.join(OUT, "panel_provincia_anual.csv"), index=False)

# resumen de cobertura
print(panel.shape)
cov = []
for c in panel.columns[2:]:
    s = panel[panel[c].notna() & (panel[c].astype(str) != "")]
    if len(s):
        cov.append((c, s.anio.min(), s.anio.max(), s.provincia.nunique(), len(s)))
print(pd.DataFrame(cov, columns=["variable", "desde", "hasta", "n_prov", "n_obs"]).to_string(index=False))
