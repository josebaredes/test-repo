# Pendientes

## Bajar resultados por mesa 2021, 2023 y 2025

Para extender el análisis por departamento a los gobiernos de Fernández y Milei (hoy termina en 2019) y para estimar el voto por grupo cruzando mesas con el censo.

1. Entrar a datos.gob.ar y bajar el zip de cada año (Dirección Nacional Electoral, escrutinio provisorio):
   - datos.gob.ar/dataset/interior-resultados-provisionales-elecciones-2021
   - datos.gob.ar/dataset/dine-resultados-provisionales-elecciones-2023
   - datos.gob.ar/dataset/interior-resultados-provisionales-elecciones-2025
2. Subirlos a `data/raw/elecciones_mesa/` en la rama `claude/hopeful-cray-d7vdc5` o adjuntarlos en el chat.

El 28 y 29/12/2026 el portal devolvía error 502 en todas sus páginas; puede haber sido una caída pasajera.

## Volver a subir los microdatos del ICG si se abre otra sesión

`data/raw/icg_microdatos/` no está versionado. `src/16_icg_grupos.py` y `src/18_voto_por_grupo.py` lo necesitan (el segundo usa las series agregadas, que sí están en el repo).

## Sin prioridad

- Brecha cambiaria de 1985 y 1987: requiere una fuente histórica privada del dólar paralelo.
- Producto provincial anterior a 2004: empalmar series del CFI o CEPAL base 1993.
- Revisar con una segunda fuente los casos marcados como dudosos en la clasificación de oficialismo por provincia (diputados 2003, 2005, 2009) y en el alineamiento de gobernadores.
