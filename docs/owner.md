# Notas del dueño

Configuración y decisiones propias de este mazo (Yago Mendoza). Nada secreto: el repositorio es público y las claves nunca entran aquí. Quien use el sistema con sus propios apuntes sustituye este archivo por el suyo. Aquí van los valores vigentes y cómo está montado el entorno; el porqué de cada decisión, en `docs/decisions.md`; lo que depende de quién aprende, en `docs/goal.md`.

## Quién estudia y cómo

- Objetivo, nivel y forma de estudiar: `docs/goal.md` (ahí se usan para decidir el contenido).
- **Su única entrada es el grupo de chino de WhatsApp, en texto.** Lo que escribe ahí y lo que pega o reenvía llega a `1-inbox/` como `wa-<fecha>-<hora>.md`, con «Notas de Yago» y «Material citado»; lo deja allí el orquestador de GGUF.OS. Por ese mismo chat manda sus correcciones, con el código de la tarjeta. No pone fotos (no se transcriben) y no son entrada los materiales de clase de Drive ni las grabaciones de clase: sus herramientas siguen en el repositorio, apagadas (`docs/norms.md`, «Entrada»).
- Escribe con teclado chino en el móvil (pinyin con tildes o hanzi) y estudia el mazo padre entero, mezclado: las nuevas ya salen en orden (lo de clase primero, con lo que ya ha visto en tarjetas estudiadas a su lado, y después nivel a nivel; `docs/goal.md`). Sus otros mazos de Anki: regla en `AGENTS.md`.

## Entorno

- Proyecto en `C:\Users\yagom\dev\SCADA.GGUF\apkg-chinese-structs`, Python en `.venv`, Windows.
- Grabaciones de clase (`tools/class_audio.py`; entrada retirada, se conserva por si vuelve): entorno aparte `.venv-audio` con Python 3.13 (`py -3.13 -m venv .venv-audio`, luego `pip install -r tools/requirements-audio.txt`). PyAV fijado en 18.1.0 porque Smart App Control de Windows bloquea la DLL de la 19.0.0. La primera vez descarga los modelos (Whisper large-v3 y small en la caché de Hugging Face, unos 3,5 GB; la huella de voz en `.venv-audio/models/`). Todo en CPU: 4 trozos en paralelo, unos 40 minutos para una clase de 73.
- En Anki, el mazo vive dentro de la familia `🌐 Language` (desde el 2026-11-09; antes, en la carpeta `🀄 Chinese`), junto a los mazos de idiomas de YAGO que no son de este proyecto: su ruta completa es `DECK_NAME` en `anki.py` (`🌐 Language::🀄 Chino práctico`). Si se mueve en Anki, hay que cambiar `DECK_NAME` antes del siguiente `push`, o `push` lo devolverá a la ruta antigua.
- Anki desktop en este PC con AnkiConnect (`2055492159`) y sesión de AnkiWeb iniciada: `push` sincroniza y el móvil recibe los cambios al sincronizar.
- El complemento `chino_practico_order` (copia de `tools/anki-order`, en la carpeta de complementos de Anki): pone las nuevas en su orden. Si `push` dice que falta, copiarlo y reiniciar Anki.
- Azure AI Speech: recurso `apkg-chinese-structs`, región North Europe (West Europe no admitía clientes nuevos), nivel **S0**. Clave y región como variables de entorno del usuario de Windows (`AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`). La consola del agente puede arrancar sin ellas: en PowerShell se leen del ámbito de usuario con `[Environment]::GetEnvironmentVariable("AZURE_SPEECH_KEY","User")` (igual la región) antes de `anki.py audio`. La clave no se imprime nunca. Aviso de presupuesto recomendado: 1 € al mes en Cost Management → Budgets (Azure no permite un tope que corte el gasto en pago por uso). Solo se gasta al ejecutar `anki.py audio`: unos céntimos por lote.

## Lo que lo refleja en GGUF.OS

GGUF.OS (`C:\Users\yagom\dev\SCADA.GGUF`) enseña cómo está montado el mazo en tres sitios. Si cambia algo de cómo se estructura en Anki, se cambian en la misma sesión (regla en `AGENTS.md`):

- **App Chino › «Ajustes y mantenimiento» › «Ajustes que aplica el mazo»**: `app/chino/mantenimiento.mjs` lee de `anki.py` los límites (la línea `NEW_PER_DAY, REVIEWS_PER_DAY = …`, que no se parte), la retención, el paso entre tarjetas de una palabra (`STAGE_GAP`) y el orden de las nuevas (`MET_FIRST_ORDER`, `MET_SHARE`); `app/chino/chino.html` lo pinta. Un ajuste nuevo que deba verse ahí se añade a los dos.
- **Cockpit › la tarjeta del lote del chino (`worker:chino.batch`) › «Ajustes fijos que conviene recordar»**: la lista `fixed` en `model/tools/seed/hand.json`, de la que sale `model/cards/worker/chino.batch.json` (`node model/tools/build-cards.mjs`; `--check` dice si coinciden). Una fila por ajuste: FSRS, límites diarios, pasos, orden de los repasos, orden de las nuevas, voz.
- **El Plano** (`app/menu/plano/mundo/ak.js` y `app/menu/plano/hoja-anki.js`: el mazo, el complemento de orden, el lote): una línea en la bitácora con `apunta.mjs --hoja anki`; el dibujo se rehace solo cuando él lo pide.

## Decisiones

- Voz `zh-CN-YunyangNeural` (elegida escuchando muestras: clara y estable para fijar tonos); voces HD descartadas por ahora.
- Velocidad: -30 % en frases y -40 % en palabras sueltas, con 200 ms de silencio inicial.
- Ritmo: 40 nuevas y 300 repasos al día como límite de Anki; lo que abre de verdad, unas 40 nuevas al día (`STUDY_PACE`, con el que se calculan los días de cola; se vuelve a 30 si los repasos pasan de una hora o el «Otra vez», del 30 %). A 40 nuevas, los repasos rondan los 200 a 320 al día: si un día llegan al límite de 300, lo que sobra espera al siguiente; el límite se sube si pasa a menudo (historia en `docs/decisions.md`). Pasos de aprendizaje: una nueva vuelve al minuto y a los 10 minutos; una fallada, a los 10 minutos. Sin FSRS, lo aprendido se repasa al día siguiente («Fácil», a los 4 días); con FSRS, que es lo que está activo, los días de «Bien» y «Fácil» los decide FSRS con sus parámetros (con los del 21 de octubre, una nueva va a 1 día con «Bien» y a 2 con «Fácil», y luego crece según cómo la recuerda). Lo fallado vuelve al día siguiente. Primero los repasos y luego las nuevas; entre los repasos, primero lo que más se está olvidando. FSRS, con retención del 90 %: se activa a mano en Anki (Opciones del mazo → FSRS) y vale para toda la colección. Un día con ganas de más: Estudio personalizado → aumentar el límite de nuevas de hoy, sin tocar el límite fijo. Lotes: cuando YAGO los pide, sin costumbre fija. `STAGE_GAP` sigue a `STUDY_PACE`: los pasos de una palabra, un día de estudio aparte. Se cambia en `anki.py`, no a mano en Anki, porque `push` lo vuelve a fijar.
- FSRS optimizado: primera vez el 2026-10-21 (670 repasos), y lo repite el agente cada 10 lotes (el próximo, hacia el lote 022), con el móvil y el ordenador sincronizados antes, y la ficha de control lo dice. En Anki: Opciones del mazo → FSRS → «Optimize Current Preset» con el preset «🐉 Chino práctico» (nunca «Optimize All Presets», que toca los de otros mazos), «Reschedule cards on change» apagado, «Save» y sincronizar. `push` conserva los parámetros: solo vuelve a fijar la retención.
- No se corrige nada dentro de Anki: las correcciones van al grupo de chino, con el código de la tarjeta, y las aplica el lote siguiente.
- **Fase de pruebas: cerrada.** El progreso de Anki se conserva siempre; `push --reset` se niega (`TESTING_PHASE = False` en `anki.py`) y solo lo haría con `--force` si YAGO lo pide expresamente.
- `1-inbox/history/` se versiona: los apuntes no son privados.
- Licencia: MIT para el código y CC BY 4.0 para el contenido, con cita obligatoria y uso comercial permitido.

## Sincronizar sin perder nada

Al sincronizar, si la misma tarjeta cambió en dos sitios, Anki se queda con la versión modificada más tarde. Lo estudiado en el móvil y aún no sincronizado puede perderse si el agente sube el mazo entre medias.

- En el móvil, sincronización automática al abrir y al cerrar Anki (AnkiMobile: Preferencias → Sincronización; AnkiDroid: Ajustes → Sincronización); en el iPhone de YAGO no funciona. Y al terminar cada sesión, sincronizar a mano y esperar a que acabe.
- Antes de pedir un lote («procesa el inbox»), sincronizar el móvil. Mientras el agente trabaja, no estudiar en el móvil.
- **Pedir un lote es la confirmación de que el móvil está sincronizado**: YAGO sincroniza antes de pedirlo, siempre, así que el agente no vuelve a preguntar y pasa `--phone-synced` a `push` al acabar (sin él, `push` se niega). Si YAGO dice que estudió en el móvil mientras tanto, se espera a que sincronice (`docs/decisions.md`, 2026-10-16, 2026-10-19 y 2026-11-01).
- YAGO no usa Anki en el ordenador, nunca: el complemento de la web que manda el registro de estudio al sincronizar desde la ventana de Anki no llega a ejecutarse. Lo manda `anki.py` cada vez que sincroniza (`stats`, `push`).
- Cuando el agente termina (`push` sincroniza al empezar y al acabar), sincronizar el móvil antes de estudiar.
- Si Anki pide una sincronización completa, elegir la dirección con cuidado: descargar de AnkiWeb, salvo que se sepa que el dispositivo tiene lo más nuevo.

## Si algo falla

- **`push` dice que AnkiConnect no responde**: abrir Anki en el PC; si ya estaba abierto, cerrarlo del todo y reabrirlo (el complemento se carga al arrancar).
- **Sin sincronizar**: iniciar sesión en AnkiWeb desde el botón Sincronizar de Anki desktop.
- **El móvil muestra algo viejo, o va a empezar un lote**: ver «Sincronizar sin perder nada».
- **Un lote salió mal**: volver a la etiqueta del lote anterior (`lote-NNN`) y hacer `push` (ver «Lotes disruptivos» en `docs/design.md`).
- **`audio` falla**: comprobar las variables de entorno (reiniciar la terminal tras cambiarlas) y que el recurso de Azure sigue activo.
- **Pocas tarjetas azules un día**: Anki cuenta las nuevas ya empezadas hoy contra el límite; se puede ampliar solo para hoy (Estudio personalizado → aumentar el límite de nuevas de hoy) o pedirlo al agente.

## Mantenimiento

Cada 4 lotes (`MAINTENANCE_EVERY`) lo hace el agente, desde Anki en el PC, y la ficha de control lo dice:

- **Borrar los audios que ya no usa ninguna tarjeta**: en Anki desktop, Herramientas → Comprobar multimedia → Borrar no utilizados. Al cambiar o retirar tarjetas quedan audios huérfanos en la colección; no afecta a ninguna tarjeta ni a ningún progreso, y vale para toda la colección (solo borra lo que nada usa). Antes, sincronizar; después, sincronizar otra vez.
- **Comprobar la base de datos** (Herramientas → Comprobar base de datos) si Anki avisa de algo raro.

## Por comprobar en uso real

- Que el móvil conserva lo escrito entre anverso y reverso (si no, las tarjetas escritas quedan como autoevaluación).

Comprobado: el progreso se conserva al reimportar y al cambiar de subdeck (prueba en este Anki, ver `docs/decisions.md`, 2026-10-01).
