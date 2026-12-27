"""Grupos de votantes dentro de cada provincia (departamentos, 2005-2019).
(1) voto al oficialismo por tercil socioeconómico del departamento; (2) qué rasgos amplifican cada variable económica."""
import pandas as pd, numpy as np, statsmodels.formula.api as smf, warnings
warnings.filterwarnings("ignore")
m = pd.read_csv("data/processed/panel_depto.csv")
f = pd.read_csv("data/processed/features_eleccion.csv")
# para cada año se usa la categoría presidencial si existe; si no, diputados
m["pri"] = (m.categoria == "presi").astype(int)
m = m.sort_values("pri").drop_duplicates(["anio", "link"], keep="last")
z = lambda v: (v - v.mean()) / v.std()
m["nse"] = z(m.c2010_pct_hog_computadora)                    # nivel socioeconómico: % hogares con computadora 2010
m["g_universitarios"] = z(m.c2022_pct_25mas_universitario_completo)
m["g_precariedad"] = z(m.c2010_pct_hog_sin_heladera)
m["g_urbano"] = z(np.log(m.densidad_2010_hab_km2.clip(lower=0.01)))
m["g_agro"] = z(m.c2022_pct_ocup_agro)
m["g_empleo_publico"] = z(m.c2022_pct_ocup_admpub)
m["g_industria"] = z(m.c2022_pct_ocup_industria)
m["g_sin_cobertura"] = z(m.c2022_pct_pob_sin_cobertura_salud)   # proxy de informalidad
G = ["nse", "g_universitarios", "g_precariedad", "g_urbano", "g_agro", "g_empleo_publico", "g_industria", "g_sin_cobertura"]
m = m.merge(f, on="anio")
m["peronista"] = (m.anio <= 2015).astype(int)
# (1) terciles ponderados por población
m = m.sort_values("nse"); cut = m.drop_duplicates("link").sort_values("nse")
cum = cut.pob_2010.cumsum() / cut.pob_2010.sum()
lims = [cut.nse[cum >= q].iloc[0] for q in (1 / 3, 2 / 3)]
m["tercil_nse"] = np.where(m.nse <= lims[0], "1 bajo", np.where(m.nse <= lims[1], "2 medio", "3 alto"))
t = m.groupby(["anio", "categoria", "tercil_nse"]).apply(lambda q: q.votos_ofi.sum() / q.positivos.sum() * 100).unstack().round(1)
t["alto - bajo"] = t["3 alto"] - t["1 bajo"]
t = t.reset_index().merge(f[["anio", "partido_gob", "pib_2a", "inf_12m", "salario_real_var_12m", "pobreza_var_24m", "brecha"]].round(1), on="anio")
t.to_csv("output/depto_voto_por_tercil.csv", index=False)
pd.set_option("display.width", 220); print(t.to_string(index=False))
# (2) interacciones: voto relativo al promedio de su provincia en esa elección, EF de departamento x signo del gobierno
m["w"] = m.positivos
m["y"] = m.voto_ofi - m.groupby(["anio", "provincia"]).voto_ofi.transform("mean")
for g in G: m[g + "_r"] = m[g] - m.groupby("provincia")[g].transform("mean")      # rasgo relativo al promedio de su provincia
m["fe"] = m.link.astype(int).astype(str) + "_" + m.peronista.astype(str)
m["y_d"] = m.y - m.groupby("fe").y.transform("mean")
rows = []
X = ["pib_2a", "linf_12m", "salario_real_var_12m", "pobreza_var_24m", "brecha", "tcr_var_12m"]
for per, nom in ((1, "FPV 2005-2015"), (0, "Cambiemos 2017-2019")):
    d = m[m.peronista == per]
    for xv in X:
        d = d.assign(xc=d[xv] - d[xv].mean())
        for g in G:
            d2 = d.assign(i=d.xc * d[g + "_r"])
            d2["i_d"] = d2.i - d2.groupby("fe").i.transform("mean")
            r = smf.ols("y_d ~ i_d - 1", d2).fit(cov_type="cluster", cov_kwds={"groups": d2.link})
            rows.append(dict(gobierno=nom, variable=xv, rasgo=g, coef=r.params["i_d"], t=r.tvalues["i_d"], elecciones=d2.anio.nunique(), n=len(d2)))
h = pd.DataFrame(rows); h.to_csv("output/depto_heterogeneidad.csv", index=False)
print(h.pivot_table(index=["gobierno", "variable"], columns="rasgo", values="coef").round(2).to_string())
print(h.pivot_table(index=["gobierno", "variable"], columns="rasgo", values="t").round(1).to_string())
