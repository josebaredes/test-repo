#!/usr/bin/env python3
"""Construye las series alternativas/corregidas de data/raw/alt/.

Entradas (ya descargadas en data/raw/alt/_fuentes_crudas/):
  api/<id>.json      -> API de series de datos.gob.ar (apis.datos.gob.ar/series/api/series/?ids=<id>)
  indec/*.pdf|xls    -> informes de pobreza de INDEC (www.indec.gob.ar/ftp/cuadros/sociedad/)
  argendata/*.csv    -> github.com/argendatafundar/data (Fundar / CEDLAS)
Los valores "citados" (prensa/papers hallados por WebSearch) estan tipeados abajo con su URL.

Uso: python3 data/raw/alt/_build_alt.py
"""
import csv, json, os, math
from collections import defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "_fuentes_crudas")
ND = NormalDist()
API = "https://apis.datos.gob.ar/series/api/series/?ids={}&limit=5000&format=csv"
ARG = "https://raw.githubusercontent.com/argendatafundar/data/dc9f0f9eff2ff89f238ef325533cbfe2bea1ccd0/{}"
DIRECTO = "descarga_directa"          # el numero sale de un archivo bajado de la fuente
CALC = "calculado_de_descarga"        # calculado por mi a partir de un archivo bajado
WS = "websearch_resumen_no_abierto"   # numero reportado por WebSearch; no pude abrir la pagina (host bloqueado)


def api(sid):
    d = json.load(open(os.path.join(RAW, "api", sid + ".json")))
    return {r[0][:7]: r[1] for r in d["data"] if r[1] is not None}


def write(name, header, rows):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows))


def r(x, n=2):
    return "" if x is None else round(x, n)


# ---------------------------------------------------------------- 1) IPC mensual
IPC = [
    # clave, id, descripcion, confiable 2007-2015?, nota
    ("san_luis", "197.1_NIVEL_GENERAL_2014_0_13", "IPC San Luis (DPEyC San Luis), base 2003=100", "si",
     "No intervenido. Serie alternativa mas usada 2007-2016 (la usa Argendata/Fundar)."),
    ("neuquen", "196.1_NIVEL_GENERAL_2014_0_13", "IPC Neuquen (DPEyC Neuquen), base ene-2007=100", "si",
     "No alineado con INDEC en 2007-2015. Cobertura: Neuquen capital."),
    ("chaco_gran_resistencia", "464.1_IPC_CHACO_NG_0_0_22_93", "IPC Gran Resistencia (Chaco), serie historica", "si",
     "La API solo trae datos desde 2010-06."),
    ("caba", "193.1_NIVEL_GENERAL_JULI_0_13", "IPCBA (DGEyC CABA), base jul-2011/jun-2012=100", "si",
     "Empieza 2012-07. Sigue en la serie caba_base2021 desde 2022-02."),
    ("caba_base2021", "193.2_NIVEL_GENERAL_2021_0_13_2", "IPCBA (IDECBA), base 2021=100", "si",
     "Continuacion de caba; empalmar con el mes comun 2022-02."),
    ("cordoba", "194.1_NIVEL_GENERAL_2014_0_13", "IPC Cordoba (DGEyC Cordoba), base 2014=100", "si",
     "La API trae datos desde 2013-07."),
    ("santa_fe", "198.1_NIVEL_GENERAL_2014_0_13", "IPC Santa Fe (IPEC), base 2014=100", "si",
     "La API trae datos desde 2013-12."),
    ("mendoza", "195.1_NIVEL_GENERAL_0_0_13", "IPC Mendoza (DEIE), base 2010=100", "NO desde 2008",
     "OJO: dic-dic 2007=17,7% pero 2008-2011 queda pegado al INDEC intervenido (10,8/9,6/14,3/21,3) y hay huecos 2012-2016. No usar en 2008-2016."),
    ("tucuman", "199.1_NIVEL_GENERAL_2014_0_13", "IPC Tucuman (DEP Tucuman)", "NO",
     "OJO: 2008-2013 replica exactamente al IPC-GBA intervenido (7,7/10,9/9,5/10,8/10,9). No usar como alternativa."),
    ("indec_gba_historico", "178.1_NL_GENERAL_0_0_13", "IPC-GBA INDEC historico empalmado 1943-2008", "intervenido desde 2007-01",
     "Usar hasta 2006-12."),
    ("indec_gba_base2008", "97.2_ING_2008_M_17", "IPC-GBA INDEC base abr-2008=100 (1993-2013)", "intervenido desde 2007-01",
     "Serie oficial intervenida 2007-2013."),
    ("indec_ipcnu", "98.3_INNG_2013_0_20", "IPCNu INDEC base oct-2013/sep-2014 (2013-12 a 2015-10)", "intervenido",
     "Serie oficial 2014-2015; discontinuada en oct-2015."),
    ("indec_gba_abr2016", "103.1_I2N_2016_M_19", "IPC-GBA INDEC base abr-2016 (nuevo INDEC)", "si",
     "Primer indice del INDEC normalizado; arranca 2016-04."),
    ("indec_gba_dic2016", "145.3_INGGBAGBA_DICI_M_10", "IPC INDEC region GBA base dic-2016=100", "si", ""),
    ("indec_nacional_dic2016", "148.3_INIVELNAL_DICI_M_26", "IPC Nacional INDEC base dic-2016=100", "si", "Usar desde 2017-01."),
]
ipc = {}
rows = []
for key, sid, desc, conf, nota in IPC:
    s = api(sid)
    ipc[key] = s
    ks = sorted(s)
    for i, k in enumerate(ks):
        prev = None
        if i > 0:
            y, m = map(int, k.split("-"))
            pk = f"{y - (m == 1)}-{12 if m == 1 else m - 1:02d}"
            prev = s.get(pk)
        var = (s[k] / prev - 1) * 100 if prev else None
        rows.append([k + "-01", key, sid, s[k], r(var, 3), desc, conf, API.format(sid), nota])
write("ipc_provincias_mensual.csv",
      ["fecha", "serie", "serie_id_datosgobar", "indice", "var_mensual_pct", "descripcion", "confiable_2007_2015", "fuente_url", "nota"], rows)


def months(a, b):
    y, m = map(int, a.split("-"))
    out = []
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def prevm(k):
    y, m = map(int, k.split("-"))
    return f"{y - (m == 1)}-{12 if m == 1 else m - 1:02d}"


# IPC empalmado propuesto
PANEL = ["san_luis", "neuquen", "chaco_gran_resistencia", "caba", "cordoba", "santa_fe"]
last = max(ipc["indec_nacional_dic2016"])
emp_sl, emp_pr = {"1943-01": ipc["indec_gba_historico"]["1943-01"]}, {"1943-01": ipc["indec_gba_historico"]["1943-01"]}
rows = []
for k in months("1943-02", last):
    p = prevm(k)
    if k <= "2006-12":
        f_sl = f_pr = ipc["indec_gba_historico"][k] / ipc["indec_gba_historico"][p]
        origen, n = "indec_gba", 1
    elif k <= "2016-12":
        f_sl = ipc["san_luis"][k] / ipc["san_luis"][p]
        fs = [ipc[s][k] / ipc[s][p] for s in PANEL if k in ipc[s] and p in ipc[s]]
        f_pr = math.exp(sum(math.log(x) for x in fs) / len(fs))
        origen, n = "provincias", len(fs)
    else:
        f_sl = f_pr = ipc["indec_nacional_dic2016"][k] / ipc["indec_nacional_dic2016"][p]
        origen, n = "indec_nacional", 1
    emp_sl[k] = emp_sl[p] * f_sl
    emp_pr[k] = emp_pr[p] * f_pr
b_sl, b_pr = emp_sl["2016-12"] / 100, emp_pr["2016-12"] / 100
for k in months("1943-01", last):
    origen = "indec_gba" if k <= "2006-12" else ("provincias" if k <= "2016-12" else "indec_nacional")
    n = 1
    if origen == "provincias":
        n = sum(1 for s in PANEL if k in ipc[s] and prevm(k) in ipc[s])
    rows.append([k + "-01", emp_sl[k] / b_sl, emp_pr[k] / b_pr, origen, n])
write("ipc_empalmado_mensual.csv",
      ["fecha", "ipc_empalme_san_luis_dic2016_100", "ipc_empalme_promedio_provincias_dic2016_100", "origen", "n_series_en_promedio"], rows)


def dd(s, y):
    a, b = s.get(f"{y - 1}-12"), s.get(f"{y}-12")
    return (b / a - 1) * 100 if a and b else None


# ---------------------------------------------------------------- inflacion anual alternativa
rows = []
ANUAL = [
    ("indec_oficial_ipc_gba", "indec_gba_base2008", "IPC-GBA oficial (intervenido desde ene-2007)"),
    ("indec_oficial_ipcnu", "indec_ipcnu", "IPCNu oficial (intervenido); 2015 no tiene dic (serie termina en oct-2015)"),
    ("indec_ipc_gba_dic2016", "indec_gba_dic2016", "INDEC normalizado, region GBA"),
    ("indec_ipc_nacional", "indec_nacional_dic2016", "INDEC normalizado, nacional"),
    ("ipc_san_luis", "san_luis", "Provincial no intervenido"),
    ("ipc_neuquen", "neuquen", "Provincial no intervenido"),
    ("ipc_chaco_gran_resistencia", "chaco_gran_resistencia", "Provincial; API desde 2010-06"),
    ("ipc_caba", "caba", "IPCBA; desde 2012-07"),
    ("ipc_cordoba", "cordoba", "Provincial; API desde 2013-07"),
    ("ipc_santa_fe", "santa_fe", "Provincial; API desde 2013-12"),
    ("ipc_mendoza", "mendoza", "OJO: solo creible hasta 2007; 2008-2011 alineado al INDEC intervenido"),
    ("ipc_tucuman", "tucuman", "OJO: replica al INDEC intervenido 2008-2013; no es alternativa"),
]
for serie, key, nota in ANUAL:
    sid = [x[1] for x in IPC if x[0] == key][0]
    for y in range(2006, 2018):
        v = dd(ipc[key], y)
        if v is not None:
            rows.append([y, serie, r(v), "dic-dic", CALC, API.format(sid), nota])
# parciales oficiales utiles
v = (ipc["indec_ipcnu"]["2015-10"] / ipc["indec_ipcnu"]["2014-12"] - 1) * 100
rows.append([2015, "indec_oficial_ipcnu", r(v), "dic-2014 a oct-2015 (parcial, 10 meses)", CALC, API.format("98.3_INNG_2013_0_20"),
             "INDEC dejo de publicar el IPCNu tras oct-2015; no existe dato oficial dic-2015"])
v = (ipc["indec_gba_abr2016"]["2016-12"] / ipc["indec_gba_abr2016"]["2016-04"] - 1) * 100
rows.append([2016, "indec_ipc_gba_abr2016", r(v), "abr-2016 a dic-2016 (parcial, 8 meses)", CALC, API.format("103.1_I2N_2016_M_19"),
             "No hay IPC INDEC para nov-2015 a abr-2016 (emergencia estadistica)"])
for y in range(2006, 2018):
    for col, emp, nota in (("empalme_propio_san_luis", emp_sl, "INDEC-GBA hasta dic-2006; San Luis 2007-2016; INDEC nacional 2017+"),
                           ("empalme_propio_promedio_provincias", emp_pr,
                            "INDEC-GBA hasta dic-2006; media geometrica de var. mensuales de San Luis, Neuquen (+Chaco 2010-07, CABA 2012-08, Cordoba 2013-08, Santa Fe 2014-01) 2007-2016; INDEC nacional 2017+")):
        rows.append([y, col, r(dd(emp, y)), "dic-dic", CALC, "ver ipc_empalmado_mensual.csv", nota])
CIT = [
    (2011, "ipc_congreso", 22.81, "dic-dic", "https://www.cronista.com/economia-politica/segun-el-indice-del-congreso-la-inflacion-de-2011-fue-228/", "Promedio de consultoras difundido por diputados opositores; dic-2011 +1,9%"),
    (2012, "ipc_congreso", 25.6, "dic-dic", "https://www.cronista.com/economia-politica/la-inflacion-que-difunde-el-congreso-fue-casi-26-en-2012/", "dic-2012 +2,1%"),
    (2013, "ipc_congreso", 28.38, "dic-dic", "https://www.lanacion.com.ar/economia/consultoras-registraron-una-inflacion-de-2838-en-2013-la-mas-alta-en-una-decada-nid1655509/", "dic-2013 +3,38%"),
    (2014, "ipc_congreso", 38.5, "dic-dic", "https://www.laizquierdadiario.com/Indice-Congreso-la-inflacion-en-2014-fue-de-38-5", "Una columna de El Cronista (cronista.com/columnistas/Desaceleracion-inflacionaria-20150224-0019.html) cita 33,5% para 2014: fuentes difieren, verificar"),
    (2015, "ipc_congreso", None, "dic-dic", "", "NO ENCONTRADO el cierre 2015. Parciales: 27,15% interanual a jul-2015; ~26% a sep-2015 (laizquierdadiario.com)"),
    (2016, "ipc_congreso", None, "dic-dic", "https://diariodecuyo.com.ar/economia/Inflacion-Congreso-trepo-1-9-en-noviembre-20161209-0042.html", "Cierre no encontrado. Ene-nov 2016 acumulado 38,2%; interanual a nov 43,4%; proyeccion de cierre 40-41%"),
    (2017, "ipc_congreso", 24.6, "dic-dic", "https://diariodecuyo.com.ar/economia/Inflacion-Congreso-en-el-2017-alcanzo-el-24-6--20180109-0016.html", ""),
    (2007, "bevacqua_salvatore_buenos_aires_city", 25.7, "anual (informe 2009)", "https://www.perfil.com/noticias/economia/la-funcionaria-que-moreno-echo-del-indec-lanzo-su-ipc-20090321-0019.phtml", "Reconstruccion de Bevacqua (ex directora IPC INDEC) y Salvatore con datos privados y de Mendoza. URL probable de la nota; oficial 8,5%"),
    (2008, "bevacqua_salvatore_buenos_aires_city", 23.0, "anual (informe 2009)", "https://www.perfil.com/noticias/economia/la-funcionaria-que-moreno-echo-del-indec-lanzo-su-ipc-20090321-0019.phtml", "Idem; oficial 7,2%"),
    (2009, "bevacqua_salvatore_buenos_aires_city", 15.0, "anual (proyeccion/estimacion)", "https://www.pagina12.com.ar/diario/economia/2-153244-2010-09-16.html", "Cifra ~15% para 2009 citada como proyeccion en 2009 y en entrevista posterior; baja precision"),
    (2008, "cifra_ipc_9_provincias", 27.1, "variacion de promedios anuales (NO dic-dic)", "https://docs.google.com/spreadsheets/d/1gvsOBsrz99i1ixIJ_BVA06CpIr7DNN9YuxO9_04Gul0/edit", "Calculado de niveles del indice CIFRA-CTA reportados por WebSearch: 2007=213,6; 2008=271,4"),
    (2009, "cifra_ipc_9_provincias", 14.6, "variacion de promedios anuales (NO dic-dic)", "https://docs.google.com/spreadsheets/d/1gvsOBsrz99i1ixIJ_BVA06CpIr7DNN9YuxO9_04Gul0/edit", "Niveles 2008=271,4; 2009=311,0"),
    (2010, "cifra_ipc_9_provincias", 23.1, "variacion de promedios anuales (NO dic-dic)", "https://docs.google.com/spreadsheets/d/1gvsOBsrz99i1ixIJ_BVA06CpIr7DNN9YuxO9_04Gul0/edit", "Niveles 2009=311,0; 2010=382,9"),
    (2011, "cifra_ipc_9_provincias", 23.4, "variacion de promedios anuales (NO dic-dic)", "https://docs.google.com/spreadsheets/d/1gvsOBsrz99i1ixIJ_BVA06CpIr7DNN9YuxO9_04Gul0/edit", "Niveles 2010=382,9; 2011=472,6"),
    (2012, "cifra_ipc_9_provincias", 23.5, "variacion de promedios anuales (NO dic-dic)", "https://docs.google.com/spreadsheets/d/1gvsOBsrz99i1ixIJ_BVA06CpIr7DNN9YuxO9_04Gul0/edit", "Niveles 2011=472,6; 2012=583,8. El IPC-9 se interrumpe luego (provincias dejaron de medir)"),
    (None, "pricestats_cavallo", None, "", "https://www.thebillionpricesproject.com/assets/downloads/FillingTheGap.pdf", "NO OBTENIDO anual. Cavallo (2013): oficial promedio ~8% anual 2007-2011 vs precios online >20% anual. Serie mensual 1943-2016 (Cavallo y Bertolotto 2016) descargable como CSV en thebillionpricesproject.com (host bloqueado en esta sesion)"),
]
for y, s, v, tipo, url, nota in CIT:
    rows.append([y if y else "", s, "" if v is None else v, tipo, WS if url else "", url, nota])
write("inflacion_alternativa.csv", ["anio", "serie", "inflacion_pct", "tipo_variacion", "verificacion", "fuente_url", "nota"], rows)

# ---------------------------------------------------------------- 2) pobreza
P = []  # periodo, frecuencia, serie, valor, unidad, cobertura, verificacion, fuente_url, nota
U60 = "https://infra.datos.gob.ar/catalog/sspm/dataset/60/distribution/60.1/download/hogares-por-debajo-linea-pobreza-e-indigencia-eph-puntual.csv"
U64 = "https://infra.datos.gob.ar/catalog/sspm/dataset/64/distribution/64.1/download/poblacion-con-ingresos-por-debajo-linea-pobreza-eph-puntual.csv"
PDF13 = "https://www.indec.gob.ar/ftp/cuadros/sociedad/pob_tot_1sem13.pdf"
XLS26 = "https://www.indec.gob.ar/ftp/cuadros/sociedad/cuadros_informe_pobreza_09_26.xls"
gba = api("60.1_PP_0_0_15")
gba_p = {}
for k, v in sorted(gba.items()):
    per = k[:4] + ("-05" if k[5:] == "01" else "-10")
    gba_p[per] = v * 100
    P.append([per, "onda EPH puntual", "indec_gba_eph_puntual", r(v * 100, 1), "% personas", "GBA", DIRECTO, U60,
              "Metodologia historica INDEC (CBT 1985/86). La API fecha mayo como -01-01 y octubre como -07-01"])
for k, v in sorted(api("64.1_T_0_0_5").items()):
    per = k[:4] + ("-05" if k[5:] == "01" else "-10")
    P.append([per, "onda EPH puntual", "indec_total_aglomerados_eph_puntual", r(v * 100, 1), "% personas", "28 aglomerados urbanos", DIRECTO, U64, "Metodologia historica INDEC"])
OF = """2003S1 54.0 27.7|2003S2 47.8 20.5|2004S1 44.3 17.0|2004S2 40.2 15.0|2005S1 38.9 13.8|2005S2 33.8 12.2|2006S1 31.4 11.2|2006S2 26.9 8.7|2007S1 23.4 8.2|2007S2 20.6 5.9|2008S1 17.8 5.1|2008S2 15.3 4.4|2009S1 13.9 4.0|2009S2 13.2 3.5|2010S1 12.0 3.1|2010S2 9.9 2.5|2011S1 8.3 2.4|2011S2 6.5 1.7|2012S1 6.5 1.7|2012S2 5.4 1.5|2013S1 4.7 1.4"""
of_old = {}
for item in OF.split("|"):
    per, pob, ind = item.split()
    interv = per >= "2007S1"
    serie = "indec_oficial_intervenido" if interv else "indec_total_aglomerados_eph_continua"
    nota = "Metodologia historica INDEC, EPH continua."
    if interv:
        nota += " INDEC INTERVENIDO: linea valorizada con IPC-GBA manipulado -> pobreza subestimada."
    if per == "2007S2":
        nota += " Dato corresponde a 4T2007+1T2008 (no se relevo 3T2007 en GBA y otros)."
    if per == "2003S1":
        nota += " Sin Gran Santa Fe."
    of_old[per] = float(pob)
    P.append([per, "semestre", serie, pob, "% personas", "28/31 aglomerados urbanos", DIRECTO, PDF13, nota])
    P.append([per, "semestre", serie + "_indigencia", ind, "% personas", "28/31 aglomerados urbanos", DIRECTO, PDF13, nota])
N16 = "2016S2 30.3 6.1|2017S1 28.6 6.2|2017S2 25.7 4.8|2018S1 27.3 4.9|2018S2 32.0 6.7|2019S1 35.4 7.7|2019S2 35.5 8.0|2020S1 40.9 10.5|2020S2 42.0 10.5|2021S1 40.6 10.7|2021S2 37.3 8.2|2022S1 36.5 8.8|2022S2 39.2 8.1|2023S1 40.1 9.3|2023S2 41.7 11.9|2024S1 52.9 18.1|2024S2 38.1 8.2|2025S1 31.6 6.9|2025S2 28.2 6.3|2026S1 32.3 7.5"
new = {}
P.append(["2016T2", "trimestre", "indec_metodologia_2016", 32.2, "% personas", "31 aglomerados urbanos", DIRECTO,
          "https://infra.datos.gob.ar/catalog/sspm/dataset/64/distribution/64.2/download/poblacion-con-ingresos-por-debajo-linea-pobreza-eph-continua.csv",
          "Primer dato del INDEC normalizado: solo 2do trimestre 2016 (no es semestre). En el CSV de datos.gob.ar figura fechado 2016-01-01"])
for item in N16.split("|"):
    per, pob, ind = item.split()
    new[per] = float(pob)
    nota = "Metodologia nueva INDEC (CBT ENGHo 2004/05, adulto equivalente, lineas regionales)."
    if per == "2026S1":
        nota += " Dato provisorio (marcado con * por INDEC)."
    P.append([per, "semestre", "indec_metodologia_2016", pob, "% personas", "31 aglomerados urbanos", DIRECTO, XLS26, nota])
    P.append([per, "semestre", "indec_metodologia_2016_indigencia", ind, "% personas", "31 aglomerados urbanos", DIRECTO, XLS26, nota])
# CEDLAS comparable (Argendata)
UC = ARG.format("POBREZ/ISA_pobreza_monetaria_it3.csv")
ced = {}
for row in csv.DictReader(open(os.path.join(RAW, "argendata", "ISA_pobreza_monetaria_it3.csv"))):
    v = float(row["poverty_rate"]) if row["poverty_rate"] else 0.0
    if v == 0.0:
        continue
    if row["period_type"] == "mes":
        per, fr = f"{row['year']}-{int(row['date']):02d}", "onda EPH puntual"
    else:
        per, fr = f"{row['year']}S{row['date']}", "semestre"
    suf = "" if row["poverty_line"] == "pobreza" else "_indigencia"
    if not suf:
        ced[per] = v
    P.append([per, fr, "cedlas_comparable_metodologia_2016" + suf, r(v, 2), "% personas", "aglomerados EPH (ver nota)", DIRECTO, UC,
              "Serie comparable CEDLAS (Indicadores Sociales de Argentina; metodologia tipo Tornarolli 2018) publicada por Argendata/Fundar: aplica hacia atras la linea oficial 2016. 1992-2003 ondas mayo/octubre EPH puntual; 2003S2+ EPH continua; desde 2016S2 coincide con INDEC. Sin dato 2015S2 y 2016S1 (INDEC no publico microdatos)."])
# anios 80 GBA hogares
U1 = ARG.format("POBREZ/ISA_pobreza_monetaria_it1.csv")
h80 = defaultdict(dict)
for row in csv.DictReader(open(os.path.join(RAW, "argendata", "ISA_pobreza_monetaria_it1.csv"))):
    if row["poverty_rate"]:
        h80[row["pov_type"]][int(row["year"])] = float(row["poverty_rate"])
        P.append([row["year"], "anual", "gba_hogares_" + row["pov_type"], r(float(row["poverty_rate"]), 1), "% HOGARES", "GBA", DIRECTO, U1,
                  "Estimaciones historicas GBA 1974-1989 compiladas por CEDLAS/Argendata (autor: %s). Ojo: hogares, no personas; onda de octubre." % row["pov_type"].capitalize()])
# UCA
UCA = [
    ("2011", 31.8, "https://www.infobae.com/economia/2022/12/06/segun-la-uca-a-pesar-de-los-planes-sociales-la-pobreza-aumento-al-431-en-2022-y-profundizo-el-deterioro-de-la-ultima-decada/", "Vintage 2022 de la serie EDSA (reajustada a Agenda para la Equidad)"),
    ("2021", 42.4, "https://www.infobae.com/economia/2022/12/06/segun-la-uca-a-pesar-de-los-planes-sociales-la-pobreza-aumento-al-431-en-2022-y-profundizo-el-deterioro-de-la-ultima-decada/", ""),
    ("2022", 43.1, "https://www.infobae.com/economia/2022/12/06/segun-la-uca-a-pesar-de-los-planes-sociales-la-pobreza-aumento-al-431-en-2022-y-profundizo-el-deterioro-de-la-ultima-decada/", ""),
    ("2023", 44.7, "https://wadmin.uca.edu.ar/public/ckeditor/Observatorio%20Deuda%20Social/Presentaciones/2023/Observatorio_Pobreza_ingreso_5_12.pdf", "3er trimestre 2023 observado"),
    ("2024", 45.6, "https://www.diariodecuyo.com.ar/economia/segun-el-informe-de-la-uca-la-pobreza-cayo-al-363-en-el-tercer-trimestre-1806443.html", "3er trimestre 2024"),
    ("2025", 36.3, "https://www.diariodecuyo.com.ar/economia/segun-el-informe-de-la-uca-la-pobreza-cayo-al-363-en-el-tercer-trimestre-1806443.html", "3er trimestre 2025. Otra nota resumida por WebSearch dice 36,6%: verificar"),
    ("2026", 43.4, "https://www.infobae.com/economia/2026/12/03/los-datos-de-la-pobreza-en-la-argentina-el-gobierno-cuestiono-la-medicion-de-la-uca-y-ratifico-la-metodologia-del-indec/", "OJO: EDSA oct-nov 2026 con cambios de encuesta; el Gobierno objeto que no es continuidad homogenea de la serie previa. Tratar como NO comparable"),
]
for per, v, url, nota in UCA:
    P.append([per, "anual (3er trim.)", "uca_odsa_edsa", v, "% personas", "aglomerados urbanos EDSA", WS, url, nota])
for per in ["2010", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020"]:
    P.append([per, "anual (3er trim.)", "uca_odsa_edsa", "", "% personas", "aglomerados urbanos EDSA", "",
              "https://wadmin.uca.edu.ar/public/ckeditor/Observatorio%20Deuda%20Social/Presentaciones/2024/Observatorio-Pobreza-Informe-serie-historica-2004-2023.pdf",
              "NO OBTENIDO: el PDF de la UCA con la serie 2004-2023 existe en esta URL pero el host esta bloqueado en la sesion"])
P.append(["", "semestre", "zack_schteingart_favata_2003_2018", "", "% personas", "31 aglomerados", "",
          "https://www.redalyc.org/journal/996/99665044004/99665044004.pdf",
          "NO OBTENIDO: paper (Sociedad y Economia 40, 2020, doi 10.25100/sye.v0i40.8020) con la serie homogenea; hosts redalyc/dialnet/unsam bloqueados. La serie cedlas_comparable_metodologia_2016 cumple el mismo rol."])
P.sort(key=lambda x: (x[2], str(x[0])))
write("pobreza_larga.csv", ["periodo", "frecuencia", "serie", "valor", "unidad", "cobertura", "verificacion", "fuente_url", "nota"], P)

# ---- empalme
E = []


def z(p):
    return ND.inv_cdf(p / 100)


# delta probit entre CEDLAS comparable y GBA oficial historico en el solape 1992-1993
ov = ["1992-05", "1992-10", "1993-05", "1993-10"]
d1 = sum(z(ced[k]) - z(gba_p[k]) for k in ov) / len(ov)
sem = lambda per: per[:4] + ("S1" if per.endswith("-05") else "S2")
emp = {}
for per in sorted(gba_p):
    if per < "1992-05":
        v = ND.cdf(z(gba_p[per]) + d1) * 100
        emp[sem(per)] = v
        E.append([sem(per), "semestre", r(v, 1), "retropolado_gba_probit",
                  f"INDEC GBA {per} = {gba_p[per]:.1f}% llevado a nivel de la serie comparable con corrimiento probit constante d={d1:.3f} (solape 1992-93). Calidad media-baja: solo GBA."])
for per in sorted(ced):
    if "-" in per:
        emp[sem(per)] = ced[per]
        E.append([sem(per), "semestre", r(ced[per], 1), "cedlas_comparable", f"Onda {per} EPH puntual, metodologia 2016 hacia atras"])
    elif per <= "2015S1":
        emp[per] = ced[per]
        E.append([per, "semestre", r(ced[per], 1), "cedlas_comparable", "EPH continua, metodologia 2016 hacia atras"])
emp["2016S1"] = 32.2
emp["2015S2"] = (emp["2015S1"] + emp["2016S1"]) / 2
E.append(["2015S2", "semestre", r(emp["2015S2"], 1), "interpolado", "Sin EPH publicada (3T2015-1T2016). Promedio de 2015S1 (CEDLAS) y 2T2016 (INDEC)"])
E.append(["2016S1", "semestre", 32.2, "indec_2T2016", "Solo 2do trimestre 2016 (INDEC); no hubo 1T2016"])
for per in sorted(new):
    emp[per] = new[per]
    E.append([per, "semestre", new[per], "indec_metodologia_2016", "Oficial" + (" (provisorio)" if per == "2026S1" else "")])
# anios 80: Arakaki/Beccaria (hogares GBA, anual) -> nivel empalmado via probit, solape 1988-1989
ar = h80["arakaki"]
d2 = sum(z((emp[f"{y}S1"] + emp[f"{y}S2"]) / 2) - z(ar[y]) for y in (1988, 1989)) / 2
for y in (1980, 1981, 1982, 1983, 1985, 1986, 1987):
    src = ar.get(y)
    autor = "Arakaki"
    if src is None:
        src, autor = h80["beccaria"][y], "Beccaria"
    v = ND.cdf(z(src) + d2) * 100
    E.append([str(y), "anual", r(v, 1), "retropolado_hogares_gba_80s",
              f"{autor}: {src:.1f}% de HOGARES GBA, llevado a nivel empalmado (personas, metodologia 2016) con corrimiento probit d={d2:.3f} calibrado en 1988-89. CALIDAD BAJA: orden de magnitud. 1984 sin dato."])
E.sort(key=lambda x: (x[0][:4], x[0]))
write("pobreza_empalmada.csv", ["periodo", "frecuencia", "pobreza_pct", "origen", "nota"], E)

# ---------------------------------------------------------------- 3) PIB
G = []
b93 = {k[:4]: v for k, v in api("2.1_OGP_1993_A_17").items()}
b04 = {k[:4]: v for k, v in api("9.1_PP2_2004_A_16").items()}
em = defaultdict(list)
for k, v in api("10.3_ISOM_1993_M_29").items():
    em[k[:4]].append(v)
em = {y: sum(v) / 12 for y, v in em.items() if len(v) == 12}
for y in range(2004, 2016):
    a, b = b93.get(str(y - 1)), b93.get(str(y))
    if a and b:
        G.append([y, "indec_base1993_oficial", r((b / a - 1) * 100), CALC, API.format("2.1_OGP_1993_A_17"),
                  "PIB a precios de 1993 (serie vieja). Intervenida 2007+: sobreestima. Ultimo anio completo 2012."])
G.append([2013, "indec_base1993_emae", r((em["2013"] / em["2012"] - 1) * 100), CALC, API.format("10.3_ISOM_1993_M_29"),
          "EMAE base 1993 (promedio anual); el PIB base 1993 no se cerro para 2013 (se paso a base 2004 en mar-2014). Coincide con PIB base 1993 en 2004-2012."])
for y in range(2005, 2018):
    G.append([y, "indec_base2004_revisada", r((b04[str(y)] / b04[str(y - 1)] - 1) * 100), CALC, API.format("9.1_PP2_2004_A_16"),
              "PIB a precios de 2004, serie revisada por el INDEC normalizado (jun-2016 y revisiones posteriores; vintage dic-2026)."])
G.append([2004, "indec_base2004_revisada", 9.03, DIRECTO, "https://api.worldbank.org/v2/country/ARG/indicator/NY.GDP.MKTP.KD.ZG?format=json&date=2004",
          "La base 2004 no tiene 2003; Banco Mundial empalma con base 1993 (9,03%). WB coincide con base 2004 revisada en 2005-2017."])
GC = [
    (2008, "arklems_coremberg", 3.0, "https://infonegocios.info/nota-principal/ni-el-mas-alto-de-la-historia-ni-el-mayor-de-la-region-los-mitos-del-pib-a-tasas-chinas", "vs 6,8% base 1993"),
    (2009, "arklems_coremberg", -3.1, "https://chequeado.com/el-explicador/tasas-chinas-con-menos-brillo-mitos-secretos-y-sorpresas-sobre-el-crecimiento-del-pbi/", "vs +0,9/+1% oficial base 1993"),
    (2009, "arklems_coremberg", -3.4, "https://www.redalyc.org/journal/5123/512357697010/html/", "Segunda fuente (articulo academico) da -3,4%; guardo ambas"),
    (2012, "arklems_coremberg", 1.0, "https://chequeado.com/el-explicador/tasas-chinas-con-menos-brillo-mitos-secretos-y-sorpresas-sobre-el-crecimiento-del-pbi/", "WebSearch: 'apenas 1% para el investigador' vs 2,2% oficial; otra cita de Coremberg habla de caida en 2012: ambiguo"),
    ("2007-2012 acum", "arklems_coremberg", 15.9, "https://arklems.org/wp-content/uploads/2013/08/argentinagdpgrowtharklems2.pdf", "Acumulado 2007-2012 (~3% anual) vs 29,4-30% oficial base 1993 (~5,3% anual)"),
    ("2004-2013 acum", "arklems_coremberg", 50.0, "https://www.redalyc.org/journal/5123/512357697010/html/", "Acumulado desde 2004 hasta 2013: ARKLEMS 50% vs base 1993 68% vs base 2004 discontinuada 58%"),
    ("2004-2014 acum", "arklems_coremberg", 49.0, "https://chequeado.com/ultimas-noticias/zannini-duplicamos-el-pbi-en-diez-anos/", "Acumulado 2004-2014 ARKLEMS"),
    (2012, "ojf_iga", -0.3, "https://www.infobae.com/2013/01/17/691919-un-estudio-privado-concluye-que-se-estanco-la-actividad-economica-2012/", "Indice General de Actividad de Orlando J. Ferreres"),
    ("2008-2012 prom", "ojf_iga", 2.4, "https://gallery.mailchimp.com/222d404b913e27a42549d9601/files/9d8c423b-6ca6-4aa6-8b33-a5a917ececd0/CYP1307.pdf", "Promedio anual 2008-2012 IGA-OJF 2,4% vs INDEC 5,5% (cita de informe JP Morgan)"),
    (2009, "indec_base2004_primera_version_2014", 0.1, "https://fortuna.perfil.com/noticias/economia/2016-06-30-179629-la-decada-maquillada-el-indec-de-moreno-y-el-falso-crecimiento-del-pbi.phtml", "Primera version base 2004 (INDEC intervenido, mar-2014); la revision 2016 da -5,9/-6%"),
    ("2004-2014 acum", "indec_base2004_primera_version_2014", 62.9, "https://www.laarena.com.ar/el-pais/2016-7-1-4-27-50-todesca-una-suave-recesion", "Acumulado 2004-2014: 62,9% version intervenida vs 45,1% revisada jun-2016"),
]
for y, s, v, url, nota in GC:
    G.append([y, s, v, WS, url, nota])
for s, url in (("arklems_coremberg", "https://arklems.org/pbi/"), ("ojf_iga", "")):
    have = {g[0] for g in G if g[1] == s}
    for y in range(2004, 2016):
        if y not in have:
            G.append([y, s, "", "", url, "NO OBTENIDO (arklems.org / informes OJF no accesibles desde la sesion)"])
G.sort(key=lambda g: (g[1], str(g[0])))
write("pib_alternativo.csv", ["anio", "serie", "crecimiento_pct", "verificacion", "fuente_url", "nota"], G)

# ---------------------------------------------------------------- 4) salario real
S = []
US = ARG.format("SALING/{}")
for row in csv.DictReader(open(os.path.join(RAW, "argendata", "salario_real_base1970.csv"))):
    S.append([row["anio"], "argendata_salario_real_base1970", r(float(row["salario_real_base1970"]), 2), "indice 1970=100", DIRECTO, US.format("salario_real_base1970.csv"),
              "Salario real promedio, serie larga 1935-2025 de Argendata/Fundar (tema Salarios e Ingresos). El README no detalla fuentes primarias ni deflactor 2007-2015 (verificar en argendata.fund.ar)."])
for row in csv.DictReader(open(os.path.join(RAW, "argendata", "ISA_salario_real_i3.csv"))):
    S.append([row["ano"], "argendata_cedlas_salario_medio_real", r(float(row["salario"]), 2), "pesos constantes de 2014", DIRECTO, US.format("ISA_salario_real_i3.csv"),
              "Salario medio real 1947-2022 (CEDLAS-ISA via Argendata)."])
for row in csv.DictReader(open(os.path.join(RAW, "argendata", "ISA_salario_real_i1.csv"))):
    if row["valor"]:
        S.append([row["ano"], "cedlas_eph_" + row["variable"], r(float(row["valor"]), 2), "indice 1992=100", DIRECTO, US.format("ISA_salario_real_i1.csv"),
                  "Ingreso laboral real (EPH, todos los ocupados) a precios de dic-2016; CEDLAS-ISA via Argendata. 'ingresohorrario' = ingreso horario (sic)."])
ripte = api("158.1_REPTE_0_0_5")
rr = {k: ripte[k] / emp_pr[k] for k in ripte if k in emp_pr}
rs = {k: ripte[k] / emp_sl[k] for k in ripte if k in emp_sl}
ya, yb = defaultdict(list), defaultdict(list)
for k in rr:
    ya[k[:4]].append(rr[k]); yb[k[:4]].append(rs[k])
base_a, base_b = sum(ya["1995"]) / 12, sum(yb["1995"]) / 12
for y in sorted(ya):
    n = len(ya[y])
    nota = "RIPTE (Sec. Trabajo, asalariados registrados estables) deflactado por ipc_empalmado_mensual.csv; promedio anual" + ("" if n == 12 else f" de {n} meses (anio incompleto)")
    S.append([y, "ripte_real_ipc_promedio_provincias", r(sum(ya[y]) / n / base_a * 100, 2), "indice 1995=100", CALC, API.format("158.1_REPTE_0_0_5"), nota])
    S.append([y, "ripte_real_ipc_san_luis", r(sum(yb[y]) / n / base_b * 100, 2), "indice 1995=100", CALC, API.format("158.1_REPTE_0_0_5"), nota])
S.sort(key=lambda s: (s[1], s[0]))
write("salario_real.csv", ["anio", "serie", "valor", "unidad", "verificacion", "fuente_url", "nota"], S)
ba, bb = rr["2016-12"], rs["2016-12"]
write("ripte_real_mensual.csv", ["fecha", "ripte_nominal_pesos", "ripte_real_ipc_promedio_provincias_dic2016_100", "ripte_real_ipc_san_luis_dic2016_100", "fuente_url"],
      [[k + "-01", ripte[k], r(rr[k] / ba * 100, 3), r(rs[k] / bb * 100, 3), API.format("158.1_REPTE_0_0_5")] for k in sorted(rr)])
print("probit d1", d1, "d2", d2)
