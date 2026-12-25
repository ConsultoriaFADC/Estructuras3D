# Mapa de datos

Cada CSV es una tabla. Cada dato de norma lleva `documento` (el `id` en `1-fuentes/documentos.csv`, que tiene el enlace) y `pagina`; los del NEC llevan `articulo`.

Las otras formas de leerlos (JSON, SQLite, Python) están en [`../README.md`](../README.md).

## 1. Fuentes

| Tabla | Qué contiene |
|---|---|
| [`catalogo`](1-fuentes/catalogo.csv) | Qué contiene cada tabla |
| [`documentos`](1-fuentes/documentos.csv) | Documentos con su enlace oficial |
| [`codigos`](1-fuentes/codigos.csv) | Significado de cada letra de los códigos |
| [`equivalencias`](1-fuentes/equivalencias.csv) | Código INECEL y su equivalente del Ministerio |
| [`observaciones`](1-fuentes/observaciones.csv) | Contradicciones y errores encontrados en las normas |

## 2. Estructuras aéreas

| Tabla | Qué contiene |
|---|---|
| [`estructuras`](2-estructuras/estructuras.csv) | Estructuras del Ministerio, EEQ e INECEL |
| [`limites`](2-estructuras/limites.csv) | Vano y ángulo admitidos por calibre |
| [`requisitos`](2-estructuras/requisitos.csv) | Tensor, fijación y amortiguadores que exige la lámina |
| [`materiales`](2-estructuras/materiales.csv) | Materiales homologados |
| [`lista_materiales`](2-estructuras/lista_materiales.csv) | Materiales de cada unidad de construcción |
| [`despiece`](2-estructuras/despiece.csv) | Posición de cada pieza en 3D |
| [`tensores_tipo`](2-estructuras/tensores_tipo.csv) | Tipos de tensor |
| [`tensores_carga`](2-estructuras/tensores_carga.csv) | Tiro del tensor y carga del poste (1974) |
| [`tensores_cable`](2-estructuras/tensores_cable.csv) | Cables y varillas por aplicación |
| [`distancias_seguridad`](2-estructuras/distancias_seguridad.csv) | Distancias a edificios, vías y terreno |
| [`aisladores_1980`](2-estructuras/aisladores_1980.csv) | Aisladores por voltaje (1980) |

## 3. Cálculo eléctrico

| Tabla | Qué contiene |
|---|---|
| [`estratos`](3-electrico/estratos.csv) | Demanda por estrato |
| [`demanda_diversificada`](3-electrico/demanda_diversificada.csv) | Demanda según el número de usuarios |
| [`factor_m`](3-electrico/factor_m.csv) | Factor de diversidad M |
| [`caida_admisible`](3-electrico/caida_admisible.csv) | Caída de voltaje admitida |
| [`capacidad_1pct`](3-electrico/capacidad_1pct.csv) | kVA por distancia para 1 % de caída, aéreo y en ducto |
| [`limite_termico`](3-electrico/limite_termico.csv) | Corriente admisible de cables en ducto |
| [`transformadores`](3-electrico/transformadores.csv) | Potencias normalizadas |
| [`fusibles_transformador`](3-electrico/fusibles_transformador.csv) | Fusibles por transformador |
| [`conexion_transformador`](3-electrico/conexion_transformador.csv) | Cable de conexión del transformador |
| [`pararrayos`](3-electrico/pararrayos.csv) | Pararrayos por voltaje |

## 4. Cálculo mecánico

| Tabla | Qué contiene |
|---|---|
| [`conductores`](4-mecanico/conductores.csv) | Conductores desnudos: peso, rotura y resistencia |
| [`postes`](4-mecanico/postes.csv) | Postes: altura, rotura y empotramiento |
| [`cimentacion_autosoportante`](4-mecanico/cimentacion_autosoportante.csv) | Base de postes autosoportantes |
| [`hipotesis_1980`](4-mecanico/hipotesis_1980.csv) | Hipótesis de temperatura y viento (1980) |

## 5. Redes soterradas

| Tabla | Qué contiene |
|---|---|
| [`soterradas_unidades`](5-soterradas/soterradas_unidades.csv) | Bancos de ductos, pozos y cámaras con su código |
| [`soterradas_materiales`](5-soterradas/soterradas_materiales.csv) | Materiales de cada unidad soterrada |
| [`soterradas_ductos`](5-soterradas/soterradas_ductos.csv) | Diámetros de los ductos |
| [`soterradas_conductores_por_ducto`](5-soterradas/soterradas_conductores_por_ducto.csv) | Cables que admite cada ducto |
| [`soterradas_cables`](5-soterradas/soterradas_cables.csv) | Cables aislados: diámetro y corriente |
| [`soterradas_profundidad`](5-soterradas/soterradas_profundidad.csv) | Profundidad mínima: EEQ, Ministerio y NEC |
| [`soterradas_pozos`](5-soterradas/soterradas_pozos.csv) | Pozos de revisión: medidas y uso |
| [`soterradas_tapas`](5-soterradas/soterradas_tapas.csv) | Carga de rotura de las tapas |
| [`soterradas_camaras`](5-soterradas/soterradas_camaras.csv) | Cómo se compone cada medida de una cámara |
| [`soterradas_ventilacion`](5-soterradas/soterradas_ventilacion.csv) | Ventilación de cámaras por potencia |
| [`soterradas_espacio_trabajo`](5-soterradas/soterradas_espacio_trabajo.csv) | Espacio de trabajo por voltaje (NEC 110.26 y 110.34) |
| [`soterradas_malla_tierra`](5-soterradas/soterradas_malla_tierra.csv) | Conductor de la malla de tierra |
| [`soterradas_equipos`](5-soterradas/soterradas_equipos.csv) | Transformadores, codos, barrajes y celdas homologados |
| [`soterradas_reglas`](5-soterradas/soterradas_reglas.csv) | Reglas de construcción por tema |
