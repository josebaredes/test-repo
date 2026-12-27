"""Validaciones del dataset electoral (data/raw/elecciones_nac_provincia.csv y elecciones_nac_total.csv)."""
import os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = pd.read_csv(os.path.join(ROOT, "data", "raw", "elecciones_nac_provincia.csv")).fillna("")
t = pd.read_csv(os.path.join(ROOT, "data", "raw", "elecciones_nac_total.csv"))
pd.set_option("display.width", 250)

print("== (a) suma de pct por elección-provincia")
s = d.groupby(["anio", "categoria", "provincia"]).pct.sum()
print("   n=%d  min=%.2f  max=%.2f  (fuera de 99.5-100.5: %d)" % (len(s), s.min(), s.max(), ((s < 99.5) | (s > 100.5)).sum()))
print("== cobertura: provincias por elección")
print(d.groupby(["categoria", "anio"]).provincia.nunique().unstack(0).fillna(0).astype(int).T.to_string())
print("== (b) agregado nacional ponderado por votos vs. referencia")
REF = {("presi", 1989): 37.1, ("presi", 1995): 49.94, ("presi", 1999): 38.27, ("presi", 2003): 22.25, ("presi", 2007): 45.28, ("presi", 2011): 54.11,
       ("presi", 2015): 37.08, ("presi", 2019): 40.28, ("presi", 2023): 36.78, ("dip", 2009): 31.0, ("dip", 2013): 33.0, ("dip", 2017): 42.0,
       ("dip", 2021): 34.0, ("dip", 2025): 41.0}
x = t[t.anio != 1983][["anio", "categoria", "pct_oficialismo_nacional", "pct_oficialismo_nucleo", "pct_oficialismo_wikipedia"]].copy()
x["ref_conocida"] = [REF.get((c, a)) for a, c in zip(x.anio, x.categoria)]
x["dif_vs_ref"] = (x.pct_oficialismo_nacional - x.ref_conocida).round(2)
x["dif_vs_wiki"] = (x.pct_oficialismo_nacional - x.pct_oficialismo_wikipedia).round(2)
print(x.to_string(index=False))
print("== 1983:", t[t.anio == 1983][["categoria", "pct_ucr_1983", "pct_pj_1983"]].to_dict("records"))
print("== provincias con oficialismo ausente o <8%")
o = d[d.bloque == "OFICIALISMO_NAC"].groupby(["anio", "categoria", "provincia"]).pct.sum()
allk = d[d.anio != 1983].groupby(["anio", "categoria", "provincia"]).size().index
print([(k, round(o.get(k, 0), 1)) for k in allk if o.get(k, 0) < 8])
print("== filas con nota DUDOSO:", d[d.nota.str.contains("DUDOSO")].groupby(["anio", "categoria", "provincia"]).size().to_dict())
