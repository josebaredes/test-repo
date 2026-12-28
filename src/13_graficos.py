"""Gráficos del informe (PNG estáticos en output/)."""
import pandas as pd, numpy as np, matplotlib, statsmodels.api as sm
matplotlib.use("Agg"); import matplotlib.pyplot as plt
B, O, A, T1, T2 = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#cccccc", "axes.labelcolor": T2,
                     "xtick.color": T2, "ytick.color": T2, "text.color": T1, "axes.grid": True, "grid.color": "#eeeeee", "axes.axisbelow": True})
x = pd.read_csv("data/processed/panel_nacional.csv")
# 1. observado vs predicho dejando la elección afuera
V = ["pib_2a", "linf_acel_corta", "presidencial"]
pred = [float(sm.OLS(x.drop(i).voto_dip, sm.add_constant(x.drop(i)[V])).fit().predict(sm.add_constant(x[V], has_constant="add").iloc[[i]]).iloc[0]) for i in range(len(x))]
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.plot(x.anio, x.voto_dip, color=B, lw=2, marker="o", ms=6, label="Voto observado al oficialismo (diputados)")
ax.plot(x.anio, pred, color=O, lw=2, marker="s", ms=5, label="Predicción del modelo económico sin usar esa elección")
for a_, v, p in zip(x.anio, x.voto_dip, pred):
    if abs(v - p) > 6: ax.annotate(f"{int(a_)}: {v - p:+.0f}", (a_, v), textcoords="offset points", xytext=(0, 9 if v > p else -15), ha="center", color=T2, fontsize=9)
ax.set_xticks(x.anio); ax.set_xticklabels(x.anio, rotation=45); ax.set_ylabel("% de votos positivos"); ax.set_ylim(15, 60)
ax.legend(frameon=False, loc="upper left"); ax.set_title("Voto al oficialismo nacional: observado y predicho (error típico 4,4 puntos)", loc="left", fontsize=11)
fig.tight_layout(); fig.savefig("output/g1_observado_vs_predicho.png", dpi=200); plt.close(fig)
# 2. crecimiento de dos años vs voto
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(x.pib_2a, x.voto_dip, s=45, color=B, edgecolor="white", linewidth=1.5, zorder=3)
b = np.polyfit(x.pib_2a, x.voto_dip, 1); xs = np.array([x.pib_2a.min(), x.pib_2a.max()]); ax.plot(xs, b[0] * xs + b[1], color=T2, lw=1.5, ls="--")
for _, r in x.iterrows(): ax.annotate(int(r.anio), (r.pib_2a, r.voto_dip), textcoords="offset points", xytext=(5, 4), fontsize=8, color=T2)
ax.set_xlabel("Crecimiento acumulado del PIB en el año electoral y el anterior (%)"); ax.set_ylabel("% del oficialismo en diputados")
ax.set_title("Más crecimiento, más votos: cada punto suma cerca de medio punto", loc="left", fontsize=11)
fig.tight_layout(); fig.savefig("output/g2_crecimiento_vs_voto.png", dpi=200); plt.close(fig)
# 3. voto por tercil socioeconómico del departamento
t = pd.read_csv("output/depto_voto_por_tercil.csv")
fig, ax = plt.subplots(figsize=(9, 4.6))
for c, col, lab in (("1 bajo", O, "Tercil bajo"), ("2 medio", A, "Tercil medio"), ("3 alto", B, "Tercil alto")):
    ax.plot(t.anio, t[c], color=col, lw=2, marker="o", ms=6); ax.annotate(lab, (t.anio.iloc[-1], t[c].iloc[-1]), textcoords="offset points", xytext=(8, -3), fontsize=9)
ax.axvline(2016, color="#cccccc", lw=1); ax.text(2010, 71, "Gobierno FPV", ha="center", color=T2); ax.text(2018, 71, "Cambiemos", ha="center", color=T2)
ax.set_xticks(t.anio); ax.set_xlim(2004.5, 2020.6); ax.set_ylim(15, 75); ax.set_ylabel("% al oficialismo nacional")
ax.set_title("Voto al oficialismo según nivel socioeconómico del departamento", loc="left", fontsize=11)
fig.tight_layout(); fig.savefig("output/g3_voto_por_tercil.png", dpi=200); plt.close(fig)
# 4. ICG y voto
g = x.dropna(subset=["icg_utdt"])
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(g.icg_utdt, g.voto_dip, s=45, color=B, edgecolor="white", linewidth=1.5, zorder=3)
xs = np.array([0.8, 3.0]); ax.plot(xs, xs * 20, color=O, lw=1.5, label="Regla ICG x 20"); b = np.polyfit(g.icg_utdt, g.voto_dip, 1); ax.plot(xs, b[0] * xs + b[1], color=T2, lw=1.5, ls="--", label=f"Ajuste: {b[1]:.0f} + {b[0]:.1f} x ICG")
for _, r in g.iterrows(): ax.annotate(int(r.anio), (r.icg_utdt, r.voto_dip), textcoords="offset points", xytext=(5, 4), fontsize=8, color=T2)
ax.set_xlabel("ICG (UTDT) del mes previo a la elección"); ax.set_ylabel("% del oficialismo en diputados"); ax.legend(frameon=False)
ax.set_title("El ICG acompaña al voto, pero la regla x20 exagera los extremos", loc="left", fontsize=11)
fig.tight_layout(); fig.savefig("output/g4_icg_vs_voto.png", dpi=200); plt.close(fig)
# 5. ICG por grupo de votante y presidencia (microdatos UTDT)
n = pd.read_csv("output/icg_grupos_nivel_por_presidencia.csv", index_col=0)
P = ["Kirchner", "CFK 1", "CFK 2", "Macri", "A. Fernández", "Milei"]
fig, axs = plt.subplots(1, 4, figsize=(15, 4.4), sharey=True)
for ax, dim in zip(axs, ["Sexo", "Edad", "Educación", "Zona"]):
    t = n[n.dimension == dim][P]
    for (g, r), c in zip(t.iterrows(), [B, O, A]):
        ax.plot(range(len(P)), r.values, color=c, lw=2, marker="o", ms=6, markeredgecolor="white", label=g)
    ax.set_xticks(range(len(P))); ax.set_xticklabels(P, rotation=45, ha="right"); ax.set_title(dim, loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="lower left"); ax.set_ylim(0.8, 2.8)
axs[0].set_ylabel("ICG promedio (escala 0 a 5)")
fig.suptitle("Confianza en el gobierno por grupo: el orden entre grupos se invierte según quién gobierna", x=0.01, ha="left", fontsize=12)
fig.tight_layout(); fig.savefig("output/g5_icg_por_grupo.png", dpi=200); plt.close(fig)
