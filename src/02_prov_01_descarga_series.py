#!/usr/bin/env python3
"""Descarga distribuciones CSV subnacionales del catálogo SSPM (infra.datos.gob.ar).

Nota: la API apis.datos.gob.ar/series devuelve vacías varias series de la EPH puntual 1974-2003
(p.ej. desocupación de Gran Córdoba / GBA), por eso se bajan los CSV completos de cada distribución.
Salida: data/raw/prov/sspm/<id>__<archivo>.csv y data/raw/prov/sspm/_catalogo_sspm.json
"""
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "raw", "prov", "sspm")
os.makedirs(OUT, exist_ok=True)
UA = "research-script/1.0"
CAT = "https://infra.datos.gob.ar/catalog/sspm/data.json"
DISTS = [
    "341.1", "342.1", "343.1", "344.1",            # EPH puntual 1974-2003 por aglomerado
    "43.2", "44.2", "45.2",                        # EPH continua trimestral por aglomerado
    "63.1", "63.2", "64.1", "64.2",                # pobreza por aglomerado
    "154.1",                                       # asalariados registrados privados por provincia (SIPA)
    "70.1", "71.1", "72.1", "73.1",                # INDEC puestos y remuneraciones privados por provincia 2006-2014
    "193.1", "193.2", "194.1", "195.1", "196.1", "197.1", "198.1", "199.1", "199.2",  # IPC provinciales
    "350.1",                                       # exportaciones por provincia y rubro
]


def curl(url, dest):
    for i in range(5):
        r = subprocess.run(["curl", "-sL", "-m", "180", "-A", UA, "-o", dest, "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        if r.stdout.strip() == "200":
            return
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"fallo {url}: {r.stdout}")


def main():
    cat = os.path.join(OUT, "_catalogo_sspm.json")
    if not os.path.exists(cat):
        curl(CAT, cat)
    d = json.load(open(cat, encoding="utf-8"))
    urls = {r["identifier"]: r["downloadURL"] for ds in d["dataset"] for r in ds.get("distribution", [])
            if r.get("identifier") in DISTS}
    for k in DISTS:
        dest = os.path.join(OUT, f"{k}__{os.path.basename(urls[k])}")
        if os.path.exists(dest) and "--force" not in sys.argv:
            continue
        curl(urls[k], dest)
        print(k, os.path.getsize(dest), flush=True)
        time.sleep(0.5)


if __name__ == "__main__":
    main()
