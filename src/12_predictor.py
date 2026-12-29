"""Predictor del voto al oficialismo nacional.

Uso:
  python src/12_predictor.py                      # escenarios predefinidos para octubre de 2027
  python src/12_predictor.py --pib-anio 3 --pib-anio-previo 1 --inf-mensual 1.5 --inf-12m 22 \
         --salario-real 2 --brecha 5 --tcr-var 0 --presidencial 1 --meses-mandato 46 [--icg 2.1] [--icc 42] [--reeleccion 1]

Tres modelos, todos sobre el % de votos positivos del oficialismo en diputados nacionales:
  A. Economía (1985-2025, 21 elecciones): crecimiento acumulado de 2 años + aceleración reciente de la inflación + tipo de elección.
  B. ICG (2003-2025, 12 elecciones): ICG del mes previo + crecimiento de 2 años. Si no se pasa --icg, se proyecta desde el
     último ICG observado, sumando el cambio que predice la ecuación mensual economía -> ICG.
  C. ICC (2003-2025, 12 elecciones): Índice de Confianza del Consumidor (UTDT) del mes previo + crecimiento de 2 años.
     Se proyecta igual que el ICG si no se pasa --icc.
  Combinado: promedio de A, B y C.
El intervalo usa el error de predicción dejando una elección afuera (no el ajuste dentro de la muestra)."""
import argparse, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from math import erf, sqrt
x = pd.read_csv("data/processed/panel_nacional.csv")
icg = pd.read_csv("data/processed/icg_mensual.csv", parse_dates=["fecha"])
Y = "voto_dip"
def ajustar(df, vars_):
    z = df[[Y] + vars_].dropna().reset_index(drop=True)
    r = sm.OLS(z[Y], sm.add_constant(z[vars_])).fit()
    e = [z[Y][i] - float(sm.OLS(z.drop(i)[Y], sm.add_constant(z.drop(i)[vars_])).fit().predict(sm.add_constant(z[vars_], has_constant="add").iloc[[i]]).iloc[0]) for i in range(len(z))]
    return r, float(np.sqrt(np.mean(np.square(e))))
VA, VB, VC = ["pib_2a", "linf_acel_corta", "presidencial"], ["icg_utdt", "pib_2a"], ["icc_utdt", "pib_2a"]
mA, rmseA = ajustar(x, VA); mB, rmseB = ajustar(x, VB); mC, rmseC = ajustar(x, VC)
# variante: distingue si el presidente en ejercicio es el candidato (solo 3 casos: 1995, 2011, 2019)
mR, rmseR = ajustar(x, VA + ["reeleccion_presidente"])
icg["meses2"] = icg.meses ** 2
ICG_X = ["log_inf_m", "emae_var_12m", "salario_real_var_12m", "brecha", "meses", "meses2"]
mI = smf.ols("icg_utdt ~ " + " + ".join(ICG_X) + " + C(presidencia)", icg.dropna(subset=ICG_X + ["icg_utdt"])).fit()
# ancla: último ICG observado (promedio de 3 meses) y condiciones económicas del último mes con datos completos
ult = icg.dropna(subset=ICG_X).iloc[-1]
ICG_HOY = float(icg.icg_utdt.dropna().tail(3).mean())
ICC_X = ["log_inf_m", "emae_var_12m", "salario_real_var_12m", "meses", "meses2"]
mK = smf.ols("icc_utdt ~ " + " + ".join(ICC_X) + " + C(presidencia)", icg.dropna(subset=ICC_X + ["icc_utdt"])).fit()
ICC_HOY = float(icg.icc_utdt.dropna().tail(3).mean())
L = lambda v: np.log1p(v / 100) * 100
def predecir(pib_anio, pib_anio_previo, inf_mensual, inf_12m, salario_real, brecha, tcr_var, presidencial, meses_mandato, icg_valor=None, icc_valor=None, presidencia="Milei", reeleccion=None):
    pib_2a = ((1 + pib_anio / 100) * (1 + pib_anio_previo / 100) - 1) * 100
    inf_3m_anual = ((1 + inf_mensual / 100) ** 12 - 1) * 100
    acel = L(inf_3m_anual) - L(inf_12m)
    a = float(mA.predict(pd.DataFrame([{"const": 1, "pib_2a": pib_2a, "linf_acel_corta": acel, "presidencial": presidencial}]))[0])
    if icg_valor is None:
        esc = {"log_inf_m": np.log10(max(inf_mensual, 0.1)), "emae_var_12m": pib_anio, "salario_real_var_12m": salario_real,
               "brecha": brecha, "meses": meses_mandato, "meses2": meses_mandato ** 2}
        # ICG proyectado = ICG de hoy + cambio que predice la ecuación mensual entre las condiciones de hoy y las del escenario
        icg_valor = float(np.clip(ICG_HOY + sum(mI.params[k] * (esc[k] - ult[k]) for k in ICG_X), 0.3, 4.0))
    b = float(mB.predict(pd.DataFrame([{"const": 1, "icg_utdt": icg_valor, "pib_2a": pib_2a}]))[0])
    if icc_valor is None:
        esc = {"log_inf_m": np.log10(max(inf_mensual, 0.1)), "emae_var_12m": pib_anio, "salario_real_var_12m": salario_real, "meses": meses_mandato, "meses2": meses_mandato ** 2}
        icc_valor = float(np.clip(ICC_HOY + sum(mK.params[k] * (esc[k] - ult[k]) for k in ICC_X), 25, 65))
    k = float(mC.predict(pd.DataFrame([{"const": 1, "icc_utdt": icc_valor, "pib_2a": pib_2a}]))[0])
    if reeleccion is not None:   # reemplaza el modelo A por la variante con candidatura del presidente
        a = float(mR.predict(pd.DataFrame([{"const": 1, "pib_2a": pib_2a, "linf_acel_corta": acel, "presidencial": presidencial, "reeleccion_presidente": reeleccion}]))[0])
    c = (a + b + k) / 3; sd = ((rmseA if reeleccion is None else rmseR) + rmseB + rmseC) / 3
    P = lambda u: 1 - 0.5 * (1 + erf((u - c) / (sd * sqrt(2))))
    return dict(pib_2a=pib_2a, acel_inflacion=acel, icg=icg_valor, icc=icc_valor, modelo_A_economia=a, modelo_B_icg=b, modelo_C_icc=k, combinado=c,
                piso_80=c - 1.28 * sd, techo_80=c + 1.28 * sd, prob_mas_de_40=P(40), prob_mas_de_45=P(45))
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k, d in (("pib-anio", None), ("pib-anio-previo", None), ("inf-mensual", None), ("inf-12m", None), ("salario-real", 0.0), ("brecha", 0.0), ("tcr-var", 0.0),
                 ("presidencial", 1), ("meses-mandato", 46), ("icg", None), ("icc", None), ("reeleccion", None)):
        ap.add_argument("--" + k, type=float, default=d)
    a = ap.parse_args()
    print(f"Modelo A: {dict(mA.params.round(3))} | error típico fuera de muestra {rmseA:.1f} pts | n={int(mA.nobs)}")
    print(f"ICG de hoy (prom. 3 meses) {ICG_HOY:.2f} | ecuación ICG: {dict(mI.params[ICG_X].round(4))} | último mes completo {ult.fecha.date()}")
    print(f"Modelo B: {dict(mB.params.round(3))} | error típico fuera de muestra {rmseB:.1f} pts | n={int(mB.nobs)}")
    print(f"ICC de hoy (prom. 3 meses) {ICC_HOY:.1f} | Modelo C: {dict(mC.params.round(3))} | error típico fuera de muestra {rmseC:.1f} pts | n={int(mC.nobs)}")
    if a.pib_anio is not None:
        r = predecir(a.pib_anio, a.pib_anio_previo, a.inf_mensual, a.inf_12m, a.salario_real, a.brecha, a.tcr_var, int(a.presidencial), a.meses_mandato, a.icg, a.icc, reeleccion=None if a.reeleccion is None else int(a.reeleccion))
        print(pd.Series(r).round(2).to_string())
    else:
        # Escenarios para la presidencial de octubre de 2027 (supuestos, no pronósticos macro). 2026 se toma del EMAE ene-ago: ~1%.
        ESC = {"Recesión con rebrote inflacionario": dict(pib_anio=-2.5, pib_anio_previo=1, inf_mensual=4.0, inf_12m=40, salario_real=-6, brecha=30, tcr_var=15),
               "Estancamiento (sigue como 2026)":     dict(pib_anio=0.5, pib_anio_previo=1, inf_mensual=2.0, inf_12m=28, salario_real=-2, brecha=5, tcr_var=0),
               "Recuperación moderada":               dict(pib_anio=3.0, pib_anio_previo=1, inf_mensual=1.5, inf_12m=22, salario_real=2, brecha=3, tcr_var=0),
               "Crecimiento fuerte con desinflación": dict(pib_anio=5.5, pib_anio_previo=1, inf_mensual=0.8, inf_12m=14, salario_real=6, brecha=0, tcr_var=-5)}
        t = pd.DataFrame({k: predecir(**v, presidencial=1, meses_mandato=46) for k, v in ESC.items()}).T
        t = pd.concat([pd.DataFrame(ESC).T, t], axis=1)
        t.to_csv("output/escenarios_2027.csv"); pd.set_option("display.width", 250)
        print(t.round(1).to_string())
        # voto presidencial 2027 según quién sea el candidato del oficialismo
        v = pd.DataFrame({k: {"sin distinguir candidato": t.loc[k, "combinado"],
                              "presidente es candidato": predecir(**e, presidencial=1, meses_mandato=46, reeleccion=1)["combinado"],
                              "otro candidato": predecir(**e, presidencial=1, meses_mandato=46, reeleccion=0)["combinado"]} for k, e in ESC.items()}).T
        v.round(1).to_csv("output/escenarios_2027_candidato.csv"); print(f"Variante con candidatura del presidente: {dict(mR.params.round(2))} | error fuera de muestra {rmseR:.1f}"); print(v.round(1).to_string())
        # sensibilidades del modelo combinado alrededor del escenario de estancamiento
        base = ESC["Estancamiento (sigue como 2026)"]; b0 = predecir(**base, presidencial=1, meses_mandato=46)["combinado"]
        sens = []
        for k, dlt, txt in (("pib_anio", 1, "+1 punto de crecimiento en el año electoral"), ("inf_mensual", 1, "+1 punto de inflación mensual al votar"),
                            ("salario_real", 5, "+5% de salario real interanual"), ("brecha", 50, "+50 puntos de brecha"), ("tcr_var", 20, "devaluación real de 20%")):
            sens.append(dict(cambio=txt, efecto_pts=predecir(**{**base, k: base[k] + dlt}, presidencial=1, meses_mandato=46)["combinado"] - b0))
        s = pd.DataFrame(sens); s.to_csv("output/sensibilidades.csv", index=False); print(s.round(2).to_string(index=False))
        # por provincia: resultado de LLA en diputados 2025 + cambio nacional previsto (el cambio entre elecciones es parejo entre provincias)
        pv = pd.read_csv("data/processed/panel_provincia.csv"); pv = pv[pv.anio == 2025][["provincia", "voto_ofi_dip"]]
        nac25 = float(x.loc[x.anio == 2025, Y].iloc[0])
        for k in ESC: pv[k] = (pv.voto_ofi_dip + t.loc[k, "combinado"] - nac25).round(1)
        pv.rename(columns={"voto_ofi_dip": "LLA_dip_2025"}).round(1).to_csv("output/escenarios_2027_provincia.csv", index=False)
