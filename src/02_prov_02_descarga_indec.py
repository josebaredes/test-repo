#!/usr/bin/env python3
"""Descarga cuadros de INDEC (www.indec.gob.ar/ftp) y el anexo CEPAL (espejo en GitHub).

- Censo 2010, cuadros definitivos por provincia con apertura por departamento (P1, P4, P7, H3, H4, H22, V2)
  y cuadros de total país.
- Censo 2022, cuadros por provincia con apertura por departamento (est, educacion, hogares, salud, actividad).
- NBI por provincia 1980-2022 (serie_nbi_2022.xlsx), PBG 2004 por provincia (PIB_provincial_06_17.xls).
- CEPAL-MECON VAB provincial 2004-2024 (Jurisdiccion_52sectores.xlsx) desde un espejo público en GitHub,
  porque www.cepal.org / repositorio.cepal.org devuelven desafío de Cloudflare (403).
- Argendata/Fundar (GitHub): benchmarks históricos de VAB provincial, NBI 2022 por departamento, recursos propios.
"""
import os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "prov")
UA = "research-script/1.0"
BASE = "https://www.indec.gob.ar"

PROV10 = ["Caba", "Buenos_Aires", "Catamarca", "Chaco", "Chubut", "Cordoba", "Corrientes", "Entre_Rios",
          "Formosa", "Jujuy", "La_Pampa", "La_Rioja", "Mendoza", "Misiones", "Neuquen", "Rio_Negro", "Salta",
          "San_Juan", "San_Luis", "Santa_Cruz", "Santa_Fe", "Santiago_del_Estero", "Tierra_del_Fuego", "Tucuman"]
CUADROS10 = ["P1", "P4", "P7", "H3", "H4", "H22", "V2"]
TP10 = ["P1", "P2", "P3", "P4", "P7", "P29", "P30", "H3", "H4", "H22", "V1", "V2"]
TEMAS22 = {"est": [1, 2], "educacion": [3], "hogares": [3, 7], "salud": [1], "actividad_economica": [1, 3, 6, 9]}


def get(url, dest, binary_magic=True):
    if os.path.exists(dest) and os.path.getsize(dest) > 0 and "--force" not in sys.argv:
        return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for i in range(4):
        r = subprocess.run(["curl", "-sL", "-m", "120", "-A", UA, "-o", dest, "-w", "%{http_code} %{content_type}", url],
                           capture_output=True, text=True)
        code, _, ctype = r.stdout.partition(" ")
        if code == "200" and "html" not in ctype:
            time.sleep(0.3)
            return True
        if code == "200" and "html" in ctype:   # INDEC devuelve la home (200, html) cuando el archivo no existe
            os.remove(dest)
            return False
        time.sleep(2 * (i + 1))
    if os.path.exists(dest):
        os.remove(dest)
    return False


def main():
    faltan = []
    # --- Censo 2010
    for p in PROV10:
        for c in CUADROS10:
            ok = get(f"{BASE}/ftp/censos/2010/CuadrosDefinitivos/{c}-P_{p}.xls", os.path.join(RAW, "censo2010", f"{c}-P_{p}.xls"))
            if not ok:
                faltan.append(f"censo2010 {c} {p}")
    for c in TP10:
        get(f"{BASE}/ftp/censos/2010/CuadrosDefinitivos/{c}-P_Total_pais.xls", os.path.join(RAW, "censo2010", f"{c}-P_Total_pais.xls"))
    # --- Censo 2022: la lista de archivos sale de la página de resultados
    idx = os.path.join(RAW, "censo2022", "_indice_Nivel4_Tema_2_41_165.html")
    get(f"{BASE}/Nivel4/Tema/2/41/165", idx, binary_magic=False) or subprocess.run(
        ["curl", "-sL", "-m", "180", "-A", UA, "-o", idx, f"{BASE}/Nivel4/Tema/2/41/165"])
    html = open(idx, encoding="utf-8", errors="ignore").read()
    links = sorted(set(re.findall(r'href="[^"]*?(/ftp/cuadros/poblacion/c2022_[a-z]+_[a-z_]+_c\d+(?:_\d+)?\.xlsx)"', html)))
    for l in links:
        m = re.match(r"/ftp/cuadros/poblacion/c2022_([a-z]+)_([a-z_]+)_c(\d+)(?:_\d+)?\.xlsx", l)
        prov, tema, n = m.group(1), m.group(2), int(m.group(3))
        if tema in TEMAS22 and n in TEMAS22[tema]:
            if not get(BASE + l, os.path.join(RAW, "censo2022", os.path.basename(l))):
                faltan.append("censo2022 " + l)
    # --- otros INDEC
    get(f"{BASE}/ftp/cuadros/sociedad/serie_nbi_2022.xlsx", os.path.join(RAW, "indec", "serie_nbi_2022.xlsx"))
    get(f"{BASE}/ftp/cuadros/economia/PIB_provincial_06_17.xls", os.path.join(RAW, "indec", "PIB_provincial_06_17.xls"))
    # --- CEPAL (espejo GitHub) y exportaciones
    get("https://raw.githubusercontent.com/jumar-projects/pipeline-etl-flor-econ-ar/main/Dataset/Jurisdiccion_52sectores.xlsx",
        os.path.join(RAW, "cepal", "Jurisdiccion_52sectores.xlsx"))
    # --- Argendata (Fundar), espejo público en GitHub de series ya procesadas
    AD = "https://raw.githubusercontent.com/argendatafundar/data/main/"
    for f in ["CRECIM/provincia_part_vab.csv", "CRECIM/provincia_pib_pc.csv", "ESTPRO/densidad_nbi.csv",
              "ESTPRO/densidad_nbi.json", "TRIBUT/recursos_propios_y_pbg_per_capita.csv",
              "TRIBUT/recaudacion_de_ingresos_brutos_en_relacion_al_pbg.csv",
              "INFDES/tasa_informalidad_provincia_definicion_productiva_legal.csv"]:
        if not get(AD + f, os.path.join(RAW, "argendata", f.replace("/", "__"))):
            faltan.append("argendata " + f)
    print("faltantes:", faltan)


if __name__ == "__main__":
    main()
