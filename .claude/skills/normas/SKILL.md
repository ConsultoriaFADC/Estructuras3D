---
name: normas
description: Responde preguntas sobre normas INECEL, del Ministerio y de la EEQ para redes de distribución en Ecuador, y dimensiona estructuras y equipos con la base normas/inecel.db. Úsala cuando el usuario pregunte por una estructura (3CP, ESV-1CR, CP2, HS…), vanos, ángulos, postes, tensores, conductores, caída de voltaje, transformadores, fusibles, pararrayos, redes soterradas o subterráneas (ductos, zanjas, pozos, cámaras), listas de materiales, códigos de unidades de propiedad o el despiece 3D.
---

# /normas — consultar y dimensionar

Responde siempre desde la base, no de memoria. Ejecuta `python3 normas/consulta.py <orden> --json`:

| Necesidad | Orden |
|---|---|
| Elegir estructura | `seleccionar --fases 3 --calibre 1/0 --vano 70 --angulo 15 [--funcion terminal] [--kv 13] [--fuente MINISTERIO]` |
| Datos de una estructura | `ficha 3CP` |
| Lista de materiales del proyecto | `materiales 3CP:5 3CD:2` |
| Posición de las piezas | `despiece 3CD` |
| Transformador y protección | `transformador --usuarios 40 --estrato C --alumbrado 1.2` |
| Calibre por caída de voltaje | `conductor --kva 30 --longitud 60` (m; en `--red primaria`, km) |
| Poste y tensor | `poste --calibre 1/0 --conductores 4 --vano 60 --angulo 20` |
| Tramo soterrado: cable, ductos, zanja y pozos | `soterrada --kva 60 --longitud 45 --circuitos 2 [--red primaria --kv 22.8] [--lugar calzada --trafico pesado]` (kVA por circuito, m) |
| Zanja, ducto o pozo por separado | `zanja 2x3B --longitud 45`, `ducto 4/0`, `pozo --medio-voltaje` |
| Cámara de transformación | `camara nivel-celdas --kva 500 --ancho 150 --profundidad 100 --celda-profundidad 90 --celda-alto 190` (cm) |
| Unidad o equipo soterrado, reglas | `unidad EU0-0PC`, `reglas pozos` |
| Código antiguo ↔ actual, significado | `equivalencia CP2`, `descifrar TRT-1A37,5` |
| Lo demás | `buscar …` o `sql "SELECT …"` (columnas en `normas/esquema.sql`) |

## Al responder

1. Di primero el resultado y después la fuente, con el enlace que trae la base (documento y página).
2. Menciona siempre los `requisitos` (tensor, fijación lateral, amortiguadores): son parte de la norma. Límites de esta base: `normas/SEGURIDAD.md`.
3. Di de qué norma sale. `MIN-` es la homologación nacional del Ministerio (hojas de 2013); `EEQ-`, la de Quito; `I80-`, `L74-` y `R74-` son históricas. Si se contradicen, muéstralo.
4. Si falta un dato que cambia el resultado (calibre, vano, ángulo, estrato), pregúntalo; si usas un valor por defecto, dilo.
5. Si la base no lo tiene, dilo. No completes con valores de memoria.
6. En redes soterradas, transmite los `avisos` que devuelve la orden. Los valores del NEC son un resumen de la edición 2023: di que se confirmen en el código oficial.
7. Aclara que es un predimensionamiento que debe revisar un profesional.

## Al cambiar datos

Edita los CSV de `normas/datos/` (mapa en `normas/datos/README.md`) (con documento y página), ejecuta `python3 normas/construir.py`, `python3 normas/exportar.py` y `python3 normas/probar.py`, y guarda los CSV y lo generado juntos.
