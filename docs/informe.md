# Qué explica el voto al oficialismo nacional (1985-2025)

Primer pase. Variable a explicar: % de votos positivos del oficialismo nacional en diputados nacionales, que existe en las 21 elecciones desde 1985. En años presidenciales el voto a presidente y a diputados del oficialismo casi coinciden, salvo 2003.

## Lo que dicen los datos

**1. El crecimiento es lo único sólido a nivel nacional.** Cada punto de crecimiento acumulado entre el año electoral y el anterior suma entre 0,5 y 0,6 puntos de voto. Solo, explica un tercio de la variación entre elecciones.

**2. De la inflación importa el cambio reciente, no el nivel.** El nivel de inflación no predice nada: oficialismos ganaron con 25% anual y perdieron con 0%. Lo que resta es que la inflación de los últimos tres meses venga por encima de la del último año. Con inflación mensual de 4% contra 40% interanual, resta cerca de 1 punto; en 1989 restó cerca de 7.

**3. Las presidenciales suman unos 7 puntos al oficialismo respecto de las legislativas**, a igual economía. Una lectura posible, que estos datos no prueban, es que el voto se concentra más cuando se elige presidente.

**4. Salario real, pobreza, desempleo y tipo de cambio real no agregan poder de predicción** una vez que está el crecimiento. La brecha cambiaria tiene signo negativo, pero débil: 50 puntos de brecha restan cerca de 1 punto y no se distingue de cero.

**5. El ICG de la Di Tella sirve, pero menos de lo que se repite.**
- Correlación con el voto en diputados: 0,63 en 12 elecciones (2003-2025). Con el voto presidencial: 0,90, pero son 6 elecciones.
- La regla "ICG x 20" erra en promedio 9 puntos, más que predecir siempre el promedio histórico. Exagera los extremos: daba 57% en 2017 (fue 42%) y 21% en 2023 (fue 38%).
- La relación ajustada es más chata: 27 + 6,6 x ICG. Cada punto de ICG vale 6 o 7 puntos de voto, no 20.
- ICG más crecimiento da un error típico de 4,8 puntos, parecido al modelo económico puro.

**5 bis. El Índice de Confianza del Consumidor (ICC, UTDT) predice parecido al ICG y no le agrega.**
- Correlación con el voto en diputados: 0,74 (13 elecciones, 2001-2025). Solo, erra 5,7 puntos, igual que el ICG solo.
- Con crecimiento erra 5,6 (13 elecciones); el ICG con crecimiento, 4,8. Con los dos índices juntos el ICC queda con coeficiente casi cero.
- A diferencia del ICG, el ICC responde claramente a toda la economía, mes a mes: inflación (pasar de 1% a 10% mensual le resta 9,5 puntos sobre un índice que ronda 40-50), actividad (+0,3 por punto) y salario real (+0,2 por punto). La respuesta es casi idéntica en Capital, GBA e Interior.
- Queda en el predictor como tercer modelo, promediado con los otros dos.

**6. Qué mueve al ICG, mes a mes (2005-2026, 250 meses).** Con efecto fijo por presidencia:
- Pasar de 1% a 10% de inflación mensual resta 0,64 puntos de ICG (Gervasoni y De Leo reportan 0,46).
- El ICG cae durante el mandato y recupera algo al final.
- Actividad, salario real y brecha: signo esperado, sin distinguirse de cero.
- Con gobiernos peronistas el ICG responde a inflación y brecha. Con no peronistas responde a la actividad. Esto último sale de 73 meses, casi todos de Macri.

**7. Los años de estadísticas manipuladas.** En 2007-2015 la inflación oficial del INDEC no tiene relación con el ICG (coeficiente +0,16, no distinguible de cero). La corregida va en el sentido esperado (-0,62) pero es significativa solo al 10%. Las dos regresiones no cubren exactamente los mismos meses porque la serie oficial termina en 2013. Todo el modelo usa:
- Inflación 2007-2016: promedio de IPC provinciales no intervenidos (San Luis, Neuquén, Chaco, CABA, Córdoba, Santa Fe).
- Pobreza: serie comparable de CEDLAS empalmada con INDEC desde 2016.
- PIB: base 2004 revisada en 2016.

## Grupos de votantes

**Por provincia (24 provincias x 21 elecciones).** El cambio de voto entre elecciones es parejo: el efecto del crecimiento es el mismo en provincias pobres, ricas, grandes o dependientes de la Nación. Las diferencias que aparecen:
- Con gobiernos peronistas, una aceleración inflacionaria castiga más en provincias ricas, industriales y con más universitarios, y menos en las pobres.
- Las provincias agropecuarias acompañan más al oficialismo cuando el tipo de cambio real sube, y menos cuando sube el salario real.
- Se probaron 54 combinaciones de variable y rasgo; algunas de estas diferencias pueden ser azar.

**Economía de la propia provincia.** Pesa poco frente a la nacional, en línea con Remmer y Gélineau. Lo único que aparece: un punto más de crecimiento del empleo privado registrado que el promedio del país suma 0,25 puntos de voto al oficialismo nacional (2007-2025, 9 elecciones). El producto provincial y el desempleo provincial no muestran efecto.

**Por departamento (unos 490 departamentos, 2005-2019).** La brecha por nivel socioeconómico es grande y cambia de signo con el gobierno:
- Con el FPV, el tercio más pobre votó al oficialismo unos 20 puntos por encima del tercio más rico.
- Con Cambiemos fue al revés: 9 puntos más en el tercio rico en 2017 y 14 en 2019.
- Dentro de un mismo gobierno, las subas y bajas son parecidas en los tres tercios. De 2011 a 2013 el FPV cayó 24 puntos en el tercio bajo y 21 en el alto.
- De 2017 a 2019, con recesión e inflación, Cambiemos perdió 3 puntos en el tercio bajo y ganó 2 en el alto. Compara diputados con presidente, así que es indicativo.

Conclusión para predecir: la economía mueve a todos los grupos en la misma dirección y en magnitud parecida. Lo que distingue a los grupos es el piso de cada espacio político, no la sensibilidad a la economía.

### Grupos de votantes con los microdatos del ICG (317.817 encuestados, 2001-2026)

La base de la UTDT trae sexo, edad, educación y zona de cada encuestado. El promedio mensual de los microdatos reproduce exacto el ICG publicado. Gráfico: `output/g5_icg_por_grupo.png`.

**El piso de cada grupo depende de quién gobierna.** ICG promedio (escala 0 a 5):

| Grupo | Kirchner | CFK 1 | CFK 2 | Macri | A. Fernández | Milei |
|---|---|---|---|---|---|---|
| Primario | 2,61 | 1,80 | 1,95 | 1,98 | 1,97 | 1,88 |
| Terciario o universitario | 2,37 | 1,65 | 1,77 | 2,40 | 1,65 | 2,47 |
| 18 a 29 años | 2,38 | 1,78 | 2,04 | 2,01 | 1,75 | 2,65 |
| 50 años o más | 2,48 | 1,59 | 1,67 | 2,52 | 1,64 | 2,41 |
| Mujer | 2,41 | 1,61 | 1,73 | 2,33 | 1,69 | 2,16 |
| Varón | 2,54 | 1,83 | 1,98 | 2,18 | 1,72 | 2,56 |
| CABA | 2,32 | 1,58 | 1,60 | 2,46 | 1,63 | 2,20 |
| Prov. de Buenos Aires | 2,46 | 1,86 | 2,00 | 1,97 | 1,89 | 2,02 |
| Interior | 2,54 | 1,64 | 1,80 | 2,38 | 1,63 | 2,56 |

- Educación: con gobiernos peronistas los de menor educación confían más (0,2 a 0,3 puntos); con Macri y Milei se invierte (0,4 y 0,6 a favor de los más educados).
- Edad: los mayores de 50 fueron la base de Macri; con Milei los que más confían son los menores de 30.
- Sexo: con Milei la diferencia entre varones y mujeres es 0,4 puntos, la mayor de la serie. Con Macri las mujeres confiaban algo más.
- Zona: la provincia de Buenos Aires es la más favorable a los peronistas y la menos favorable a Macri y Milei. El Interior es donde Milei tiene más confianza.

**La reacción a la economía es casi igual en todos los grupos.** Regresión sobre los encuestados individuales, con la misma especificación mensual del punto 6:
- Inflación: pasar de 1% a 10% mensual resta entre 0,50 y 0,63 puntos de ICG en todos los grupos de sexo, edad y educación. Ninguna diferencia entre grupos es estadísticamente clara. La única que se acerca: CABA reacciona menos (-0,45) que la provincia de Buenos Aires (-0,58).
- Salario real: los jóvenes reaccionan tres veces más que los mayores de 50 (0,015 contra 0,005 por punto de salario real). Es la diferencia más firme de todas, aunque chica en magnitud: 10 puntos de salario real mueven 0,15 el ICG de los jóvenes.
- Actividad: los de educación primaria reaccionan más (0,014 contra 0,005 por punto), también chico.
- Con gobiernos no peronistas la inflación no mueve al ICG en ningún grupo y la actividad los mueve a todos por igual (cerca de 0,06 por punto).

**Lo que más separa es cómo le fue a cada uno.** Quienes dicen que su situación económica mejoró en el último año tienen entre 1,3 y 2,8 puntos más de ICG que quienes dicen que empeoró. La distancia creció: 1,3 con Kirchner, 2,6 con CFK 2, 2,4 con Macri, 2,8 con Milei. Parte de eso es al revés de lo que parece: quien apoya al gobierno tiende a decir que le fue mejor, así que no se puede leer como efecto puro del bolsillo.

**Quién dice que le fue peor.** En promedio, 42% de los mayores de 50 y de los de educación primaria dice que empeoró, contra 27% de los jóvenes y 36% de los universitarios. Cada punto de caída del salario real suma cerca de 0,45 puntos al porcentaje que dice que empeoró, parejo en todos los grupos.

**El ICG de un grupo no se puede traducir a voto de ese grupo.** Lo probé donde se puede verificar: las tres zonas del ICG (CABA, provincia de Buenos Aires, Interior) tienen voto real conocido en las 12 elecciones de 2003 a 2025. Estimar el voto de cada zona a partir de cuánto se aparta su ICG del promedio nacional erra 9,5 puntos, casi lo mismo que suponer que las tres zonas votan igual que el país (10,9). El caso más claro es CABA: con gobiernos peronistas su ICG era apenas más bajo que el promedio, pero el voto al oficialismo era 14 a 35 puntos menor al que eso implicaría; con Milei en 2025 pasó lo contrario. El voto depende de contra quién se compite en cada lugar, y eso el ICG no lo mide. Por eso el informe no da votos estimados por sexo, edad o educación: harían falta encuestas poselectorales o resultados por mesa cruzados con el censo. Detalle en `output/voto_grupo_calibracion.csv`.

La variable de región de la base (AMBA, Pampeana, Cuyo, NOA, NEA, Patagonia) solo está completa entre 2010 y 2023 y no se usó.

## Oficialismos provinciales (gobernadores, 233 elecciones, 1987-2025)

- El oficialismo provincial gana el 79% de las veces y saca 50% en promedio. Es mucho más estable que el nacional.
- Que el gobernador en ejercicio sea candidato suma 5 o 6 puntos.
- La economía nacional casi no pesa: un punto de crecimiento suma 0,1 puntos y no se distingue de cero. Separando por alineamiento, a los gobernadores del mismo espacio que el presidente les suma 0,2 y a los no alineados nada; ninguno de los dos es estadísticamente claro.
- El ICG sí separa: desde 2003, cada punto de ICG suma 4 puntos a los gobernadores alineados con la Nación y resta 4 a los no alineados. El efecto sobre los no alineados es el más firme.
- Economía provincial: cada punto que el desempleo de la provincia sube por encima del promedio del país resta medio punto al oficialismo provincial. El producto provincial y el empleo registrado no muestran efecto (solo hay datos desde 2007).
- La clasificación de alineamiento es curada a mano y tiene casos discutibles (radicales K, Misiones, Córdoba, Salta 2019); están anotados en `data/raw/elecciones_gobernador.csv`.

## Precisión del predictor

| Modelo | Elecciones | Error típico fuera de muestra |
|---|---|---|
| Predecir siempre el promedio | 21 | 7,0 puntos |
| Solo crecimiento de 2 años | 21 | 6,1 |
| Crecimiento + aceleración de inflación | 21 | 5,6 |
| Crecimiento + aceleración de inflación + tipo de elección | 21 | 4,4 |
| ICG + crecimiento | 12 | 4,8 |
| ICC + crecimiento | 13 | 5,6 |

El error se mide prediciendo cada elección sin usarla para estimar. El modelo de 4,4 puntos salió mejor entre unas 600 combinaciones probadas, así que ese número es optimista; el error real esperable está más cerca de 5 o 6 puntos. Los peores errores: 1995 (Menem sacó 8 más que lo previsto), 2001 (la Alianza 9 menos), 2017 (Cambiemos 9 más).

### Desempeño elección por elección

![Predictor contra resultado](../output/g6_predictor_historico.png)

Predicción del promedio de los modelos disponibles en cada elección (economía en todas, ICC desde 2001, ICG desde 2003), estimados sin la elección que se predice. Error típico 4,3 puntos, igual en presidenciales (4,3) que en legislativas (4,4). En 13 de las 21 elecciones el error fue menor a 4,5 puntos.

| Elección | Oficialismo | Predicho | Sacó | Diferencia |
|---|---|---|---|---|
| 1985 legislativa | UCR · Alfonsín | 45,3 | 43,6 | -1,7 |
| 1987 legislativa | UCR · Alfonsín | 34,3 | 37,2 | +3,0 |
| 1989 presidencial | UCR · Angeloz | 32,6 | 29,2 | -3,3 |
| 1991 legislativa | PJ · Menem | 42,1 | 40,9 | -1,2 |
| 1993 legislativa | PJ · Menem | 42,9 | 43,5 | +0,5 |
| 1995 presidencial | PJ · Menem | 41,1 | 49,4 | +8,3 |
| 1997 legislativa | PJ · Menem | 41,9 | 36,4 | -5,5 |
| 1999 presidencial | PJ · Duhalde | 40,4 | 38,6 | -1,8 |
| 2001 legislativa | Alianza · De la Rúa | 31,7 | 22,7 | -9,0 |
| 2003 presidencial | PJ · Kirchner (gob. Duhalde) | 34,0 | 37,5 | +3,5 |
| 2005 legislativa | FPV · Kirchner | 47,2 | 41,5 | -5,7 |
| 2007 presidencial | FPV · C. Kirchner | 46,3 | 46,5 | +0,3 |
| 2009 legislativa | FPV · C. Kirchner | 33,7 | 29,4 | -4,4 |
| 2011 presidencial | FPV · C. Kirchner | 47,2 | 52,4 | +5,2 |
| 2013 legislativa | FPV · C. Kirchner | 37,3 | 33,0 | -4,3 |
| 2015 presidencial | FPV · Scioli | 40,6 | 37,4 | -3,2 |
| 2017 legislativa | Cambiemos · Macri | 38,1 | 41,8 | +3,6 |
| 2019 presidencial | JxC · Macri | 34,6 | 40,4 | +5,8 |
| 2021 legislativa | FdT · A. Fernández | 34,5 | 34,1 | -0,5 |
| 2023 presidencial | UxP · Massa | 37,5 | 37,9 | +0,4 |
| 2025 legislativa | LLA · Milei | 36,1 | 40,7 | +4,6 |

### Prueba en tiempo real

Otra forma de medirlo: estimar el modelo solo con las elecciones anteriores y predecir la siguiente, como si se hubiera usado en su momento. En las 14 elecciones de 1999 a 2025 el error típico es 4,1 puntos, contra 7,3 de predecir el promedio histórico. Solo el modelo económico erra 4,8. Vale una salvedad: las variables se eligieron mirando toda la historia, así que la prueba es limpia en los coeficientes pero no en la elección de variables. Detalle en `output/predictor_tiempo_real.csv`.

## Voto presidencial y candidatura del presidente

**El voto a presidente del oficialismo es casi igual a su voto en diputados cuando va unificado.** En 7 de las 9 presidenciales la diferencia fue menor a 2 puntos. Las dos excepciones son 1989 (la fórmula sacó 7,8 puntos más que la lista de diputados) y 2003 (el PJ fue dividido en tres candidatos: Kirchner sacó 22,2 y las listas peronistas sumaron 37,5). Por eso el predictor de diputados sirve también como predictor del voto presidencial, salvo que el oficialismo se parta.

**Modelar directamente el voto presidencial no mejora.** Son 9 elecciones: predecir siempre el promedio erra 9,7 puntos; con crecimiento, 8,5; con el ICG (6 elecciones), 6,8. Usar la predicción de diputados como predicción del voto presidencial erra 6,1 puntos, y 5,0 sin 2003.

**Cuando el presidente en ejercicio es el candidato, el oficialismo saca unos 7 puntos más.** Agregando esa variable al modelo económico, el error fuera de muestra baja de 4,4 a 3,7 puntos, y el plus de las presidenciales se divide en dos: 4,7 puntos por ser presidencial y 6,9 más si el candidato es el presidente. Hay que tomarlo con cuidado: son solo tres casos (Menem 1995, Cristina Kirchner 2011, Macri 2019) y la variable la probé después de ver los resultados. Queda como variante del predictor (`--reeleccion 1` o `0`), no como modelo principal.

## Escenarios para octubre de 2027

Son supuestos macro, no pronósticos. El 2026 se toma en +1% por el EMAE de enero a agosto. El ICG de partida es 1,98 y el ICC 40,7 (promedio de los últimos tres meses).

| Escenario | PIB 2027 | Inflación mensual | Voto oficialismo | Rango 80% | Economía | ICG | ICC |
|---|---|---|---|---|---|---|---|
| Recesión con rebrote inflacionario | -2,5% | 4,0% | 37,0% | 31 a 43 | 38,0 | 37,7 | 35,3 |
| Estancamiento | 0,5% | 2,0% | 39,8% | 33 a 46 | 41,0 | 39,9 | 38,4 |
| Recuperación moderada | 3,0% | 1,5% | 41,5% | 35 a 48 | 42,6 | 41,4 | 40,6 |
| Crecimiento fuerte con desinflación | 5,5% | 0,8% | 43,6% | 37 a 50 | 44,2 | 43,2 | 43,3 |

Las tres últimas columnas son los modelos por separado; el voto es su promedio. La proyección del ICG y del ICC parte del último dato y suma lo que predice la economía, incluida la mejora de fin de mandato que muestran los dos índices en presidencias anteriores.

Según quién sea el candidato del oficialismo (variante con candidatura del presidente):

| Escenario | Sin distinguir | Presidente candidato | Otro candidato |
|---|---|---|---|
| Recesión con rebrote inflacionario | 37,0% | 38,6% | 36,3% |
| Estancamiento | 39,8% | 41,3% | 39,0% |
| Recuperación moderada | 41,5% | 43,0% | 40,7% |
| Crecimiento fuerte con desinflación | 43,6% | 45,0% | 42,7% |

Entre el peor y el mejor escenario hay 6 puntos, del mismo orden que el error del modelo: la economía mueve el resultado, pero no lo define sola. La versión por provincia está en `output/escenarios_2027_provincia.csv` (resultado de 2025 más el cambio nacional previsto).

## Límites

- Son 21 elecciones. Cualquier coeficiente tiene un margen amplio y un par de elecciones raras lo mueven.
- 2003 es atípica: presidente interino y peronismo dividido en tres listas.
- La clasificación de qué lista es "oficialismo" en cada provincia tiene casos discutibles, sobre todo en diputados 2003, 2005 y 2009. Están marcados en la columna `nota` de `data/raw/elecciones_nac_provincia.csv`.
- La pobreza anterior a 1988 es de calidad baja, y la brecha cambiaria de 1985 y 1987 falta.
- Los datos electorales anteriores a 2003 y posteriores a 2019 vienen de Wikipedia, no de la Justicia Electoral. Los totales nacionales coinciden con los oficiales.
- Los rasgos por departamento son de los censos 2010 y 2022; no hay NBI 2010 por departamento.
- En gobernadores, 8 elecciones bajo intervención federal quedan afuera por no tener oficialismo provincial definible.
