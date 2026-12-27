# Plan de deepwork-mcp

## Objetivo

Que puedas lanzar trabajo a tus agentes, concentrarte durante un bloque y volver a una hora fija a leer un único resumen. Debe servir con cualquier agente compatible con MCP y ser fácil de instalar para otras personas.

## Decisiones

| Tema | Decisión |
| --- | --- |
| Compatibilidad | Todo lo esencial funciona solo con MCP. Lo específico de un agente (hooks) es un extra opcional. |
| Agentes | Varias sesiones o proyectos comparten un bloque y un reloj. |
| Duración | 90 minutos por defecto, configurable. |
| Cierre | El último 15 % (configurable) es para terminar lo abierto. No se corta al agente. |
| Tareas | De cualquier tipo, con prioridad P1, P2 o P3. |
| Stack | Python, FastMCP y uv. Estado en SQLite (incluido en Python). |
| Idioma | Código y README en inglés, con README en español. |
| Licencia | MIT. |

## Cómo funciona

- Cada respuesta de cualquier herramienta incluye los minutos restantes, la fase y qué hacer ahora. Así el agente sigue el reloj sin necesitar hooks.
- El estado se guarda en una carpeta del usuario, para que todos los agentes vean el mismo bloque.
- La fase se calcula a partir de la hora: `IDLE`, `WORKING`, `WRAP_UP`, `FINISHED`.
- `DIGEST.md` se actualiza con cada cambio, no solo al final. Si un agente se cuelga, el resumen sigue ahí.
- Las suposiciones solo valen para acciones reversibles. Borrar, publicar o gastar se pospone.

## Herramientas

| Herramienta | Qué hace |
| --- | --- |
| `start_block` | Abre un bloque, o se une al que está en marcha, y añade tareas. |
| `check_clock` | Devuelve minutos restantes, fase y tareas pendientes. |
| `update_task` | Marca una tarea como hecha, bloqueada o pospuesta. |
| `queue_question` | Guarda una duda y la suposición tomada. |
| `finish_block` | Cierra la parte de este agente. El bloque termina cuando cierran todos o se acaba el tiempo y se pide cerrar. |

## Fases

1. **Núcleo:** reloj, estados, tareas y resumen, con pruebas.
2. **Servidor MCP:** las 5 herramientas y el prompt con las reglas.
3. **Prueba real:** un bloque corto en Claude Code y en al menos otro agente.
4. **Publicación:** README con instalación por agente y guía de permisos, licencia, pruebas automáticas en GitHub y paquete instalable con `uvx`.
5. **Extras:** hooks para Claude Code, notificación al cerrar y ramas de Git.

Las fases 1 a 4 forman la primera versión.
