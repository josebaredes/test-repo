"""Índice de Confianza del Consumidor (UTDT): qué lo mueve, total y por región. Salida: output/icc_economia_coef.csv"""
import pandas as pd, statsmodels.formula.api as smf
d = pd.read_csv("data/processed/icg_mensual.csv", parse_dates=["fecha"]); d["meses2"] = d.meses ** 2
X = ["log_inf_m", "emae_var_12m", "salario_real_var_12m", "brecha", "meses", "meses2"]
out = []
for y in ("icc_utdt", "icc_capital", "icc_gba", "icc_interior"):
    dd = d.dropna(subset=[y] + X)
    r = smf.ols(f"{y} ~ {' + '.join(X)} + C(presidencia)", dd).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    out.append(pd.DataFrame({"indice": y, "variable": X, "coef": r.params[X].values, "t": r.tvalues[X].values, "n": int(r.nobs), "r2": r.rsquared}))
o = pd.concat(out); o.to_csv("output/icc_economia_coef.csv", index=False)
print(o.pivot(index="variable", columns="indice", values="coef").round(3).to_string()); print(o.pivot(index="variable", columns="indice", values="t").round(1).to_string())
