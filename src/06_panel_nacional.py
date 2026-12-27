"""Panel nacional: voto al oficialismo (diputados y presidente) + economía a la fecha de la elección.
Salida: data/processed/panel_nacional.csv"""
import pandas as pd, numpy as np
t = pd.read_csv("data/raw/elecciones_nac_total.csv")
f = pd.read_csv("data/processed/features_eleccion.csv")
d = t[t.categoria == "dip"][["anio", "pct_oficialismo_nacional", "pct_oficialismo_nucleo", "pct_principal_oposicion", "participacion_pct", "nombre_oficialismo"]]
d = d.rename(columns={"pct_oficialismo_nacional": "voto_dip", "pct_oficialismo_nucleo": "voto_dip_nucleo", "pct_principal_oposicion": "opo_dip"})
p = t[t.categoria == "presi"][["anio", "pct_oficialismo_nacional"]].rename(columns={"pct_oficialismo_nacional": "voto_presi"})
x = f.merge(d, on="anio").merge(p, on="anio", how="left")
x = x[x.anio >= 1985].reset_index(drop=True)
# voto previo del MISMO espacio político (diputados): para la primera elección de un gobierno, su voto cuando era oposición
prov = pd.read_csv("data/raw/elecciones_nac_provincia.csv")
x["voto_dip_prev"] = x.voto_dip.shift(1)
prev_espacio = {1985: 47.97,  # UCR dip 1983
                1991: None, 2001: None, 2003: None, 2005: None, 2017: None, 2021: None, 2025: None}
x["cambio_gobierno"] = x.partido_gob.ne(x.partido_gob.shift(1)).astype(int)   # primera elección de un nuevo oficialismo
x["peronista"] = x.partido_gob.isin(["PJ", "FPV", "FdT"]).astype(int)
x["presidencial"] = (x.tipo == "presi").astype(int)
x["reeleccion_presidente"] = x.anio.isin([1995, 2011, 2019]).astype(int)      # el presidente en ejercicio es candidato
x["mandatos_partido"] = [1, 1, 2, 1, 1, 2, 2, 3, 1, 1, 1, 1, 2, 2, 3, 3, 1, 1, 1, 1, 1][: len(x)]  # nro. de mandato consecutivo del espacio
x["anio_atipico"] = x.anio.isin([2003]).astype(int)   # 2003: presidente interino, peronismo dividido en 3 listas
x.to_csv("data/processed/panel_nacional.csv", index=False)
print(x[["anio", "tipo", "partido_gob", "voto_dip", "voto_presi", "voto_dip_prev", "cambio_gobierno", "mandatos_partido", "icg_utdt"]].round(1).to_string())
V = ["pib_pond", "pib_var", "pib_2a", "linf_12m", "linf_3m", "linf_acel", "linf_acel_corta", "salario_real_var_12m", "salario_real_var_24m", "jub_min_real_var_12m",
     "pobreza", "pobreza_var_12m", "pobreza_var_24m", "desocup", "desocup_var", "desocup_var_2a", "empleo_var", "brecha", "tcr_desvio", "tcr_var_12m", "tcr_var_24m", "meses_mandato", "icg_utdt", "icc_utdt"]
r = []
for v in V:
    for nom, s in (("todas", x), ("sin 2003", x[x.anio != 2003]), ("desde 1991", x[x.anio >= 1991])):
        z = s[[v, "voto_dip"]].dropna()
        r.append(dict(variable=v, muestra=nom, n=len(z), corr=z[v].corr(z.voto_dip), corr_rango=z[v].corr(z.voto_dip, method="spearman")))
c = pd.DataFrame(r).pivot(index="variable", columns="muestra", values="corr").loc[V]
c["n"] = [x[v].notna().sum() for v in V]
c.to_csv("output/nacional_correlaciones.csv")
print(c.round(2).to_string())
