"""Panel provincia x elección: voto al oficialismo nacional (diputados y presidente).
Salida: data/processed/panel_provincia.csv"""
import pandas as pd, numpy as np
p = pd.read_csv("data/raw/elecciones_nac_provincia.csv")
f = pd.read_csv("data/processed/features_eleccion.csv")
o = p[p.bloque == "OFICIALISMO_NAC"].groupby(["anio", "categoria", "provincia"]).pct.sum().rename("voto_ofi")
todas = p.groupby(["anio", "categoria", "provincia"]).votos.sum().rename("positivos")
d = pd.concat([todas, o], axis=1).reset_index()
d = d[d.anio >= 1985]
d["voto_ofi"] = d.voto_ofi.fillna(0)
d["sin_lista_oficialista"] = (d.voto_ofi < 3).astype(int)      # provincias donde el oficialismo no presentó lista propia identificable
w = d.pivot_table(index=["anio", "provincia"], columns="categoria", values=["voto_ofi", "positivos", "sin_lista_oficialista"]).reset_index()
w.columns = ["_".join([c for c in col if c]) for col in w.columns]
x = w.merge(f, on="anio")
x["peronista"] = x.partido_gob.isin(["PJ", "FPV", "FdT"]).astype(int)
x["presidencial"] = (x.tipo == "presi").astype(int)
x["linf_acel_w"] = x.linf_acel.clip(-60, 60)
x.to_csv("data/processed/panel_provincia.csv", index=False)
print(x.shape, x.groupby("anio").voto_ofi_dip.agg(["count", "mean", "min", "max"]).round(1).to_string())
print(x[x.sin_lista_oficialista_dip == 1][["anio", "provincia", "voto_ofi_dip"]].to_string())
