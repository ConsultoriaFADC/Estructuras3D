# Revisión de seguridad (25 de diciembre de 2026)

La hizo el mismo asistente que construyó la base: **no es una revisión independiente ni reemplaza la de un profesional**, y pudo pasar cosas por alto.

## Estructuras y modelo 3D

| Hallazgo | Estado |
|---|---|
| **La base no decía que hace falta tensor.** 22 láminas del Ministerio y 23 de la EEQ lo ordenan. | Añadido: tabla `requisitos`, y aviso en `ficha`, `seleccionar`, el explorador y el 3D |
| **Puentes energizados demasiado cerca de herrajes a tierra** en el dibujo: 107 mm en 3BD, 120 en 3CD, 121 en 1BD y 133 en 1CD. | Redibujados. Distancia mínima medida ahora: 158 mm (atadura del aislador de punta a poste, dada por la lámina) |
| Tampoco constaban la fijación lateral en ángulo ni los amortiguadores en vanos de 300 m o más. | Añadidos en `requisitos` |
| Faltaba el vano máximo de 40 m en 1PR3 y 1PR4. | Añadido |
| Los límites de bajo voltaje citaban la hoja 1; están en la 2. | Corregido |
| **Cruceta de las estructuras terminales (3CR):** ver abajo. | **Pendiente: requiere cálculo de un profesional** |
| No se dibujan el tensor, la puesta a tierra ni el resto del poste. | Se avisa; no tome el dibujo como completo |

**Crucetas con tiro terminal.** Estimación propia para dos perfiles L 75 × 75 × 6 mm, con los conductores a 1,10 m del eje y tensión de 11 kg/mm² (INECEL 1980):

| Calibre | Tiro por conductor | Si cada perfil trabaja solo | Si trabajan como uno |
|---|---|---|---|
| 2 | 432 kg | 259 MPa | 31 MPa |
| 1/0 | 686 kg | 411 MPa | 49 MPa |
| 4/0 | 1 376 kg | 825 MPa | 99 MPa |

El acero estructural común fluye a unos 250 MPa. El valor real queda entre ambas columnas y depende de los pernos que unen los perfiles y de los tensores. Las propias láminas dejan el ancho de la cruceta a «los resultados de las pruebas mecánicas». Verifíquelo antes de usar 1/0 o mayor a esa tensión.

Las distancias se midieron sobre las mallas del modelo (puntos cada 20 a 35 mm), sin contar el perno que va dentro del aislador. No incluyen balanceo ni flecha del conductor.

## Redes soterradas

La sección predimensiona; no sustituye el diseño. Quedan fuera y los debe calcular un profesional:

- la corriente admisible con más de tres ductos cargados o con otras fuentes de calor;
- la tensión de halado del cable, el cortocircuito y la coordinación de protecciones;
- la estabilidad de la zanja y su entibado (con tráfico pesado pasa de 1,5 m de profundidad), el nivel freático y la losa de pozos y cámaras;
- la malla de tierra: solo se da el calibre y la resistencia máxima que pide la norma.

Donde la EEQ, el Ministerio y el NEC no coinciden, está anotado en `observaciones`. Los valores del NEC no se cotejaron con el libro oficial.

## Programa y datos

| Hallazgo | Estado |
|---|---|
| La orden `sql` permitía crear o abrir otros archivos con `ATTACH` y `VACUUM INTO`. | Bloqueado, con prueba |
| Un dato con `</script>` podría inyectar código en el explorador. | No había ninguno; ahora se neutraliza al generar, con prueba |
| Enlaces: los 479 son `https`. Sin contraseñas ni claves en los archivos ni en la historia de git. | Sin cambios |
| El programa no usa red ni bibliotecas externas. El explorador solo pide las tipografías a Google Fonts. | Sin cambios |

## Repositorio (decisiones del dueño)

- **Es público e incluye 16 DLL de AutoCAD** en `Resource/Referencias/2027/inc`. Revise si la licencia de Autodesk permite redistribuirlas. Lo prudente es quitarlas y apuntar `AcadInstallPath` a la instalación local; mientras sigan en la historia de git, seguirán siendo públicas.
- La rama `main` no está protegida: cualquiera con permiso de escritura puede cambiarla sin revisión.
- No hay archivo `LICENSE`: otros no tienen permiso claro para reutilizar el código.
