"""Grupos de votantes con los microdatos del ICG (UTDT, 2001-2026): cómo reacciona la confianza en el gobierno
de cada grupo (sexo, edad, educación, región) a la economía.
Requiere data/raw/icg_microdatos/base_historica_icg.dta (no versionado; se pide en el sitio de la UTDT).
Salidas: data/processed/icg_grupos_mensual.csv, output/icg_grupos_*.csv"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf, warnings
warnings.filterwarnings("ignore")
d = pd.read_stata("data/raw/icg_microdatos/base_historica_icg.dta", convert_categoricals=False)
d["fecha"] = (pd.Period("2001-11", "M") + (d.ola.astype(int) - 502).values).to_timestamp() if False else pd.PeriodIndex([pd.Period("2001-11", "M") + int(k) for k in (d.ola - 502)], freq="M").to_timestamp()
d["w"] = d.ponderacion_UTDT.fillna(1.0)
d["sexo_g"] = d.sexo.map({0: "Mujer", 1: "Varón"})
d["edad_g"] = d.edad.map({1: "18 a 29", 2: "30 a 49", 3: "50 o más"})
d["edu_g"] = d.edu.map({1: "Primario", 2: "Secundario", 3: "Terciario o universitario"})
d["zona_g"] = d.Zona.map({1: "CABA", 2: "Prov. Buenos Aires", 3: "Interior"})
d["region_g"] = d.Region.map({1: "AMBA", 2: "Pampeana", 3: "Cuyo", 4: "NOA", 5: "NEA", 6: "Patagonia"})
d["empeoro"] = np.where(d.sitec.isin([1, 2, 3]), (d.sitec == 3) * 100.0, np.nan)      # situación económica personal empeoró vs un año atrás
d["sit_g"] = d.sitec.map({1: "Mejoró", 2: "Igual", 3: "Empeoró"})
m = pd.read_csv("data/processed/icg_mensual.csv", parse_dates=["fecha"])
X = ["log_inf_m", "emae_var_12m", "salario_real_var_12m", "brecha"]
d = d.merge(m[["fecha", "presidencia", "peronista", "meses"] + X], on="fecha", how="left")
d["meses2"] = d.meses ** 2
# chequeo: el promedio ponderado mensual debe reproducir el ICG publicado
chk = d.groupby("fecha").apply(lambda q: np.average(q.ICG.dropna(), weights=q.w[q.ICG.notna()])).rename("icg_micro").reset_index().merge(m[["fecha", "icg_utdt"]], on="fecha")
print("meses:", len(chk), "| correlación con el ICG publicado:", round(chk.icg_micro.corr(chk.icg_utdt), 4), "| dif. media abs.:", round((chk.icg_micro - chk.icg_utdt).abs().mean(), 3))
# la variable Region solo está completa entre 2010 y 2023: no se usa
G = {"sexo_g": "Sexo", "edad_g": "Edad", "edu_g": "Educación", "zona_g": "Zona", "sit_g": "Situación económica personal"}
wm = lambda q, c: np.average(q[c].dropna(), weights=q.w[q[c].notna()]) if q[c].notna().any() else np.nan
# serie mensual por grupo
ser = []
for g, nom in G.items():
    t = d.dropna(subset=[g]).groupby(["fecha", g]).apply(lambda q: pd.Series({"icg": wm(q, "ICG"), "empeoro_pct": wm(q, "empeoro"), "n": len(q)})).reset_index()
    t.columns = ["fecha", "grupo", "icg", "empeoro_pct", "n"]; t.insert(1, "dimension", nom); ser.append(t)
ser = pd.concat(ser); ser.to_csv("data/processed/icg_grupos_mensual.csv", index=False)
# 1. nivel de ICG por grupo y presidencia
niv = []
for g, nom in G.items():
    t = d.dropna(subset=[g, "presidencia"]).groupby(["presidencia", g]).apply(lambda q: wm(q, "ICG")).unstack(0)
    t.insert(0, "dimension", nom); niv.append(t)
niv = pd.concat(niv)[["dimension", "Duhalde", "Kirchner", "CFK 1", "CFK 2", "Macri", "A. Fernández", "Milei"]]
niv.to_csv("output/icg_grupos_nivel_por_presidencia.csv"); pd.set_option("display.width", 220); print(niv.round(2).to_string())
# 2. sensibilidad a la economía por grupo: regresión individual, EF grupo x presidencia, errores agrupados por mes
rows = []
dd = d.dropna(subset=X + ["ICG", "meses"])
for muestra, sub in (("todas las presidencias", dd), ("gobiernos peronistas", dd[dd.peronista == 1]), ("gobiernos no peronistas", dd[dd.peronista == 0])):
    for g, nom in list(G.items())[:4]:
        s = sub.dropna(subset=[g])
        cats = sorted(s[g].unique())
        r = smf.wls(f"ICG ~ C({g}):({' + '.join(X)} + meses + meses2) + C({g}):C(presidencia) - 1", s, weights=s.w).fit(cov_type="cluster", cov_kwds={"groups": s.ola})
        for c in cats:
            for x in X:
                k = [p for p in r.params.index if p.startswith(f"C({g})[{c}]:{x}") or p == f"C({g})[T.{c}]:{x}"]
                k = [p for p in r.params.index if f"[{c}]" in p and p.endswith(":" + x)] or k
                rows.append(dict(muestra=muestra, dimension=nom, grupo=c, variable=x, coef=r.params[k[0]], ee=r.bse[k[0]], t=r.tvalues[k[0]], n=int((s[g] == c).sum())))
        # test: ¿difiere la sensibilidad entre los grupos extremos?
        for x in X:
            a, b = [p for p in r.params.index if f"[{cats[0]}]" in p and p.endswith(":" + x)][0], [p for p in r.params.index if f"[{cats[-1]}]" in p and p.endswith(":" + x)][0]
            tt = r.t_test(f"{a} - {b} = 0")
            rows.append(dict(muestra=muestra, dimension=nom, grupo=f"DIFERENCIA {cats[0]} - {cats[-1]}", variable=x, coef=float(tt.effect[0]), ee=float(tt.sd[0][0]), t=float(tt.tvalue[0][0]), n=len(s)))
h = pd.DataFrame(rows); h.to_csv("output/icg_grupos_sensibilidad.csv", index=False)
for mu in h.muestra.unique():
    print("\n==", mu); print(h[h.muestra == mu].pivot_table(index=["dimension", "grupo"], columns="variable", values="coef", sort=False).round(3).to_string())
    print(h[(h.muestra == mu) & h.grupo.str.startswith("DIF")].pivot_table(index=["dimension", "grupo"], columns="variable", values="t", sort=False).round(1).to_string())
# 3. voto económico individual: ICG según cómo le fue a la persona
e = d.dropna(subset=["sit_g", "presidencia"]).groupby(["presidencia", "sit_g"]).apply(lambda q: wm(q, "ICG")).unstack()
e["brecha Mejoró - Empeoró"] = e["Mejoró"] - e["Empeoró"]; e.to_csv("output/icg_por_situacion_personal.csv"); print(e.round(2).to_string())
# 4. quién siente la economía: % que dice que empeoró, por grupo, según inflación y actividad
rows = []
for g, nom in list(G.items())[:4]:
    s = d.dropna(subset=[g, "empeoro"] + X)
    for c in sorted(s[g].unique()):
        q = s[s[g] == c].groupby("fecha").apply(lambda z: pd.Series({"y": wm(z, "empeoro"), **{x: z[x].iloc[0] for x in X}, "presidencia": z.presidencia.iloc[0]})).reset_index()
        q[X + ["y"]] = q[X + ["y"]].astype(float)
        r = smf.ols(f"y ~ {' + '.join(X)} + C(presidencia)", q).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
        rows.append(dict(dimension=nom, grupo=c, promedio_empeoro=q.y.mean(), **{x: r.params[x] for x in X}, **{"t_" + x: r.tvalues[x] for x in X}))
p = pd.DataFrame(rows); p.to_csv("output/icg_grupos_situacion_personal.csv", index=False); print(p.round(2).to_string(index=False))
