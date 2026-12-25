-- Esquema de inecel.db. Una celda vacía en el CSV es NULL aquí.
-- Todo dato lleva su fuente: documento (documentos.id) y página del PDF.

CREATE TABLE documentos (
  id TEXT PRIMARY KEY, titulo TEXT NOT NULL, institucion TEXT NOT NULL, autor TEXT, anio INTEGER, paginas INTEGER,
  carpeta TEXT, url TEXT NOT NULL, acceso_por_repositorio INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE estructuras (
  id TEXT PRIMARY KEY,                     -- MIN-3CP, EEQ-3HP, I80-CP, L74-HS, R74-SC
  codigo TEXT NOT NULL, fuente TEXT NOT NULL, nivel TEXT NOT NULL CHECK (nivel IN ('MT', 'BT')),
  unidad_construccion TEXT, unidad_13kv TEXT, nombre TEXT NOT NULL, fases INTEGER,
  funcion TEXT NOT NULL, disposicion TEXT NOT NULL, vias INTEGER, conductores INTEGER, poste_kg INTEGER,
  geometria TEXT,                          -- JSON en cm desde la punta del poste
  documento TEXT REFERENCES documentos(id), pagina INTEGER,
  documento_materiales TEXT REFERENCES documentos(id), pagina_materiales INTEGER, nota TEXT
) WITHOUT ROWID;
CREATE INDEX estructuras_codigo ON estructuras (codigo COLLATE NOCASE);
CREATE INDEX estructuras_uc ON estructuras (unidad_construccion);

-- Límites de uso ya desplegados: una fila por estructura, calibre, voltaje, neutro y rango de vano.
CREATE TABLE limites (
  estructura_id TEXT NOT NULL REFERENCES estructuras(id), calibre TEXT, kv TEXT, neutro INTEGER,
  vano_min_m REAL NOT NULL, vano_max_m REAL, limitado_por TEXT, angulo_min REAL, angulo_max REAL, nota TEXT,
  documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER
);
CREATE INDEX limites_estructura ON limites (estructura_id, calibre);

-- Lo que la lámina exige además de la estructura: tensor, fijación lateral, amortiguadores…
CREATE TABLE requisitos (
  estructura_id TEXT NOT NULL REFERENCES estructuras(id), requisito TEXT NOT NULL, condicion TEXT NOT NULL, texto TEXT NOT NULL,
  documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER NOT NULL, PRIMARY KEY (estructura_id, requisito)
) WITHOUT ROWID;

CREATE TABLE materiales (id INTEGER PRIMARY KEY, descripcion TEXT NOT NULL, categoria TEXT NOT NULL);

CREATE TABLE lista_materiales (
  unidad_construccion TEXT NOT NULL REFERENCES documentos(id), tipo TEXT NOT NULL CHECK (tipo IN ('principal', 'sustitutivo')),
  referencia TEXT, material_id INTEGER NOT NULL REFERENCES materiales(id), cantidad REAL, unidad TEXT NOT NULL, nota TEXT
);
CREATE INDEX lista_uc ON lista_materiales (unidad_construccion, tipo);
CREATE INDEX lista_material ON lista_materiales (material_id);

-- Posición de cada pieza (mm desde la punta del poste) y hacia dónde se separa en el despiece.
CREATE TABLE despiece (
  estructura_id TEXT NOT NULL REFERENCES estructuras(id), nombre TEXT NOT NULL, pieza TEXT NOT NULL,
  material_id INTEGER REFERENCES materiales(id),   -- NULL: poste, conductores y puentes (no están en la lista)
  x_mm REAL NOT NULL, y_mm REAL NOT NULL, z_mm REAL NOT NULL, eje_x TEXT NOT NULL, eje_z TEXT NOT NULL, espejo TEXT,
  parametros TEXT, explota_x REAL NOT NULL, explota_y REAL NOT NULL, explota_z REAL NOT NULL,
  PRIMARY KEY (estructura_id, nombre)
) WITHOUT ROWID;

CREATE TABLE equivalencias (codigo_historico TEXT NOT NULL, codigo_ministerio TEXT NOT NULL);
CREATE INDEX equivalencias_h ON equivalencias (codigo_historico);
CREATE INDEX equivalencias_m ON equivalencias (codigo_ministerio);
CREATE TABLE codigos (campo TEXT NOT NULL, codigo TEXT NOT NULL, significado TEXT NOT NULL, PRIMARY KEY (campo, codigo)) WITHOUT ROWID;

-- Dimensionamiento eléctrico
CREATE TABLE estratos (estrato TEXT PRIMARY KEY, consumo_min_kwh REAL, consumo_max_kwh REAL, dmu_kw REAL, dmu_kva REAL,
  carga_instalada_kw REAL, carga_instalada_kva REAL, factor_n REAL, documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE demanda_diversificada (usuarios INTEGER, estrato TEXT REFERENCES estratos(estrato), dmd_kw REAL NOT NULL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (estrato, usuarios)) WITHOUT ROWID;
CREATE TABLE factor_m (usuarios INTEGER PRIMARY KEY, factor_m REAL NOT NULL, documento TEXT REFERENCES documentos(id), pagina INTEGER);
CREATE TABLE caida_admisible (red TEXT, zona TEXT, cambiador_de_taps INTEGER, limite_pct REAL NOT NULL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (red, zona, cambiador_de_taps)) WITHOUT ROWID;
-- kva_longitud: kVA·m por 1 % en la red secundaria, kVA·km por 1 % en la primaria.
CREATE TABLE capacidad_1pct (red TEXT, instalacion TEXT, material TEXT, calibre TEXT, seccion_mm2 REAL, kv TEXT, fases INTEGER,
  kva_longitud REAL NOT NULL, documento TEXT REFERENCES documentos(id), pagina INTEGER,
  PRIMARY KEY (red, instalacion, material, kv, fases, calibre)) WITHOUT ROWID;
CREATE TABLE limite_termico (red TEXT, material TEXT, instalacion TEXT, calibre TEXT, seccion_mm2 REAL, corriente_a REAL NOT NULL,
  temperatura TEXT, documento TEXT REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (red, material, instalacion, calibre)) WITHOUT ROWID;
CREATE TABLE transformadores (tipo TEXT, fases INTEGER, kv TEXT, kva REAL, documento TEXT REFERENCES documentos(id), pagina INTEGER,
  PRIMARY KEY (tipo, fases, kv, kva)) WITHOUT ROWID;
CREATE TABLE fusibles_transformador (fases INTEGER, kva REAL, kv TEXT, lado TEXT, capacetas INTEGER, corriente_nominal_a REAL,
  fusible_a REAL, tipo TEXT, documento TEXT REFERENCES documentos(id), pagina INTEGER);
CREATE INDEX fusibles_kva ON fusibles_transformador (fases, kva, kv);
CREATE TABLE conexion_transformador (fases INTEGER, kva REAL, corriente_nominal_a REAL, cobre_ttu TEXT, ampacidad_a REAL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (fases, kva)) WITHOUT ROWID;
CREATE TABLE pararrayos (kv_sistema TEXT PRIMARY KEY, kv_nominal REAL, mcov_kv REAL, descarga_min_kv REAL, descarga_max_kv REAL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;

-- Dimensionamiento mecánico
CREATE TABLE conductores (clave TEXT PRIMARY KEY, calibre TEXT NOT NULL, tipo TEXT, seccion_al_mm2 REAL, seccion_total_mm2 REAL, diametro_mm REAL,
  peso_kg_km REAL, rotura_kg REAL, resistencia_20c_ohm_km REAL, corriente_a REAL, documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE postes (material TEXT, forma TEXT, altura_m REAL, rotura_kg REAL, factor_seguridad REAL, empotramiento_m REAL, autosoportante INTEGER,
  codigo_eeq TEXT PRIMARY KEY, documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE cimentacion_autosoportante (suelo TEXT PRIMARY KEY, compresibilidad_kg_cm3 REAL, lado_a_cm REAL, lado_b_cm REAL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE hipotesis_1980 (estado TEXT PRIMARY KEY, sierra_c REAL, costa_c REAL, viento_kg_m2 REAL, tension_max_pct_rotura REAL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE tensores_tipo (codigo TEXT PRIMARY KEY, nombre TEXT, uso TEXT, cable_3_8 TEXT) WITHOUT ROWID;
CREATE TABLE tensores_carga (tipo_1974 TEXT, calibre TEXT, angulo REAL, tiro_tensor_kg REAL, carga_poste_kg REAL,
  documento TEXT REFERENCES documentos(id), pagina INTEGER);
CREATE TABLE tensores_cable (aplicacion TEXT, calibre TEXT, cables_y_varillas TEXT, documento TEXT REFERENCES documentos(id), pagina INTEGER);
CREATE TABLE aisladores_1980 (kv TEXT PRIMARY KEY, pin TEXT, cadena TEXT, documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE distancias_seguridad (sentido TEXT, lugar TEXT, bajo_voltaje_m REAL, medio_voltaje_m REAL, documento TEXT REFERENCES documentos(id), pagina INTEGER);
CREATE TABLE observaciones (tema TEXT PRIMARY KEY, texto TEXT NOT NULL, documento TEXT REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;

-- Redes soterradas. Las filas de la norma NEC llevan artículo en vez de página.
CREATE TABLE soterradas_unidades (
  codigo TEXT PRIMARY KEY, codigo_up TEXT, tipo TEXT NOT NULL CHECK (tipo IN ('banco', 'pozo', 'camara')), fuente TEXT NOT NULL,
  configuracion TEXT NOT NULL,             -- filas x columnas y letra del ducto: 2x3B, (1x2C+2x2B)
  lugar TEXT, uso TEXT, descripcion TEXT NOT NULL, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER,
  documento_materiales TEXT REFERENCES documentos(id), pagina_materiales INTEGER
) WITHOUT ROWID;
-- En los bancos la cantidad es por metro; en pozos y cámaras, por unidad. NULL: depende del diseño.
CREATE TABLE soterradas_materiales (
  unidad TEXT NOT NULL REFERENCES soterradas_unidades(codigo), tipo TEXT NOT NULL CHECK (tipo IN ('principal', 'sustitutivo')), referencia TEXT,
  descripcion TEXT NOT NULL, cantidad REAL, medida TEXT NOT NULL, nota TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER
);
CREATE INDEX soterradas_materiales_u ON soterradas_materiales (unidad);
CREATE TABLE soterradas_ductos (letra TEXT PRIMARY KEY, nominal_mm REAL NOT NULL, uso TEXT, exterior_min_mm REAL, exterior_max_mm REAL, interior_min_mm REAL,
  documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE soterradas_conductores_por_ducto (fuente TEXT, instalacion TEXT CHECK (instalacion IN ('canalizacion', 'transicion')), nivel TEXT CHECK (nivel IN ('MV', 'BV', 'AP')),
  calibre TEXT, conductores INTEGER NOT NULL, ducto_mm REAL NOT NULL, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (fuente, instalacion, nivel, calibre)) WITHOUT ROWID;
-- diametro_de: 'norma' o 'suma de mínimos' (los cables de 25 kV no traen diámetro exterior).
CREATE TABLE soterradas_cables (nivel TEXT, material TEXT, calibre TEXT, aislamiento TEXT, kv REAL, diametro_exterior_mm REAL NOT NULL, diametro_de TEXT NOT NULL,
  corriente_a REAL, condicion TEXT, corriente_ducto_a REAL, codigo_eeq TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (nivel, material, calibre)) WITHOUT ROWID;
CREATE TABLE soterradas_profundidad (norma TEXT, lugar TEXT, metodo TEXT, kv_max REAL, profundidad_m REAL NOT NULL, nota TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER, articulo TEXT);
CREATE TABLE soterradas_pozos (fuente TEXT, tipo TEXT, largo_m REAL, ancho_m REAL, profundidad_m REAL, alumbrado INTEGER, bajo_voltaje INTEGER, medio_voltaje INTEGER,
  aplicacion TEXT, tapa TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (fuente, tipo)) WITHOUT ROWID;
CREATE TABLE soterradas_tapas (lugar TEXT PRIMARY KEY, carga_kn REAL NOT NULL, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
-- Cada medida interior es la suma de sus partes: cm fijos o una medida del equipo.
CREATE TABLE soterradas_camaras (modelo TEXT, eje TEXT, orden INTEGER, concepto TEXT NOT NULL, cm REAL, equipo TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER, PRIMARY KEY (modelo, eje, orden),
  CHECK ((cm IS NULL) <> (equipo IS NULL))) WITHOUT ROWID;
CREATE TABLE soterradas_ventilacion (kva_desde REAL, kva_hasta REAL PRIMARY KEY, area_neta_m2 REAL, pozo_largo_m REAL, pozo_ancho_m REAL, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE soterradas_espacio_trabajo (voltios_desde REAL, voltios_hasta REAL, condicion INTEGER, profundidad_m REAL, articulo_nec TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER,
  PRIMARY KEY (voltios_desde, condicion)) WITHOUT ROWID;
CREATE TABLE soterradas_malla_tierra (material TEXT, alimentador_mas_de TEXT, alimentador_hasta TEXT, malla_cobre TEXT, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER);
CREATE TABLE soterradas_equipos (codigo_up TEXT PRIMARY KEY, unidad TEXT NOT NULL, grupo TEXT, descripcion TEXT NOT NULL, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER) WITHOUT ROWID;
CREATE TABLE soterradas_reglas (id INTEGER PRIMARY KEY, tema TEXT NOT NULL, fuente TEXT NOT NULL, texto TEXT NOT NULL, documento TEXT NOT NULL REFERENCES documentos(id), pagina INTEGER, articulo TEXT);
CREATE TABLE catalogo (tabla TEXT PRIMARY KEY, tema TEXT NOT NULL, descripcion TEXT NOT NULL) WITHOUT ROWID;

-- Texto completo, sin distinguir tildes ni mayúsculas.
CREATE VIRTUAL TABLE buscador USING fts5 (tipo, clave UNINDEXED, titulo, texto, tokenize = 'unicode61 remove_diacritics 2', prefix = '2 3');

-- Vistas para las preguntas frecuentes
CREATE VIEW v_materiales AS
  SELECT e.codigo, l.unidad_construccion, l.tipo, l.referencia, m.descripcion, m.categoria, l.cantidad, l.unidad, d.url
  FROM lista_materiales l JOIN materiales m ON m.id = l.material_id JOIN documentos d ON d.id = l.unidad_construccion
  LEFT JOIN estructuras e ON l.unidad_construccion IN (e.unidad_construccion, e.unidad_13kv) AND e.fuente = 'MINISTERIO';
CREATE VIEW v_limites AS
  SELECT e.codigo, e.fuente, e.nombre, l.calibre, l.kv, l.neutro, l.vano_min_m, l.vano_max_m, l.angulo_min, l.angulo_max, l.nota,
    d.url || CASE WHEN l.pagina IS NULL THEN '' ELSE '#page=' || l.pagina END AS enlace
  FROM limites l JOIN estructuras e ON e.id = l.estructura_id JOIN documentos d ON d.id = l.documento;
CREATE VIEW v_despiece AS
  SELECT e.codigo, p.pieza, m.descripcion, count(*) AS piezas FROM despiece p JOIN estructuras e ON e.id = p.estructura_id
  LEFT JOIN materiales m ON m.id = p.material_id GROUP BY e.codigo, p.pieza, p.material_id;
