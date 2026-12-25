# CLAUDE.md — CabinaElectrica3D (plugin de AutoCAD, .NET 10 / WPF)

## Protocolo de relevo (sesiones y cuentas distintas)
- **Al empezar una sesión**, si el usuario no dice otra cosa, ejecuta la skill `/retomar`: lee el último `.claude/relevo.md` (esté en la rama que esté) y resume dónde quedó el trabajo. No cambies nada hasta que el usuario confirme.
- **Al terminar** o antes de cambiar de cuenta, el usuario pide `/relevo`: deja el estado en `.claude/relevo.md` y lo sube.
- El proyecto hermano es `consultoriafadc/cabina-blender` (mismo modelo de dominio, en Blender/Python) — si el relevo lo menciona, revísalo también.

## Qué es
Plugin de AutoCAD (WPF, `net10.0-windows`, AutoCAD 2027) que genera paramétricamente una cabina eléctrica de transformación: caseta, transformador, celdas MT, cuadro BT, acometida e instalaciones auxiliares. Se carga con `NETLOAD`. Comando de AutoCAD: `CABINA` (abre la paleta de configuración).

## Arquitectura
| Carpeta | Qué es |
|---|---|
| `Models/CabinaParameters.cs` | Records inmutables con todos los parámetros (por elemento) |
| `Core/Services/` | `LayerService` (capas AutoCAD), `SolidFactory` (primitivas: Box/Cylinder/Subtract) |
| `Core/Builders/Elements/*Builder.cs` | Un builder por elemento (Caseta, Transformador, CeldaMT, CuadroBT, Acometida, Installations) |
| `Core/Builders/CabinaOrchestrator.cs` | Pipeline: abre transacción, llama a cada builder en orden, confirma |
| `UI/` | Paleta WPF (`CabinaPalette.xaml`) + `ViewModels/CabinaViewModel.cs` |
| `Commands/CabinaElectricaCommand.cs` | Registra el comando `CABINA` y el `IExtensionApplication` |

## Base de normas (`normas/`)
Base SQLite con normas INECEL, del Ministerio y de la EEQ: estructuras, redes soterradas, equipos, dimensionamiento y despiece 3D. Independiente del plugin (Python puro; el `.csproj` no la compila) y **sí se puede ejecutar y probar en la nube**.
- Para cualquier pregunta de normas o dimensionamiento usa la skill `/normas`; el detalle está en `normas/README.md`.
- La fuente son los CSV de `normas/datos/` (mapa en `normas/datos/README.md`); `normas/inecel.db` se genera con `python3 normas/construir.py`; `normas/api/`, `normas/explorador.html` y `normas/soterradas.html`, con `python3 normas/exportar.py`. Otros repositorios leen esos archivos: no cambies nombres ni campos de `api/v1`. Pruebas: `python3 normas/probar.py`.
- Cada dato lleva documento y página. No añadas valores sin fuente.

## Entorno y cómo probar
- Requiere Visual Studio en Windows con el SDK de **.NET 10**, y AutoCAD 2027 instalado. Las DLL se toman de esa instalación; si está en otra carpeta, compile con `-p:AcadInstallPath="<ruta>"`. No se suben al repositorio: son de Autodesk.
- Perfil de depuración **"Perfil 1"**: F5 abre AutoCAD 2027 y corre `test.SCR` (hace `NETLOAD` del plugin y abre `SG0.dwg`).
- En la consola de AutoCAD, escribir `CABINA` abre la paleta; ajustar parámetros y generar.
- No hay CI configurada; las pruebas son manuales en AutoCAD.

## Trampas que ya costaron tiempo
- El `TargetFramework` debe ser `net10.0-windows` (no `net8.0`): las DLL de AutoCAD 2027 (`acdbmgd.dll`, etc.) exigen `.NETCoreApp v10.0`.
- Con `<Platforms>x64</Platforms>` en el `.csproj`, la salida del build queda en `bin\x64\<Config>\<TFM>\`, **no** en `bin\<Config>\<TFM>\<RID>\`.
- `test.SCR` necesita `<CopyToOutputDirectory>` en el `.csproj` o nunca llega a la carpeta de salida (y el perfil de depuración falla con "no se puede encontrar el archivo").
- Nunca dejar marcadores de conflicto de git (`<<<<<<<`) sin resolver en el `.csproj`: es XML inválido y el build falla con errores confusos que no apuntan al conflicto.
- `LetterSpacing` no existe en WPF (es de UWP/WinUI) — no usarlo en XAML de `TextBlock`.
