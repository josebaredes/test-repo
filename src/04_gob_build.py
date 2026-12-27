"""Construye data/raw/elecciones_gobernador.csv (una fila por eleccion a gobernador, 1983-2025).

Fuente de los numeros: fichas ("Ficha de eleccion") y tablas de resultados de es.wikipedia, cacheadas en
data/raw/wiki_cache_gob/ (ver 02_gob_wiki.py y 03_gob_extract.py). Los porcentajes de candidatos se leen
SIEMPRE de la ficha cacheada (no se tipean a mano); solo se tipean a mano (opts pct_ofi / pct_g / pct_2) las
sumas de lema, que salen de la tabla de resultados de la misma pagina y quedan documentadas en `nota`.

La codificacion politica (quien era el oficialismo provincial, si el gobernador se presentaba, alineamiento
con Nacion) es curada a mano en la tabla ROWS; los casos dudosos llevan nota.

Convenciones:
- pct_oficialismo_prov: % en primera vuelta del candidato del oficialismo provincial; con ley de lemas, suma del lema.
- ganador / partido_ganador: gobernador finalmente electo (incluye balotaje / colegio electoral).
- pct_ganador: % de primera vuelta del ganador final (o de su lema). pct_segundo: % de primera vuelta del
  mejor rival (o lema rival). En los pocos casos en que el electo NO fue el mas votado en primera vuelta
  (balotaje revertido, colegio electoral, balotaje entre sublemas) pct_segundo > pct_ganador y
  ganador_no_fue_primero = 1.
- alineado_nacion: 1 si el oficialismo provincial era del partido/coalicion del presidente en ejercicio el dia
  de la eleccion. En INTERVENCION federal se codifica 1 (el interventor es delegado del presidente). 1983: vacio.
- simultanea_con_nacional: 1 si coincide con la fecha de una eleccion nacional (general o PASO) en esa
  provincia. En 1991 y 2003 las legislativas nacionales fueron escalonadas por provincia.
"""
import csv, json, os, sys, re, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", "data", "raw", "wiki_cache_gob")
OUT = os.path.join(HERE, "..", "data", "raw", "elecciones_gobernador.csv")
EX = {o["title"]: o for o in json.load(open(os.path.join(CACHE, "_extract.json")))}

TIT = {"Buenos Aires": "Elecciones provinciales de Buenos Aires de %d", "CABA": "Elecciones de la Ciudad Autónoma de Buenos Aires de %d",
       "Chaco": "Elecciones provinciales del Chaco de %d", "Chubut": "Elecciones provinciales del Chubut de %d",
       "Neuquén": "Elecciones provinciales del Neuquén de %d", "La Rioja": "Elecciones provinciales de La Rioja (Argentina) de %d"}
PROVS = ["Buenos Aires", "CABA", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes", "Entre Ríos", "Formosa", "Jujuy", "La Pampa",
         "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro", "Salta", "San Juan", "San Luis", "Santa Cruz", "Santa Fe",
         "Santiago del Estero", "Tierra del Fuego", "Tucumán"]
def title(p, y): return (TIT.get(p) or "Elecciones provinciales de " + p + " de %d") % y

# ---- fechas de elecciones nacionales -------------------------------------------------------------------
NAT = {"1983-10-30", "1985-11-03", "1987-09-06", "1989-05-14", "1993-10-03", "1995-05-14", "1997-10-26", "1999-10-24", "2001-10-14",
       "2005-10-23", "2007-10-28", "2009-06-28", "2011-10-23", "2013-10-27", "2015-10-25", "2017-10-22", "2019-10-27", "2021-11-14",
       "2023-10-22", "2025-10-26"}
PASO = {"2011-08-14", "2013-08-11", "2015-08-09", "2017-08-13", "2019-08-11", "2021-09-12", "2023-08-13"}
NAT1991 = {"1991-08-11", "1991-09-08", "1991-10-27", "1991-12-01"}  # legislativas nacionales escalonadas
NAT2003 = {"Buenos Aires": "09-14", "CABA": "08-24", "Catamarca": "10-26", "Chaco": "09-14", "Chubut": "11-09", "Córdoba": "10-05",
           "Corrientes": "11-23", "Entre Ríos": "11-23", "Formosa": "10-19", "Jujuy": "09-14", "La Pampa": "10-26", "La Rioja": "04-27",
           "Mendoza": "10-26", "Misiones": "09-28", "Neuquén": "09-28", "Río Negro": "08-31", "Salta": "11-16", "San Juan": "10-05",
           "San Luis": "11-23", "Santa Cruz": "09-14", "Santa Fe": "09-07", "Santiago del Estero": "04-27", "Tierra del Fuego": "11-23",
           "Tucumán": "10-26"}  # fuente: Elecciones legislativas de Argentina de 2003 (tabla "Cargos a elegir")
def simult(p, f):
    if f.startswith("2003"): return int(f == "2003-04-27" or f[5:] == NAT2003.get(p))
    return int(f in NAT or f in PASO or f in NAT1991)

# ---- fecha de la eleccion de gobernador (1a vuelta) a partir del texto de la ficha -----------------------
MES = dict(enero=1, febrero=2, marzo=3, abril=4, mayo=5, junio=6, julio=7, agosto=8, septiembre=9, setiembre=9, octubre=10,
           noviembre=11, diciembre=12)
BAD = re.compile(r"primarias|consulta|convencional|constituyente|anulad|diputados|legislatura|complementaria", re.I)
def pick_date(raw):
    s = raw.lower()
    pat = re.compile(r"(\d{1,2})º?°? de (\w+) (?:de |del )?(\d{4})|\{\{(?:fecha|dts)\|(\d+)\|(\w+)\|(\d{4})[^}]*\}\}")
    ms = list(pat.finditer(s))
    cands = []
    for i, m in enumerate(ms):
        d, mo, y = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(4), m.group(5), m.group(6))
        mm = MES.get(mo) or (int(mo) if mo.isdigit() else None)
        if not mm: continue
        pre = s[(ms[i-1].end() if i else 0):m.start()]
        post = s[m.end():(ms[i+1].start() if i + 1 < len(ms) else len(s))]
        lab = pre if re.search(r":\s*/?\s*$", pre) else post
        cands.append(("%04d-%02d-%02d" % (int(y), mm, int(d)), lab))
    for f, lab in cands:
        if "gobernador" in lab or "general" in lab or "vuelta" in lab: return f
    for f, lab in cands:
        if not BAD.search(lab): return f
    return cands[0][0] if cands else ""

def norm(s): return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
def find(cands, key):
    hit = [c for c in cands if norm(key) in norm(c["n"])]
    if not hit: raise KeyError(key)
    return hit[0]
def clean_name(s): return re.sub(r"\s+", " ", s.replace("&nbsp;", " ")).strip()

# ---- tabla curada ------------------------------------------------------------------------------------
# (prov, anio, gobernador_saliente, partido_saliente, clave_candidato_oficialista|None, se_presenta, alineado, nota, opts)
# opts: pct_ofi, win (clave del electo si no es el 1o de la ficha), pct_g, pct_2, gano, fecha, bal, lem, col, cand (nombre a mostrar),
#       pg (partido ganador a mostrar)
R = []
def row(p, y, sal, psal, key, sp, al, nota="", **o): R.append((p, y, sal, psal, key, sp, al, nota, o))
I = "INTERVENCION"

# Buenos Aires
row("Buenos Aires", 1987, "Alejandro Armendáriz", "UCR", "Casella", 0, 1)
row("Buenos Aires", 1991, "Antonio Cafiero", "PJ", "Duhalde", 0, 1)
row("Buenos Aires", 1995, "Eduardo Duhalde", "PJ", "Duhalde", 1, 1)
row("Buenos Aires", 1999, "Eduardo Duhalde", "PJ", "Ruckauf", 0, 1)
row("Buenos Aires", 2003, "Felipe Solá", "PJ", "Solá", 1, 1, "Solá era vicegobernador y asumió en 2002 por renuncia de Ruckauf.")
row("Buenos Aires", 2007, "Felipe Solá", "PJ-FPV", "Scioli", 0, 1)
row("Buenos Aires", 2011, "Daniel Scioli", "PJ-FPV", "Scioli", 1, 1)
row("Buenos Aires", 2015, "Daniel Scioli", "PJ-FPV", "Aníbal Fernández", 0, 1)
row("Buenos Aires", 2019, "María Eugenia Vidal", "PRO-Cambiemos", "Vidal", 1, 1)
row("Buenos Aires", 2023, "Axel Kicillof", "PJ-Frente de Todos", "Kicillof", 1, 1)
# CABA
row("CABA", 1996, "Jorge Domínguez", "PJ", "Domínguez", 1, 1, "Primera elección de Jefe de Gobierno; Domínguez era intendente designado por el presidente Menem.")
row("CABA", 2000, "Enrique Olivera", "UCR-Alianza", "Ibarra", 0, 1, "Olivera reemplazó a De la Rúa (dic-1999). No hubo balotaje: Cavallo desistió.")
row("CABA", 2003, "Aníbal Ibarra", "Frente Grande-Fuerza Porteña", "Ibarra", 1, 1,
    "Balotaje 14-9-2003: Ibarra ganó tras ir segundo en 1a vuelta (Macri 37,55). Alineamiento dudoso: Ibarra no era PJ pero Kirchner lo apoyó (Partido de la Victoria integró Fuerza Porteña).", bal=1)
row("CABA", 2007, "Jorge Telerman", "PJ disidente (ex Fuerza Porteña)", "Telerman", 1, 0,
    "Telerman asumió en 2006 por destitución de Ibarra. Oficialismo local enfrentado al FPV nacional (candidato K: Filmus). Balotaje Macri-Filmus.", bal=1)
row("CABA", 2011, "Mauricio Macri", "PRO", "Macri", 1, 0, "Balotaje con Filmus.", bal=1)
row("CABA", 2015, "Mauricio Macri", "PRO", "Larreta", 0, 0, "Balotaje con Lousteau.", bal=1)
row("CABA", 2019, "Horacio Rodríguez Larreta", "PRO-Cambiemos", "Larreta", 1, 1)
row("CABA", 2023, "Horacio Rodríguez Larreta", "PRO-JxC", "Jorge Macri", 0, 0, "No hubo balotaje: Santoro desistió.")
# Catamarca
row("Catamarca", 1987, "Ramón Saadi", "PJ", "Vicente Saadi", 0, 0)
row("Catamarca", 1988, "Oscar Garbe", "PJ", "Ramón Saadi", 0, 0, "Elección anticipada por muerte de Vicente Saadi; Garbe (vice) era gobernador interino.")
row("Catamarca", 1991, "Luis Prol (interventor)", I, None, 0, 1,
    "Intervención federal (abr-1991) que desplazó a Ramón Saadi (PJ). PJ dividido: Saadi 37,80 (PJ saadista desplazado), Sotomayor 11,66 (PJ apoyado por el gobierno nacional). Sin oficialismo provincial claro.")
row("Catamarca", 1995, "Arnoldo Castillo", "UCR-Frente Cívico y Social", "Arnoldo Castillo", 1, 0)
row("Catamarca", 1999, "Arnoldo Castillo", "UCR-Frente Cívico y Social", "Oscar Castillo", 0, 0)
row("Catamarca", 2003, "Oscar Castillo", "UCR-Frente Cívico y Social", "Brizuela", 0, 0, "La elección del 2-3-2003 fue anulada; se usa la del 24-8-2003.")
row("Catamarca", 2007, "Eduardo Brizuela del Moral", "UCR-FCyS (aliado FPV)", "Brizuela", 1, 1, "Radical K: el FCyS fue en alianza con el FPV. Alineamiento codificado 1.")
row("Catamarca", 2011, "Eduardo Brizuela del Moral", "UCR-Frente Cívico y Social", "Brizuela", 1, 0, "Brizuela había roto con el kirchnerismo (2008).")
row("Catamarca", 2015, "Lucía Corpacci", "PJ-FPV", "Corpacci", 1, 1)
row("Catamarca", 2019, "Lucía Corpacci", "PJ-FPV", "Jalil", 0, 0)
row("Catamarca", 2023, "Raúl Jalil", "PJ-Frente de Todos", "Raúl Jalil", 1, 1)
# Chaco
row("Chaco", 1987, "Florencio Tenev", "PJ", "Baroni", 0, 0)
row("Chaco", 1991, "Danilo Baroni", "PJ", "Jorge Morales", 0, 1)
row("Chaco", 1995, "Rolando Tauguinas", "Acción Chaqueña", "Ruiz Palacios", 0, 0, "Balotaje 8-10-1995: Rozas (UCR) ganó tras ir segundo en 1a vuelta (Tenev PJ 43,82).", bal=1)
row("Chaco", 1999, "Ángel Rozas", "UCR-Alianza", "Rozas", 1, 0)
row("Chaco", 2003, "Ángel Rozas", "UCR-Frente de Todos", "Nikisch", 0, 0)
row("Chaco", 2007, "Roy Nikisch", "UCR-Frente de Todos", "Rozas", 0, 0)
row("Chaco", 2011, "Jorge Capitanich", "PJ-FPV", "Capitanich", 1, 1)
row("Chaco", 2015, "Jorge Capitanich", "PJ-FPV", "Peppo", 0, 1, "Capitanich retomó el cargo en feb-2015 tras su paso por la Jefatura de Gabinete (interinato de Bacileff Ivanoff).")
row("Chaco", 2019, "Domingo Peppo", "PJ", "Capitanich", 0, 0, "Peppo declinó su reelección; el PJ llevó a Capitanich.")
row("Chaco", 2023, "Jorge Capitanich", "PJ-Frente de Todos", "Capitanich", 1, 1)
# Chubut
row("Chubut", 1987, "Atilio Viglione", "UCR", "Migliaro", 0, 1)
row("Chubut", 1991, "Fernando Cosentino", "PJ", "Sala", 0, 1,
    "Lemas + balotaje entre candidatos: lema PJ 53,44 (Sala 28,15; Guinle 22,70) pero Maestro (UCR, 33,74) ganó el balotaje del 13-10-1991 a Sala. pct_oficialismo = suma del lema PJ. Cosentino (vice) asumió en 1990 por renuncia de Perl.",
    pct_ofi=53.44, pct_2=53.44, bal=1, lem=1, cand="Osvaldo Sala (sublema PJ más votado)")
row("Chubut", 1995, "Carlos Maestro", "UCR", "Maestro", 1, 0)
row("Chubut", 1999, "Carlos Maestro", "UCR-Alianza", "Lizurume", 0, 0)
row("Chubut", 2003, "José Luis Lizurume", "UCR", "Lizurume", 1, 0)
row("Chubut", 2007, "Mario Das Neves", "PJ", "Das Neves", 1, 1)
row("Chubut", 2011, "Mario Das Neves", "PJ disidente (Modelo Chubut)", "Buzzi", 0, 0, "Das Neves había roto con el kirchnerismo; el FPV llevó a Eliceche (40,28). Incluye elecciones complementarias del 29-5-2011.")
row("Chubut", 2015, "Martín Buzzi", "PJ-FPV", "Buzzi", 1, 1, "Buzzi (electo por el dasnevismo) se pasó al FPV; perdió contra Das Neves.")
row("Chubut", 2019, "Mariano Arcioni", "Chubut Somos Todos", "Arcioni", 1, 0, "Arcioni (vice) asumió en 2017 por muerte de Das Neves.")
row("Chubut", 2023, "Mariano Arcioni", "Chubut Somos Todos (aliado Frente de Todos)", "Luque", 0, 1,
    "Dudoso: Arcioni no tuvo candidato propio; su espacio integró el frente Arriba Chubut (PJ) que llevó a Luque. Arcioni estaba alineado con el FdT (massismo).")
# Córdoba
row("Córdoba", 1987, "Eduardo Angeloz", "UCR", "Angeloz", 1, 1)
row("Córdoba", 1991, "Eduardo Angeloz", "UCR", "Angeloz", 1, 0)
row("Córdoba", 1995, "Eduardo Angeloz", "UCR", "Ramón Mestre", 0, 0)
row("Córdoba", 1998, "Ramón Mestre", "UCR", "Ramón Mestre", 1, 0)
row("Córdoba", 2003, "José Manuel de la Sota", "PJ-Unión por Córdoba", "de la Sota", 1, 1, "Gobernador electo el 8-6-2003 (legislatura el 5-10). De la Sota PJ con presidente PJ-FPV (Kirchner), aunque no kirchnerista.")
row("Córdoba", 2007, "José Manuel de la Sota", "PJ-Unión por Córdoba", "Schiaretti", 0, 1, "Alineamiento dudoso: PJ cordobés aliado circunstancial del FPV en 2007.")
row("Córdoba", 2011, "Juan Schiaretti", "PJ-Unión por Córdoba", "de la Sota", 0, 0, "PJ cordobés distanciado del kirchnerismo (codificado 0).")
row("Córdoba", 2015, "José Manuel de la Sota", "PJ-Unión por Córdoba", "Schiaretti", 0, 0)
row("Córdoba", 2019, "Juan Schiaretti", "PJ-Unión por Córdoba", "Schiaretti", 1, 0)
row("Córdoba", 2023, "Juan Schiaretti", "PJ-Hacemos por Córdoba", "Llaryora", 0, 0)
# Corrientes
row("Corrientes", 1987, "José Antonio Romero Feris", "Pacto Autonomista-Liberal", "Leconte", 0, 0, "Elección indirecta (Colegio Electoral).", col=1)
row("Corrientes", 1991, "Ricardo Leconte", "Pacto Autonomista-Liberal", "Romero Feris", 0, 0,
    "Colegio Electoral sin mayoría: no se eligió gobernador y la provincia fue intervenida (feb-1992). oficialismo_prov_gano vacío.", col=1, gano="", winner="(sin gobernador electo)", pg="")
row("Corrientes", 1992, "Claudia Bello (interventora)", I, None, 0, 1,
    "Intervención federal. Nueva elección de electores; el Colegio Electoral tampoco eligió gobernador (elección anulada). El PAL (oficialismo desplazado) sacó 44,49.", col=1, winner="(sin gobernador electo)", pg="")
row("Corrientes", 1993, "Ideler Tonelli (interventor)", I, None, 0, 1, "Intervención federal. Primera elección directa; el PJ (Di Filippo) desistió del balotaje.")
row("Corrientes", 1997, "Raúl Romero Feris", "Partido Nuevo (ex PAL)", "Braillard", 0, 0,
    "Romero Feris rompió con el Pacto Autonomista-Liberal y fundó el Partido Nuevo; el PAL llevó a Tomasella (19,67). Balotaje ganado por Braillard Poccard.", bal=1)
row("Corrientes", 2001, "Oscar Aguad (interventor)", I, None, 0, 1,
    "Intervención federal (dic-1999, gobierno de la Alianza). Balotaje 4-11-2001: Colombi (UCR) ganó tras ir segundo en 1a vuelta (Romero Feris 43,04).", bal=1, win="Ricardo Colombi")
row("Corrientes", 2005, "Ricardo Colombi", "UCR-Frente de Todos", "Arturo Colombi", 0, 1, "Alineamiento dudoso: el Frente de Todos (UCR + PJ kirchnerista) contó con apoyo de Kirchner (radicales K).")
row("Corrientes", 2009, "Arturo Colombi", "UCR-Frente de Todos (radical K)", "Arturo Colombi", 1, 1,
    "Oficialismo radical dividido: Arturo Colombi (gobernador, radical K) vs. su primo Ricardo Colombi (UCR), que ganó el balotaje. Alineamiento dudoso: el FPV llevó candidato propio en 1a vuelta (Ríos 30,74).", bal=1)
row("Corrientes", 2013, "Ricardo Colombi", "UCR-Encuentro por Corrientes", "Ricardo Colombi", 1, 0)
row("Corrientes", 2017, "Ricardo Colombi", "UCR-ECO+Cambiemos", "Valdés", 0, 1)
row("Corrientes", 2021, "Gustavo Valdés", "UCR-ECO+Vamos Corrientes", "Gustavo Valdés", 1, 0)
row("Corrientes", 2025, "Gustavo Valdés", "UCR-Vamos Corrientes", "Juan Pablo Valdés", 0, 0)
# Entre Ríos
row("Entre Ríos", 1987, "Sergio Montiel", "UCR", "Lafferriere", 0, 1)
row("Entre Ríos", 1991, "Jorge Busti", "PJ", "Moine", 0, 1)
row("Entre Ríos", 1995, "Mario Moine", "PJ", "Busti", 0, 1)
row("Entre Ríos", 1999, "Jorge Busti", "PJ", "Maya", 0, 1)
row("Entre Ríos", 2003, "Sergio Montiel", "UCR", "Varisco", 0, 0)
row("Entre Ríos", 2007, "Jorge Busti", "PJ-FPV", "Urribarri", 0, 1)
row("Entre Ríos", 2011, "Sergio Urribarri", "PJ-FPV", "Urribarri", 1, 1)
row("Entre Ríos", 2015, "Sergio Urribarri", "PJ-FPV", "Bordet", 0, 1)
row("Entre Ríos", 2019, "Gustavo Bordet", "PJ", "Bordet", 1, 0)
row("Entre Ríos", 2023, "Gustavo Bordet", "PJ-Frente de Todos", "Bahl", 0, 1)
# Formosa (ley de lemas: todos los sublemas del PJ llevan al mismo candidato salvo 1999)
row("Formosa", 1987, "Floro Bogado", "PJ", "Joga", 0, 0, "Ley de lemas (todos los sublemas PJ con Joga).", lem=1)
row("Formosa", 1991, "Vicente Joga", "PJ", "Joga", 1, 1, "Ley de lemas (todos los sublemas PJ con Joga).", lem=1)
row("Formosa", 1995, "Vicente Joga", "PJ", "Insfrán", 0, 1, "Ley de lemas.", lem=1)
row("Formosa", 1999, "Gildo Insfrán", "PJ", "Insfrán", 1, 1,
    "Ley de lemas: lema oficialista Frente de la Unidad = Insfrán 53,52 + Joga 20,19 (opositor interno) = 73,71; lema Alianza = 22,43+3,08+0,56 = 26,07 (suma de sublemas de la ficha).",
    pct_ofi=73.71, pct_g=73.71, pct_2=26.07, lem=1)
row("Formosa", 2003, "Gildo Insfrán", "PJ", "Insfrán", 1, 1, "Ley de lemas; lema UCR-Frente de Todos = 13,39+5,30+3,82 = 22,51 (suma de sublemas de la ficha).", lem=1, pct_2=22.51)
row("Formosa", 2007, "Gildo Insfrán", "PJ-FPV", "Insfrán", 1, 1, "Ley de lemas; lema opositor = 13,62+5,53 = 19,15 (suma de sublemas de la ficha).", lem=1, pct_2=19.15)
row("Formosa", 2011, "Gildo Insfrán", "PJ-FPV", "Insfrán", 1, 1, "Ley de lemas.", lem=1)
row("Formosa", 2015, "Gildo Insfrán", "PJ-FPV", "Insfrán", 1, 1, "Ley de lemas.", lem=1)
row("Formosa", 2019, "Gildo Insfrán", "PJ", "Insfrán", 1, 0, "Ley de lemas.", lem=1)
row("Formosa", 2023, "Gildo Insfrán", "PJ", "Insfrán", 1, 1, "Ley de lemas.", lem=1)
# Jujuy
row("Jujuy", 1987, "Carlos Snopek", "PJ", "Aparici", 0, 0)
row("Jujuy", 1991, "Eduardo Alderete", "PJ", "Domínguez", 0, 1,
    "Ley de lemas: lema PJ 94.275/197.421 = 47,75 (Domínguez 18,04 fue el sublema más votado y resultó electo); UCR (Salum) 24,73 fue el candidato individual más votado. Alderete asumió en 1990 por renuncia de De Aparici.",
    pct_ofi=47.75, pct_g=47.75, pct_2=24.73, lem=1, win="Domínguez")
row("Jujuy", 1995, "Oscar Perassi", "PJ", "Guillermo Eugenio Snopek", 1, 1,
    "Ley de lemas: lema PJ 116.775/213.017 = 54,82; electo Snopek (24,44), el gobernador Perassi compitió en otro sublema (21,32). Lema Frente Cívico (Morales) 73.175 = 34,35.",
    pct_ofi=54.82, pct_g=54.82, pct_2=34.35, lem=1, win="Guillermo Eugenio Snopek", cand="Guillermo Snopek (sublema ganador); Oscar Perassi (gobernador, otro sublema)")
row("Jujuy", 1999, "Eduardo Fellner", "PJ", "Fellner", 1, 1,
    "Ley de lemas: lema PJ 129.318/255.700 = 50,57; lema Alianza 126.382 = 49,43 (Morales fue el candidato individual más votado, 47,98). Fellner asumió en 1998 por renuncia de Ferraro.",
    pct_ofi=50.57, pct_g=50.57, pct_2=49.43, lem=1, win="Fellner")
row("Jujuy", 2003, "Eduardo Fellner", "PJ", "Fellner", 1, 1)
row("Jujuy", 2007, "Eduardo Fellner", "PJ-FPV", "Barrionuevo", 0, 1)
row("Jujuy", 2011, "Walter Barrionuevo", "PJ-FPV", "Fellner", 0, 1)
row("Jujuy", 2015, "Eduardo Fellner", "PJ-FPV", "Fellner", 1, 1)
row("Jujuy", 2019, "Gerardo Morales", "UCR-Cambia Jujuy", "Gerardo Morales", 1, 1)
row("Jujuy", 2023, "Gerardo Morales", "UCR-Cambia Jujuy", "Sadir", 0, 0)
# La Pampa
row("La Pampa", 1987, "Rubén Marín", "PJ", "Ahuad", 0, 0)
row("La Pampa", 1991, "Néstor Ahuad", "PJ", "Marín", 0, 1)
row("La Pampa", 1995, "Rubén Marín", "PJ", "Marín", 1, 1)
row("La Pampa", 1999, "Rubén Marín", "PJ", "Marín", 1, 1)
row("La Pampa", 2003, "Rubén Marín", "PJ", "Verna", 0, 1)
row("La Pampa", 2007, "Carlos Verna", "PJ", "Oscar Mario Jorge", 0, 1)
row("La Pampa", 2011, "Oscar Mario Jorge", "PJ", "Oscar Mario Jorge", 1, 1)
row("La Pampa", 2015, "Oscar Mario Jorge", "PJ", "Verna", 0, 1, "Alineamiento dudoso: el PJ pampeano compitió por fuera del FPV (que llevó candidato propio, 5,56).")
row("La Pampa", 2019, "Carlos Verna", "PJ", "Ziliotto", 0, 0)
row("La Pampa", 2023, "Sergio Ziliotto", "PJ", "Ziliotto", 1, 1)
# La Rioja
row("La Rioja", 1987, "Carlos Menem", "PJ", "Menem", 1, 0)
row("La Rioja", 1991, "Luis Beder Herrera (interino)", "PJ", "Arnaudo", 0, 1,
    "Ley de lemas: lema PJ 78,72 (Arnaudo 41,81 electo; Santander 36,91); UCR 18,75.", pct_ofi=78.72, pct_g=78.72, pct_2=18.75, lem=1)
row("La Rioja", 1995, "Bernabé Arnaudo", "PJ", "Maza", 1, 1,
    "Ley de lemas: lema PJ 82,01; electo Maza (43,46), el gobernador Arnaudo compitió en otro sublema (38,56). Lema UCR-Frente Solidario 16,11.",
    pct_ofi=82.01, pct_g=82.01, pct_2=16.11, lem=1, cand="Ángel Maza (sublema ganador); Bernabé Arnaudo (gobernador, otro sublema)")
row("La Rioja", 1999, "Ángel Maza", "PJ", "Maza", 1, 1)
row("La Rioja", 2003, "Ángel Maza", "PJ", "Maza", 1, 1, "Ley de lemas: lema opositor (Yoma PJ + UCR) 43,44. Simultánea con la presidencial del 27-4-2003.", pct_2=43.44, lem=1)
row("La Rioja", 2007, "Luis Beder Herrera", "PJ", "Beder Herrera", 1, 1,
    "Beder Herrera (vice) asumió en 2007 por destitución de Maza. Alineamiento dudoso: PJ dividido, el FPV formal llevó a Quintela (27,84).")
row("La Rioja", 2011, "Luis Beder Herrera", "PJ-FPV", "Beder Herrera", 1, 1)
row("La Rioja", 2015, "Luis Beder Herrera", "PJ-FPV", "Casas", 0, 1)
row("La Rioja", 2019, "Sergio Casas", "PJ", "Quintela", 0, 0, "El exgobernador Beder Herrera compitió por fuera (23,22).")
row("La Rioja", 2023, "Ricardo Quintela", "PJ-Frente de Todos", "Quintela", 1, 1)
# Mendoza
row("Mendoza", 1987, "Santiago Llaver", "UCR", "Baglini", 0, 1, "La ficha de Wikipedia dice 8-9-1987 (martes); se corrige al domingo 6-9-1987, día de las elecciones nacionales.", fecha="1987-09-06")
row("Mendoza", 1991, "José Octavio Bordón", "PJ", "Rodolfo Gabrielli", 0, 1)
row("Mendoza", 1995, "Rodolfo Gabrielli", "PJ", "Lafalla", 0, 1)
row("Mendoza", 1999, "Arturo Lafalla", "PJ", "Francisco García", 0, 1)
row("Mendoza", 2003, "Roberto Iglesias", "UCR", "Cobos", 0, 0)
row("Mendoza", 2007, "Julio Cobos", "UCR-Concertación Plural", "Biffi", 0, 1,
    "Cobos (radical K) era candidato a vicepresidente de CFK; su candidato Biffi perdió contra Jaque (PJ-FPV), también alineado con Nación.")
row("Mendoza", 2011, "Celso Jaque", "PJ-FPV", "Francisco Pérez", 0, 1)
row("Mendoza", 2015, "Francisco Pérez", "PJ-FPV", "Bermejo", 0, 1)
row("Mendoza", 2019, "Alfredo Cornejo", "UCR-Cambia Mendoza", "Suárez", 0, 1)
row("Mendoza", 2023, "Rodolfo Suárez", "UCR-Cambia Mendoza", "Cornejo", 0, 0)
# Misiones
row("Misiones", 1987, "Ricardo Barrios Arrechea", "UCR", "Losada", 0, 1)
row("Misiones", 1991, "Julio César Humada", "PJ", "Puerta", 0, 1, "Ley de lemas: lema PJ 52,22; lema UCR 44,03.", lem=1)
row("Misiones", 1995, "Ramón Puerta", "PJ", "Puerta", 1, 1, "Ley de lemas: lema PJ 49,07 (Puerta 46,27); lema UCR 46,30.", pct_ofi=49.07, pct_g=49.07, pct_2=46.30, lem=1)
row("Misiones", 1999, "Ramón Puerta", "PJ", "Rovira", 0, 1)
row("Misiones", 2003, "Carlos Rovira", "Frente Renovador (ex PJ)", "Rovira", 1, 1,
    "Rovira rompió con el PJ de Puerta y fundó el Frente Renovador con apoyo de Kirchner; el PJ llevó a Puerta (33,10).")
row("Misiones", 2007, "Carlos Rovira", "Frente Renovador de la Concordia", "Closs", 0, 1, "Alineamiento dudoso: FRC aliado de Kirchner, pero el FPV llevó candidato propio (Tschirsch 28,61).")
row("Misiones", 2011, "Maurice Closs", "Frente Renovador de la Concordia", "Closs", 1, 1, "FRC aliado al FPV.")
row("Misiones", 2015, "Maurice Closs", "Frente Renovador de la Concordia", "Passalacqua", 0, 1, "FRC aliado al FPV.")
row("Misiones", 2019, "Hugo Passalacqua", "Frente Renovador de la Concordia", "Herrera Ahuad", 0, 0)
row("Misiones", 2023, "Oscar Herrera Ahuad", "Frente Renovador de la Concordia", "Passalacqua", 0, 0, "Alineamiento dudoso: FRC partido provincial, aliado legislativo del FdT pero fuera de la coalición (codificado 0).")
# Neuquén
row("Neuquén", 1987, "Felipe Sapag", "MPN", "Salvatori", 0, 0)
row("Neuquén", 1991, "Pedro Salvatori", "MPN", "Sobisch", 0, 0)
row("Neuquén", 1995, "Jorge Sobisch", "MPN", "Felipe Sapag", 0, 0, "Sobisch perdió la interna del MPN con Sapag.")
row("Neuquén", 1999, "Felipe Sapag", "MPN", "Sobisch", 0, 0)
row("Neuquén", 2003, "Jorge Sobisch", "MPN", "Sobisch", 1, 0)
row("Neuquén", 2007, "Jorge Sobisch", "MPN", "Jorge Sapag", 0, 0)
row("Neuquén", 2011, "Jorge Sapag", "MPN", "Jorge Sapag", 1, 0)
row("Neuquén", 2015, "Jorge Sapag", "MPN", "Gutiérrez", 0, 0)
row("Neuquén", 2019, "Omar Gutiérrez", "MPN", "Gutiérrez", 1, 0)
row("Neuquén", 2023, "Omar Gutiérrez", "MPN", "Koopmann", 0, 0, "Figueroa (ganador) era un desprendimiento del MPN.")
# Río Negro
row("Río Negro", 1987, "Osvaldo Álvarez Guerrero", "UCR", "Massaccesi", 0, 1)
row("Río Negro", 1991, "Horacio Massaccesi", "UCR", "Massaccesi", 1, 0)
row("Río Negro", 1995, "Horacio Massaccesi", "UCR", "Verani", 0, 0)
row("Río Negro", 1999, "Pablo Verani", "UCR-Alianza", "Verani", 1, 0)
row("Río Negro", 2003, "Pablo Verani", "UCR", "Saiz", 0, 0)
row("Río Negro", 2007, "Miguel Saiz", "UCR-Concertación (radical K)", "Saiz", 1, 1, "Alineamiento dudoso: Saiz era radical K, pero el FPV llevó candidato propio (Pichetto 40,83).")
row("Río Negro", 2011, "Miguel Saiz", "UCR-Concertación (radical K)", "Barbeito", 0, 1, "Alineamiento dudoso: UCR rionegrina aliada de CFK, pero perdió contra el FPV (Soria).")
row("Río Negro", 2015, "Alberto Weretilneck", "Juntos Somos Río Negro (ex FPV)", "Weretilneck", 1, 0,
    "Weretilneck (vice electo por el FPV) asumió en 2012 por muerte de Soria, rompió con el FPV y fundó JSRN.")
row("Río Negro", 2019, "Alberto Weretilneck", "Juntos Somos Río Negro", "Carreras", 0, 0)
row("Río Negro", 2023, "Arabela Carreras", "Juntos Somos Río Negro", "Weretilneck", 0, 0)
# Salta
row("Salta", 1987, "Roberto Romero", "PJ", "Cornejo", 0, 0)
row("Salta", 1991, "Hernán Cornejo", "PJ", "Roberto Romero", 0, 1, "Ley de lemas: lema PJ 35,80.", pct_ofi=35.80, pct_2=35.80, lem=1)
row("Salta", 1995, "Roberto Ulloa", "Partido Renovador de Salta", "Folloni", 0, 0, "Ley de lemas: lema PJ 47,41; PRS 42,45.", lem=1)
row("Salta", 1999, "Juan Carlos Romero", "PJ", "Juan Carlos Romero", 1, 1)
row("Salta", 2003, "Juan Carlos Romero", "PJ", "Juan Carlos Romero", 1, 1, "Romero PJ (compañero de fórmula de Menem en 2003), no kirchnerista; presidente PJ-FPV.")
row("Salta", 2007, "Juan Carlos Romero", "PJ", "Wayar", 0, 1,
    "Alineamiento dudoso: el candidato del romerismo (Wayar, PJ) perdió contra Urtubey (PJ-FPV + PRS); ambos peronistas.")
row("Salta", 2011, "Juan Manuel Urtubey", "PJ-FPV", "Urtubey", 1, 1)
row("Salta", 2015, "Juan Manuel Urtubey", "PJ-FPV", "Urtubey", 1, 1)
row("Salta", 2019, "Juan Manuel Urtubey", "PJ", "Leavy", 0, 0,
    "Muy dudoso: Urtubey (PJ, enfrentado al kirchnerismo) no tuvo sucesor claro; su candidato (Isa) perdió la PASO del Frente de Todos con Leavy. Se toma al candidato del PJ-FdT (Leavy). Sáenz (ganador) tenía apoyo parcial del urtubeycismo.")
row("Salta", 2023, "Gustavo Sáenz", "Identidad Salteña (PAIS)", "Sáenz", 1, 0, "Alineamiento dudoso: Sáenz cercano al massismo pero con frente propio (codificado 0).")
# San Juan
row("San Juan", 1987, "Jorge Ruiz Aguilar", "Partido Bloquista", "Gómez Centurión", 0, 0, "Ruiz Aguilar (vice) asumió en 1985 por renuncia de Leopoldo Bravo.")
row("San Juan", 1991, "Carlos Gómez Centurión", "Partido Bloquista", "Maratta", 0, 0)
row("San Juan", 1995, "Jorge Escobar", "PJ", "Escobar", 1, 1,
    "Ley de lemas: lema PJ-FREJUPO 47,96 (Escobar 43,74); lema Alianza Federal 28,68. Escobar fue destituido en 1992 y repuesto en dic-1994.",
    pct_ofi=47.96, pct_g=47.96, pct_2=28.68, lem=1)
row("San Juan", 1999, "Jorge Escobar", "PJ", "Escobar", 1, 1)
row("San Juan", 2003, "Wbaldino Acosta", "Partido Bloquista (ex Alianza)", "Acosta", 1, 0, "Acosta (vice, bloquista) asumió en 2002 por destitución de Avelín (Cruzada Renovadora-Alianza).")
row("San Juan", 2007, "José Luis Gioja", "PJ-FPV", "Gioja", 1, 1)
row("San Juan", 2011, "José Luis Gioja", "PJ-FPV", "Gioja", 1, 1)
row("San Juan", 2015, "José Luis Gioja", "PJ-FPV", "Uñac", 0, 1)
row("San Juan", 2019, "Sergio Uñac", "PJ", "Uñac", 1, 0)
row("San Juan", 2023, "Sergio Uñac", "PJ-Frente de Todos", "Rubén Uñac", 0, 1,
    "Ley de lemas (SIPAD): lema oficialista San Juan por Todos 43,94 (Gioja 27,21; Rubén Uñac 16,73); lema Unidos por San Juan 51,60 (Orrego 49,81). La Corte Suprema inhabilitó a Sergio Uñac; elección de gobernador pospuesta al 2-7-2023.",
    pct_ofi=43.94, pct_g=51.60, pct_2=43.94, lem=1, cand="Rubén Uñac (candidato del gobernador); José Luis Gioja (sublema más votado)")
# San Luis
row("San Luis", 1987, "Adolfo Rodríguez Saá", "PJ", "Adolfo", 1, 0)
row("San Luis", 1991, "Adolfo Rodríguez Saá", "PJ", "Adolfo", 1, 1)
row("San Luis", 1995, "Adolfo Rodríguez Saá", "PJ", "Adolfo", 1, 1)
row("San Luis", 1999, "Adolfo Rodríguez Saá", "PJ", "Adolfo", 1, 1)
row("San Luis", 2003, "María Alicia Lemme", "PJ", "Alberto", 0, 1, "Simultánea con la presidencial del 27-4-2003 (Adolfo Rodríguez Saá candidato). Presidente Duhalde (PJ), rival interno.")
row("San Luis", 2007, "Alberto Rodríguez Saá", "PJ (no kirchnerista)", "Alberto", 1, 0, "PJ puntano opositor al kirchnerismo (codificado 0).")
row("San Luis", 2011, "Alberto Rodríguez Saá", "PJ-Compromiso Federal", "Poggi", 0, 0)
row("San Luis", 2015, "Claudio Poggi", "PJ-Compromiso Federal", "Alberto", 0, 0)
row("San Luis", 2019, "Alberto Rodríguez Saá", "PJ", "Alberto", 1, 0, "Adolfo Rodríguez Saá compitió contra su hermano (22,03).")
row("San Luis", 2023, "Alberto Rodríguez Saá", "PJ-Frente de Todos", "Jorge Fernández", 0, 1)
# Santa Cruz (ley de lemas)
row("Santa Cruz", 1987, "Arturo Puricelli", "PJ", "del Val", 0, 0)
row("Santa Cruz", 1991, "Héctor Marcelino García", "PJ", "Kirchner", 0, 1,
    "Ley de lemas: lema PJ 60,76 (Kirchner 32,92; Puricelli 27,84); lema UCR 36,18. García asumió en 1990 por destitución de Del Val.",
    pct_ofi=60.76, pct_g=60.76, pct_2=36.18, lem=1)
row("Santa Cruz", 1995, "Néstor Kirchner", "PJ", "Kirchner", 1, 1, "Ley de lemas: lema opositor Encuentro Santacruceño 32,29.", pct_2=32.29, lem=1)
row("Santa Cruz", 1999, "Néstor Kirchner", "PJ", "Kirchner", 1, 1, "Ley de lemas: lema opositor Convergencia 44,30.", pct_2=44.30, lem=1)
row("Santa Cruz", 2003, "Héctor Icazuriaga", "PJ-FPV", "Acevedo", 0, 1, "Icazuriaga (vice) asumió en mayo-2003 al asumir Kirchner la presidencia.", lem=1)
row("Santa Cruz", 2007, "Daniel Peralta", "PJ-FPV", "Peralta", 1, 1,
    "Peralta fue designado gobernador en mayo-2007 tras la renuncia de Carlos Sancho (la ficha de Wikipedia lista a Sancho como predecesor).", lem=1)
row("Santa Cruz", 2011, "Daniel Peralta", "PJ-FPV", "Daniel Peralta", 1, 1, lem=1)
row("Santa Cruz", 2015, "Daniel Peralta", "PJ-FPV", "Alicia Kirchner", 1, 1,
    "Ley de lemas: lema FPV 50,97 (Alicia Kirchner 34,42 electa; el gobernador Peralta, distanciado del kirchnerismo, 16,56); lema Unión para Vivir Mejor 46,46 (Costa 41,63 fue el candidato más votado).",
    pct_ofi=50.97, pct_g=50.97, pct_2=46.46, lem=1, win="Alicia Kirchner", cand="Alicia Kirchner (sublema ganador); Daniel Peralta (gobernador, otro sublema)")
row("Santa Cruz", 2019, "Alicia Kirchner", "FPV-Frente de Todos", "Alicia Kirchner", 1, 0,
    "Ley de lemas: lema Frente de Todos 58,59; lema Nueva Santa Cruz 32,03. Votada el día de las PASO nacionales (11-8-2019).", pct_ofi=58.59, pct_g=58.59, pct_2=32.03, lem=1)
row("Santa Cruz", 2023, "Alicia Kirchner", "Frente de Todos-Unión por la Patria", "Grasso", 0, 1,
    "Ley de lemas: lema oficialista UxP 43,71 (Grasso 22,22; Belloni 21,25); lema Por Santa Cruz 46,59 (Vidal 33,31). Votada el día de las PASO nacionales (13-8-2023).",
    pct_ofi=43.71, pct_g=46.59, pct_2=43.71, lem=1, cand="Pablo Grasso (sublema oficialista más votado)")
# Santa Fe
row("Santa Fe", 1987, "José María Vernet", "PJ", "Reviglio", 0, 0)
row("Santa Fe", 1991, "Víctor Reviglio", "PJ", "Reutemann", 0, 1,
    "Ley de lemas: lema PJ 46,83 (Reutemann 33,07 electo); lema UCR 40,54 (Usandizaga 40,73 según ficha, candidato individual más votado).",
    pct_ofi=46.83, pct_g=46.83, pct_2=40.54, lem=1, win="Reutemann")
row("Santa Fe", 1995, "Carlos Reutemann", "PJ", "Obeid", 0, 1,
    "Ley de lemas: lema PJ 50,74 (Obeid electo); lema Alianza Santafesina 47,34 (Usandizaga candidato individual más votado).",
    pct_ofi=50.74, pct_g=50.74, pct_2=47.34, lem=1, win="Obeid")
row("Santa Fe", 1999, "Jorge Obeid", "PJ", "Reutemann", 0, 1, "Ley de lemas: lema PJ 57,57; lema Alianza Santafesina 41,41.", pct_ofi=57.57, pct_g=57.57, pct_2=41.41, lem=1)
row("Santa Fe", 2003, "Carlos Reutemann", "PJ", "Obeid", 0, 1,
    "Ley de lemas: lema PJ 50,23 (Obeid electo); lema Encuentro Progresista 44,53 (Binner candidato individual más votado).",
    pct_ofi=50.23, pct_g=50.23, pct_2=44.53, lem=1, win="Obeid")
row("Santa Fe", 2007, "Jorge Obeid", "PJ-FPV", "Bielsa", 0, 1)
row("Santa Fe", 2011, "Hermes Binner", "PS-Frente Progresista", "Bonfatti", 0, 0)
row("Santa Fe", 2015, "Antonio Bonfatti", "PS-Frente Progresista", "Lifschitz", 0, 0)
row("Santa Fe", 2019, "Miguel Lifschitz", "PS-Frente Progresista", "Bonfatti", 0, 0)
row("Santa Fe", 2023, "Omar Perotti", "PJ-Frente de Todos", "Lewandowski", 0, 1)
# Santiago del Estero
row("Santiago del Estero", 1987, "Carlos Juárez", "PJ", "Iturre", 0, 0)
row("Santiago del Estero", 1991, "César Iturre", "PJ (Corriente Renovadora)", "Mujica", 0, 1,
    "Ley de lemas: lema justicialista 55,13 (Mujica, candidato de Iturre, 27,83 electo; Juárez 25,33); UCR (Zavalía) 43,96 fue el candidato más votado. Iturre había roto con Juárez.",
    pct_ofi=55.13, pct_g=55.13, pct_2=43.96, lem=1, win="Mujica")
row("Santiago del Estero", 1995, "Juan Schiaretti (interventor)", I, None, 0, 1,
    "Intervención federal desde el Santiagueñazo (dic-1993). Ley de lemas: lema PJ 65,56 (Juárez 34,69 electo; Bertolino 26,33); UCR (Zavalía) 20,43.", pct_g=65.56, pct_2=20.43, lem=1)
row("Santiago del Estero", 1999, "Carlos Juárez", "PJ", "Juárez", 1, 1)
row("Santiago del Estero", 2002, "Carlos Díaz", "PJ", "Díaz", 1, 1, "Elección anticipada. Díaz gobernaba desde dic-2001 por sucesión (juarismo).")
row("Santiago del Estero", 2005, "Pablo Lanusse (interventor)", I, None, 0, 1,
    "Intervención federal (abr-2004) que desplazó al juarismo (PJ). El PJ (Figueroa, apoyado por Kirchner) sacó 39,81 y perdió contra Zamora (UCR-Frente Cívico).")
row("Santiago del Estero", 2008, "Gerardo Zamora", "Frente Cívico por Santiago (radical K)", "Zamora", 1, 1, "Zamora, radical K aliado al FPV.")
row("Santiago del Estero", 2013, "Gerardo Zamora", "Frente Cívico por Santiago", "Ledesma", 0, 1, "Frente Cívico aliado al FPV. La Corte Suprema impidió la re-reelección de Zamora; gobernador votado el 1-12-2013.")
row("Santiago del Estero", 2017, "Claudia Ledesma Abdala", "Frente Cívico por Santiago", "Zamora", 0, 0)
row("Santiago del Estero", 2021, "Gerardo Zamora", "Frente Cívico por Santiago", "Zamora", 1, 1, "Frente Cívico aliado al Frente de Todos.")
row("Santiago del Estero", 2025, "Gerardo Zamora", "Frente Cívico por Santiago", "Elías Suárez", 0, 0)
# Tierra del Fuego
row("Tierra del Fuego", 1991, "Matilde Menéndez (interventora)", I, None, 0, 1,
    "Primera elección tras la provincialización; territorio gobernado por delegada del gobierno nacional (PJ). El PJ (Martínez) sacó 43,56. Balotaje ganado por Estabillo (MPF).", bal=1)
row("Tierra del Fuego", 1995, "José Estabillo", "Movimiento Popular Fueguino", "Estabillo", 1, 0)
row("Tierra del Fuego", 1999, "José Estabillo", "Movimiento Popular Fueguino", "Martinelli", 0, 0,
    "Balotaje 4-7-1999: Manfredotti (PJ) ganó tras ir segundo en 1a vuelta (Colazo 39,98).", bal=1, win="Manfredotti")
row("Tierra del Fuego", 2003, "Carlos Manfredotti", "PJ", "Manfredotti", 1, 1,
    "Balotaje 29-6-2003: Colazo (UCR) ganó tras ir segundo en 1a vuelta; el gobernador Manfredotti fue el más votado en 1a vuelta (30,99).", bal=1, win="Colazo")
row("Tierra del Fuego", 2007, "Hugo Cóccaro", "PJ-FPV", "Cóccaro", 1, 1,
    "Cóccaro (vice, PJ) asumió en 2005 por destitución de Colazo (UCR-Frente de Unidad Provincial). Fue el más votado en 1a vuelta (37,11) pero perdió el balotaje con Ríos (ARI).", bal=1, win="Fabiana Ríos")
row("Tierra del Fuego", 2011, "Fabiana Ríos", "Partido Social Patagónico (ex ARI)", "Fabiana Ríos", 1, 0,
    "Balotaje 3-7-2011: Ríos ganó tras ir segunda en 1a vuelta (Bertone FPV 46,73).", bal=1, win="Fabiana Ríos")
row("Tierra del Fuego", 2015, "Fabiana Ríos", "Partido Social Patagónico", "Crocianelli", 0, 0, "Balotaje ganado por Bertone (FPV).", bal=1)
row("Tierra del Fuego", 2019, "Rosana Bertone", "PJ", "Bertone", 1, 0)
row("Tierra del Fuego", 2023, "Gustavo Melella", "FORJA (aliado Frente de Todos)", "Melella", 1, 1, "FORJA integraba el Frente de Todos nacional.")
# Tucumán
row("Tucumán", 1987, "Fernando Riera", "PJ", "Domato", 0, 0,
    "Elección indirecta: el Colegio Electoral eligió a Domato (PJ, 24,81; 2o en votos) sobre Chebaia (UCR, 33,57).", col=1, win="Domato")
row("Tucumán", 1991, "Julio César Aráoz (interventor)", I, None, 0, 1, "Intervención federal (ene-1991) que desplazó a Domato (PJ). Ganó Ortega (PJ, candidato del gobierno nacional) 50,55.")
row("Tucumán", 1995, "Ramón Ortega", "PJ", "Olijela", 0, 1)
row("Tucumán", 1999, "Antonio Domingo Bussi", "Fuerza Republicana", "Ricardo Bussi", 0, 0)
row("Tucumán", 2003, "Julio Miranda", "PJ", "Alperovich", 0, 1)
row("Tucumán", 2007, "José Alperovich", "PJ-FPV", "Alperovich", 1, 1)
row("Tucumán", 2011, "José Alperovich", "PJ-FPV", "Alperovich", 1, 1)
row("Tucumán", 2015, "José Alperovich", "PJ-FPV", "Manzur", 0, 1)
row("Tucumán", 2019, "Juan Manzur", "PJ", "Manzur", 1, 0, "El exgobernador Alperovich compitió por fuera (11,62).")
row("Tucumán", 2023, "Juan Manzur", "PJ-Frente de Todos", "Jaldo", 0, 1)

NOTA83 = {"Corrientes": "Elección indirecta (Colegio Electoral). pct_ganador = Pacto Autonomista-Liberal (PA 29,18 + PL 17,43, listas separadas).",
          "San Juan": "El gobernador de facto saliente era del Partido Bloquista, que ganó la elección.",
          "Mendoza": "El gobernador de facto saliente era del Partido Demócrata (13,03 en la elección).",
          "Tucumán": "Elección indirecta (Colegio Electoral) con mayoría propia del PJ."}

COLS = ["provincia", "anio", "fecha", "gobernador_saliente", "partido_saliente", "candidato_oficialista", "gobernador_se_presenta",
        "pct_oficialismo_prov", "ganador", "partido_ganador", "pct_ganador", "pct_segundo", "oficialismo_prov_gano", "alineado_nacion",
        "simultanea_con_nacional", "balotaje", "ley_lemas", "colegio_electoral", "ganador_no_fue_primero", "nota", "fuente_url"]

def party(c): return (c["p"] + ("-" + c["co"] if c["co"] and c["co"].lower() not in ("apoyado por",) else "")).strip("-")
def url(t): return "https://es.wikipedia.org/wiki/" + t.replace(" ", "_")
def f2(x): return "" if x in ("", None) else ("%.2f" % x)

def build():
    out = []
    # 1983
    for p in PROVS:
        if p in ("CABA", "Tierra del Fuego"): continue
        e = EX[title(p, 1983)]; c = e["cands"]; w = c[0]
        pg, p2 = w["pct"], max(x["pct"] for x in c[1:] if x["n"] or x["p"] != "Otros candidatos")
        if p == "Corrientes": pg = round(29.18 + 17.43, 2); p2 = 22.94
        out.append(dict(provincia=p, anio=1983, fecha=pick_date(e["fecha_raw"]), gobernador_saliente=clean_name(e["pred"]) + " (de facto)",
                        partido_saliente="DICTADURA", candidato_oficialista="", gobernador_se_presenta=0, pct_oficialismo_prov="",
                        ganador=clean_name(w["n"]), partido_ganador=party(w), pct_ganador=f2(pg), pct_segundo=f2(p2), oficialismo_prov_gano="",
                        alineado_nacion="", simultanea_con_nacional=1, balotaje=0, ley_lemas=0, colegio_electoral=int(p in ("Corrientes", "Tucumán")),
                        ganador_no_fue_primero=0, nota=NOTA83.get(p, ""), fuente_url=url(e["title"])))
    for p, y, sal, psal, key, sp, al, nota, o in R:
        e = EX[title(p, y)]; c = [x for x in e["cands"] if x["pct"] is not None]
        named = [x for x in c if x["n"] or "Otros" not in x["p"]]
        ofi = find(c, key) if key else None
        w = find(c, o["win"]) if o.get("win") else c[0]
        fecha = o.get("fecha") or pick_date(e["fecha_raw"])
        pct_ofi = o.get("pct_ofi", ofi["pct"] if ofi else "")
        pct_g = o.get("pct_g", w["pct"])
        rest = [x["pct"] for x in named if x is not w]
        pct_2 = o.get("pct_2", max(rest))
        if "gano" in o: gano = o["gano"]
        elif ofi is None: gano = ""
        elif o.get("lem") and "pct_ofi" in o: gano = int(abs(pct_ofi - pct_g) < 1e-9)   # gano el lema oficialista
        else: gano = int(ofi is w)
        ganador = o.get("winner", clean_name(w["n"])); pgan = o.get("pg", party(w))
        if "winner" in o: pct_g = w["pct"]
        out.append(dict(provincia=p, anio=y, fecha=fecha, gobernador_saliente=sal, partido_saliente=psal,
                        candidato_oficialista=o.get("cand", clean_name(ofi["n"]) if ofi else ""), gobernador_se_presenta=sp,
                        pct_oficialismo_prov=f2(pct_ofi), ganador=ganador, partido_ganador=pgan, pct_ganador=f2(pct_g), pct_segundo=f2(pct_2),
                        oficialismo_prov_gano=gano, alineado_nacion=al, simultanea_con_nacional=simult(p, fecha), balotaje=o.get("bal", 0),
                        ley_lemas=o.get("lem", 0), colegio_electoral=o.get("col", 0), ganador_no_fue_primero=int(pct_2 > pct_g),
                        nota=nota, fuente_url=url(e["title"])))
    out.sort(key=lambda r: (PROVS.index(r["provincia"]), r["anio"]))
    return out

def validate(rows):
    probs = []
    seen = set()
    for r in rows:
        k = (r["provincia"], r["anio"]); assert k not in seen, k; seen.add(k)
        for col in ("pct_oficialismo_prov", "pct_ganador", "pct_segundo"):
            if r[col] != "" and not (0 <= float(r[col]) <= 100): probs.append((k, col, "fuera de rango"))
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", r["fecha"]) or int(r["fecha"][:4]) != r["anio"]: probs.append((k, "fecha", r["fecha"]))
        if r["pct_ganador"] and r["pct_segundo"] and float(r["pct_ganador"]) < float(r["pct_segundo"]) and not r["ganador_no_fue_primero"]:
            probs.append((k, "pct_ganador<pct_segundo"))
        if r["ganador_no_fue_primero"] and not (r["balotaje"] or r["ley_lemas"] or r["colegio_electoral"]): probs.append((k, "reversion sin balotaje/lemas/colegio"))
        if r["oficialismo_prov_gano"] == 1 and r["pct_oficialismo_prov"] != r["pct_ganador"]: probs.append((k, "gano pero pct_ofi != pct_ganador"))
        if r["oficialismo_prov_gano"] == 0 and r["pct_oficialismo_prov"] == r["pct_ganador"] and not r["balotaje"]: probs.append((k, "perdio pero pct iguales"))
        if r["gobernador_se_presenta"] == 1 and r["partido_saliente"] in ("INTERVENCION", "DICTADURA"): probs.append((k, "se_presenta en intervencion"))
    # periodicidad
    by = {}
    for r in rows: by.setdefault(r["provincia"], []).append(r["anio"])
    gaps = {p: [(a, b) for a, b in zip(ys, ys[1:]) if b - a != 4] for p, ys in by.items()}
    return probs, {p: g for p, g in gaps.items() if g}, {p: len(v) for p, v in by.items()}

if __name__ == "__main__":
    rows = build()
    probs, gaps, n = validate(rows)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=COLS); wr.writeheader(); wr.writerows(rows)
    print("filas:", len(rows)); print("por provincia:", n)
    print("problemas de validacion:", probs)
    print("intervalos != 4 anios:", gaps)
    print("pct_oficialismo vacio (no 1983):", [(r["provincia"], r["anio"]) for r in rows if r["pct_oficialismo_prov"] == "" and r["anio"] > 1983])
