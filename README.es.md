# deepwork-mcp

**Tus agentes trabajan mientras tú te concentras.**

[English](README.md) | Español

Conversar con un agente de IA en tiempo real obliga a esperar respuestas impredecibles, y esa espera rompe la concentración. `deepwork-mcp` es un servidor MCP que le da la vuelta: entregas un lote de tareas, cierras la ventana y vuelves a una hora fija a leer un único resumen.

- **Un reloj de verdad.** Los agentes no perciben el tiempo. Cada respuesta les dice cuánto queda.
- **Sin interrupciones.** En vez de preguntarte, el agente anota la duda y la suposición que ha tomado, y sigue.
- **Un bloque, varios agentes.** Varias sesiones o proyectos comparten reloj y resumen.
- **Un resumen que no se pierde.** `DIGEST.md` se actualiza con cada cambio, así que existe aunque un agente se cuelgue.

> Estado: primera versión (0.1). Tiene pruebas automáticas; todavía no se ha probado a fondo con agentes reales.

## Requisitos

[uv](https://docs.astral.sh/uv/) y un agente compatible con MCP.

## Instalación

Instala el servidor una sola vez:

```
uv tool install --compile-bytecode git+https://github.com/aledelgadoo/deepwork-mcp
```

Si después tu terminal no encuentra `deepwork-mcp`, ejecuta esto y abre una terminal nueva:

```
uv tool update-shell
```

Después regístralo en tu agente.

**Claude Code**

```
claude mcp add --scope user deepwork -- deepwork-mcp
```

**OpenCode**

```
opencode mcp add --global deepwork -- deepwork-mcp
```

**Otros agentes (archivo JSON `mcpServers`)**

```json
{
  "mcpServers": {
    "deepwork": {
      "command": "deepwork-mcp"
    }
  }
}
```

Para actualizar:

```
uv tool upgrade deepwork-mcp
```

### Comprueba la conexión antes de irte

Asegúrate de que tu agente muestra `deepwork` como conectado (en Claude Code, `claude mcp list` o `/mcp`). Si no conecta, el agente trabajará **sin reloj y sin resumen**. El servidor tarda unos segundos en arrancar; en un equipo lento, amplía el tiempo de espera de tu agente (en Claude Code, la variable de entorno `MCP_TIMEOUT`, en milisegundos).

## Uso

Dile a tu agente:

> Usa deepwork para un bloque de 90 minutos. P1: arregla el error del inicio de sesión. P2: escribe sus pruebas. P3: actualiza la documentación.

Si tu agente admite prompts de MCP, puedes usar el prompt `deep_work`.

**Antes de irte**, permite en tu agente las herramientas de `deepwork` y las que necesiten tus tareas. Un agente esperando un permiso está parado, y este servidor no puede contestar por ti.

Puedes ver [un ejemplo real paso a paso](docs/ejemplo.md).

## Herramientas

| Herramienta | Qué hace |
| --- | --- |
| `start_block` | Abre un bloque, o se une al que está en marcha, y añade tareas. |
| `check_clock` | Minutos restantes, fase y tareas pendientes. |
| `update_task` | Marca una tarea como hecha, bloqueada o pospuesta. |
| `queue_question` | Guarda una duda y la suposición tomada. |
| `finish_block` | Cierra la parte del agente y devuelve el resumen. |

Un bloque pasa por `IDLE` → `WORKING` → `WRAP_UP` (último 15 %, sin tareas nuevas) → `FINISHED`.

## Configuración

| Variable de entorno | Valor inicial | Significado |
| --- | --- | --- |
| `DEEPWORK_MINUTES` | `90` | Duración del bloque. |
| `DEEPWORK_WRAPUP_PERCENT` | `15` | Parte del bloque reservada para cerrar. |
| `DEEPWORK_HOME` | `~/.deepwork-mcp` | Dónde se guardan el estado y los resúmenes. |

## Límites

Un servidor MCP solo contesta cuando lo llaman. No puede despertar a un agente, detenerlo ni obligarle a seguir: las reglas que envía son instrucciones que se espera que el agente cumpla.

## Desarrollo

```
uv sync
uv run pytest
```

## Licencia

[MIT](LICENSE)
