#!/usr/bin/env python3
"""Características estructurales por provincia -> data/processed/provincia_estructura.csv
Requiere haber corrido 02_prov_03 (panel) y 02_prov_04 (deptos / conteos censo 2022)."""
import os, unicodedata
import numpy as np
import pandas as pd
import openpyxl, xlrd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "prov")
OUT = os.path.join(ROOT, "data", "processed")
PROVS = ["Buenos Aires", "CABA", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes", "Entre Ríos", "Formosa",
         "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro", "Salta", "San Juan",
         "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán"]


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return " ".join(s.replace(",", " ").split())


SLUG = {norm(p): p for p in PROVS}
SLUG.update({"ciudad autonoma de buenos aires": "CABA", "ciudad de buenos aires": "CABA",
             "tierra del fuego antartida e islas del atlantico sur": "Tierra del Fuego"})
E = pd.DataFrame(index=pd.Index(PROVS, name="provincia"))

# --- NBI % hogares, censos 1980-2022 (INDEC)
wb = openpyxl.load_workbook(os.path.join(RAW, "indec", "serie_nbi_2022.xlsx"), read_only=True, data_only=True)
R = list(wb["NBI_Hogares_%_80_22"].iter_rows(values_only=True))
yrs = [int(x) for x in R[3][1:6]]
for r in R[4:]:
    k = norm(r[0]).split("(")[0].strip() if r[0] else ""
    k = " ".join(k.split())
    if k in SLUG:
        for y, v in zip(yrs, r[1:6]):
            E.loc[SLUG[k], f"nbi_hog_pct_{y}"] = float(v)
assert E.nbi_hog_pct_2010.notna().all(), E[E.nbi_hog_pct_2010.isna()].index.tolist()

# --- población censos 2001, 2010 (INDEC cuadro P1 total país) y 2022 (suma de departamentos)
sh = xlrd.open_workbook(os.path.join(RAW, "censo2010", "P1-P_Total_pais.xls")).sheet_by_index(0)
for r in range(sh.nrows):
    k = norm(sh.cell_value(r, 0))
    if k in SLUG and isinstance(sh.cell_value(r, 1), float):
        E.loc[SLUG[k], "pob_2001"] = sh.cell_value(r, 1)
        E.loc[SLUG[k], "pob_2010"] = sh.cell_value(r, 2)
c22 = pd.read_csv(os.path.join(OUT, "censo2022_provincia_conteos.csv")).set_index("provincia")
E["pob_2022"] = c22.pob_2022
E["superficie_km2"] = c22.superficie_km2          # incluye Antártida e Islas en Tierra del Fuego
E["densidad_2022_hab_km2"] = E.pob_2022 / E.superficie_km2
assert E[["pob_2001", "pob_2010", "pob_2022"]].notna().all().all()

# --- PBG per cápita y estructura sectorial (CEPAL, precios constantes de 2004)
sec = pd.read_csv(os.path.join(OUT, "pbg_sectores_provincia_anual.csv")).set_index(["provincia", "anio"])
for y, pob in ((2004, "pob_2001"), (2010, "pob_2010"), (2022, "pob_2022")):
    v = sec.xs(y, level="anio").vab_total
    E[f"pbg_pc_{y}_pesos2004"] = v * 1e6 / E[pob]
    E[f"pbg_pc_{y}_rel_pais100"] = E[f"pbg_pc_{y}_pesos2004"] / (v.sum() * 1e6 / E[pob].sum()) * 100
E = E.rename(columns={"pbg_pc_2004_pesos2004": "pbg_pc_2004_pesos2004_pob2001", "pbg_pc_2004_rel_pais100": "pbg_pc_2004_rel_pais100_pob2001"})
m = sec[sec.index.get_level_values("anio").isin(range(2004, 2023))].groupby(level=0).sum()
for s in ["agro_pesca", "hidrocarburos", "mineria", "industria", "sector_publico", "construccion"]:
    E[f"vab_pct_{s}_prom2004_2022"] = m[f"vab_{s}"] / m.vab_total * 100
E["vab_pct_primario_extractivo_prom2004_2022"] = E[[f"vab_pct_{s}_prom2004_2022" for s in ("agro_pesca", "hidrocarburos", "mineria")]].sum(axis=1)

# --- estructura sectorial a precios corrientes 2004 (INDEC, PIB por provincia 2004)
sh = xlrd.open_workbook(os.path.join(RAW, "indec", "PIB_provincial_06_17.xls")).sheet_by_name("VAB")
hdr = [SLUG.get(norm(x)) for x in sh.row_values(3)]
SECC = {"AGRICULTURA, GANADERÍA, CAZA Y SILVICULTURA": "agro", "PESCA": "pesca", "EXPLOTACIÓN DE MINAS Y CANTERAS": "minas_hidrocarb",
        "INDUSTRIA MANUFACTURERA": "industria", "ELECTRICIDAD, GAS Y AGUA": "x", "CONSTRUCCIÓN": "x", "COMERCIO": "x",
        "HOTELES Y RESTAURANTES": "x", "TRANSPORTE Y COMUNICACIONES": "x", "INTERMEDIACIÓN FINANCIERA": "x",
        "ACTIVIDADES INMOBILIARIAS, EMPRESARIALES Y DE ALQUILER": "x", "ADMINISTRACION PÚBLICA Y DEFENSA": "adm_publica",
        "EDUCACIÓN": "educacion", "SERVICIOS DE SALUD": "salud",
        "OTRAS ACTIVIDADES DE SERVICIOS COMUNITARIAS, SOCIALES Y PERSONALES": "x", "HOGARES PRIVADOS CON SERVICIO DOMÉSTICO": "x"}
acc, found = {}, set()
for r in range(4, sh.nrows):
    n = str(sh.cell_value(r, 0)).strip()
    if n in SECC and n not in found:
        found.add(n)
        for j, p in enumerate(hdr):
            if p:
                acc.setdefault(p, {}).setdefault(SECC[n], 0.0)
                acc[p][SECC[n]] += float(sh.cell_value(r, j) or 0)
assert found == set(SECC), set(SECC) - found
c04 = pd.DataFrame(acc).T
tot04 = c04.sum(axis=1)
E["vab2004corr_pct_agro_pesca"] = (c04.agro + c04.pesca) / tot04 * 100
E["vab2004corr_pct_minas_hidrocarb"] = c04.minas_hidrocarb / tot04 * 100
E["vab2004corr_pct_industria"] = c04.industria / tot04 * 100
E["vab2004corr_pct_adm_publica"] = c04.adm_publica / tot04 * 100
E["vab2004corr_pct_adm_educ_salud"] = (c04.adm_publica + c04.educacion + c04.salud) / tot04 * 100
E["pbg_pc_2004_pesos_corrientes_pob2001"] = tot04 * 1e3 / E.pob_2001      # el cuadro está en miles de pesos

# --- empleo: asalariados privados registrados (SIPA) cada 1000 hab; censo 2022
pan = pd.read_csv(os.path.join(OUT, "panel_provincia_anual.csv")).set_index(["provincia", "anio"])
E["asal_priv_reg_c1000hab_2010"] = pan.xs(2010, level="anio").asal_priv_sipa_miles * 1e3 / E.pob_2010 * 1000
E["asal_priv_reg_c1000hab_2022"] = pan.xs(2022, level="anio").asal_priv_sipa_miles * 1e3 / E.pob_2022 * 1000
E["c2022_pct_ocup_adm_publica"] = c22.ocup_admpub / c22.ocup_tot * 100
E["c2022_pct_ocup_adm_ens_salud"] = (c22.ocup_admpub + c22.ocup_ens_salud) / c22.ocup_tot * 100
E["c2022_pct_ocup_agro"] = c22.ocup_agro / c22.ocup_tot * 100
E["c2022_pct_ocup_minas"] = c22.ocup_minas / c22.ocup_tot * 100
E["c2022_pct_ocup_industria"] = c22.ocup_industria / c22.ocup_tot * 100
E["c2022_ocup_adm_publica_c1000hab"] = c22.ocup_admpub / c22.pob_2022 * 1000
E["c2022_tasa_desocup"] = c22.desocupados / c22.pea * 100
E["c2022_pct_pob_sin_cobertura_salud"] = c22.sin_cobertura / c22.pobvp_2022 * 100
E["c2022_pct_25mas_secundario_completo_omas"] = c22.sec_comp_omas / c22.pob25 * 100
E["c2022_pct_25mas_universitario_completo"] = c22.univ_comp / c22.pob25 * 100
E["c2022_pct_hog_internet"] = c22.hog22_internet / c22.hog22 * 100

# --- censo 2010 por provincia (suma de departamentos)
dep = pd.read_csv(os.path.join(OUT, "depto_censo.csv"))
w = dep.hogares_2010
E["c2010_pct_hog_computadora"] = (dep.c2010_pct_hog_computadora * w).groupby(dep.provincia).sum() / w[dep.c2010_pct_hog_computadora.notna()].groupby(dep.provincia).sum()
E["c2010_pct_analfabetos_10mas"] = (dep.c2010_pct_analfabetos_10mas * dep.pob_2010).groupby(dep.provincia).sum() / dep.pob_2010.groupby(dep.provincia).sum()

# --- dependencia fiscal: recursos propios / recursos totales 2022 (Argendata sobre datos DNAP-Min. Economía)
rp = pd.read_csv(os.path.join(RAW, "argendata", "TRIBUT__recursos_propios_y_pbg_per_capita.csv"))
rp = rp[rp.indicador == "Recursos propios"].set_index("geonombreFundar").valor
E["recursos_propios_pct_2022"] = rp
E["recursos_origen_nacional_pct_2022_aprox"] = 100 - rp
ib = pd.read_csv(os.path.join(RAW, "argendata", "TRIBUT__recaudacion_de_ingresos_brutos_en_relacion_al_pbg.csv"))
ib = ib[ib.indicador == "Porcentaje del PBG"]
E["iibb_pct_pbg_prom2004_2022"] = ib[ib.anio.between(2004, 2022)].groupby("geonombreFundar").valor.mean()
inf = pd.read_csv(os.path.join(RAW, "argendata", "INFDES__tasa_informalidad_provincia_definicion_productiva_legal.csv"))
inf = inf[inf.tipo_informalidad.str.contains("legal") & inf.geonombreFundar.notna()]
E["informalidad_legal_pct_prom2016_2019"] = inf[inf.anio.between(2016, 2019)].groupby("geonombreFundar").valor.mean() * 100

# --- promedios del panel
E["desocup_princ_prom2016_2019"] = pan[pan.index.get_level_values("anio").isin(range(2016, 2020))].groupby(level=0).desocup_princ.mean()
E["pobreza_princ_prom2016_2019"] = pan[pan.index.get_level_values("anio").isin(range(2016, 2020))].groupby(level=0).pobreza_princ.mean()
E["expo_usd_pc_2010"] = pan.xs(2010, level="anio").expo_mill_usd * 1e6 / E.pob_2010
E["aglomerado_eph_principal"] = pd.Series({
    "Buenos Aires": "Partidos del GBA", "CABA": "Ciudad de Buenos Aires", "Catamarca": "Gran Catamarca", "Chaco": "Gran Resistencia",
    "Chubut": "Comodoro Rivadavia - Rada Tilly", "Córdoba": "Gran Córdoba", "Corrientes": "Corrientes", "Entre Ríos": "Gran Paraná",
    "Formosa": "Formosa", "Jujuy": "S.S. de Jujuy - Palpalá", "La Pampa": "Santa Rosa - Toay", "La Rioja": "La Rioja",
    "Mendoza": "Gran Mendoza", "Misiones": "Posadas", "Neuquén": "Neuquén - Plottier", "Río Negro": "Viedma - Carmen de Patagones",
    "Salta": "Salta", "San Juan": "Gran San Juan", "San Luis": "San Luis - El Chorrillo", "Santa Cruz": "Río Gallegos",
    "Santa Fe": "Gran Rosario", "Santiago del Estero": "Santiago del Estero - La Banda", "Tierra del Fuego": "Ushuaia - Río Grande",
    "Tucumán": "Gran Tucumán - Tafí Viejo"})

num = E.select_dtypes("number").columns
E[num] = E[num].round(3)
E.reset_index().to_csv(os.path.join(OUT, "provincia_estructura.csv"), index=False)
print(E.shape, "faltantes por columna:", E.isna().sum()[lambda s: s > 0].to_dict())
pd.set_option("display.width", 250)
print(E.loc[["CABA", "Buenos Aires", "Formosa", "Neuquén", "Santa Cruz", "Tierra del Fuego"]].T.to_string())
