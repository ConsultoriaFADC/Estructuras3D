# Relevo — 2026-12-08 00:00

## Dónde está el trabajo
- Rama de trabajo: todo en `main` · último commit: `817cf9a` Fix output path (bin\x64\Debug\...) and copy test.SCR to output
- PR abiertos: ninguno.

## Qué se hizo en esta sesión
- Creado el repositorio y subida la solución inicial `CabinaElectrica3D.slnx` desde el PC Windows del usuario.
- `UI/CabinaPalette.xaml`: quitado `LetterSpacing` (no existe en WPF, es de UWP/WinUI).
- `.csproj`: retargeteado de `net8.0-windows` a `net10.0-windows` (las DLL de AutoCAD 2027 en `Resource/Referencias/2027/inc` exigen `.NETCoreApp v10.0`); `AcadInstallPath` por defecto actualizado a `AutoCAD 2027`.
- `Core/Builders/Elements/CasetaBuilder.cs`: `ventZOffsetHigh` no podía ser `const` (dependía de `_p.Height`, no es constante de compilación) — pasado a variable normal; quitado el método auxiliar `_p_Height()` que ya no se usaba.
- `Core/Builders/Elements/InstallationsBuilder.cs`: `trayLayer` estaba mal tipado como `double`, debía ser `string` (CS0029).
- Resuelto dos veces un conflicto de merge mal cerrado en el `.csproj` (quedaron marcadores `<<<<<<<` sin quitar tras un `git stash pop` del usuario) — causaba errores de compilación confusos no relacionados con el conflicto real.
- `Properties/launchSettings.json` y `test.SCR`: corregida la ruta de salida del build. Con `<Platforms>x64</Platforms>`, MSBuild usa `bin\x64\<Config>\<TFM>\`, no `bin\<Config>\<TFM>\<RID>\` (se había asumido mal al principio).
- `test.SCR`: el `NETLOAD` apuntaba a `Proyecto.dll` (no existe); corregido a `CabinaElectrica3D.dll` (el `AssemblyName` real).
- `.csproj`: agregado `<None Include="test.SCR"><CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory></None>` — antes nunca se copiaba a la carpeta de salida, por eso el perfil de depuración no lo encontraba.

## En curso / a medias
- El usuario estaba a punto de probar el flujo completo en su PC Windows (ARM64): F5 con "Perfil 1" → AutoCAD abre, corre `test.SCR` → escribir `CABINA` en la consola → generar la cabina con la paleta. **No llegó a confirmar si ese ciclo completo funciona** — la conversación se desvió a configurar Blender antes de esa prueba final.

## Pendiente del usuario
- Confirmar que `test.SCR` encuentra el archivo y hace `NETLOAD` correctamente tras los últimos fixes de ruta.
- Confirmar que el comando `CABINA` abre la paleta y que "Generar" produce la geometría 3D esperada (caseta, transformador, celdas MT, cuadro BT, acometida, instalaciones) sin errores en la consola de AutoCAD.

## Siguiente paso
- Pedirle al usuario que corra el flujo de prueba de arriba y reporte el resultado (o el error exacto, con archivo/línea si es de compilación).

## Decisiones y aprendizajes
- La máquina de desarrollo de este proyecto es un **PC Windows ARM64** (no x64) — relevante si se vuelve a tocar el tema de `uv`/herramientas Python en esa máquina (`cryptography` no tiene wheel para `win-arm64`, hay que forzar un intérprete x64 emulado).
- El usuario prueba a mano en Visual Studio/AutoCAD; espera su confirmación explícita antes de asumir que algo quedó resuelto.
- Proyecto hermano: `consultoriafadc/cabina-blender` — mismo modelo de dominio (caseta, transformador, celdas MT, cuadro BT, acometida, instalaciones), reescrito en Python/`bpy` para Blender, pensado para que Claude lo controle en vivo vía el conector MCP "MCP for Blender". Ver su propio `.claude/relevo.md`.
