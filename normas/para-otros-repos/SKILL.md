---
name: normas
description: Consulta la base de normas INECEL, del Ministerio y de la EEQ (redes de distribución del Ecuador) que vive en ConsultoriaFADC/Estructuras3D. Úsala cuando haga falta elegir o dimensionar estructuras (3CP, ESV-1CR, CP2…), postes, tensores, conductores, transformadores, fusibles o pararrayos, diseñar redes soterradas (ductos, zanjas, pozos, cámaras), o saber sus materiales, límites o medidas.
---

# /normas — consultar desde cualquier repositorio

Responde desde la base, no de memoria.

## 1. Con la herramienta (consulta y dimensiona)

Una sola vez por entorno:

```bash
pip install "git+https://github.com/ConsultoriaFADC/Estructuras3D@main#subdirectory=normas"
```

Después, sin conexión: `normas-inecel <orden> --json`.

| Necesidad | Orden |
|---|---|
| Elegir estructura | `seleccionar --fases 3 --calibre 1/0 --vano 70 --angulo 15 [--funcion terminal] [--fuente MINISTERIO]` |
| Límites, requisitos y materiales | `ficha 3CP` |
| Materiales de un proyecto | `materiales 3CP:5 3CD:2` |
| Posición de cada pieza (mm) | `despiece 3CD` |
| Transformador y protección | `transformador --usuarios 40 --estrato C --alumbrado 1.2` |
| Calibre por caída de voltaje | `conductor --kva 30 --longitud 60` |
| Poste y tensor | `poste --calibre 1/0 --conductores 4 --vano 60 --angulo 20` |
| Tramo soterrado: cable, ductos, zanja y pozos | `soterrada --kva 60 --longitud 45 --circuitos 2 [--red primaria --kv 22.8] [--lugar calzada --trafico pesado]` (kVA por circuito, m) |
| Zanja, ducto o pozo por separado | `zanja 2x3B --longitud 45`, `ducto 4/0`, `pozo --medio-voltaje` |
| Cámara de transformación | `camara nivel-celdas --kva 500 --ancho 150 --profundidad 100 --celda-profundidad 90 --celda-alto 190` (cm) |
| Unidad o equipo soterrado, reglas | `unidad EU0-0PC`, `reglas pozos` |
| Códigos | `equivalencia CP2`, `descifrar TRT-1A37,5` |
| Buscar | `buscar aislador suspension` |

En Python: `import normas_inecel as ni; ni.ficha(ni.abrir(), '3CP')`.

## 2. Sin instalar nada (solo leer)

Base: `https://raw.githubusercontent.com/ConsultoriaFADC/Estructuras3D/main/normas/api/v1/`

- `catalogo.json`: qué hay en cada tabla, con sus columnas.
- `soterradas.json`: redes soterradas completas (unidades, materiales, cables, profundidades, pozos, cámaras y reglas).
- `indice.json`: las 132 estructuras con límites y requisitos.
- `estructuras/MIN-3CP.json`: ficha, materiales y despiece. Prefijos: `MIN-` Ministerio, `EEQ-`, `I80-` INECEL 1980, `L74-` y `R74-` INECEL 1974.
- `tablas/<tabla>.json`: `postes`, `conductores`, `transformadores`, `fusibles_transformador`, `capacidad_1pct`, `tensores_carga`…

## Al responder

1. Da el resultado y después la fuente, con el enlace a documento y página que trae la base.
2. Menciona siempre los `requisitos` (tensor, fijación lateral, amortiguadores): son parte de la norma.
3. Si faltan calibre, vano, ángulo o estrato, pregúntalos. Si la base no tiene el dato, dilo.
4. En redes soterradas, transmite los `avisos` que devuelve la orden. Los valores del NEC son un resumen de la edición 2023: di que se confirmen en el código oficial.
5. Aclara que es un predimensionamiento que debe revisar un profesional.
