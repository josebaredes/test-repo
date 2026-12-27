"""Construye la base macro mensual nacional 1980-2026 con IPC corregido por el período
de intervención del INDEC (2007-2015). Salida: data/processed/macro_mensual.csv"""
import pandas as pd, numpy as np
R = "data/raw/macro/"
def s(name):
    d = pd.read_csv(R + name + ".csv", parse_dates=["fecha"]).set_index("fecha")[name]
    return d.dropna()
idx = pd.date_range("1975-01-01", "2026-12-01", freq="MS")
m = pd.DataFrame(index=idx)

# ---------- IPC ----------
# Empalme (data/raw/alt/ipc_empalmado_mensual.csv): INDEC-GBA hasta dic-2006; 2007-2016 promedio geométrico de
# IPC provinciales no intervenidos (San Luis, Neuquén, Chaco, CABA, Córdoba, Santa Fe); INDEC nacional desde 2017.
e = pd.read_csv("data/raw/alt/ipc_empalmado_mensual.csv", parse_dates=["fecha"]).set_index("fecha")
m["ipc"] = e.ipc_empalme_promedio_provincias_dic2016_100.reindex(idx)
m["ipc_san_luis"] = e.ipc_empalme_san_luis_dic2016_100.reindex(idx)
m["ipc_origen"] = e.origen.reindex(idx)
m["ipc_var_m"] = m.ipc.pct_change()
gba = s("ipc_gba_b2008")
v_ofi = m.ipc.pct_change(); v_ofi.loc["2007-01-01":] = np.nan
g = gba.pct_change().loc["2007-01-01":"2013-12-01"]; v_ofi.loc[g.index] = g       # IPC-GBA oficial intervenido
m["ipc_oficial"] = (1 + v_ofi.fillna(0)).cumprod().where(v_ofi.notna())
m["inf_12m"] = m.ipc.pct_change(12) * 100
m["inf_12m_san_luis"] = m.ipc_san_luis.pct_change(12) * 100
m["inf_12m_oficial"] = m.ipc_oficial.pct_change(12) * 100
m["inf_3m_anualizada"] = ((m.ipc / m.ipc.shift(3)) ** 4 - 1) * 100
m["intervencion_indec"] = ((m.index >= "2007-01-01") & (m.index <= "2015-12-01")).astype(int)

# ---------- Pobreza (serie empalmada a metodología 2016: CEDLAS comparable + INDEC) ----------
pb = pd.read_csv("data/raw/alt/pobreza_empalmada.csv")
ps = pd.Series(np.nan, index=idx); po = pd.Series("", index=idx)
for _, r in pb.iterrows():
    per = str(r.periodo)
    y = int(per[:4]); meses = range(1, 13) if len(per) == 4 else (range(1, 7) if per.endswith("S1") else range(7, 13))
    for mm in meses:
        ps.loc[pd.Timestamp(y, mm, 1)] = r.pobreza_pct; po.loc[pd.Timestamp(y, mm, 1)] = r.origen
ps.loc["1984-01-01":"1984-12-01"] = (ps.loc["1983-12-01"] + ps.loc["1985-01-01"]) / 2; po.loc["1984-01-01":"1984-12-01"] = "interpolado"
m["pobreza"] = ps; m["pobreza_origen"] = po
m["pobreza_var_12m"] = m.pobreza - m.pobreza.shift(12)
m["pobreza_var_24m"] = m.pobreza - m.pobreza.shift(24)
m["pobreza_calidad_baja"] = (m.index < "1988-01-01").astype(int)

# ---------- Dólar ----------
ofi = s("usd_oficial_1992"); m["usd_oficial"] = ofi
blue = pd.read_csv(R + "usd_blue_diario.csv", parse_dates=["fecha"]).set_index("fecha").venta.resample("MS").mean()
m["usd_blue"] = blue
m["brecha"] = (m.usd_blue / m.usd_oficial - 1) * 100
# 1992-2010: tipo de cambio unificado (convertibilidad; 2002-2010 flotación sin cepo) -> brecha 0
m.loc["1992-01-01":"2010-12-01", "brecha"] = 0.0
o76, l76 = s("usd_oficial_venta_1976"), s("usd_libre_venta_1976")
b80 = ((l76 / o76 - 1) * 100).dropna()
b80 = b80[(b80 > -5) & (b80 < 400)]          # descarta meses con cambio de unidad monetaria
m.loc[b80.index, "brecha"] = b80
m.loc["1990-01-01":"1991-12-01", "brecha"] = 0.0   # flotación unificada tras dic-1989
m["deval_12m"] = m.usd_oficial.pct_change(12) * 100

# ---------- Tipo de cambio real ----------
it = s("itcrm_d")                                  # BCRA ITCRM, promedio mensual, 1997+
it01 = s("itcrm_b2001_t")                          # ITCRM base 2001 trimestral 1991-2015
q = it.resample("QS").mean()
f = (q / it01).loc["1997-01-01":"2001-10-01"].mean()
old = (it01 * f).loc[:"1996-10-01"]
old.index = old.index + pd.DateOffset(months=1)   # centra el trimestre
tcr = pd.concat([old.reindex(idx).interpolate(limit_area="inside").loc["1991-02-01":"1996-12-01"], it])
# antes de 1991: TCR bilateral anual con EEUU (TC oficial BM x IPC EEUU / IPC local)
wb = pd.read_csv(R + "banco_mundial.csv")
e = wb[(wb.serie == "tc_oficial_wb")].set_index("anio").valor
pus = wb[(wb.serie == "ipc_idx_wb") & (wb.pais == "USA")].set_index("anio").valor
par = m.ipc.groupby(m.index.year).mean()
bil = (e * pus / par).dropna()
tcr_a = tcr.groupby(tcr.index.year).mean()
k = (tcr_a / bil).loc[1992:1996].mean()
for y in range(1980, 1991):
    m.loc[f"{y}-01-01":f"{y}-12-01", "tcr"] = bil[y] * k
m.loc[tcr.index.intersection(idx), "tcr"] = tcr
m.loc[:"1990-12-01", "tcr"] = m.loc[:"1990-12-01", "tcr"].rolling(12, min_periods=1, center=True).mean()
m["tcr_origen"] = np.where(m.index < "1991-01-01", "bilateral EEUU anual (BM)", np.where(m.index < "1997-01-01", "ITCRM base 2001 trim.", "ITCRM BCRA"))
m["tcr_desvio"] = (np.log(m.tcr) - np.log(m.tcr.loc["1980":"2025"]).mean()) * 100   # + = peso barato, - = atraso cambiario
m["tcr_var_12m"] = (np.log(m.tcr) - np.log(m.tcr.shift(12))) * 100

# ---------- Salarios, jubilación ----------
ripte = s("ripte"); iso = s("iso_industria_t")
w = ripte.reindex(idx)
isom = iso.copy(); isom.index = isom.index + pd.DateOffset(months=1)
isom = isom.reindex(idx).interpolate(limit_area="inside")
k = (w / isom).loc["1994-08-01":"1995-08-01"].mean()
w = w.fillna(isom * k)
m["salario_nominal"] = w
m["salario_origen"] = np.where(m.index < "1994-07-01", "ISO industria (INDEC)", "RIPTE")
m["salario_real"] = m.salario_nominal / m.ipc
m["salario_real_var_12m"] = m.salario_real.rolling(3).mean().pct_change(12) * 100
for n, col in (("jubilacion_minima", "jub_min_real"), ("smvm", "smvm_real")):
    x = s(n).reindex(idx).ffill()
    r = (x / m.ipc)
    # las series nominales cambian de unidad monetaria (1983, 1985, 1992): anula saltos imposibles
    m[col + "_var_12m"] = (r.rolling(3).mean().pct_change(12) * 100).where(lambda z: z.between(-80, 300))

# ---------- Actividad ----------
emae = s("emae_sa"); m["emae"] = emae
m["emae_var_12m"] = m.emae.rolling(3).mean().pct_change(12) * 100
m["emae_var_6m_anualizada"] = ((m.emae.rolling(3).mean() / m.emae.rolling(3).mean().shift(6)) ** 2 - 1) * 100
m["icc_utdt"] = s("icc_utdt"); m["icg_utdt"] = s("icg_utdt")
m = m.loc["1980-01-01":]
m.index.name = "fecha"
m.to_csv("data/processed/macro_mensual.csv")

# ---------- Anual ----------
a = wb[wb.pais == "ARG"].pivot(index="anio", columns="serie", values="valor")
a["inf_dic_dic"] = m.ipc.resample("YS").last().pct_change().values[-len(a):] * 100 if False else np.nan
dd = m.ipc[m.index.month == 12]; dd.index = dd.index.year
a["inf_dic_dic"] = dd.pct_change() * 100
do = m.ipc_oficial[m.index.month == 12]; do.index = do.index.year
a["inf_dic_dic_oficial"] = do.pct_change() * 100
for n in ("desocup_anual", "empleo_anual"):
    x = s(n); x.index = x.index.year; a[n] = x * 100
sr = pd.read_csv("data/raw/alt/salario_real.csv")
x = sr[sr.serie == "argendata_salario_real_base1970"].set_index("anio").valor
a["salario_real_largo_var"] = x.pct_change() * 100
a.loc[1980:].to_csv("data/processed/macro_anual.csv")
print(a.loc[1983:, ["pib_var", "pib_pc_var", "inf_dic_dic", "inf_dic_dic_oficial", "desocup_anual", "salario_real_largo_var"]].round(1).to_string())
chk = m.loc[m.index.month.isin([10]) & (m.index.year.isin([1985,1987,1989,1991,1995,1999,2001,2005,2007,2011,2013,2015,2017,2019,2021,2023,2025])), ["inf_12m","inf_12m_san_luis","inf_12m_oficial","pobreza","pobreza_var_12m","brecha","tcr","tcr_desvio","tcr_var_12m","salario_real_var_12m","jub_min_real_var_12m","emae_var_12m"]]
print(chk.round(1).to_string())
