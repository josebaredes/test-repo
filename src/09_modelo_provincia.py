"""Modelos por provincia: (1) efecto promedio de la economía nacional con efectos fijos de provincia,
(2) qué tipo de provincia reacciona más a cada variable (interacciones), (3) economía provincial propia."""
import pandas as pd, numpy as np, statsmodels.formula.api as smf, warnings
warnings.filterwarnings("ignore")
x = pd.read_csv("data/processed/panel_provincia.csv")
s = pd.read_csv("data/processed/provincia_estructura.csv")
a = pd.read_csv("data/processed/panel_provincia_anual.csv")
z = lambda v: (v - v.mean()) / v.std()
s["g_pobre"] = z(s.nbi_hog_pct_2001)                               # % hogares con NBI 2001
s["g_rica"] = z(np.log(s.pbg_pc_2004_rel_pais100_pob2001))         # PBG per cápita
s["g_publico"] = z(s.c2022_pct_ocup_adm_ens_salud)                 # % ocupados en adm. pública, enseñanza y salud
s["g_agro"] = z(s.vab_pct_agro_pesca_prom2004_2022)
s["g_extractiva"] = z(s.vab_pct_hidrocarburos_prom2004_2022 + s.vab_pct_mineria_prom2004_2022)
s["g_industria"] = z(s.vab_pct_industria_prom2004_2022)
s["g_educada"] = z(s.c2022_pct_25mas_universitario_completo)
s["g_dep_nacion"] = z(s.recursos_origen_nacional_pct_2022_aprox)   # dependencia de transferencias nacionales
s["g_grande"] = z(np.log(s.pob_2010))
G = [c for c in s.columns if c.startswith("g_")]
print(s[G].corr().round(2).to_string())
x = x.merge(s[["provincia"] + G], on="provincia")
# economía provincial: desocupación del aglomerado principal y PBG
a = a.sort_values(["provincia", "anio"])
a["desocup_prov_var"] = a.groupby("provincia").desocup_media.diff()
a["desocup_prov_var_2a"] = a.groupby("provincia").desocup_media.diff(2)
a["pbg_prov_2a"] = ((1 + a.pbg_var_real / 100) * (1 + a.groupby("provincia").pbg_var_real.shift(1) / 100) - 1) * 100
a["empleo_reg_var_2a"] = ((1 + a.empleo_reg_priv_var / 100) * (1 + a.groupby("provincia").empleo_reg_priv_var.shift(1) / 100) - 1) * 100
x = x.merge(a[["provincia", "anio", "desocup_media", "desocup_prov_var", "desocup_prov_var_2a", "pbg_var_real", "pbg_prov_2a", "empleo_reg_priv_var", "empleo_reg_var_2a", "pobreza_media"]], on=["provincia", "anio"], how="left")
for v in ("desocup_prov_var_2a", "pbg_prov_2a", "empleo_reg_var_2a", "desocup_prov_var"):      # desvío respecto del promedio de provincias ese año
    x[v + "_rel"] = x[v] - x.groupby("anio")[v].transform("mean")
x["fe"] = x.provincia + "_" + x.peronista.astype(str)
d = x[(x.sin_lista_oficialista_dip == 0)].copy()
d.to_csv("data/processed/panel_provincia_modelo.csv", index=False)
out = []
def run(formula, data, nombre, show=None):
    data = data.dropna(subset=[v for v in data.columns if v in formula and v not in ("fe",)])
    r = smf.ols(formula, data).fit(cov_type="cluster", cov_kwds={"groups": data.anio})
    t = pd.DataFrame({"modelo": nombre, "coef": r.params, "ee": r.bse, "t": r.tvalues, "n": int(r.nobs), "elecciones": data.anio.nunique()})
    t = t[~t.index.str.contains(r"C\(|Intercept")]
    out.append(t.reset_index().rename(columns={"index": "variable"}))
    print(f"\n== {nombre} (n={int(r.nobs)}, elecciones={data.anio.nunique()})"); print(t[["coef", "ee", "t"]].round(3).to_string())
    return r
X = ["pib_2a", "linf_acel_corta", "salario_real_var_12m", "pobreza_var_24m", "brecha", "tcr_var_12m"]
run("voto_ofi_dip ~ pib_2a + linf_acel_corta + presidencial + C(fe)", d, "1. Economía nacional, EF provincia x signo")
run("voto_ofi_dip ~ pib_2a + linf_acel_corta + salario_real_var_12m + pobreza_var_24m + presidencial + C(fe)", d, "1b. + salario real y pobreza")
run("voto_ofi_dip ~ pib_2a + linf_acel_corta + brecha + tcr_var_12m + presidencial + C(fe)", d, "1c. + brecha y TCR (1989+)")
# 2. heterogeneidad: cada variable nacional x cada rasgo, con EF de elección (el efecto promedio queda absorbido)
rows = []
for xv in X:
    for g in G:
        dd = d.dropna(subset=[xv])
        r = smf.ols(f"voto_ofi_dip ~ {xv}:{g} + C(fe) + C(anio)", dd).fit(cov_type="cluster", cov_kwds={"groups": dd.anio})
        k = f"{xv}:{g}"
        row = dict(variable=xv, rasgo=g, coef=r.params[k], t=r.tvalues[k])
        for per, nom in ((1, "peronista"), (0, "no_peronista")):
            d2 = dd[dd.peronista == per]
            r2 = smf.ols(f"voto_ofi_dip ~ {xv}:{g} + C(provincia) + C(anio)", d2).fit(cov_type="cluster", cov_kwds={"groups": d2.anio})
            row[f"coef_{nom}"] = r2.params[k]; row[f"t_{nom}"] = r2.tvalues[k]
        rows.append(row)
h = pd.DataFrame(rows); h.to_csv("output/provincia_heterogeneidad.csv", index=False)
pd.set_option("display.width", 220)
print("\n== 2. Interacciones variable nacional x rasgo provincial (EF provincia x signo + EF elección)")
print(h.round(2).to_string(index=False))
# 3. economía provincial propia (desvío respecto del promedio nacional ese año), con EF de elección
run("voto_ofi_dip ~ desocup_prov_var_2a_rel + C(fe) + C(anio)", d, "3a. Desocupación provincial (1985+)")
run("voto_ofi_dip ~ pbg_prov_2a_rel + C(fe) + C(anio)", d, "3b. PBG provincial (2007-2021)")
run("voto_ofi_dip ~ empleo_reg_var_2a_rel + C(fe) + C(anio)", d, "3c. Empleo privado registrado provincial (2007+)")
run("voto_ofi_dip ~ pbg_prov_2a_rel + desocup_prov_var_2a_rel + empleo_reg_var_2a_rel + C(fe) + C(anio)", d, "3d. Las tres juntas")
pd.concat(out).to_csv("output/provincia_modelos_coef.csv", index=False)
