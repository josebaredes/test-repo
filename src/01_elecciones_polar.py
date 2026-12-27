"""Agrega los resultados por mesa de PolAr_Data (2003-2019) a nivel departamento.

Uso: python src/01_elecciones_polar.py <carpeta del clon de electorArg/PolAr_Data>
Salida: data/processed/votos_depto_2003_2019.csv.gz
"""
import sys, re, glob, os
import pandas as pd

src = sys.argv[1]
out = []
for f in sorted(glob.glob(os.path.join(src, "data", "*.csv"))):
    m = re.match(r"(.+)_(dip|sen|presi)_(gral|paso|balota)(\d{4})\.csv", os.path.basename(f))
    if not m:
        continue
    _, cat, turno, anio = m.groups()
    df = pd.read_csv(f, dtype=str)
    df.columns = [c.strip() for c in df.columns]
    ids = ["codprov", "depto", "coddepto", "circuito", "mesa"]
    num = [c for c in df.columns if c not in ids]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce").fillna(0)
    listas = [c for c in num if c not in ("electores", "blancos", "nulos")]
    df["depto"] = df["depto"].str.strip()
    g = df.groupby(["codprov", "coddepto"]).agg(
        depto=("depto", "first"), **{c: (c, "sum") for c in num}).reset_index()
    base = g[["codprov", "coddepto", "depto", "electores", "blancos", "nulos"]].copy()
    base["positivos"] = g[listas].sum(axis=1)
    long = g.melt(id_vars=["codprov", "coddepto"], value_vars=listas, var_name="lista", value_name="votos")
    long = long.merge(base, on=["codprov", "coddepto"])
    lf = os.path.join(src, "listas", f"listas_{cat}_{turno}{anio}.csv")
    if os.path.exists(lf):
        l = pd.read_csv(lf, dtype=str)
        l.columns = ["lista", "codprov", "nombre_lista"]
        l["nombre_lista"] = l["nombre_lista"].str.strip()
        l = l.drop_duplicates(["lista", "codprov"])
        long = long.merge(l, on=["lista", "codprov"], how="left")
    else:
        long["nombre_lista"] = None
    long.insert(0, "anio", int(anio)); long.insert(1, "categoria", cat); long.insert(2, "turno", turno)
    out.append(long)
res = pd.concat(out, ignore_index=True)
res.to_csv("data/processed/votos_depto_2003_2019.csv.gz", index=False)
print(res.shape, res.nombre_lista.isna().mean())
print(res.groupby(["anio", "categoria", "turno"]).agg(prov=("codprov", "nunique"), positivos=("votos", "sum")))
