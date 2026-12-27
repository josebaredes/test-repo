"""Panel departamento x elección (2005-2019): voto al oficialismo nacional y rasgos censales del departamento.
Salida: data/processed/panel_depto.csv"""
import pandas as pd, numpy as np, re, unicodedata
PROV = {"01": "CABA", "02": "Buenos Aires", "03": "Catamarca", "04": "Córdoba", "05": "Corrientes", "06": "Chaco", "07": "Chubut", "08": "Entre Ríos",
        "09": "Formosa", "10": "Jujuy", "11": "La Pampa", "12": "La Rioja", "13": "Mendoza", "14": "Misiones", "15": "Neuquén", "16": "Río Negro",
        "17": "Salta", "18": "San Juan", "19": "San Luis", "20": "Santa Cruz", "21": "Santa Fe", "22": "Santiago del Estero", "23": "Tucumán", "24": "Tierra del Fuego"}
d = pd.read_csv("data/processed/votos_depto_2003_2019.csv.gz", dtype={"codprov": str, "coddepto": str, "lista": str})
d = d[(d.turno == "gral") & (d.categoria.isin(["dip", "presi"])) & (d.anio >= 2005)]
d["provincia"] = d.codprov.map(PROV)
n = d.nombre_lista.fillna("").str.upper()
d["ofi"] = np.where(d.anio <= 2015, n.str.contains(r"FRENTE PARA LA VICTORIA|F\.P\.V|FPV|PARA LA VICTORIA"), n.str.contains(r"CAMBIEMOS|JUNTOS POR EL CAMBIO"))
d.loc[d.anio == 2019, "ofi"] = d.lista == "00050"      # 2019: el archivo no trae nombres; 00050 = Juntos por el Cambio
g = d.groupby(["anio", "categoria", "provincia", "codprov", "coddepto", "depto"]).apply(lambda z: pd.Series({"votos_ofi": z.votos[z.ofi].sum(), "positivos": z.votos.sum()})).reset_index()
g["voto_ofi"] = g.votos_ofi / g.positivos * 100
# validación contra el dato provincial definitivo: solo se usan provincia-elección donde la clasificación por nombre coincide (±4 pts)
ref = pd.read_csv("data/processed/panel_provincia.csv")[["anio", "provincia", "voto_ofi_dip", "voto_ofi_presi"]].melt(["anio", "provincia"], var_name="categoria", value_name="ref")
ref["categoria"] = ref.categoria.str.replace("voto_ofi_", "")
pp = g.groupby(["anio", "categoria", "provincia"])[["votos_ofi", "positivos"]].sum().reset_index()
pp["calc"] = pp.votos_ofi / pp.positivos * 100
pp = pp.merge(ref, on=["anio", "categoria", "provincia"], how="left")
pp["ok"] = (pp.calc - pp.ref).abs() <= 4
print(pp.groupby(["anio", "categoria"]).ok.agg(["sum", "count"]).T.to_string())
g = g.merge(pp[["anio", "categoria", "provincia", "ok"]], on=["anio", "categoria", "provincia"])
g = g[g.ok & (g.positivos > 300)]
# cruce con el censo por nombre normalizado dentro de la provincia
def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
    s = re.sub(r"\b(GENERAL|GRAL|GDOR|GOBERNADOR|CNEL|CORONEL|DR|DOCTOR|TTE|TENIENTE|PTE|PRESIDENTE|ALMIRANTE|ALTE|COMANDANTE|CTE|SAN|SANTA|DE|DEL|LA|LOS|LAS|EL)\b", " ", s)
    return re.sub(r"[^A-Z0-9]", "", s)
c = pd.read_csv("data/processed/depto_censo.csv")
c["k"] = c.nombre.map(norm); g["k"] = g.depto.map(norm)
c.loc[c.provincia == "CABA", "k"] = c.loc[c.provincia == "CABA", "nombre"].str.extract(r"(\d+)")[0].astype(float).map(lambda v: f"COMUNA{int(v):02d}").values
g.loc[g.provincia == "CABA", "k"] = g.loc[g.provincia == "CABA", "depto"].str.extract(r"(\d+)")[0].astype(float).map(lambda v: f"COMUNA{int(v):02d}" if v == v else None).values
c = c.drop_duplicates(["provincia", "k"])
m = g.merge(c.drop(columns=["codprov", "coddepto"]), on=["provincia", "k"], how="left")
print("departamentos-elección:", len(m), "| sin cruce censal:", m.pob_2010.isna().mean().round(3))
print(m[m.pob_2010.isna()].groupby("provincia").depto.nunique().sort_values(ascending=False).head(8).to_string())
m = m.dropna(subset=["pob_2010"])
m.to_csv("data/processed/panel_depto.csv", index=False)
print(m.groupby(["anio", "categoria"]).agg(deptos=("link", "nunique"), provincias=("provincia", "nunique")).T.to_string())
