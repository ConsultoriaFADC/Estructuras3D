---
name: relevo
description: Cierra la sesión dejando el estado del trabajo en el repositorio para que otra sesión (de esta u otra cuenta de Claude) lo retome con /retomar. Escribe .claude/relevo.md y lo sube. Úsala solo cuando el usuario pida cerrar, «hacer el relevo», «guardar dónde quedamos» o cambiar de cuenta.
---

# /relevo — dejar el trabajo listo para otra sesión

Lo que no esté en GitHub **no llega** a la otra cuenta. Esta skill deja por escrito, en el repositorio, lo que la siguiente sesión necesita saber, y lo sube.

## Pasos (en este orden)

1. **Ver el estado.** `git status --short --branch` y `git log --oneline -10`.
2. **Cambios sin commit.** Si hay, enséñaselos al usuario y pregúntale si se suben (en un commit propio, antes del relevo) o se quedan fuera. Si se quedan fuera, anótalo en el relevo: no viajarán.
3. **Commits sin subir.** Si la rama tiene commits por delante de su remota, súbelos (`git push -u origin <rama>`).
4. **Reunir lo que no está en git**: qué se hizo en esta conversación, qué le falta probar al usuario en AutoCAD/Blender y no ha confirmado, decisiones que tomó, trampas nuevas descubiertas, y el siguiente paso acordado.
5. **Escribir `.claude/relevo.md`** con exactamente estas secciones (sustituye el archivo entero):

   ```markdown
   # Relevo — <AAAA-MM-DD HH:MM>
   ## Dónde está el trabajo
   - Rama de trabajo: <claude/...> (o «todo en main») · último commit: <hash corto> <título>
   ## Qué se hizo en esta sesión
   - <una línea por cambio>
   ## En curso / a medias
   - <qué quedó sin terminar y en qué punto exacto> (o «nada»)
   ## Pendiente del usuario
   - <pruebas en AutoCAD/Blender sin confirmar, decisiones pendientes> (o «nada»)
   ## Siguiente paso
   - <lo primero que debe hacer la próxima sesión>
   ## Decisiones y aprendizajes
   - <decisiones del usuario y trampas nuevas que aún no estén en CLAUDE.md>
   ```

   - Sin datos personales, sin secretos.
   - Hechos comprobados, no suposiciones: si algo no se verificó, escríbelo así.
   - Si una trampa nueva es de las que se repiten, añádela también a `CLAUDE.md` (sección «Trampas»).
6. **Subir.** Commit de `.claude/relevo.md` (y `CLAUDE.md` si lo cambiaste), mensaje `Relevo: <resumen en una línea>`, en la rama de trabajo. Si estás en `main`, usa `git checkout -B claude/relevo` y nunca empujes directo a `main`. Sube con `git push -u origin <rama>`.
7. **Decirle al usuario**, en dos líneas: dónde quedó el relevo (rama y commit) y qué hacer en la otra cuenta: «abre una sesión de Claude Code con este repositorio y escribe `/retomar`».

## Reglas
- No abras PR ni fusiones para guardar el relevo: `/retomar` lo encuentra en cualquier rama.
- No reescribas el historial ni hagas force-push.
