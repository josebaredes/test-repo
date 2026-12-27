"""Modelos nacionales del voto al oficialismo (diputados, 1985-2025) con validación dejando una elección afuera."""
import pandas as pd, numpy as np, itertools, statsmodels.api as sm
x = pd.read_csv("data/processed/panel_nacional.csv")
x["linf_acel_w"] = x.linf_acel.clip(-60, 60)      # 1991 (fin de la híper) es un outlier de -200
Y = "voto_dip"
CAND = ["pib_2a", "pib_pond", "linf_12m", "linf_3m", "linf_acel_w", "linf_acel_corta", "salario_real_var_12m", "jub_min_real_var_12m",
        "pobreza_var_24m", "pobreza_var_12m", "desocup_var_2a", "tcr_desvio", "tcr_var_12m", "meses_mandato", "presidencial", "mandatos_partido", "brecha"]
def loo(df, vars_):
    z = df[[Y, "anio"] + vars_].dropna().reset_index(drop=True)
    pred = []
    for i in range(len(z)):
        tr = z.drop(i)
        b = sm.OLS(tr[Y], sm.add_constant(tr[vars_])).fit()
        pred.append(float(b.predict(sm.add_constant(z[vars_], has_constant="add").iloc[[i]]).iloc[0]) if vars_ else tr[Y].mean())
    e = z[Y] - np.array(pred)
    full = sm.OLS(z[Y], sm.add_constant(z[vars_])).fit() if vars_ else None
    return dict(vars=" + ".join(vars_) or "(solo promedio)", n=len(z), rmse_loo=np.sqrt((e ** 2).mean()), mae_loo=e.abs().mean(),
                r2=full.rsquared if full else 0, r2_adj=full.rsquared_adj if full else 0), z.assign(pred_loo=pred), full
res = []
for k in (0, 1, 2, 3):
    for c in itertools.combinations(CAND, k):
        if {"pib_2a", "pib_pond"} <= set(c) or sum(v.startswith("linf") for v in c) > 1 or {"pobreza_var_24m", "pobreza_var_12m"} <= set(c): continue
        res.append(loo(x, list(c))[0])
r = pd.DataFrame(res).sort_values("rmse_loo")
r.to_csv("output/nacional_modelos_loo.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 80)
print("Base (promedio):", r[r.vars == "(solo promedio)"].round(2).to_dict("records"))
print(r[r.n == 21].head(15).round(2).to_string(index=False))
print("\nUna variable:"); print(r[~r.vars.str.contains(r"\+") & (r.vars != "(solo promedio)")].round(2).to_string(index=False))
# modelo elegido a priori (no por búsqueda): crecimiento 2 años + aceleración de inflación + salario real
for spec in (["pib_2a"], ["pib_2a", "linf_acel_corta"], ["pib_2a", "linf_acel_corta", "salario_real_var_12m"], ["pib_2a", "brecha"], ["pib_2a", "linf_3m", "meses_mandato"]):
    s, z, full = loo(x, spec)
    print("\n###", s["vars"], "| n", s["n"], "| R2", round(s["r2"], 2), "| RMSE LOO", round(s["rmse_loo"], 2))
    print(pd.DataFrame({"coef": full.params, "ee": full.bse, "t": full.tvalues}).round(3).to_string())
s, z, full = loo(x, ["pib_2a", "linf_acel_corta"])
z["error"] = z[Y] - z.pred_loo; print(z[["anio", Y, "pred_loo", "error"]].round(1).to_string(index=False))
# ICG
g = x.dropna(subset=["icg_utdt"]).copy(); g["icg_x20"] = g.icg_utdt * 20
print("\nICG x 20 vs voto dip: RMSE", round(np.sqrt(((g.icg_x20 - g[Y]) ** 2).mean()), 2), "| corr", round(g.icg_utdt.corr(g[Y]), 2), "| corr con voto presi", round(g.icg_utdt.corr(g.voto_presi), 2))
for spec in (["icg_utdt"], ["icg_utdt", "pib_2a"], ["icc_utdt"], ["icg_utdt", "icc_utdt"]):
    for nom, gg in (("2003-2025", g), ("sin 2003", g[g.anio != 2003])):
        s, z, full = loo(gg, spec)
        print(spec, nom, "n", s["n"], "R2", round(s["r2"], 2), "RMSE LOO", round(s["rmse_loo"], 2), "coef", full.params.round(2).to_dict())
s0 = loo(g, [])[0]; print("base promedio 2003-2025: RMSE LOO", round(s0["rmse_loo"], 2))
print(g[["anio", "tipo", Y, "voto_presi", "icg_utdt", "icg_x20", "icc_utdt"]].round(1).to_string(index=False))
