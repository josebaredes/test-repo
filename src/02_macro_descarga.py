"""Descarga las series macro nacionales crudas (datos.gob.ar, Banco Mundial, argentinadatos)."""
import requests, pandas as pd, io, json, time
OUT = "data/raw/macro/"
API = "https://apis.datos.gob.ar/series/api/series/"
SERIES = {  # nombre: (id, collapse)
    "ipc_mendoza": ("195.1_NIVEL_GENERAL_0_0_13", None),
    "ipc_gba_b2008": ("97.2_ING_2008_M_17", None),
    "ipc_sanluis": ("197.1_NIVEL_GENERAL_2014_0_13", None),
    "ipc_neuquen": ("196.1_NIVEL_GENERAL_2014_0_13", None),
    "ipc_nacional": ("148.3_INIVELNAL_DICI_M_26", None),
    "usd_oficial_1992": ("175.1_DR_ESTANSE_0_0_20", "month"),
    "usd_oficial_venta_1976": ("175.1_DR_OFICNTA_0_0_19", "month"),
    "usd_libre_venta_1976": ("175.1_DR_LIBRNTA_0_0_17", "month"),
    "itcrm_m": ("116.3_TCRMA_0_M_36", None),
    "itcrm_d": ("116.4_TCRZE_2015_D_36_4", "month"),
    "itcrm_b2001_t": ("115.2_TCRM_0_T_29", None),
    "emae_sa": ("143.3_NO_PR_2004_A_31", None),
    "pib_b2004_t": ("4.2_OGP_2004_T_17", None),
    "pib_b1993_t": ("1.2_OGP_D_1993_T_17", None),
    "desocup_puntual": ("42.2_EPDT_0_M_30", None),
    "desocup_continua": ("42.3_EPH_PUNTUATAL_0_M_30", None),
    "ripte": ("158.1_REPTE_0_0_5", None),
    "iso_industria_t": ("18.2_NG_1997_T_13", None),
    "smvm": ("57.1_SMVMM_0_M_34", None),
    "jubilacion_minima": ("58.1_MP_0_M_13", None),
    "pobreza_hogares_oficial": ("63.2_HOGARES_PONUA_0_0_41_84", None),
    "icc_utdt": ("380.3_ICC_NACIONNAL_0_T_12", None),
    "icg_utdt": ("370.3_ICG_NIVEL_RAL_0_0_17_94", None),
    "desocup_anual": ("42.1_EPDT_0_A_30", None),
    "empleo_anual": ("42.1_EPET_0_A_24", None),
}
for name, (sid, col) in SERIES.items():
    p = {"ids": sid, "format": "csv", "limit": 5000, "start_date": "1975-01-01"}
    if col: p.update(collapse=col, collapse_aggregation="avg")
    r = requests.get(API, params=p, timeout=60)
    if r.status_code != 200:
        print("FALLO", name, sid, r.status_code, r.text[:100]); continue
    df = pd.read_csv(io.StringIO(r.text)); df.columns = ["fecha", name]
    df.to_csv(OUT + name + ".csv", index=False)
    print(name, len(df), df.fecha.min(), df.fecha.max()); time.sleep(0.5)

WB = {"pib_var": "NY.GDP.MKTP.KD.ZG", "pib_pc_var": "NY.GDP.PCAP.KD.ZG", "ipc_var_wb": "FP.CPI.TOTL.ZG",
      "tc_oficial_wb": "PA.NUS.FCRF", "ipc_idx_wb": "FP.CPI.TOTL", "consumo_priv_var": "NE.CON.PRVT.KD.ZG",
      "desempleo_wb": "SL.UEM.TOTL.ZS", "tot_idx": "TT.PRI.MRCH.XD.WD"}
rows = []
for name, ind in WB.items():
    for c in ("ARG", "USA"):
        if c == "USA" and name != "ipc_idx_wb": continue
        j = requests.get(f"https://api.worldbank.org/v2/country/{c}/indicator/{ind}", params={"format": "json", "per_page": 200}, timeout=60).json()
        for o in j[1] or []:
            rows.append({"pais": c, "serie": name, "anio": int(o["date"]), "valor": o["value"]})
wb = pd.DataFrame(rows).dropna()
wb.to_csv(OUT + "banco_mundial.csv", index=False)
print(wb.groupby(["pais", "serie"]).anio.agg(["min", "max", "count"]))
b = pd.DataFrame(requests.get("https://api.argentinadatos.com/v1/cotizaciones/dolares/blue", timeout=60).json())
b.to_csv(OUT + "usd_blue_diario.csv", index=False); print("blue", len(b), b.fecha.min(), b.fecha.max())
