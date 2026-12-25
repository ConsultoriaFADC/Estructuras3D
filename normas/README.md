# Normas INECEL: base de consulta

Estructuras aéreas, redes soterradas y equipos de redes de distribución del Ecuador en una base SQLite, con herramienta de consulta, dimensionamiento y despiece 3D. **Cada límite, tabla y lista guarda el documento y la página de donde salió.**

- **Despiece 3D interactivo:** <https://claude.ai/artifact/KD2E1V1RYrsVtBqR3ARzYp> (privado de su dueño hasta que lo comparta)
- **Explorador:** descargue [`explorador.html`](explorador.html) y ábralo en el navegador. Filtra por vano, ángulo y calibre, gira cada estructura en 3D y suma los materiales de un proyecto.
- **Redes soterradas:** descargue [`soterradas.html`](soterradas.html). Calcula cable, ductos, zanja, pozos y cámaras, con el corte a escala, y reúne las reglas de la EEQ, el Ministerio y el NEC.
- **Seguridad:** lea [`SEGURIDAD.md`](SEGURIDAD.md) antes de usar los resultados.
- **Sin instalar nada:** Python 3.9 o posterior, solo biblioteca estándar.

## Dónde está cada cosa

| Carpeta o archivo | Para qué |
|---|---|
| [`datos/`](datos/) | **La fuente**: tablas CSV en cinco carpetas por tema, con su [mapa](datos/README.md) |
| [`api/v1/`](api/v1/) | Lo mismo en JSON, para otros programas. Empiece por [`catalogo.json`](api/v1/catalogo.json) |
| `inecel.db` | Lo mismo en SQLite |
| `explorador.html`, `soterradas.html` | Páginas para usar en el navegador |
| `consulta.py`, `soterradas.py`, `base.py` | La herramienta de consulta y cálculo |
| [`despiece/`](despiece/) | Piezas 3D de las estructuras |
| [`para-otros-repos/`](para-otros-repos/) | La skill de Claude Code para copiar en otro proyecto |

## Consultar

```bash
python3 normas/consulta.py seleccionar --fases 3 --calibre 1/0 --vano 70 --angulo 15
```

| Pregunta | Orden |
|---|---|
| ¿Qué estructura uso para este vano y ángulo? | `seleccionar --fases 3 --calibre 1/0 --vano 70 --angulo 15` |
| ¿Qué límites y materiales tiene la 3CP? | `ficha 3CP` |
| ¿Qué materiales pido para este proyecto? | `materiales 3CP:5 3CD:2 TRT-1A-R` |
| ¿Dónde va cada pieza? | `despiece 3CD` |
| ¿Qué transformador, fusible y pararrayos? | `transformador --usuarios 40 --estrato C --alumbrado 1.2` |
| ¿Qué calibre por caída de voltaje? | `conductor --kva 30 --longitud 60 --instalacion preensamblada` |
| ¿Qué poste, y hace falta tensor? | `poste --calibre 1/0 --conductores 4 --vano 60 --angulo 20` |
| ¿Qué cable, ductos, zanja y pozos lleva este tramo? | `soterrada --kva 60 --longitud 45 --circuitos 2 --lugar acera` |
| ¿Cuánto excavo para un banco 2x3 de 110 mm? | `zanja 2x3B --lugar calzada --longitud 45` |
| ¿Qué ducto y qué pozo? | `ducto 4/0`, `pozo --medio-voltaje` |
| ¿Qué medidas lleva la cámara? | `camara nivel-celdas --kva 500 --ancho 150 --profundidad 100 --celda-profundidad 90 --celda-alto 190` |
| ¿Qué materiales tiene un pozo tipo C? | `unidad EU0-0PC` |
| ¿Qué reglas hay sobre pozos? | `reglas pozos` |
| ¿A qué equivale la CP2 de INECEL? | `equivalencia CP2` |
| ¿Qué significa TRT-1A37,5? | `descifrar TRT-1A37,5` |
| Buscar cualquier cosa | `buscar aislador suspension` |
| Consulta libre | `sql "SELECT * FROM v_limites WHERE codigo = '3CP'"` |

`--json` devuelve datos en vez de texto. Desde Python: `import consulta; consulta.ficha(consulta.abrir(), '3CP')`. Desde .NET, `inecel.db` se abre con `Microsoft.Data.Sqlite`.

## Desde otro repositorio

| Cómo | Qué hacer |
|---|---|
| **Claude Code** | Copie la skill (orden de abajo) y pregunte en español |
| **Python** | `pip install "git+https://github.com/ConsultoriaFADC/Estructuras3D@main#subdirectory=normas"` y luego `normas-inecel ficha 3CP` o `import normas_inecel` |
| **Cualquier lenguaje, sin instalar** | Lea `https://raw.githubusercontent.com/ConsultoriaFADC/Estructuras3D/main/normas/api/v1/indice.json`, `…/soterradas.json`, `…/catalogo.json` (qué hay en cada tabla), `…/estructuras/MIN-3CP.json` o `…/tablas/postes.json` |
| **SQLite** | Descargue `https://raw.githubusercontent.com/ConsultoriaFADC/Estructuras3D/main/normas/inecel.db` |

```bash
curl -fsSL --create-dirs -o .claude/skills/normas/SKILL.md https://raw.githubusercontent.com/ConsultoriaFADC/Estructuras3D/main/normas/para-otros-repos/SKILL.md
```

Para que un proyecto no cambie de un día a otro, use un commit en lugar de `main`.

## Qué contiene

| Grupo | Tablas |
|---|---|
| Estructuras | `estructuras` (132), `limites`, `requisitos` (tensor, amortiguadores…), `materiales`, `lista_materiales`, `despiece`, `equivalencias`, `codigos` |
| Eléctrico | `estratos`, `demanda_diversificada`, `factor_m`, `transformadores`, `fusibles_transformador`, `conexion_transformador`, `pararrayos`, `capacidad_1pct`, `limite_termico`, `caida_admisible` |
| Mecánico | `conductores`, `postes`, `cimentacion_autosoportante`, `hipotesis_1980`, `tensores_*`, `aisladores_1980`, `distancias_seguridad` |
| Soterradas | `soterradas_unidades` (bancos de ductos, pozos y cámaras), `soterradas_materiales`, `soterradas_cables`, `soterradas_profundidad`, `soterradas_pozos`, `soterradas_camaras`, `soterradas_equipos` (556), `soterradas_reglas`… |
| Fuentes | `catalogo`, `documentos` (479, con su enlace), `observaciones` (erratas y contradicciones halladas) |

Vistas: `v_limites`, `v_materiales`, `v_despiece`. Buscador de texto completo: `buscador`. Las columnas están en `esquema.sql`.

El prefijo del `id` indica la norma; el mismo código puede tener límites distintos en cada una:

| Prefijo | Norma |
|---|---|
| `MIN-` | Ministerio de Electricidad, homologación de unidades de propiedad (hojas de 2013; 49 estructuras) |
| `EEQ-` | Empresa Eléctrica Quito, Parte B, sección B-11 |
| `I80-` | INECEL-UNEPER, 1980 |
| `L74-`, `R74-` | INECEL, 1974: líneas y redes |

Las de INECEL (1974 y 1980) son **históricas**: sirven para redes existentes y para entender el origen de las actuales.

## Despiece 3D

`datos/2-estructuras/despiece.csv` tiene las 1 078 piezas de las 49 estructuras del Ministerio: posición en mm desde la punta del poste, orientación, parámetros y dirección en que se separan. Con esa tabla se puede dibujar cualquier estructura desde el plugin de AutoCAD o desde Blender.

- `despiece/piezas.py`: forma de cada herraje.
- `despiece/armado.py`: reglas de armado por disposición y función.
- `despiece/mallas.json`: malla ligera de cada pieza, la que usa el explorador (`despiece/mallas.py`).
- `despiece/generar.py --verificar`: comprueba, pieza por pieza, que cada armado coincide con la lista oficial de materiales.

## Cambiar un dato

Los CSV de `datos/` son la fuente; `inecel.db`, `api/`, `explorador.html` y `soterradas.html` se generan.

```bash
python3 normas/construir.py
```

```bash
python3 normas/exportar.py
```

```bash
python3 normas/probar.py
```

## Límites de uso

- Es un **predimensionamiento**: el diseño lo revisa y firma un profesional, y manda la norma vigente de cada distribuidora.
- Las formas de porcelana, fundición y herrajes preformados son aproximadas; las láminas no las acotan. Los conductores son ilustrativos y solo se dibuja la parte alta del poste.
- En los volados monofásicos (1V*) la lista oficial y la lámina no coinciden en el largo de la cruceta (2,00 m y 2,40 m).
- `MIN-3BA` y `MIN-3BD` no tienen límites en su hoja: use los de `EEQ-`. A `I80-BR` y `I80-VP` les falta esa hoja en el escaneo.
- `poste` supone 16 cm de diámetro en la punta y 1,5 cm/m de conicidad, y aplica toda la fuerza a 20 cm de la punta. La tensión del conductor (11 kg/mm²) se cambia con `--tension`: use la de su tabla de flechas y tensiones.
- **Soterradas:** la corriente admisible de la EEQ vale para tres ductos con carga; con más hace falta un cálculo térmico. El diámetro del cable de 25 kV es la suma de espesores mínimos: confírmelo con el fabricante.
- **NEC:** su texto oficial no es de acceso abierto. Los valores están resumidos de la edición 2023 y no se cotejaron con el libro: confírmelos antes de citarlos.
- Los documentos no se copian aquí: se enlazan en su sitio original.

## Derechos

Todos los derechos reservados; vea [`LICENSE`](../LICENSE). Para usar la base en un proyecto ajeno, pida permiso al titular.
