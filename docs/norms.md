# Normas del flujo, como interruptores

Las normas del flujo de un lote, cada una con un nombre fijo, para que una página de ajustes (los ajustes del chino en GGUF.OS) pueda encenderlas o apagarlas y el flujo se arme a partir de las que estén puestas.

**Qué va aquí y qué no.** Va el registro de interruptores: el nombre (`id`, en inglés y kebab-case; no se renombra nunca), el título, el valor por defecto, qué hace en una frase, en qué paso del flujo actúa y qué lo aplica hoy. No va la regla entera: vive en su documento (`docs/goal.md`, `docs/design.md`, `docs/owner.md`), que cada fila nombra; por qué existe, en `docs/decisions.md`. Al añadir o cambiar una norma se cambian su documento y su fila aquí.

**Cómo se lee.** «Por defecto» es el valor vigente en este mazo. «Lo aplica hoy» dice qué la hace cumplir: una función o constante de `anki.py`, «criterio» si la aplica el agente con la regla escrita, o **sin aplicar** si el código aún hace otra cosa (lo que falta, abajo, en «Cambios de código pendientes»). Hoy ningún interruptor se lee de un archivo de ajustes: el valor está fijo en el código o en la regla. **[pendiente]** Un archivo de ajustes que lean el código y el agente; hasta entonces, cambiar un valor es cambiar la regla, con su entrada en `docs/decisions.md`.

Pasos del flujo: los de `docs/design.md`, «Flujo de un lote»: 1 entrada · 2 correcciones · 3 integrar · 4 `use` · 5 comentarios · 6 decidir lo ambiguo · 7 tarjetas · 8 estructura · 8b lecciones · 9 log, ficha de control y estado · 10 audio, `push`, el progreso y el orden de nuevas · 11 cerrar.

## Entrada

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `input-chat-only` | Solo el grupo de chino | sí | La única entrada son los textos del grupo de chino de WhatsApp (`1-inbox/wa-*.md`, «Notas de Yago» y «Material citado»). | 1 | design «Flujo», paso 1; owner «Quién estudia» | criterio (`close-batch` archiva cualquier archivo del inbox) |
| `input-photos` | Transcribir fotos | no | Leer y transcribir imágenes de apuntes. Apagado, una imagen se ignora y la ficha de control lo dice. | 1 | design «Flujo», paso 1 | criterio |
| `input-class-materials` | Materiales de clase (Drive) | no | Revisar los materiales de clase pendientes y resolver sus ejercicios para sacar frases y vocabulario. | 1 | design «Flujo», paso 1 | `anki.py materials` existe; el flujo no lo llama |
| `input-class-recordings` | Grabaciones de clase | no | Transcribir la grabación de una clase y usarla de contexto. | 1, 11 | design «Grabaciones de clase (retirada)» | `tools/class_audio.py` existe; el flujo no lo llama (`close-batch` sigue sin cerrar con una grabación en el inbox) |

## Decidir y rendir cuentas

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `no-questions` | Sin preguntas | sí | Lo ambiguo se decide con los criterios escritos y la elección queda en la ficha de control; nunca se pregunta al que aprende. | 2–9 | design «Flujo», paso 6; goal «Cómo se le habla» | criterio; **sin aplicar** en el código (`write_review_doc` y `review_rules` aún hacen y exigen el review con «Sine qua non» y líneas «>») |
| `control-sheet` | Ficha de control | sí | Al cerrar, `2-digests/control-<lote>.md`, una hoja seca con sus apartados fijos, en lugar del review. | 9, 11 | design «Log, ficha de control y estado» | **sin aplicar** (el código escribe y comprueba `1-inbox/review-<lote>.md`) |
| `corrections-via-chat` | Correcciones por el chat | sí | Un código de tarjeta (#K7Q2M) con un comentario en el grupo de chino es una corrección que el lote aplica, al nivel que la resuelve. | 2 | design «Flujo», paso 2 | criterio; `lookup #código` (`card_code`, `cmd_lookup`) |

## Qué entra y qué tarjetas tiene

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `hsk-official-level` | Nivel oficial del HSK | sí | Una palabra de la lista del HSK 3.0 toma su nivel oficial; fuera de ella, uno estimado con su motivo. | 3 | design «Niveles» | `level_of`; `check` (error sin nivel) |
| `sentence-level-hardest-word` | Nivel de una frase: su palabra más difícil | sí | Una frase tiene el nivel de su palabra más alta, y no sale de ejemplo en una tarjeta de nivel inferior. | 3, 7 | design «Niveles» | `level_of`, `examples_for` |
| `card-level-hardest-target` | Nivel de una tarjeta: su objetivo más difícil | sí | Una tarjeta va al subdeck y al bloque de orden del nivel de su objetivo más difícil. | 7, 10 | design «Niveles» | `exercise_level` |
| `use-say-hear-read` | Tarjetas por `use` | sí | Decir, oír o leer (o descartar) decide qué tarjetas exige cada entrada y frase. | 4, 7 | design «Cobertura» | `required_cards`, `plan`, `check` (error si falta una) |
| `cards-for-formulas-only` | Tarjetas para las fórmulas | sí | Las fórmulas tienen tarjetas; un ejemplo, solo si el agente juzga que sirve por sí solo en la vida real; los demás, solo de ejemplo. | 3, 7 | design «Datos» (frases) | **sin aplicar**: `required_cards` no mira `kind` |
| `listen-only-challenges` | Oír, solo si es un reto | sí | Una frase pide tarjeta de oír si mezcla vocabulario y no es una fórmula hecha; si ya se dice, solo si es de clase. | 7 | design «Cobertura» | `listen_challenge`, `required_cards` |
| `max-cards-per-item` | Tope de tarjetas por palabra | sí, 6 | Pasar de 6 tarjetas por palabra pide un motivo (`accept_cards`). | 7 | goal «Cuánto y en qué proporción» | `cards_per_item`, `CARDS_PER_ITEM_MAX` (aviso) |
| `attic` | Desván | sí | Lo que no entra pero merece guardarse espera con sus notas y entra cuando algo lo despierta. | 3 | design «Desván» | `attic_awake`, `check`, `close-batch` |
| `hanzi-order-suggestions` | Huecos según el orden por hanzi | sí, solo propuesta | Cruza el mazo con el orden ideal de estudio por hanzi y propone las próximas palabras y los huecos gratis. | 9 | design «Niveles» (huecos y propuestas) | parcial: `orden_section` solo sale en el borrador del review de `plan --doc`, si existe el orden local; el flujo no ejecuta `anki.py orden` ni elige nada por él |

## La tarjeta por dentro

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `no-personal-content` | Nada personal | sí | Ni el nombre del que aprende (en ningún idioma) ni nada sobre él en tarjetas, mnemotecnias, notas, frases o referencias. | 5, 7 | design «Comentarios» (nada personal) | criterio; **sin aplicar** en el código |
| `mnemonic-every-item` | Mnemotecnia para todo | sí | Cada palabra y carácter nuevo, y cada antiguo que se toca, lleva una mnemotecnia sugerida, genérica y nunca personal. | 5, 7 | design «Comentarios» (mnemotecnia para todo); goal «Cómo se explica un carácter» | parcial: `needs_memory` solo avisa de los hanzi difíciles |
| `min-help-panels` | Ningún reverso vacío | sí, 2 | Toda tarjeta lleva al menos dos paneles de ayuda; una frase sin paneles propios muestra los de sus palabras más difíciles. | 7 | design «Tarjetas» (ningún reverso vacío) | parcial: `spread_mnemonics` (solo mnemotecnias de otras palabras, hasta `SPREAD_MAX`) |
| `short-gradable-answer` | Respuesta corta, explicación en un panel | sí | La respuesta de delante se puntúa de cabeza; el porqué va en un panel; ningún párrafo hace de respuesta. | 7 | design «Tarjetas»; goal «Una respuesta que se puede puntuar» | parcial: `check` avisa por encima de `ANSWER_MAX` solo en matices y situaciones; `answer_lines` parte la explicación |
| `no-line-diagrams` | Sin diagramas de línea | sí | Ninguna tarjeta dibuja la franja del día, la escala ni el eje de tiempo; lo que aclaraban va en las pistas y en un «Para entender». | 7 | design «Tarjetas» (sin diagramas de línea); goal «Cómo se practican las frases» | **sin aplicar**: `card_fields` dibuja `diagrams_html` (rango 8.6) |
| `no-pronunciation-theory` | Sin teoría de pronunciación | sí | Ninguna tarjeta ni reverso explica una regla de pronunciación; se practica de oído. | 7 | goal «El pinyin por delante» | `card_fields`, `required_cards` |
| `standard-mandarin-only` | Solo mandarín estándar | sí | El erhua del norte y las formas regionales se descartan. | 3 | goal «Cómo se practican las frases» | `standard_rules` (error) |
| `mnemonic-museum-link` | Mnemotecnia enlazada al museo | sí | El título de cada panel de mnemotecnia (la propia, las de otras palabras y la imagen para recordar de un carácter) enlaza al museo de mnemotecnias de la web, y al final lleva «Ver en el museo»; el panel entero no es un enlace. | 7 | design «Tarjetas» (reverso por importancia) | `museum_note`, `museum_link`, `character_lines` (`MUSEUM_URL`) |
| `tone-colors` | Colores por tono | sí | Cada sílaba y su hanzi, del color de su tono, solo donde se ve su pinyin. | 10 | design «Tarjetas» (colores por tono) | `tone_color` |

## Lecciones

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `lessons` | Libro de lecciones | sí | Las ideas del chino que no se traducen palabra por palabra, como un libro de texto ordenado por nivel HSK (`3-data/lessons.yaml`); cada lote cuelga lo nuevo de una lección o abre una. | 8b | design «Lecciones»; design «Flujo», paso 8b | `load_lessons`, `validate_lessons`, `lesson_book`, `export_lessons` (exportación: `lessons`, `lessonIndex`, `counts.lessons`) |
| `lesson-practice` | Cada lección, practicada | sí | Toda lección tiene al menos una tarjeta especial (calco, matiz, construir, comprensión) que la practica; las nuevas se escriben contra una lección, y las que no tienen ninguna van primero. | 7, 8b | design «Lecciones»; design «Flujo», paso 8b | `check` avisa (`validate_lessons`); criterio al escribirlas |
| `lessons-balance` | Lecciones anidadas y equilibradas | sí | Unidad › apartado › lección, unidades por tipo de idea y cada lección en un apartado; ninguna unidad del doble de la típica sin partir, ningún apartado de una sola lección, cada nivel repartido en varias unidades. El lote reparte cuando `check` avisa y lo apunta en la ficha de control. | 8b, 9 | design «Lecciones»; design «Flujo», paso 8b | `lessons_balance` (avisos en `check`); el reparto, criterio |
| `lesson-panel` | Panel «Lección» en el reverso | sí | Una tarjeta que comparte algo con una lección (estructura, grupo, entrada clave, frase) lleva su título, su idea y el enlace «Ver la lección» a la web; una sola lección, la más concreta. | 7 | design «Tarjetas» (reverso por importancia); design «Lecciones» | `card_lesson`, `lesson_panel`, `card_fields` (`LESSON_URL`) |

## El progreso no se pierde

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `progress-snapshot` | Foto y copia antes de importar | sí | `push` fotografía la programación de cada tarjeta del mazo y guarda una copia (la colección entera con Anki cerrado, el mazo con su progreso con Anki abierto) antes de importar; revisa el `.apkg` y se para si un GUID no sale del ID o un tipo de nota cambia de campos o plantillas. | 10 | design «Lotes disruptivos» | `progress_snapshot`, `backup_collection`, `import_preflight`; `push --dry-run` lo simula sin tocar Anki |
| `auto-restore` | Restaurar lo que se pierda | sí | Antes de sincronizar, `push` compara con la foto y devuelve a su programación lo que la perdió al importar o recolocar. | 10 | design «Lotes disruptivos» | `progress_regressions`, `restore_progress` |
| `stop-before-sync-if-lost` | No sincronizar si algo no vuelve | sí | Si una tarjeta no puede recuperar su programación, `push` se para sin sincronizar con AnkiWeb, y la ficha de control lo pone en «Lo que de verdad importa». | 10 | design «Lotes disruptivos»; design «Log, ficha de control y estado» | `progress_kept` |
| `full-sync-choose-download` | Sincronización completa: descargar | pauta | Si Anki pide una sincronización completa, se descarga de AnkiWeb, salvo que se sepa que el dispositivo tiene lo más nuevo. | 10 | owner «Sincronizar sin perder nada» | criterio (el código no elige la dirección: `import_preflight` se para antes de un cambio de esquema que la provocaría) |

## Orden de las nuevas

| id | Título | Por defecto | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `class-first-order` | Lo de clase primero | sí | Lo de clase sale antes que todo, sea del nivel que sea, por dos colas (7 de cada 10 de la clase más reciente hacia atrás, 3 de la más antigua hacia delante); después, el resto nivel a nivel. | 10 | goal «Qué entra y qué sale primero»; design «Niveles» | `class_queues`, `new_card_order`, `CLASS_RECENT_SHARE`; sin interruptor: siempre encendido |
| `interleave-by-skill` | Siempre mezclado | sí | Cualquier tramo de nuevas trae oír, decir, leer y contrastes, en proporción, y la pronunciación repartida. | 10 | goal «Cuánto y en qué proporción»; design «Anki» | `interleave_streams`, `SKILL_TARGETS`, `STREAM_WEIGHT`, `PRON_SHARE` |
| `stage-gap` | Un día entre pasos | sí, 30 | Los pasos de una misma palabra (leer, oír, tonos, decir), y dos contrastes de un mismo grupo, separados las nuevas de un día. | 10 | design «Anki» | `STAGE_GAP` |
| `context-before-card` | Lo que se ve, antes que la tarjeta | sí | Una tarjeta no sale antes que las palabras que enseña escritas en el anverso. | 10 | design «Anki» | `shown_context`, `context_first` |

## Cambios de código pendientes

Lo que necesita el código para que las filas marcadas **sin aplicar** o **parcial** se cumplan. Se hace en una sesión de trabajo sobre el repositorio, con sus pruebas en `tests/`, nunca a mitad de un lote:

1. **Ficha de control en lugar del review** (`control-sheet`, `no-questions`): `plan --doc` escribe `2-digests/control-<lote>.md` con sus apartados (sustituye a `write_review_doc` y a `REVIEW_HEADER`); `close-batch` la exige con sus apartados y sin líneas «>» (sustituye a `review_rules`, `SINE_QUA_NON` y `SINE_QUA_NON_MAX`) y deja de esperar un review en `1-inbox/`; `balance_section` y `orden_section` pasan a la ficha y al log; «Suenan parecido» (`near_review_lines`) y «Falta» dejan de pedir respuesta y pasan a decisiones del agente.
2. **Tarjetas solo para fórmulas** (`cards-for-formulas-only`): un campo para el ejemplo que sí gana tarjeta, con su motivo (esquema en `3-data/README.md`), y `required_cards` que lea `kind`. Al aplicarlo, `plan` lista las tarjetas de ejemplos que sobran, y `push --prune` solo retira las que no tienen repasos (`orphans`); las estudiadas se quedan hasta decidirlas una a una.
3. **Sin diagramas de línea** (`no-line-diagrams`): `card_fields` deja de añadir `diagrams_html` (los dos `add(8.6, …)`), sin borrar `timeline`, `scale` ni `aspect` de los datos; las pistas de esos grupos se reescriben en palabras.
4. **Ningún reverso vacío** (`min-help-panels`): una frase hereda los paneles de sus palabras clave (mnemotecnia, uso, caracteres; hoy `spread_mnemonics` solo da mnemotecnias), y `check` avisa de toda tarjeta con menos de dos paneles bajo la línea (`HELP_RANK`).
5. **Mnemotecnia para todo** (`mnemonic-every-item`): `check` avisa de cada palabra o carácter sin mnemotecnia entre lo que el lote añade o toca (hoy `needs_memory` solo cubre los hanzi difíciles).
6. **Respuesta corta** (`short-gradable-answer`): el aviso de `ANSWER_MAX` en todos los tipos, y en el matiz la explicación sale de la respuesta a su panel.
7. **Nada personal** (`no-personal-content`): `check` busca en lo versionado una lista local de términos personales (como ya hace con `private/forbidden.txt`), y el lote que lo active limpia lo que encuentre (entre otras, las tarjetas con su nombre en chino).
8. **Interruptores leídos de un archivo de ajustes**: cuando exista la página de ajustes; hasta entonces, los valores siguen fijos.
