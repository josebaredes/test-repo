# Fuentes de los datos subnacionales (provincia / departamento)

Generado por los scripts `src/02_prov_*.py` (orden de ejecución: 01 → 02 → 03 → 04 → 05).
Crudos en `data/raw/prov/`. Fecha de descarga: 2026-12-27. Nada está imputado ni interpolado salvo
donde se indica explícitamente (columna `pbg_var_media_benchmark`).

| Script | Qué hace |
|---|---|
| `02_prov_01_descarga_series.py` | CSV de distribuciones del catálogo SSPM (infra.datos.gob.ar) |
| `02_prov_02_descarga_indec.py` | Cuadros INDEC (censos 2010 y 2022, NBI, PBG 2004), anexo CEPAL (espejo GitHub), Argendata |
| `02_prov_03_panel_provincia.py` | `panel_provincia_anual.csv`, `eph_*_semestral.csv`, `pobreza_aglomerado_semestral.csv`, `ipc_provincial_anual.csv`, `pbg_sectores_provincia_anual.csv` |
| `02_prov_04_depto_censo.py` | `depto_censo.csv`, `censo2022_provincia_conteos.csv` |
| `02_prov_05_estructura_provincia.py` | `provincia_estructura.csv` |

## 1. panel_provincia_anual.csv (24 provincias × 1983-2026)

### a) Producto provincial
| Columna | Fuente | Cobertura | Caveats |
|---|---|---|---|
| `pbg_real_mill_2004`, `pbg_var_real`, `pbg_part_nacional_pct`, `pbg_var_real_sin_mineria_hidrocarb` | CEPAL–Ministerio de Economía, *Desagregación provincial del valor agregado bruto de la Argentina, base 2004* (LC/TS.2022/196), anexo `Jurisdiccion_52sectores.xlsx`, actualización 2004-2024. Original: https://www.cepal.org/es/publicaciones/47900 . **Bajado de un espejo público**: https://raw.githubusercontent.com/jumar-projects/pipeline-etl-flor-econ-ar/main/Dataset/Jurisdiccion_52sectores.xlsx (cepal.org y repositorio.cepal.org devuelven 403/Cloudflare desde este entorno). | Niveles 2004-2024; variaciones 2005-2024; 24 provincias | VAB a precios básicos, millones de $ de 2004. 2023 y 2024 son preliminares (`pbg_dato_preliminar`=1). Coincide (dif. < 1e-7) con otra copia pública del mismo anexo (repo `LFarinati/divergencia_pbg_provincial`, 2004-2022); no se pudo cotejar contra el original de CEPAL. CEPAL publicó una actualización a 2025 que no se pudo bajar. No es una estadística oficial de INDEC: es una desagregación del VAB nacional (que sí incorpora la revisión 2016 de cuentas nacionales, por lo que 2007-2015 **no** arrastra la manipulación del PIB base 1993). |
| `pbg_var_media_benchmark`, `pbg_benchmark_tramo` | Argendata (Fundar), `CRECIM/provincia_part_vab.csv` (https://github.com/argendatafundar/data), VAB provincial en años benchmark 1975, 1986, 1993, 2004 | 1983-2004 | **No es un dato anual**: es la tasa media anual acumulativa entre benchmarks (1975-86, 1986-93, 1993-2004), repetida en cada año del tramo. Sirve sólo como control de tendencia de largo plazo. |

**Faltante:** serie anual de PBG por provincia 1980-2003 (CFI / Ministerio del Interior / DINREP / CEPAL "Panorama económico provincial"). No está en datos.gob.ar ni en INDEC (INDEC sólo publica el año 2004, `PIB_provincial_06_17.xls`). Hosts donde está y que no eran accesibles: repositorio.cepal.org, www.economia.gob.ar (DNAP/DINREP), www.mininterior.gob.ar, direcciones provinciales de estadística. Sustitutos incluidos para 1983-2003: tasas de empleo/desocupación EPH y exportaciones provinciales (1993+).

### b) Mercado de trabajo EPH
| Columna | Fuente | Cobertura | Caveats |
|---|---|---|---|
| `desocup_princ`, `empleo_princ` (aglomerado principal de la provincia) ; `desocup_media`, `empleo_media` (promedio simple de todos los aglomerados EPH de la provincia) ; `eph_n_aglomerados`, `eph_n_semestres`, `eph_fuente` | INDEC EPH vía SSPM: distribuciones 343.1 / 342.1 (EPH puntual 1974-2003, ondas mayo y octubre) y 45.2 / 44.2 (EPH continua trimestral 2003+). https://infra.datos.gob.ar/catalog/sspm/dataset/343/distribution/343.1/download/tasa-de-desocupacion-por-aglomerado-1974-2003.csv (ídem 342, 45, 44) | 1983-2026; 24 provincias con huecos: Río Negro sólo 2002 y 2006+ (Viedma-C. de Patagones), Tierra del Fuego 1988+, CABA 1984+ | Tasas en % (desocupación sobre PEA; empleo sobre población total). Anual = promedio de los semestres disponibles (puntual: mayo/octubre; continua: promedio de trimestres). Hasta 2002 `eph_fuente`=puntual; 2003+ continua (**quiebre metodológico 2003**: la continua mide más actividad y desocupación). Son aglomerados urbanos, no la provincia completa: Buenos Aires = Partidos del GBA (principal) + La Plata, Bahía Blanca, Mar del Plata, San Nicolás-V. Constitución; ver `provincia_estructura.csv:aglomerado_eph_principal`. Ceros del archivo fuente tratados como faltantes. La API `apis.datos.gob.ar/series` devuelve vacías varias de estas series: usar los CSV de distribución. |
| `eph_flag_cuestionada` | — | 2007-2015 | =1: EPH del período de intervención del INDEC (resultados cuestionados; INDEC recomienda usarlos con reservas). |
| `eph_flag_incompleto` | — | 2015, 2016 y años con un solo semestre | No hay datos 4T2015 ni 1T2016 (emergencia estadística); el 3T2015 sí figura en la fuente. |

Archivos de detalle: `eph_provincia_semestral.csv` (provincia × año × semestre, para alinear con la fecha de cada elección; incluye pobreza) y `eph_aglomerado_semestral.csv`.

### c) Empleo asalariado registrado privado
| Columna | Fuente | Cobertura | Caveats |
|---|---|---|---|
| `asal_priv_sipa_miles`, `asal_priv_sipa_var` | Secretaría de Trabajo (OEDE) sobre SIPA, SSPM 154.1 (serie con estacionalidad, mensual) | Nivel 2009-2026, variación 2010-2026 | Promedio anual de miles de asalariados; provincia según domicilio de explotación declarado. 2026 es parcial (ene-sep; `asal_priv_sipa_anio_parcial_hasta_mes`), su variación compara contra los mismos meses de 2025. |
| `puestos_priv_indec_miles`, `puestos_priv_indec_var` | INDEC, puestos de trabajo declarados al SIPA, sector privado por provincia, SSPM 70.1 | 2006-2014 (var. 2007-2014) | Puestos (no personas). |
| `empleo_reg_priv_var`, `empleo_reg_priv_fuente` | Empalme de variaciones: SIPA 154.1 (2010+) e INDEC 70.1 (2007-2009) | 2007-2026 | Conceptos levemente distintos (personas vs. puestos). |

**Faltante:** 1996-2005 (serie OEDE por provincia desde 1996, www.trabajo.gob.ar / argentina.gob.ar: host no permitido).

### d) Salarios y precios provinciales
| Columna | Fuente | Cobertura | Caveats |
|---|---|---|---|
| `remun_total_priv_indec_pesos`, `remun_neta_priv_indec_pesos`, `remun_total_priv_indec_var_nominal` | INDEC, remuneración promedio de los puestos registrados del sector privado por provincia, SSPM 71.1 y 72.1 | 2006-2014 | Pesos corrientes por puesto y mes (promedio anual). Nominal: deflactar con IPC no oficial en 2007-2014. |
| `ipc_prov_var_dic`, `ipc_prov_var_prom` (también `ipc_provincial_anual.csv`) | Institutos provinciales de estadística vía SSPM: Mendoza 195.1 (1968+), Tucumán 199.1 (1968+), Neuquén 196.1 (nov-2001+), San Luis 197.1 (oct-2005+), CABA 193.1+193.2 empalmadas (jul-2012+), Córdoba 194.1 (jul-2013 a ago-2025), Santa Fe 198.1 (dic-2013+) | 7 jurisdicciones; 161 provincia-años entre 1983 y 2025 | Variación % dic/dic y de promedios anuales del nivel general. San Luis y CABA son las series usadas habitualmente como alternativa al IPC-GBA intervenido 2007-2015. Mendoza, Tucumán y Neuquén: en 2007-2015 varias direcciones provinciales siguieron la metodología INDEC o discontinuaron; usar con cuidado (no verificado serie por serie). |

**Faltante:** remuneración registrada por provincia antes de 2006 y después de 2014 (OEDE / CEP XXI, hosts www.trabajo.gob.ar y cdn.produccion.gob.ar no permitidos).

### e) Pobreza
| Columna | Fuente | Cobertura | Caveats |
|---|---|---|---|
| `pobreza_princ`, `pobreza_media`, `pobreza_n_semestres`, `pobreza_metodologia` | INDEC EPH, % de personas bajo la línea de pobreza por aglomerado, SSPM 64.1 (puntual may-2001 a may-2003) y 64.2 (continua semestral) | 2001-2006 y 2016-2026 (1S2026); 23-24 provincias | **No hay dato 2007-2015**: la fuente no incluye las cifras del período intervenido (2007-2013) ni existen para 2014-2015; por eso no hay valores "manipulados" en la columna (igual se deja `flag_indec_intervenido`). **Tres metodologías no comparables** (`pobreza_metodologia`): puntual con canasta 1988 (2001-2002), continua con canasta 1988 (2003-2006), continua con canasta 2016 (2016+; da niveles ~8-10 pp más altos). El "1S2016" es sólo el 2T2016. 2003 usa la continua (la onda mayo-2003 de la puntual se descarta). Detalle en `pobreza_aglomerado_semestral.csv`. |

### Otras
| Columna | Fuente | Cobertura | Caveats |
|---|---|---|---|
| `expo_mill_usd`, `expo_var_usd` | INDEC, exportaciones por provincia y grandes rubros (origen provincial), SSPM 350.1 | 1993-2024 | Millones de USD corrientes. |
| `flag_indec_intervenido` | — | 2007-2015 = 1 | Marca general del período de estadísticas cuestionadas. |

## 2. provincia_estructura.csv (24 provincias, corte transversal)
| Columnas | Fuente | Caveats |
|---|---|---|
| `nbi_hog_pct_1980/1991/2001/2010/2022` | INDEC, https://www.indec.gob.ar/ftp/cuadros/sociedad/serie_nbi_2022.xlsx (cuadro 1) | % de hogares con NBI, censos. |
| `pob_2001`, `pob_2010` | INDEC Censo 2010, cuadro P1 total país (`/ftp/censos/2010/CuadrosDefinitivos/P1-P_Total_pais.xls`) | |
| `pob_2022`, `superficie_km2`, `densidad_2022_hab_km2` | INDEC Censo 2022, cuadros `c2022_<prov>_est_c2_*.xlsx` (suma de departamentos) | Tierra del Fuego incluye Antártida e Islas del Atlántico Sur en la superficie (densidad no comparable). |
| `pbg_pc_*`, `vab_pct_*_prom2004_2022` | CEPAL-MECON (ver 1.a) / población censal | Per cápita en $ de 2004; 2004 usa población 2001. Participaciones a precios **constantes** de 2004 (subestiman o sobreestiman el peso de hidrocarburos/minería según precios relativos). `sector_publico` = adm. pública y defensa + enseñanza pública + salud pública. |
| `vab2004corr_pct_*`, `pbg_pc_2004_pesos_corrientes_pob2001` | INDEC, PIB por provincia año 2004, https://www.indec.gob.ar/ftp/cuadros/economia/PIB_provincial_06_17.xls (hoja VAB) | Precios corrientes de 2004 (único año oficial de INDEC). Minas e hidrocarburos van juntos (sección C). |
| `asal_priv_reg_c1000hab_2010/2022` | SIPA (154.1) / población censal | Proxy inverso de dependencia del empleo público. |
| `c2022_pct_ocup_adm_publica`, `c2022_pct_ocup_adm_ens_salud`, `c2022_ocup_adm_publica_c1000hab`, `c2022_pct_ocup_agro/minas/industria`, `c2022_tasa_desocup`, `c2022_pct_pob_sin_cobertura_salud`, `c2022_pct_25mas_*`, `c2022_pct_hog_internet` | INDEC Censo 2022, cuadros por provincia (actividad económica c1 y c6, salud c1, educación c3, hogares c7), suma de departamentos | Rama "administración pública" del censo ≠ empleo público total (enseñanza y salud incluyen sector privado). Denominador de ramas = total de ocupados (incluye rama ignorada). |
| `c2010_pct_hog_computadora`, `c2010_pct_analfabetos_10mas` | Censo 2010 (agregado de `depto_censo.csv`) | |
| `recursos_propios_pct_2022`, `recursos_origen_nacional_pct_2022_aprox` | Argendata (Fundar) `TRIBUT/recursos_propios_y_pbg_per_capita.csv`, elaborado sobre DNAP-Ministerio de Economía | Recursos propios como % de los recursos totales provinciales, 2022. El complemento (100 − propios) se usa como aproximación de la dependencia de transferencias nacionales (coparticipación + otras). Un solo año. |
| `iibb_pct_pbg_prom2004_2022` | Argendata `TRIBUT/recaudacion_de_ingresos_brutos_en_relacion_al_pbg.csv` | |
| `informalidad_legal_pct_prom2016_2019` | Argendata `INFDES/tasa_informalidad_provincia_definicion_productiva_legal.csv` (EPH) | Aglomerados urbanos. |
| `desocup_princ_prom2016_2019`, `pobreza_princ_prom2016_2019`, `expo_usd_pc_2010`, `aglomerado_eph_principal` | Del panel | |

**Faltantes en estructura:** (i) % de población urbana por provincia (no está en los cuadros INDEC accesibles; se entrega densidad y, por departamento, pavimento/servicios); (ii) empleo público provincial cada 1000 habitantes (DNAP, www.economia.gob.ar, host no permitido): se entregan proxies (ocupados en administración pública del Censo 2022, peso del sector público en el VAB, asalariados privados registrados cada 1000 hab.); (iii) serie histórica de coparticipación / recursos de origen nacional sobre ingresos (DNAP): sólo corte 2022.

## 3. depto_censo.csv (527 departamentos/partidos/comunas, división del Censo 2010)
Clave: `codprov` (2 dígitos) + `coddepto` (3 dígitos) = `link` INDEC 2010. Base: shapefile INDEC `pxdptodatosok.dbf`
(copiado a `data/raw/prov/indec/`): `pob_2010`, `hogares_2010`.

| Columnas | Fuente | Caveats |
|---|---|---|
| `pob_2001`, `pob_var_2001_2010_pct` | Censo 2010, cuadro P1-P por provincia, https://www.indec.gob.ar/ftp/censos/2010/CuadrosDefinitivos/P1-P_<Provincia>.xls | Cruce por **nombre** (los cuadros no traen código); 0 nombres sin cruzar salvo "Antártida e Islas" (TdF). |
| `c2010_pct_analfabetos_10mas` | Cuadro P7-P | |
| `c2010_pct_hog_computadora`, `c2010_pct_hog_sin_heladera`, `c2010_pct_hog_celular`, `c2010_pct_hog_tel_linea` | Cuadro H4-P (disponibilidad de bienes) | Principal proxy de nivel socioeconómico 2010. |
| `c2010_pct_hog_sin_descarga_agua` | Cuadro H3-P (sin descarga de agua o sin retrete) | Componente de NBI sanitario. |
| `c2010_pct_hog_rancho_casilla`, `c2010_pct_hog_en_departamento` | Cuadro V2-P (tipo de vivienda, fila Hogares) | Rancho+casilla ≈ componente NBI vivienda; % en departamento = proxy de urbanidad densa. |
| `c2010_pct_hog_pavimento`, `..._recoleccion_residuos`, `..._transporte_publico`, `..._alumbrado_publico` | Cuadro H22 (servicios en el segmento) | Proxies de urbanización (no hay % urbano por departamento en los cuadros). |
| `superficie_km2`, `densidad_2010_hab_km2`, `pob_2022`, `densidad_2022_hab_km2`, `link_2022`, `nombre_2022` | Censo 2022, `c2022_<prov>_est_c2_*.xlsx` | Superficie 2022 aplicada a población 2010. Los códigos 2022 difieren de los de 2010 en CABA (comunas) y Tierra del Fuego: usar `link` para 2010 y `link_2022` para 2022. |
| `c2022_pct_25mas_secundario_completo_omas`, `c2022_pct_25mas_superior_completo`, `c2022_pct_25mas_universitario_completo` | Censo 2022, educación cuadro 3 (una hoja por departamento) | Sobre población de 25+ en viviendas particulares. "Secundario completo o más" = secundario/polimodal completo + todo terciario/universitario/posgrado (completo o no). "Superior completo" = terciario o universitario completo + posgrado. |
| `c2022_pct_pob_sin_cobertura_salud` | Censo 2022, salud cuadro 1 | Sin obra social, prepaga ni plan estatal: buen proxy de informalidad/NSE. |
| `c2022_tasa_actividad_14mas`, `c2022_tasa_desocup` | Censo 2022, actividad económica cuadro 1 | |
| `c2022_pct_ocup_agro/minas/industria/admpub/ens_salud` | Censo 2022, actividad económica cuadro 6 | % sobre total de ocupados. |
| `c2022_pct_hog_internet`, `c2022_pct_hog_computadora` | Censo 2022, hogares cuadro 7 | En Buenos Aires la hoja de Tres Lomas viene titulada "Tres de Febrero" (errata de INDEC); se reasignó. |
| `c2022_pct_nbi` | Argendata (Fundar) `ESTPRO/densidad_nbi.csv`: % de hogares con NBI, Censo 2022, extracción manual de REDATAM | Fuente secundaria. La columna se llama `porcentaje_hogares_con_nbi` (la doc. de Argendata la describe también como % de población): tratar como % de hogares con reserva. |

Sin datos 2022: Antártida Argentina e Islas del Atlántico Sur (TdF). Departamentos creados después de 2010 no incluidos (no existen en la base 2010): Lezama (Buenos Aires, 06466, se separó de Chascomús) y Tolhuin (TdF, 94011, se separó de Río Grande); por eso los valores 2022 de Chascomús y Río Grande no cubren exactamente el territorio de 2010.

**Faltantes:** (i) % de hogares con NBI **2010** (y 2001) por departamento: INDEC sólo lo publica vía REDATAM; existe en capas del IGN (www.ign.gob.ar), Poblaciones/CONICET (ri.conicet.gov.ar/handle/11336/277943) y datos.minem.gob.ar, hosts no permitidos. Se entregan los componentes 2010 (sanitario, vivienda, bienes) y el NBI 2022. (ii) Educación por departamento del Censo 2010 (sólo analfabetismo; el nivel educativo 2010 por departamento también es REDATAM). (iii) Censo 2001 por departamento: sólo población. (iv) % urbano por departamento.

## Hosts consultados sin éxito
- datos.gob.ar (CKAN `package_search`): 502 durante toda la sesión; se usó infra.datos.gob.ar/catalog/<nodo>/data.json como catálogo.
- www.cepal.org / repositorio.cepal.org: 403 (desafío Cloudflare).
- es.wikipedia.org: la API no respondió JSON (no se usó ningún dato de Wikipedia).
