# Series alternativas / corregidas para el período de intervención del INDEC (2007-2015)

Generado el 2026-12-27 con `data/raw/alt/_build_alt.py` (reproducible: lee `_fuentes_crudas/` y reescribe todos los CSV).

## Cómo leer la columna `verificacion`

| valor | significado |
|---|---|
| `descarga_directa` | el número está tal cual en un archivo bajado de la fuente (copia en `_fuentes_crudas/`) |
| `calculado_de_descarga` | lo calculé yo a partir de un archivo bajado (p. ej. variación dic-dic de un índice) |
| `websearch_resumen_no_abierto` | el número lo devolvió WebSearch citando esa URL, pero **no pude abrir la página** (el host está fuera de la red permitida). Tratar como "a verificar" |
| vacío | dato **no obtenido**; la fila queda como recordatorio con la URL donde debería estar |

Hosts que hubo que dejar sin abrir (bloqueados en la sesión): redalyc.org, dialnet.unirioja.es, unsam.edu.ar, wadmin.uca.edu.ar, arklems.org, thebillionpricesproject.com, chequeado.com, cronista.com, lanacion.com.ar, infobae.com, docs.google.com (planillas CIFRA). Wikipedia devolvió 429 (rate limit) y no se usó.

## 1. Inflación

### `ipc_provincias_mensual.csv` (3.911 filas, formato largo)
Índices mensuales nivel general bajados completos de la API de series de datos.gob.ar (`apis.datos.gob.ar/series/api/series/?ids=<id>`; el id está en cada fila).

| serie | cobertura | ¿sirve 2007-2015? |
|---|---|---|
| `san_luis` | 2005-10 a 2026-06, sin huecos | sí |
| `neuquen` | 2001-11 a 2026-01, sin huecos | sí |
| `chaco_gran_resistencia` | 2010-06 a 2026-06 | sí (desde 2010) |
| `caba` / `caba_base2021` | 2012-07 a 2022-02 / 2022-02 a 2026-10 | sí (desde 2012-07) |
| `cordoba` | 2013-07 a 2025-08 | sí (desde 2013-07) |
| `santa_fe` | 2013-12 a 2026-07 | sí (desde 2014) |
| `mendoza` | 1968-01 a 2026-07 con huecos 2012-2016 | **no desde 2008**: dic-dic 2007 = 17,7 % pero 2008-2011 queda pegado al INDEC |
| `tucuman` | 1968-01 a 2026-07 | **no**: 2008-2013 replica exactamente el IPC-GBA intervenido |
| `indec_gba_historico` | 1943-01 a 2008-04 | usar hasta 2006-12 |
| `indec_gba_base2008` | 1993-01 a 2013-12 | oficial intervenido |
| `indec_ipcnu` | 2013-12 a 2015-10 | oficial intervenido |
| `indec_gba_abr2016` | 2016-04 a 2020-07 | INDEC normalizado |
| `indec_gba_dic2016`, `indec_nacional_dic2016` | 2016-12 a 2026-10 | INDEC normalizado |

No hay en la API: IPC Congreso, IPC-9 provincias de CIFRA, PriceStats, ni Santa Fe/Córdoba anteriores a 2013.

### `ipc_empalmado_mensual.csv` (1943-01 a 2026-10, base dic-2016 = 100) — propuesta propia
* hasta 2006-12: IPC-GBA INDEC (`indec_gba_historico`);
* 2007-01 a 2016-12: dos variantes
  * `ipc_empalme_san_luis`: variación mensual de San Luis (misma convención que Argendata/Fundar: su serie anual da 21,5 / 20,6 / 18,5 / 27,0 / 23,3 / 23,0 / 31,9 / 39,0 / 31,6 / 31,4, idéntica);
  * `ipc_empalme_promedio_provincias`: media geométrica simple de las variaciones mensuales de las series confiables disponibles ese mes (San Luis y Neuquén desde 2007; + Chaco 2010-07; + CABA 2012-08; + Córdoba 2013-08; + Santa Fe 2014-01). La columna `n_series_en_promedio` dice cuántas entran;
* desde 2017-01: IPC Nacional INDEC.

### `inflacion_alternativa.csv` (anual 2006-2017)
Dic-dic calculado para cada índice de arriba y para los dos empalmes, más valores citados:

| año | INDEC oficial | San Luis | Neuquén | CABA | promedio prov. | IPC Congreso | otros |
|---|---|---|---|---|---|---|---|
| 2006 | 9,8 | 8,0 | 10,3 | | 9,8 | | |
| 2007 | 8,5 | 21,5 | 29,2 | | 25,3 | | Bevacqua-Salvatore 25,7 |
| 2008 | 7,2 | 20,6 | 22,0 | | 21,3 | | Bevacqua-Salvatore 23,0; CIFRA IPC-9 27,1 (prom. anual) |
| 2009 | 7,7 | 18,5 | 16,4 | | 17,4 | | Bevacqua ~15; CIFRA 14,6 (prom. anual) |
| 2010 | 10,9 | 27,0 | 26,7 | | 27,1 | | CIFRA 23,1 (prom. anual) |
| 2011 | 9,5 | 23,3 | 28,7 | | 25,4 | 22,81 | CIFRA 23,4 (prom. anual) |
| 2012 | 10,8 | 23,0 | 26,7 | | 24,9 | 25,6 | CIFRA 23,5 (prom. anual) |
| 2013 | 10,9 | 31,9 | 28,3 | 26,6 | 28,2 | 28,38 | |
| 2014 | 24,0 (IPCNu) | 39,0 | 37,2 | 38,0 | 36,4 | 38,5 | |
| 2015 | s/d (IPCNu llega a oct: 11,9 % en 10 meses) | 31,6 | 24,7 | 26,9 | 27,8 | **no encontrado** | |
| 2016 | s/d (GBA abr-dic: 16,9 %) | 31,4 | 37,6 | 41,0 | 35,3 | no encontrado (proy. 40-41) | |
| 2017 | 24,8 nacional | 24,3 | 21,4 | 26,1 | 24,8 | 24,6 | |

**Recomendación 2007-2015:** `ipc_empalme_promedio_provincias` como serie principal y `ipc_empalme_san_luis` como chequeo de robustez. El promedio queda más cerca de las referencias independientes (Bevacqua 2007-08, IPC Congreso 2011-14) y no depende de una sola canasta provincial; San Luis es la convención más citada y tiene la ventaja de ser una única fuente continua. La diferencia acumulada dic-2006 a dic-2016 entre ambas es chica.

Dudas:
* 2007-2010 el promedio tiene solo 2 series (San Luis y Neuquén); Neuquén 2007 da 29,2 % (el índice cambia de base en ene-2007), puede estar inflando ese año.
* Los valores de IPC Congreso, Bevacqua y CIFRA vienen de resúmenes de WebSearch. Para 2014 una columna de El Cronista cita 33,5 % en vez de 38,5 %.
* CIFRA IPC-9: lo que hay son niveles promedio anual (213,6 / 271,4 / 311,0 / 382,9 / 472,6 / 583,8 para 2007-2012); las variaciones son de promedios anuales, **no dic-dic**.
* PriceStats/Cavallo: no conseguí los valores anuales. El CSV mensual 1943-2016 de Cavallo y Bertolotto está en thebillionpricesproject.com.

## 2. Pobreza

### `pobreza_larga.csv` (formato largo; columnas periodo, frecuencia, serie, valor, unidad, cobertura…)

| serie | cobertura | fuente |
|---|---|---|
| `indec_gba_eph_puntual` | may-1988 a may-2003 (31 ondas), % personas, GBA | datos.gob.ar serie 60.1 |
| `indec_total_aglomerados_eph_puntual` | may-2001 a may-2003 | datos.gob.ar serie 64.1 |
| `indec_total_aglomerados_eph_continua` (+`_indigencia`) | 2003S1 a 2006S2, metodología vieja | PDF INDEC `pob_tot_1sem13.pdf`, cuadro 1 |
| `indec_oficial_intervenido` (+`_indigencia`) | 2007S1 a 2013S1 (23,4 → 4,7 %) | mismo PDF. 2007S2 es en realidad 4T2007+1T2008 |
| `indec_metodologia_2016` (+`_indigencia`) | 2T2016 y 2016S2 a 2026S1 (32,3 %, provisorio) | XLS INDEC `cuadros_informe_pobreza_09_26.xls`, cuadro 1 |
| `cedlas_comparable_metodologia_2016` (+`_indigencia`) | may-1992 a 2025S2, sin 2015S2 ni 2016S1 | Argendata/Fundar `POBREZ/ISA_pobreza_monetaria_it3.csv` (fuente: CEDLAS, Indicadores Sociales de Argentina) |
| `gba_hogares_beccaria`, `gba_hogares_arakaki` | 1974-1989 con huecos, **% de hogares**, GBA | Argendata `POBREZ/ISA_pobreza_monetaria_it1.csv` |
| `uca_odsa_edsa` | solo 2011, 2021-2026 | prensa vía WebSearch; 2010 y 2012-2020 vacíos |
| `zack_schteingart_favata_2003_2018` | vacío | paper no accesible |

Aviso sobre datos.gob.ar: en la API la serie 64.2 (EPH continua) viene corrida un semestre respecto del CSV de la distribución y de INDEC; por eso 2003-2006 y 2016+ los tomé de los archivos de INDEC, no de la API.

### `pobreza_empalmada.csv` — serie única recomendada
Nivel: **metodología INDEC 2016, % de personas, aglomerados urbanos**.

| tramo | origen | método |
|---|---|---|
| 2016S2 a 2026S1 | `indec_metodologia_2016` | oficial |
| 2016S1 | `indec_2T2016` | solo 2.º trimestre 2016 (32,2) |
| 2015S2 | `interpolado` | promedio de 2015S1 y 2T2016 (no hubo EPH publicada) |
| 1992S1 a 2015S1 | `cedlas_comparable` | serie comparable CEDLAS; ondas mayo→S1, octubre→S2 hasta 2003S1 |
| 1988S1 a 1991S2 | `retropolado_gba_probit` | INDEC GBA oficial llevado al nivel comparable sumando un corrimiento constante en escala probit (d = 0,351, calibrado en las 4 ondas de 1992-93 donde hay ambas series). Supone que la diferencia entre líneas equivale a un desplazamiento fijo de la distribución de ingresos |
| 1980-83, 1985-87 (anual) | `retropolado_hogares_gba_80s` | hogares pobres GBA de Arakaki (Beccaria para 1983) llevados al mismo nivel con otro corrimiento probit (d = 0,424, calibrado en 1988-89). **Calidad baja**, sirve como orden de magnitud. 1984 sin dato |

Elegí la serie CEDLAS y no la oficial vieja porque es la única que cubre 2007-2015 con microdatos EPH y una línea no contaminada por el IPC intervenido, y además empalma sin salto con el INDEC actual (desde 2016S2 son idénticas). Resultado en años clave: 2003S2 57,7; 2006S2 38,0; 2007S2 36,7; 2011S2 26,0; 2013S2 26,1; 2015S1 29,8.

Dudas:
* El README de Argendata no describe el método de `ISA_pobreza_monetaria_it3`; lo atribuyo a la serie comparable de CEDLAS (línea Tornarolli 2018) por la fuente declarada y porque coincide con INDEC desde 2016S2. Convendría confirmarlo en la ficha de CEDLAS y verificar qué aglomerados cubre 1992-2003.
* La EPH 2007-2015 tiene problemas propios (muestra, no respuesta de ingresos) además del IPC; Zack-Schteingart-Favata los corrigen y CEDLAS solo en parte.
* UCA mide más alto que INDEC por diferencias de encuesta; el dato 2026 (43,4 %) tuvo cambios de relevamiento y no es comparable con los anteriores.

## 3. PIB — `pib_alternativo.csv`

| año | base 1993 (intervenida) | base 2004 revisada | ARKLEMS | otros |
|---|---|---|---|---|
| 2004 | 9,03 | 9,03 (empalme Banco Mundial) | | |
| 2005 | 9,18 | 8,85 | | |
| 2006 | 8,47 | 8,05 | | |
| 2007 | 8,65 | 9,01 | | |
| 2008 | 6,76 | 4,06 | 3,0 | |
| 2009 | 0,85 | -5,92 | -3,1 / -3,4 | base 2004 1.ª versión (2014): +0,1 |
| 2010 | 9,16 | 10,13 | | |
| 2011 | 8,87 | 6,00 | | |
| 2012 | 1,90 | -1,03 | 1,0 (dudoso) | OJF -0,3 |
| 2013 | 4,92 (EMAE base 1993) | 2,41 | | |
| 2014 | | -2,51 | | |
| 2015 | | 2,73 | | |

Acumulados citados: ARKLEMS 2007-2012 = 15,9 % contra 29,4-30 % oficial; desde 2004 hasta 2013, ARKLEMS 50 % contra 68 % base 1993; 2004-2014, 62,9 % en la versión intervenida de la base 2004 contra 45,1 % en la revisada; IGA-OJF promedio 2008-2012 = 2,4 % anual contra 5,5 % INDEC.

**Recomendación 2007-2015:** `indec_base2004_revisada`. Es oficial, anual y trimestral completa, la reconstruyó el INDEC normalizado y coincide en orden de magnitud con ARKLEMS en los años en que tengo dato. Usar base 1993 solo hasta 2006.

Faltantes: tabla anual completa de ARKLEMS (está en arklems.org/pbi), IGA-OJF anual 2007-2015, y la primera versión anual de la base 2004 (mar-2014).

## 4. Salario real — `salario_real.csv` (anual) y `ripte_real_mensual.csv`

| serie | cobertura | fuente |
|---|---|---|
| `argendata_salario_real_base1970` | 1935-2025, índice 1970 = 100 | Argendata `SALING/salario_real_base1970.csv` |
| `argendata_cedlas_salario_medio_real` | 1947-2022, pesos de 2014 | Argendata `SALING/ISA_salario_real_i3.csv` |
| `cedlas_eph_ingresomensual`, `cedlas_eph_ingresohorrario` | 1992-2025, índice 1992 = 100 | Argendata `SALING/ISA_salario_real_i1.csv` |
| `ripte_real_ipc_promedio_provincias`, `ripte_real_ipc_san_luis` | 1994 (6 meses) a 2026 (8 meses), índice 1995 = 100 | RIPTE (datos.gob.ar 158.1) deflactado con `ipc_empalmado_mensual.csv` |

Para 1983-2025 la única serie continua es `argendata_salario_real_base1970`. Duda: su README no dice qué fuentes primarias ni qué deflactor usa en 2007-2015; da 2015 = 114,4 y 2003 = 63,6, un perfil parecido al del RIPTE real con IPC corregido, lo que sugiere que no usa el IPC oficial, pero no lo pude confirmar.

## 5. Archivos crudos (`_fuentes_crudas/`)
* `api/*.json`: respuestas de la API de series de datos.gob.ar (con metadatos), bajadas el 2026-12-27.
* `indec/`: `pob_tot_1sem13.pdf`, `pob_tot_2sem12.pdf`, `pob_09_26.xls` (= `cuadros_informe_pobreza_09_26.xls`), CSV de la distribución 64.2.
* `argendata/`: copias de github.com/argendatafundar/data, commit `dc9f0f9eff2ff89f238ef325533cbfe2bea1ccd0` (2026-12-23).
