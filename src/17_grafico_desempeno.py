"""Desempeño histórico del predictor: predicción de cada elección sin usarla (promedio de los modelos disponibles) vs resultado.
Salidas: output/g6_predictor_historico.png, output/predictor_historico.csv"""
import pandas as pd, numpy as np, matplotlib, statsmodels.api as sm
matplotlib.use("Agg"); import matplotlib.pyplot as plt
B, O, T1, T2 = "#257de0", "#f47230", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#cccccc", "axes.labelcolor": T2,
                     "xtick.color": T2, "ytick.color": T2, "text.color": T1, "axes.grid": True, "grid.color": "#eeeeee", "axes.axisbelow": True})
x = pd.read_csv("data/processed/panel_nacional.csv")
M = {"economia": ["pib_2a", "linf_acel_corta", "presidencial"], "icg": ["icg_utdt", "pib_2a"], "icc": ["icc_utdt", "pib_2a"]}
for k, v in M.items():   # predicción dejando afuera la elección
    z = x.dropna(subset=v)
    x["pred_" + k] = pd.Series({i: float(sm.OLS(z.drop(i).voto_dip, sm.add_constant(z.drop(i)[v])).fit().predict(sm.add_constant(z[v], has_constant="add").loc[[i]]).iloc[0]) for i in z.index})
x["pred"] = x[["pred_" + k for k in M]].mean(axis=1); x["error"] = x.voto_dip - x.pred
ETI = {1985: "UCR · Alfonsín", 1987: "UCR · Alfonsín", 1989: "UCR · Angeloz", 1991: "PJ · Menem", 1993: "PJ · Menem", 1995: "PJ · Menem", 1997: "PJ · Menem",
       1999: "PJ · Duhalde", 2001: "Alianza · De la Rúa", 2003: "PJ · Kirchner\n(gob. Duhalde)", 2005: "FPV · Kirchner", 2007: "FPV · C. Kirchner", 2009: "FPV · C. Kirchner",
       2011: "FPV · C. Kirchner", 2013: "FPV · C. Kirchner", 2015: "FPV · Scioli", 2017: "Cambiemos · Macri", 2019: "JxC · Macri", 2021: "FdT · A. Fernández",
       2023: "UxP · Massa", 2025: "LLA · Milei"}
x["oficialismo"] = x.anio.map(ETI).str.replace("\n", " ")
x[["anio", "tipo", "oficialismo", "voto_dip", "pred", "error", "pred_economia", "pred_icg", "pred_icc"]].round(1).to_csv("output/predictor_historico.csv", index=False)
rmse = np.sqrt((x.error ** 2).mean()); print(x[["anio", "tipo", "oficialismo", "voto_dip", "pred", "error"]].round(1).to_string(index=False)); print("RMSE", round(rmse, 2), "| presi", round(np.sqrt((x.error[x.presidencial == 1] ** 2).mean()), 2), "| legis", round(np.sqrt((x.error[x.presidencial == 0] ** 2).mean()), 2), "| MAE", round(x.error.abs().mean(), 2))
fig, ax = plt.subplots(figsize=(14, 6.4))
ax.plot(x.anio, x.pred, color=O, lw=2, marker="o", ms=4, label="Predicción del modelo (sin usar esa elección)", zorder=2)
ax.vlines(x.anio, x.pred, x.voto_dip, color="#bbbbbb", lw=1, zorder=1)
p, l = x[x.presidencial == 1], x[x.presidencial == 0]
ax.scatter(l.anio, l.voto_dip, s=75, color=B, edgecolor="white", linewidth=1.5, zorder=3, label="Resultado, elección legislativa")
ax.scatter(p.anio, p.voto_dip, s=90, color=B, marker="D", edgecolor="white", linewidth=1.5, zorder=3, label="Resultado, elección presidencial")
POS = {1985: (0, 10, "center", "bottom", "pred"), 1999: (0, 10, "center", "bottom", "pred"), 1991: (9, -3, "left", "top", "voto"),
       2005: (9, -14, "left", "top", "voto"), 1987: (-8, -6, "right", "top", "pred"), 2003: (-9, 3, "right", "bottom", "voto")}   # etiquetas corridas para no pisar la línea
for _, r in x.iterrows():
    up = r.voto_dip >= r.pred
    dx, dy, ha, va, anc = POS.get(r.anio, (0, 10 if up else -12, "center", "bottom" if up else "top", "voto"))
    ax.annotate(ETI[r.anio] + "\n" + f"{r.voto_dip:.1f}".replace(".", ","), (r.anio, r.pred if anc == "pred" else r.voto_dip), textcoords="offset points", xytext=(dx, dy), ha=ha, va=va, fontsize=8.5, color=T1, linespacing=1.15)
ax.set_xticks(x.anio); ax.set_ylim(12, 64); ax.set_xlim(1983.2, 2026.2); ax.set_ylabel("% de votos positivos del oficialismo (diputados nacionales)")
ax.legend(frameon=False, loc="upper left", ncol=3, fontsize=9.5)
ax.set_title(f"Predictor contra resultado, 1985-2025: error típico {rmse:.1f} puntos".replace(".", ","), loc="left", fontsize=12, pad=14)
fig.text(0.01, 0.01, "Predicción: promedio de los modelos disponibles en cada elección (economía en todas; ICG desde 2003; ICC desde 2001), estimados sin la elección que se predice. Etiqueta: oficialismo · presidente o candidato presidencial.", fontsize=8, color=T2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig("output/g6_predictor_historico.png", dpi=200)

# prueba en tiempo real: cada elección se predice con modelos estimados solo con las anteriores
rows = []
for i in range(len(x)):
    r = {"anio": x.anio[i], "voto": x.voto_dip[i], "media_historica": x.voto_dip.iloc[:i].mean() if i >= 7 else np.nan}
    for k, v in M.items():
        z = x.iloc[:i].dropna(subset=v)
        if len(z) >= len(v) + 4 and x.loc[i, v].notna().all():
            r[k] = float(sm.OLS(z.voto_dip, sm.add_constant(z[v])).fit().predict(sm.add_constant(x[v], has_constant="add").iloc[[i]]).iloc[0])
    rows.append(r)
t = pd.DataFrame(rows); t["pred"] = t[list(M)].mean(axis=1); t = t.dropna(subset=["pred"]); t["error"] = t.voto - t.pred
t.round(2).to_csv("output/predictor_tiempo_real.csv", index=False)
print("tiempo real: RMSE", round(np.sqrt((t.error ** 2).mean()), 2), "| media histórica", round(np.sqrt(((t.voto - t.media_historica) ** 2).mean()), 2), "| n", len(t))
