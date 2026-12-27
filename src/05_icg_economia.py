"""Etapa A: cómo la economía mueve el ICG (UTDT), datos mensuales.
Salidas: data/processed/icg_mensual.csv, output/icg_economia_coef.csv"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf, requests, io, os
m = pd.read_csv("data/processed/macro_mensual.csv", parse_dates=["fecha"]).set_index("fecha")
comp = {"icg_eval_general": "370.3_EVALUACIONRAL_0_0_18_90", "icg_interes_general": "370.3_INTERES_GERAL_0_0_15_61",
        "icg_eficiencia": "370.3_EFICIENCIACIA_0_0_10_66", "icg_honestidad": "370.3_HONESTIDADDAD_0_0_10_58",
        "icg_capacidad": "370.3_CAPACIDADDAD_0_0_9_83", "icc_capital": "380.3_DESAGREGACTAL_0_T_30",
        "icc_gba": "380.3_DESAGREGACGBA_0_T_26", "icc_interior": "380.3_DESAGREGACIOR_0_T_31"}
f = "data/raw/macro/icg_icc_componentes.csv"
if not os.path.exists(f):
    r = requests.get("https://apis.datos.gob.ar/series/api/series/", params={"ids": ",".join(comp.values()), "format": "csv", "limit": 1000}, timeout=60)
    c = pd.read_csv(io.StringIO(r.text)); c.columns = ["fecha"] + list(comp); c.to_csv(f, index=False)
c = pd.read_csv(f, parse_dates=["fecha"]).set_index("fecha")
d = m.join(c)
GOB = [("2001-11", "De la Rúa"), ("2002-01", "Duhalde"), ("2003-05", "Kirchner"), ("2007-12", "CFK 1"), ("2011-12", "CFK 2"),
       ("2015-12", "Macri"), ("2019-12", "A. Fernández"), ("2023-12", "Milei")]
d["presidencia"] = None; d["meses"] = np.nan
for i, (ini, n) in enumerate(GOB):
    a = pd.Timestamp(ini + "-01"); b = pd.Timestamp(GOB[i + 1][0] + "-01") if i + 1 < len(GOB) else pd.Timestamp("2027-12-01")
    s = (d.index >= a) & (d.index < b)
    d.loc[s, "presidencia"] = n; d.loc[s, "meses"] = (d.index[s].year - a.year) * 12 + d.index[s].month - a.month
d["peronista"] = d.presidencia.isin(["Duhalde", "Kirchner", "CFK 1", "CFK 2", "A. Fernández"]).astype(int)
d["inf_m3"] = (d.ipc / d.ipc.shift(3)) ** (1 / 3) * 100 - 100                 # inflación mensual promedio, últimos 3 meses
d["log_inf_m"] = np.log10(d.inf_m3.clip(lower=0.1))                          # como Gervasoni-De Leo: log10 de la inflación mensual
d["inf_m3_oficial"] = (d.ipc_oficial / d.ipc_oficial.shift(3)) ** (1 / 3) * 100 - 100
d["log_inf_m_oficial"] = np.log10(d.inf_m3_oficial.clip(lower=0.1))
d["brecha"] = d.brecha.clip(lower=0)
d["meses2"] = d.meses ** 2
d["deval_3m"] = d.usd_oficial.pct_change(3) * 100
d = d.loc["2001-11-01":"2026-09-01"]
d[["icg_utdt", "presidencia", "meses", "peronista", "inf_m3", "log_inf_m", "emae_var_12m", "salario_real_var_12m", "jub_min_real_var_12m",
   "brecha", "tcr_var_12m", "tcr_desvio", "deval_3m", "icc_utdt"] + list(comp)].to_csv("data/processed/icg_mensual.csv")

def fit(formula, data, nombre):
    x = data.dropna(subset=[v for v in ["icg_utdt", "log_inf_m", "emae_var_12m", "salario_real_var_12m", "brecha", "tcr_var_12m", "log_inf_m_oficial"] if v in formula])
    r = smf.ols(formula, x).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    t = pd.DataFrame({"modelo": nombre, "coef": r.params, "ee": r.bse, "t": r.tvalues, "n": int(r.nobs), "r2": r.rsquared})
    return r, t[~t.index.str.contains("presidencia|Intercept")]
E_ = "log_inf_m + emae_var_12m + salario_real_var_12m + brecha + tcr_var_12m"
out = []
r1, t = fit(f"icg_utdt ~ {E_} + meses + meses2", d, "sin efectos fijos"); out.append(t)
r2, t = fit(f"icg_utdt ~ {E_} + meses + meses2 + C(presidencia)", d, "con efecto fijo por presidencia"); out.append(t)
r3, t = fit(f"icg_utdt ~ log_inf_m + salario_real_var_12m + brecha + tcr_var_12m + meses + meses2 + C(presidencia)", d, "desde 2001 (sin EMAE)"); out.append(t)
# test de la manipulación: en 2007-2015, ¿explica mejor el IPC oficial o el corregido?
k = d.loc["2007-01-01":"2015-11-01"]
for v in ("log_inf_m", "log_inf_m_oficial"):
    r, t = fit(f"icg_utdt ~ {v} + emae_var_12m + meses + meses2 + C(presidencia)", k, f"2007-2015 con {'IPC corregido' if v == 'log_inf_m' else 'IPC oficial INDEC'}")
    t.index = t.index.str.replace("_oficial", ""); out.append(t)
# por componente del ICG
for cc in list(comp)[:5]:
    r, t = fit(f"{cc} ~ {E_} + meses + meses2 + C(presidencia)", d.dropna(subset=[cc]), f"componente: {cc}"); out.append(t)
# por tipo de gobierno
for p, n in ((1, "gobiernos peronistas"), (0, "gobiernos no peronistas")):
    r, t = fit(f"icg_utdt ~ {E_} + meses + meses2 + C(presidencia)", d[d.peronista == p], n); out.append(t)
res = pd.concat(out).reset_index().rename(columns={"index": "variable"})
res.to_csv("output/icg_economia_coef.csv", index=False)
pd.set_option("display.width", 200)
for n, g in res.groupby("modelo", sort=False):
    print(f"\n== {n} (n={g.n.iloc[0]}, R2={g.r2.iloc[0]:.2f})"); print(g[["variable", "coef", "ee", "t"]].round(3).to_string(index=False))
