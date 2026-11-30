# settings

Los ajustes del flujo de un lote, legibles por máquina. `pipeline.json` es la fuente única de las normas como ajustes: la página de ajustes del chino en GGUF.OS la dibuja y el agente del lote arma sus instrucciones con ella. `docs/norms.md` la refleja en tablas; la regla entera vive en su documento (`docs/goal.md`, `docs/design.md`, `docs/owner.md`) y por qué es así, en `docs/decisions.md`.

- `groups`: los apartados de la página, en el orden del flujo (`order`).
- `settings`: cada ajuste con `id` (fijo, en inglés y kebab-case; el mismo de `docs/norms.md`), `group`, `title` y `explain` (qué hace y por qué importa, en una o dos frases), `type` (`toggle`, `choice`, `number` u `order`), `default` (el recomendado para un mazo nuevo) y `value` (el vigente en este mazo).
- `choice`: `options`, cada una con `value`, `label` y `effect`. `order`: `items` (una lista que se arrastra), cada uno con `value`, `label` y `effect`; `value` es la lista en su orden.
- `promptFragment`: la frase que llevan las instrucciones del agente para cada valor. En un interruptor, las claves `"true"` y `"false"`; en una elección, el `value` de cada opción; en un número o un orden, la clave `"*"`, con `{value}` o `{items}` sustituidos.
- `enforcedBy`: qué lo aplica, el símbolo de `anki.py` o «criterio del agente»; «pendiente» o «sin aplicar» si el código aún no lo hace. `deterministic`: `true` si el código lo aplica siempre igual, `false` si depende del criterio del agente.
- `answer`: de dónde sale su valor, si lo fijó una respuesta del dueño.

Cambiar un valor aquí es cambiar la norma: se cambia también su documento y su fila de `docs/norms.md`, con su entrada en `docs/decisions.md`. Hoy el código no lee los valores de este archivo (salvo `check`, que lo valida); el agente sí, al armar el lote.
