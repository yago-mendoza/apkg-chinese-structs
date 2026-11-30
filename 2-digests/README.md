# 2-digests

El log de cada lote (`summary-<lote>.md`), escrito por el agente al procesarlo: qué entró, qué no y por qué, correcciones y reorganizaciones. Es el análisis de ese lote; la base de conocimiento está en `3-data/`.

No se reescribe. Si algo se corrige después, el cambio va a `3-data/` y aquí se añade al final una línea en «Cambios posteriores» con la fecha. Junto a cada log, la ficha de control del lote (`control-<lote>.md`): la hoja de cierre, sin preguntas (qué entró, qué se decidió y con qué criterio, qué correcciones se aplicaron). Para opinar sobre un lote: el grupo de chino, con el código de la tarjeta.

`state.md` es otra cosa: el estado vivo (nivel, clases, método, avisos y decisiones abiertas), que el agente reescribe en cada lote. Cada punto enlaza al log, a la ficha de control o al apunte archivado de donde sale, para ir a lo profundo cuando haga falta. Reglas: `docs/design.md`, «Log, ficha de control y estado».
