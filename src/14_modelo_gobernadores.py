"""Oficialismos provinciales: voto del candidato del gobernador según economía nacional, provincial y alineamiento.
Salidas: data/processed/panel_gobernadores.csv, output/gobernadores_coef.csv"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf, warnings
warnings.filterwarnings("ignore")
g = pd.read_csv("data/raw/elecciones_gobernador.csv", parse_dates=["fecha"])
m = pd.read_csv("data/processed/macro_mensual.csv", parse_dates=["fecha"]).set_index("fecha")
a = pd.read_csv("data/processed/macro_anual.csv").set_index("anio")
pa = pd.read_csv("data/processed/panel_provincia_anual.csv").sort_values(["provincia", "anio"])
L = lambda v: np.log1p(v / 100) * 100
g = g[g.pct_oficialismo_prov.notna()].copy()
t = g.fecha.dt.to_period("M").dt.to_timestamp() - pd.DateOffset(months=1)
w = g.fecha.dt.dayofyear / 365
y = g.anio
g["pib_2a"] = ((1 + y.map(a.pib_var) / 100) * (1 + (y - 1).map(a.pib_var) / 100) - 1) * 100
g["linf_acel_corta"] = (L(m.inf_3m_anualizada) - L(m.inf_12m)).reindex(t).values
g["icg"] = m.icg_utdt.reindex(t).values
g["brecha"] = m.brecha.clip(lower=0).reindex(t).values
pa["desocup_prov_var_2a"] = pa.groupby("provincia").desocup_media.diff(2)
pa["pbg_prov_2a"] = ((1 + pa.pbg_var_real / 100) * (1 + pa.groupby("provincia").pbg_var_real.shift(1) / 100) - 1) * 100
pa["empleo_reg_var_2a"] = ((1 + pa.empleo_reg_priv_var / 100) * (1 + pa.groupby("provincia").empleo_reg_priv_var.shift(1) / 100) - 1) * 100
g = g.merge(pa[["provincia", "anio", "desocup_prov_var_2a", "pbg_prov_2a", "empleo_reg_var_2a"]], on=["provincia", "anio"], how="left")
for v in ("pbg_prov_2a", "empleo_reg_var_2a", "desocup_prov_var_2a"): g[v + "_rel"] = g[v] - g.groupby("anio")[v].transform("mean")
g["pib_alineado"] = g.pib_2a * g.alineado_nacion; g["pib_no_alineado"] = g.pib_2a * (1 - g.alineado_nacion)
g["acel_alineado"] = g.linf_acel_corta * g.alineado_nacion; g["acel_no_alineado"] = g.linf_acel_corta * (1 - g.alineado_nacion)
g["icg_alineado"] = g.icg * g.alineado_nacion; g["icg_no_alineado"] = g.icg * (1 - g.alineado_nacion)
g["gano"] = g.oficialismo_prov_gano
g.to_csv("data/processed/panel_gobernadores.csv", index=False)
print("elecciones:", len(g), "| gana el oficialismo provincial:", round(g.gano.mean() * 100, 1), "% | voto medio", round(g.pct_oficialismo_prov.mean(), 1))
print(g.groupby("alineado_nacion").agg(n=("gano", "size"), gana=("gano", "mean"), voto=("pct_oficialismo_prov", "mean")).round(2).to_string())
print(g.groupby("gobernador_se_presenta").agg(n=("gano", "size"), gana=("gano", "mean"), voto=("pct_oficialismo_prov", "mean")).round(2).to_string())
print(g.groupby(pd.cut(g.anio, [1984, 1990, 1999, 2003, 2015, 2019, 2026])).agg(n=("gano", "size"), gana=("gano", "mean"), voto=("pct_oficialismo_prov", "mean")).round(2).to_string())
out = []
def run(f, nombre, d=g):
    d = d.dropna(subset=[c for c in d.columns if c in f])
    r = smf.ols(f, d).fit(cov_type="cluster", cov_kwds={"groups": d.anio})
    tt = pd.DataFrame({"modelo": nombre, "coef": r.params, "ee": r.bse, "t": r.tvalues, "n": int(r.nobs)}); tt = tt[~tt.index.str.contains(r"C\(|Intercept")]
    out.append(tt.reset_index().rename(columns={"index": "variable"}))
    print(f"\n== {nombre} (n={int(r.nobs)}, años={d.anio.nunique()})"); print(tt[["coef", "ee", "t"]].round(3).to_string())
base = "gobernador_se_presenta + alineado_nacion + simultanea_con_nacional + ley_lemas + C(provincia)"
run(f"pct_oficialismo_prov ~ pib_2a + linf_acel_corta + {base}", "1. Economía nacional")
run(f"pct_oficialismo_prov ~ pib_alineado + pib_no_alineado + acel_alineado + acel_no_alineado + {base}", "2. Economía nacional según alineamiento con la Nación")
run(f"pct_oficialismo_prov ~ desocup_prov_var_2a_rel + {base} + C(anio)", "3a. Desocupación provincial relativa (EF de año)")
run(f"pct_oficialismo_prov ~ pbg_prov_2a_rel + {base} + C(anio)", "3b. PBG provincial relativo (2007+)")
run(f"pct_oficialismo_prov ~ empleo_reg_var_2a_rel + {base} + C(anio)", "3c. Empleo privado registrado relativo (2007+)")
run(f"pct_oficialismo_prov ~ icg_alineado + icg_no_alineado + {base}", "4. ICG según alineamiento (2003+)")
run(f"gano ~ pib_2a + linf_acel_corta + gobernador_se_presenta + alineado_nacion + simultanea_con_nacional", "5. Probabilidad de que gane el oficialismo provincial (lineal)")
pd.concat(out).to_csv("output/gobernadores_coef.csv", index=False)
