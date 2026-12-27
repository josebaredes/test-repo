"""Variables económicas medidas a la fecha de cada elección nacional.
Salida: data/processed/features_eleccion.csv (una fila por elección)."""
import pandas as pd, numpy as np
m = pd.read_csv("data/processed/macro_mensual.csv", parse_dates=["fecha"]).set_index("fecha")
a = pd.read_csv("data/processed/macro_anual.csv").set_index("anio")
m["brecha"] = m.brecha.clip(lower=0)
# fecha de la elección general (1991 y 2003-dip fueron escalonadas: se usa la fecha central / la presidencial)
ELEC = {1983: "1983-10-30", 1985: "1985-11-03", 1987: "1987-09-06", 1989: "1989-05-14", 1991: "1991-09-08",
        1993: "1993-10-03", 1995: "1995-05-14", 1997: "1997-10-26", 1999: "1999-10-24", 2001: "2001-10-14",
        2003: "2003-04-27", 2005: "2005-10-23", 2007: "2007-10-28", 2009: "2009-06-28", 2011: "2011-10-23",
        2013: "2013-10-27", 2015: "2015-10-25", 2017: "2017-10-22", 2019: "2019-10-27", 2021: "2021-11-14",
        2023: "2023-10-22", 2025: "2025-10-26"}
PRESI = {1983, 1989, 1995, 1999, 2003, 2007, 2011, 2015, 2019, 2023}
# presidente en ejercicio y mes de asunción (para medir la economía "del mandato")
GOB = [("1983-12", "Alfonsín", "UCR"), ("1989-07", "Menem", "PJ"), ("1999-12", "De la Rúa", "Alianza"),
       ("2002-01", "Duhalde", "PJ"), ("2003-05", "Kirchner", "FPV"), ("2007-12", "CFK", "FPV"),
       ("2015-12", "Macri", "Cambiemos"), ("2019-12", "A. Fernández", "FdT"), ("2023-12", "Milei", "LLA")]
L = lambda x: np.log1p(x / 100) * 100          # inflación en log-puntos: comprime la híper
rows = []
for y, f in ELEC.items():
    f = pd.Timestamp(f)
    t = (f.replace(day=1) - pd.DateOffset(months=1))      # último mes completo conocido al votar
    r = m.loc[t]
    w = (f.dayofyear / 365.0)
    gob = [g for g in GOB if pd.Timestamp(g[0] + "-01") <= f]
    ini = pd.Timestamp(gob[-1][0] + "-01") if gob else pd.Timestamp("1976-03-01")
    # inicio del ciclo del partido (primer presidente consecutivo del mismo espacio)
    row = dict(anio=y, fecha=f.date(), tipo="presi" if y in PRESI else "legis",
               presidente=gob[-1][1] if gob else "dictadura", partido_gob=gob[-1][2] if gob else "",
               meses_mandato=(f.year - ini.year) * 12 + f.month - ini.month,
               pib_var=a.pib_var[y], pib_var_prev=a.pib_var[y - 1],
               pib_pond=w * a.pib_var[y] + (1 - w) * a.pib_var[y - 1],     # pondera el año anterior si se vota temprano
               pib_pc_pond=w * a.pib_pc_var[y] + (1 - w) * a.pib_pc_var[y - 1],
               pib_2a=((1 + a.pib_var[y] / 100) * (1 + a.pib_var[y - 1] / 100) - 1) * 100,
               emae_var_12m=r.emae_var_12m, emae_var_6m_anualizada=r.emae_var_6m_anualizada,
               inf_12m=r.inf_12m, inf_12m_oficial=r.inf_12m_oficial, inf_3m_anualizada=r.inf_3m_anualizada,
               linf_12m=L(r.inf_12m), linf_3m=L(r.inf_3m_anualizada),
               linf_12m_oficial=L(r.inf_12m_oficial),
               linf_acel=L(r.inf_12m) - L(m.inf_12m.shift(12).loc[t]),       # aceleración vs un año atrás
               linf_acel_corta=L(r.inf_3m_anualizada) - L(r.inf_12m),        # últimos 3 meses vs últimos 12
               salario_real_var_12m=r.salario_real_var_12m if y >= 1995 else w * a.salario_real_largo_var[y] + (1 - w) * a.salario_real_largo_var[y - 1],
               salario_real_anual=w * a.salario_real_largo_var[y] + (1 - w) * a.salario_real_largo_var[y - 1],
               pobreza=r.pobreza, pobreza_var_12m=r.pobreza_var_12m, pobreza_var_24m=r.pobreza_var_24m,
               linf_12m_san_luis=L(r.inf_12m_san_luis),
               salario_real_var_24m=(m.salario_real.rolling(3).mean().pct_change(24) * 100).loc[t],
               jub_min_real_var_12m=r.jub_min_real_var_12m, smvm_real_var_12m=r.smvm_real_var_12m,
               brecha=r.brecha, deval_12m=r.deval_12m, tcr=r.tcr, tcr_desvio=r.tcr_desvio, tcr_var_12m=r.tcr_var_12m,
               tcr_var_24m=(np.log(m.tcr) - np.log(m.tcr.shift(24))).loc[t] * 100,
               desocup=a.desocup_anual[y], desocup_var=a.desocup_anual[y] - a.desocup_anual[y - 1],
               desocup_var_2a=a.desocup_anual[y] - a.desocup_anual[y - 2],
               empleo_var=a.empleo_anual[y] - a.empleo_anual[y - 1],
               intervencion_indec=int(r.intervencion_indec), icc_utdt=r.icc_utdt, icg_utdt=r.icg_utdt)
    rows.append(row)
df = pd.DataFrame(rows)
df.to_csv("data/processed/features_eleccion.csv", index=False)
print(df.drop(columns=["fecha", "presidente", "inf_12m_oficial", "linf_12m_oficial", "icc_utdt", "icg_utdt", "tcr"]).round(1).to_string())
