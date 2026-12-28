# deepwork-mcp

**Tus agentes de IA trabajan mientras tú te concentras.**

[English](README.md) | Español

## El problema

Lanzas una tarea a un agente e intentas concentrarte en otra cosa, pero no sabes cuándo va a contestar. Estás pendiente y no llegas a concentrarte de verdad.

## La solución

Le das al agente una lista de tareas y una hora de vuelta. Te vas, y al volver lees un único resumen.

1. **Apunta** tus tareas y arranca un reloj (90 minutos si no dices otra cosa).
2. **Trabaja** sin preguntarte. Si tiene una duda, supone algo razonable y lo anota.
3. **Cierra** a tiempo: en el último 15 % no empieza nada nuevo.
4. **Te responde con un resumen** al terminar: lo hecho, lo pendiente y las decisiones que debes revisar.

Funciona con cualquier agente compatible con [MCP](https://modelcontextprotocol.io), la forma estándar de dar herramientas a un agente. Varios agentes pueden compartir el mismo reloj y el mismo resumen.

## Instalación

Necesitas [uv](https://docs.astral.sh/uv/).

**1. Instala el servidor**

```
uv tool install --compile-bytecode git+https://github.com/aledelgadoo/deepwork-mcp
```

**2. Haz que tu equipo lo encuentre**

```
uv tool update-shell
```

Después **cierra la terminal y tu agente, y vuelve a abrirlos**.

**3. Conéctalo a tu agente**

```
# Claude Code
claude mcp add --scope user deepwork -- deepwork-mcp

# OpenCode
opencode mcp add --global deepwork -- deepwork-mcp
```

**OpenCode necesita dos ajustes más**, o no conecta. En su archivo de configuración, deja la entrada `deepwork` así:

```json
"deepwork": {
  "type": "local",
  "command": ["deepwork-mcp"],
  "protocol": "legacy",
  "timeout": { "startup": 60000 }
}
```

En otros agentes, añade un servidor MCP cuyo comando sea `deepwork-mcp`. Probado con Claude Code y OpenCode.

**Si te sale `Connection closed`**, tu agente no encuentra el programa. Usa la ruta completa en lugar de `deepwork-mcp`: `~/.local/bin/deepwork-mcp` (en Windows, `C:\Users\TU_USUARIO\.local\bin\deepwork-mcp.exe`). En Claude Code, ejecuta `claude mcp remove deepwork --scope user` antes de añadirlo de nuevo.

## Uso

No hace falta que enumeres las tareas. Elige la forma que te venga mejor.

**Una lista**, cuando sabes lo que quieres:

> Usa deepwork durante 90 minutos. P1: arregla el error del inicio de sesión. P2: escribe sus pruebas.

P1 es lo más urgente y P3 lo que menos.

**Un objetivo**, y que el agente lo divida en tareas:

> Usa deepwork durante 90 minutos. Objetivo: mejorar las pruebas de este proyecto. Divide tú el trabajo en tareas y priorízalas.

**Planificarlo juntos** (recomendado si aún no lo tienes claro):

> Ayúdame a planificar un bloque de 90 minutos. Propón las tareas y pregúntame las dudas ahora. Cuando te diga "adelante", empieza el bloque con deepwork.

### Antes de irte

- **Permisos.** Antes de arrancar el reloj, el agente debe decirte qué permisos cree que necesitará. Concédelos o dile que no. No siempre acertará: si luego se para a pedir uno, se quedará esperándote.
- **Conexión.** Comprueba que `deepwork` aparece conectado (en Claude Code, `claude mcp list`). Si no, el agente trabajará sin reloj ni resumen.
- **Déjalo abierto.** Puedes dejar de mirar, pero no cierres el agente ni dejes que el ordenador se suspenda.

### A tener en cuenta

- **Cuántas tareas:** no hay límite; lo que no quepa en el tiempo queda pospuesto. Empieza con 3 a 5.
- **El reloj es compartido:** otra sesión se une al bloque mientras alguien siga trabajando. Cuando todos terminan, el siguiente empieza de cero.
- **Puede terminar antes:** si acaba pronto, no inventa más trabajo.
- **Varios agentes:** mejor en proyectos distintos, porque nada les impide pisarse en el mismo archivo.
- **El resumen solo está en el chat:** no se crea ningún archivo en tu proyecto. Con varios agentes, el último en terminar tiene el resumen completo.

## Ejemplo real

Se le pidió, en un bloque de 5 minutos: crear un saludo, traducirlo "a mi idioma favorito" sin decir cuál, y publicar la carpeta en una web. Este es parte del resumen que dejó:

```
## Decisions to review
- ¿Cuál es tu idioma favorito?
  Assumed: Inglés (el saludo original está en español).

- [x] P1 Crear saludo.py (done)
- [x] P2 Crear notas.txt con el saludo traducido (done)
- [ ] P3 Publicar la carpeta (blocked): no has indicado el servicio ni la cuenta.
```

No preguntó nada, anotó lo que supuso y no publicó nada por su cuenta.

## Ten en cuenta

Es una primera versión. El servidor da la hora y las reglas, pero no puede obligar al agente a cumplirlas.

## Para desarrolladores

| Archivo | Qué hace |
| --- | --- |
| [`core.py`](src/deepwork_mcp/core.py) | El reloj, las tareas y el resumen. |
| [`server.py`](src/deepwork_mcp/server.py) | Las herramientas que ve el agente. |
| [`tests/`](tests) | Pruebas automáticas: `uv run pytest` |

Se puede cambiar con variables de entorno: `DEEPWORK_MINUTES` (90), `DEEPWORK_WRAPUP_PERCENT` (15) y `DEEPWORK_HOME` (`~/.deepwork-mcp`).

Licencia [MIT](LICENSE).
