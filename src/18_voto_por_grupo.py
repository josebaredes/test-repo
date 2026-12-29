"""¿Se puede traducir el ICG de cada grupo de votantes a voto al oficialismo? Prueba en las tres zonas del ICG
(CABA, Prov. Buenos Aires, Interior), donde sí se conoce el voto real. Resultado: no valida (ver docs/informe.md),
por eso no se estiman votos por sexo, edad ni educación.
Salida: output/voto_grupo_calibracion.csv"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf
g = pd.read_csv("data/processed/icg_grupos_mensual.csv", parse_dates=["fecha"])
m = pd.read_csv("data/processed/icg_mensual.csv", parse_dates=["fecha"])[["fecha", "icg_utdt"]]
x = pd.read_csv("data/processed/panel_nacional.csv", parse_dates=["fecha"]); x = x[x.anio >= 2003]
p = pd.read_csv("data/processed/panel_provincia.csv")
# ICG de cada grupo: promedio ponderado de los 3 meses previos a la elección, como desvío respecto del total
rows = []
for _, e in x.iterrows():
    f1 = e.fecha.to_period("M").to_timestamp() - pd.DateOffset(months=1); f0 = f1 - pd.DateOffset(months=2)
    w = g[(g.fecha >= f0) & (g.fecha <= f1)]; nac = m[(m.fecha >= f0) & (m.fecha <= f1)].icg_utdt.mean()
    t = w.groupby(["dimension", "grupo"]).apply(lambda q: np.average(q.icg, weights=q.n)).rename("icg").reset_index()
    t["anio"], t["icg_nac"], t["voto_nac"], t["oficialismo"] = e.anio, nac, e.voto_dip, e.nombre_oficialismo
    rows.append(t)
d = pd.concat(rows); d["icg_desvio"] = d.icg - d.icg_nac
# voto real por zona
p["zona"] = np.where(p.provincia == "CABA", "CABA", np.where(p.provincia == "Buenos Aires", "Prov. Buenos Aires", "Interior"))
p = p[(p.anio >= 2003) & p.voto_ofi_dip.notna()]
z = p.groupby(["anio", "zona"]).apply(lambda q: np.average(q.voto_ofi_dip, weights=q.positivos_dip)).rename("voto_zona").reset_index()
c = d[d.dimension == "Zona"].merge(z, left_on=["anio", "grupo"], right_on=["anio", "zona"]); c["voto_desvio"] = c.voto_zona - c.voto_nac
r = smf.ols("voto_desvio ~ icg_desvio - 1", c).fit(cov_type="cluster", cov_kwds={"groups": c.anio})
r2 = smf.ols("voto_desvio ~ icg_desvio + C(grupo) - 1", c).fit(cov_type="cluster", cov_kwds={"groups": c.anio})
K = float(r.params.icg_desvio); c["voto_estimado"] = c.voto_nac + K * c.icg_desvio; c["error"] = c.voto_zona - c.voto_estimado
print(f"Calibración por zona: cada punto de ICG sobre el promedio = {K:.1f} pts de voto (ee {r.bse.icg_desvio:.1f}, n={len(c)}, R2={r.rsquared:.2f}) | con piso propio de cada zona: {r2.params.icg_desvio:.1f} (ee {r2.bse.icg_desvio:.1f})")
print("error típico por zona:", round(np.sqrt((c.error ** 2).mean()), 2), "| suponiendo que todas las zonas votan como el país:", round(np.sqrt((c.voto_desvio ** 2).mean()), 2))
print(c.pivot(index="anio", columns="grupo", values="error").round(1).to_string())
c[["anio", "oficialismo", "grupo", "icg", "icg_nac", "voto_zona", "voto_nac", "voto_estimado", "error"]].round(2).to_csv("output/voto_grupo_calibracion.csv", index=False)
