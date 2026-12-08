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

## Entorno y cómo probar
- Requiere Visual Studio en Windows con el SDK de **.NET 10**, y AutoCAD 2027 instalado (o las DLL vendored en `Resource/Referencias/2027/inc`, apuntadas por `AcadInstallPath` en el `.csproj`).
- Perfil de depuración **"Perfil 1"**: F5 abre AutoCAD 2027 y corre `test.SCR` (hace `NETLOAD` del plugin y abre `SG0.dwg`).
- En la consola de AutoCAD, escribir `CABINA` abre la paleta; ajustar parámetros y generar.
- No hay CI configurada; las pruebas son manuales en AutoCAD.

## Trampas que ya costaron tiempo
- El `TargetFramework` debe ser `net10.0-windows` (no `net8.0`): las DLL de AutoCAD 2027 (`acdbmgd.dll`, etc.) exigen `.NETCoreApp v10.0`.
- Con `<Platforms>x64</Platforms>` en el `.csproj`, la salida del build queda en `bin\x64\<Config>\<TFM>\`, **no** en `bin\<Config>\<TFM>\<RID>\`.
- `test.SCR` necesita `<CopyToOutputDirectory>` en el `.csproj` o nunca llega a la carpeta de salida (y el perfil de depuración falla con "no se puede encontrar el archivo").
- Nunca dejar marcadores de conflicto de git (`<<<<<<<`) sin resolver en el `.csproj`: es XML inválido y el build falla con errores confusos que no apuntan al conflicto.
- `LetterSpacing` no existe en WPF (es de UWP/WinUI) — no usarlo en XAML de `TextBlock`.
