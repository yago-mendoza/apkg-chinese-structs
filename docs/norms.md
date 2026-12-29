# Normas del flujo, como ajustes

Las normas del flujo de un lote, cada una con un nombre fijo, para que la página de ajustes del chino en GGUF.OS pueda cambiarlas y el flujo se arme con las que estén puestas.

**La fuente es `settings/pipeline.json`.** Ese archivo es la fuente única de las normas como ajustes: por cada una, su tipo (interruptor, elección, número u orden), su valor, sus opciones con su efecto, qué la aplica, si es determinista y la frase exacta que llevan las instrucciones del agente para cada valor (`settings/README.md`). Este documento lo refleja en tablas, con los mismos `id` y los mismos apartados, en el orden del flujo; `check` avisa si los dos no coinciden (`validate_settings`).

**Qué va aquí y qué no.** Va el registro: el nombre (`id`, en inglés y kebab-case; no se renombra nunca), el título, el valor vigente, qué hace, en qué paso del flujo actúa, dónde vive la regla y qué la aplica hoy. No va la regla entera: vive en su documento (`docs/goal.md`, `docs/design.md`, `docs/owner.md`), que cada fila nombra; por qué existe, en `docs/decisions.md`. Al añadir o cambiar una norma se cambian su documento, `settings/pipeline.json` y su fila aquí; si toca cómo se estructura el mazo en Anki, también lo que lo refleja en GGUF.OS (`AGENTS.md`).

**Cómo se lee.** «Valor» es el vigente en este mazo. «Lo aplica hoy» dice qué la hace cumplir: una función o constante de `anki.py`, «criterio» si la aplica el agente con la regla escrita, o **sin aplicar** o **pendiente** si el código aún hace otra cosa (lo que falta, abajo, en «Cambios de código pendientes»). Hoy el código lee del archivo de ajustes solo los valores del orden de las nuevas (`everyday-first` y sus pesos) y `back-by-card-kind` (`setting` en `anki.py`); los demás están fijos en el código o en la regla, y el agente los lee al armar el lote. Cambiar un valor es cambiar la norma, con su entrada en `docs/decisions.md`.

Pasos del flujo: los de `docs/design.md`, «Flujo de un lote»: 1 entrada · 2 correcciones · 3 integrar · 4 `use` · 5 comentarios · 6 decidir lo ambiguo · 7 tarjetas · 8 estructura · 8b lecciones · 9 log, ficha de control y estado · 10 audio, `push`, el progreso y el orden de nuevas · 11 cerrar.

## Entrada

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `input-chat-only` | Solo el grupo de chino | sí | La única entrada son los textos del grupo de chino de WhatsApp (`1-inbox/wa-*.md`, «Notas de Yago» y «Material citado»). | 1 | design «Flujo», paso 1; owner «Quién estudia» | criterio (`close-batch` archiva cualquier archivo del inbox) |
| `input-photos` | Transcribir fotos | no | Leer y transcribir imágenes de apuntes. Apagado, una imagen se ignora y la ficha de control lo dice. | 1 | design «Flujo», paso 1 | criterio |
| `input-class-materials` | Materiales de clase (Drive) | no | Revisar los materiales de clase pendientes y resolver sus ejercicios para sacar frases y vocabulario. | 1 | design «Flujo», paso 1 | `anki.py materials` existe; el flujo no lo llama |
| `input-class-recordings` | Grabaciones de clase | no | Transcribir la grabación de una clase y usarla de contexto. | 1, 11 | design «Grabaciones de clase (retirada)» | `tools/class_audio.py` existe; el flujo no lo llama (`close-batch` sigue sin cerrar con una grabación en el inbox) |
| `class-recognition` | Qué cuenta como clase | Solo si lo marco | Decide qué apuntes del chat son de clase, que salen antes que todo. Con «solo si lo marco», nada se da por clase sin su marca. | 1 | design «Flujo», paso 1; goal «Qué entra y qué sale primero» | criterio del agente |
| `class-date` | Fecha de clase de un apunte | La que escribas; si no, la del mensaje | La fecha que va a `source.date`, de la que salen las colas de lo de clase. Lo normal es que lo apuntado sea del mismo día o de hasta una semana antes. | 1 | design «Flujo», paso 1 | criterio del agente |
| `course-transcriptions` | Páginas del curso transcritas por un asistente | Son clase, contrastadas | Cuentan como clase, pero un asistente añade mucho por su cuenta: se contrastan con el mazo y solo entra lo comprobable y nuevo. | 6 | goal «Las clases y la investigación propia»; design «Flujo», paso 6 | criterio del agente |
| `teachers` | Distinguir profesoras | No, todo es «clase» | Si el estado y el seguimiento separan lo que da cada profesora. | 9 | goal «Las clases y la investigación propia»; design «Seguimiento» | criterio del agente |
| `unclear-notes` | Apuntes incompletos o que no se entienden | Deducir; si no sale, fuera | A menudo llegan tríos incompletos (pinyin, hanzi, traducción). El agente los completa por deducción; si no saca nada, se descartan sin más. | 6 | goal «Cómo se le habla»; design «Flujo», paso 6 | criterio del agente |

## Qué entra

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `standard-mandarin-only` | Solo mandarín estándar | sí | El erhua del norte y las formas regionales se descartan. | 3 | goal «Cómo se practican las frases» | `standard_rules` (error) |
| `no-personal-content` | Nada personal | sí | Ni el nombre del que aprende (en ningún idioma) ni nada sobre él en tarjetas, mnemotecnias, notas, frases o referencias. | 5, 7 | design «Comentarios» (nada personal) | criterio; **sin aplicar** en el código |
| `family-use` | Familias de palabras: para decir o para oír | Las básicas para decir | Colores, animales, platos, adjetivos: qué parte de la familia se practica diciéndola. | 4 | goal «Filtro de lo que entra» | criterio del agente |
| `thematic-gaps` | Huecos temáticos del día a día | Sí, un tema por lote | Si falta un tema cotidiano (pagar, taxi, casa, salud), cada lote llena uno, pero sin frenar el avance de vocabulario: lo decide una regla calculable. | 3 | goal «Huecos y propuestas» | criterio del agente |
| `slang` | Jerga y expresiones de hoy | Para oír, si llegan en una frase | Sonar natural es lo más importante: lo que hoy se dice de verdad (笑死我了 «me parto», 太厉害了) entra para oír cuando llega en una frase. | 3 | goal «Filtro de lo que entra» | criterio del agente |
| `brands-apps` | Apps y marcas del día a día en China | Sí, como palabra normal | 微信, 支付宝 y compañía son parte de vivir en China. | 3 | goal «Filtro de lo que entra» | criterio del agente |
| `use-say-hear-read` | Tarjetas por `use` | sí | Decir, oír o leer (o descartar) decide qué tarjetas exige cada entrada y frase. | 4, 7 | design «Cobertura» | `required_cards`, `plan`, `check` (error si falta una) |

## Niveles

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `hsk-official-level` | Nivel oficial del HSK | sí | Una palabra de la lista del HSK 3.0 toma su nivel oficial; fuera de ella, uno estimado con su motivo. | 3 | design «Niveles» | `level_of`; `check` (error sin nivel) |
| `sentence-level-hardest-word` | Nivel de una frase: su palabra más difícil | sí | Una frase tiene el nivel de su palabra más alta, y no sale de ejemplo en una tarjeta de nivel inferior. | 3, 7 | design «Niveles» | `level_of`, `examples_for` |
| `card-level-hardest-target` | Nivel de una tarjeta: su objetivo más difícil | sí | Una tarjeta va al subdeck y al bloque de orden del nivel de su objetivo más difícil. | 7, 10 | design «Niveles» | `exercise_level` |
| `hsk1-remaining` | Completar el HSK 1 que falta | Sí, 20 por lote, primero las que ya lees | Unas 90 palabras de HSK 1 no han salido en clase. Cada lote mete hasta 20, primero las que ya se leen con hanzi conocidos. | 3 | goal «Huecos y propuestas»; design «Niveles» | criterio del agente |
| `hsk2-frequency` | HSK 2 por frecuencia | Solo cuando baje la cola | Además de clase y notas, palabras de HSK 2 por frecuencia, pero solo cuando la cola de nuevas lo permite. | 3 | goal «Huecos y propuestas», «Cuánto y en qué proporción»; design «Niveles» | criterio del agente |
| `hanzi-order-suggestions` | Huecos según el orden por hanzi | Elige | Cruza el mazo con el orden ideal de estudio por hanzi. Con el HSK 1 por completar, ya no solo propone: elige. | 9 | design «Niveles» (huecos y propuestas) | anki.py orden (orden_cross); la elección, criterio |

## Frases y ejemplos

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `cards-for-formulas-only` | Tarjetas para las fórmulas | sí | Las fórmulas tienen tarjetas; un ejemplo, solo si el agente juzga que sirve por sí solo en la vida real; los demás, solo de ejemplo. | 3, 7 | design «Datos» (frases) | `plain_example` en `required_cards` (`useful`, `useful_reason`); `surplus` lista las sobrantes |
| `class-dictations` | Los ejemplos de clase, de dictado | sí | Un ejemplo de clase que mezcla vocabulario conserva su tarjeta de oír aunque no sea útil por sí solo; solo sobra la de decirlo (`listen: false` la quita a mano). | 3, 7 | design «Datos» (frases) | `required_cards` (frases de clase, `listen`) |
| `one-number-per-card` | Un número por tarjeta | sí | Una tarjeta de oír o decir lleva un solo número o una unidad natural (una hora, una fecha, un teléfono); una ristra de números sueltos se parte en una frase por número. | 3, 7 | goal «Cómo se practican las frases» (una tarjeta, una cosa) | `number_run_rules` en `check` (error; `accept_number_run` con motivo) |
| `one-turn-per-card` | Un turno por frase | sí | Una frase es lo que dice una sola persona: nunca una pregunta con su respuesta; un diálogo se parte en sus turnos, cada uno con sus tarjetas. | 3, 7 | goal «Cómo se practican las frases» (una tarjeta, una cosa) | `turn_rules` en `check` (error; `accept_one_speaker` con motivo) |
| `useful-say` | Lo útil, también para decir | sí | Una fórmula, una expresión corta o un ejemplo útil que dirías tú se practica también de español a chino; solo se queda para oír si lo dice otro (el camarero, un precio), con su motivo. | 3, 7 | goal «Cómo se practican las frases» (tarjetas para las fórmulas) | `useful_hear_only` en `check` (aviso; `use_reason` con motivo) |
| `pasted-lists` | Listas de frases pegadas de un asistente | Las naturales y útiles, descompuestas | Entran las naturales y útiles, pero cada una se descompone: si solo recombina lo que el mazo ya tiene, o ya hay un ejemplo que satisface, se descarta. Trabajo arduo, pero hay que hacerlo bien. | 3 | goal «Las clases y la investigación propia» | criterio del agente |
| `own-sentences` | Una frase suelta del que aprende | Corregirla y meterla | Una frase suya en el chat, sin pregunta ni código. | 3 | goal «Cómo se practican las frases» | criterio del agente |
| `first-person` | Frases en primera persona | Sí, son de cualquiera | «Soy ingeniero», «voy al gimnasio»: frases de cualquiera, que se quedan mientras no nombren ni identifiquen. | 5 | goal «Cómo se explica un carácter» (nada suyo) | criterio del agente |
| `reinforce-weak` | Palabras difíciles en las frases nuevas | Sí, una o dos por frase | Cada frase nueva trae una sola palabra nueva y reutiliza una o dos que le cuestan o que ya domina, para no perderlas. | 7 | goal «Cómo se practican las frases» (reutilizar) | criterio del agente |

## Tipos de tarjeta

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `short-gradable-answer` | Respuesta corta, explicación en un panel | sí | La respuesta de delante se puntúa de cabeza; el porqué va en un panel; ningún párrafo hace de respuesta. | 7 | design «Tarjetas»; goal «Una respuesta que se puede puntuar» | `check` avisa por encima de `ANSWER_MAX` en todos los tipos que se puntúan; `nuance_split` (`answer.short`) y el panel «Por qué» |
| `one-meaning-per-card` | Una forma, un sentido | sí | Una tarjeta que enseña algo nuevo da una forma con una lectura y un sentido: nunca dos lecturas (便 pián / biàn) ni dos sentidos distintos en la misma respuesta; el segundo, en su propia entrada (`use: context` mientras solo sale en frases) y luego en su propia tarjeta. | 3, 7 | goal «Cómo se practican las frases» (una forma, un sentido); design «Datos» | `check` (error con «a / b» en una respuesta); `char_sound_picks`; `char_gloss`, `word_ficha`; separar sentidos, criterio |
| `listen-only-challenges` | Oír, solo si es un reto | sí | Una frase pide tarjeta de oír si mezcla vocabulario y no es una fórmula hecha; si ya se dice, solo si es de clase. | 7 | design «Cobertura» | `listen_challenge`, `required_cards` |
| `listening-too-easy` | Si las de oír salen casi siempre | No, déjalas | Oír falla un 6-7 %. Se dejan como están. | 7 | goal «Cuánto y en qué proporción» (las de oír) | criterio del agente |
| `max-cards-per-item` | Tope de tarjetas por palabra | 6 | Pasar de 6 tarjetas por palabra pide un motivo (`accept_cards`). | 7 | goal «Cuánto y en qué proporción» | `cards_per_item`, `CARDS_PER_ITEM_MAX` (aviso) |
| `differentiate` | «Diferenciar X de Y» | La que pida el parecido | Qué tarjeta se hace cuando pide distinguir dos cosas: la que pida su parecido. | 2, 7 | goal «Cómo se practican las frases» (lo que se confunde) | criterio del agente |
| `contrast-size` | Opciones en un matiz o un contraste | Hasta cuatro, en cuadrícula 2 × 2 | Hasta cuatro, pero en una cuadrícula de 2 × 2, nunca una encima de otra. | 7 | goal «Cómo se practican las frases» (lo que se confunde); design «Tarjetas» | criterio; la cuadrícula, pendiente en card_fields (stack_html apila) |
| `homophone-syllable` | «Suena una sílaba: ¿qué palabras conoces?» | Sí, con 3 o más palabras | Una tarjeta por sílaba que tenga varias palabras en el mazo. | 7 | goal «Cómo se practican las frases» (oír las dos); design «Tarjetas» | pendiente: tipo de tarjeta nuevo |
| `most-failed` | Lo que más falla en Anki | Hueco o contraste, más un panel | Qué hace el agente, sin preguntar, con lo que se olvida mucho. | 6, 7 | goal «Huecos y propuestas» | criterio del agente |
| `alike-then-nuance` | Primero lo parecido, luego el matiz | sí | Lo que se parece se presenta junto y empieza por lo que comparte, la idea común; después, lo que separa a cada uno: la explicación de un grupo abre con lo común y cada pista da solo lo distintivo. | 3, 7 | goal «Cómo se practican las frases» (primero lo parecido) | criterio del agente |

## El reverso

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `examples-on-back` | Ejemplos en el reverso | Tres, y los mismos en los paneles | Tres frases cortas y cotidianas, y los paneles citan esas mismas: coherencia. | 7 | goal «Cómo se practican las frases» (el reverso); design «Integración de lo nuevo» | EXAMPLES_MAX, examples_for; la coherencia con los paneles, criterio (pendiente en código) |
| `real-use-open` | «Uso real», siempre a la vista | sí | Cómo se dice de verdad (a quién, cuándo, qué suena a manual) va abierto en el reverso, y el agente lo escribe en toda palabra o frase que se usa al hablar. | 5, 7 | goal «Cómo se practican las frases» (el reverso) | parcial: `pill_kind` lo deja abierto; escribirlo, criterio del agente |
| `explain-the-new` | Lo raro o nuevo, explicado | sí | Toda tarjeta explica, en un panel, lo raro o nuevo que trae: una palabra con otro sentido, un orden que choca, un 了 que no es pasado. | 7 | goal «Cómo se practican las frases» (el reverso) | criterio del agente |
| `explanation-panels` | «Para entender» por lote | Uno por cada cosa que lo pida | Cuántos paneles de explicación nuevos escribe cada lote. | 5 | goal «Cómo se le habla» | criterio del agente |
| `explanations-to-panels` | Cada explicación, a su sitio | sí | Toda explicación o contraste del inbox, también dentro de las respuestas de un asistente que pega, recibe destino (un panel, una tarjeta o el desván) o un motivo en el log; la ficha de control las cuenta en «Cifras». | 3, 5, 9 | design «Flujo», pasos 3 y 9; design «Log, ficha de control y estado» | criterio del agente (la cuenta, en la ficha de control) |
| `min-help-panels` | Paneles de ayuda: los de su clase de tarjeta | 0 | Ningún reverso se rellena con paneles prestados de otras palabras para llegar a un mínimo: cada clase de tarjeta lleva los suyos (`back-by-card-kind`). Con 0, no hay mínimo. | 7 | design «Tarjetas» (el reverso según la clase de tarjeta) | `back_kind`, `BACK_KEEP` en `card_fields` (sin mínimo; `spread_mnemonics` solo con `back-by-card-kind` apagado) |
| `back-by-card-kind` | El reverso según la clase de tarjeta | sí | Tres clases, tres reversos. La de una lección (calco, matiz, construir, comprensión) lleva solo el enlace a su lección. La de una palabra lleva su ficha resumida: qué significa, qué significa cada carácter, su mnemotecnia y otra palabra corriente que comparte un carácter (视力 con 视, 力 y otra de 视). La de una frase no lleva mnemotecnias de sus palabras: como mucho, el enlace a su lección. | 7 | design «Tarjetas» (el reverso según la clase de tarjeta) | `back_kind`, `BACK_KEEP`, `word_ficha` en `card_fields`; pruebas `BackByCardKind` |
| `no-line-diagrams` | Sin diagramas de línea | sí | Ninguna tarjeta dibuja la franja del día, la escala ni el eje de tiempo; lo que aclaraban va en las pistas y en un «Para entender». | 7 | design «Tarjetas» (sin diagramas de línea); goal «Cómo se practican las frases» | `card_fields` (no dibuja `diagrams_html`); prueba `NoLineDiagrams` |
| `no-pronunciation-theory` | Sin teoría de pronunciación | sí | Ninguna tarjeta ni reverso explica una regla de pronunciación; se practica de oído. | 7 | goal «El pinyin por delante» | `card_fields`, `required_cards` |
| `tone-colors` | Colores por tono | sí | Cada sílaba y su hanzi, del color de su tono, solo donde se ve su pinyin. | 10 | design «Tarjetas» (colores por tono) | `tone_color` |
| `translate-slots` | Huecos de palabras al traducir | sí | El anverso de traducir una frase lleva una casilla por palabra que se destapa al tocarla (su pinyin y su hanzi), como el test «Traducir» de la web. | 7 | design «Tarjetas» (traducir) | `TRANSLATE_SLOTS`, `slots_html` |
| `pinyin-in-panels` | Pinyin en los paneles | sí | Todo hanzi de un panel lleva su pinyin detrás, también en los ejemplos, las piezas y las explicaciones; una vez por panel, y no donde ya se ve. | 7 | goal «Cómo se practican las frases» (el reverso); design «Tarjetas» | `annotate_pinyin` en `card_fields`; prueba en `tests/` |
| `series-panels` | Series pequeñas en los paneles | sí | El agente crea, sin esperar a que se confundan, series pequeñas (hasta 4) de lo que va junto: 好, 更好, 最好; ayer, hoy, mañana; siempre, a veces, nunca. Salen como panel en la tarjeta de cada miembro. | 5, 7 | design «Datos» (grupos) | `oversized_sets` en `check` (aviso; `accept_long` con motivo); elegir las series, criterio |
| `no-confundir-panel` | Recuadro «No confundir» | sí | Lo que se confunde con la palabra va en un solo recuadro al final del reverso: hasta 4 filas, cada una con su marca (👀 se parece, 🔊 suena igual, 💭 significa algo cercano, 🧩 misma familia), el hanzi, el pinyin, la pista que los separa y el código de la tarjeta que lo practica. Sale de sus grupos, de los de sus caracteres (午 / 牛 en 牛肉) y de sus matices; primero lo que más falla; nada por encima de su nivel; ninguno en las tarjetas de contraste ni de matiz. `confusions` propone parejas nuevas, sin escribirlas. | 5, 7 | design «Tarjetas» (No confundir); design «Datos» (grupos) | `no_confundir_rows`, `no_confundir_html`, `no_confundir_rules` en `check`; `confusion_candidates` (`confusions`, solo lee); prueba `NoConfundir` |
| `card-pills` | Pastillas en el reverso | sí | Abierto: ejemplo, la ficha de la palabra, «Uso real», «En clase», «Para decirlo». El resto, en pastillas con su color y su carácter (解 Para entender, 记 Para recordar, 字 Caracteres, 音 Cómo suena, 别 No confundir, 家 Su familia) que se abren en el sitio; la lección, pastilla que enlaza a la web. | 7 | design «Tarjetas» (reverso por importancia) | `CARD_PILLS`, `pills_html`, `pill_kind`, `pill_row_in` |
| `quote-marks` | Hanzi en ficha, traducciones hundidas | sí | En los paneles que explican y en las lecciones, cada tramo de hanzi en una ficha de madera y lo citado en un recuadro hundido en vez de comillas; «X: «…»» se lee «X («…»)». | 7, 10 | design «Tarjetas» (pastillas) | `gloss_marks`, `hz_runs`; web `glossed` |
| `provenance-mark` | Quién lo escribió, a la vista | sí | Lo que sale de tus apuntes lleva «tuya» en pequeño en el título del panel, y tu mnemotecnia va en un panel verde más hondo, como en la web; lo del agente va sin marca. Todo comentario guarda quién lo escribió. | 5, 7 | design «Comentarios» (quién lo escribió) | comment_provenance_problems (error en check), by_mark, mnemonic_kind, public_notes |
| `card-links-notebook` | Todo el reverso lleva al cuaderno | sí | Cada palabra, carácter o pieza del mazo que sale en el reverso abre su ficha en el cuaderno web, con el sentido de la tarjeta; la traducción de una frase abre la frase. Se lee como texto: solo al pasar o al pulsar se nota el enlace. El anverso no enlaza nada. | 7 | design «Tarjetas» (todo el reverso lleva al cuaderno) | `notebook_links`, `notebook_hints`, `sentence_tr` (`NOTEBOOK_URL`) |

## Mnemotecnias

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `mnemonic-every-item` | Mnemotecnia para todo | sí | Cada palabra y carácter nuevo, y cada antiguo que se toca, lleva una mnemotecnia sugerida, genérica y nunca personal. | 5, 7 | design «Comentarios» (mnemotecnia para todo); goal «Cómo se explica un carácter» | parcial: `needs_memory` solo avisa de los hanzi difíciles |
| `tone-in-mnemonic` | El tono dentro de la mnemotecnia | Sí, cuando no fuerce | Recordar el tono es lo que más cuesta: la imagen lo mete cuando sale natural. | 5 | goal «Cómo se explica un carácter» | criterio del agente |
| `mnemonic-and-origin` | Mnemotecnia y origen del carácter | Las dos, el origen solo si de verdad ayuda | La mnemotecnia primero; el origen, en una línea, solo cuando de verdad ayuda. Un «ayuda fonética» a secas no ayuda: se omite. | 7 | goal «Cómo se practican las frases» (el reverso) | character_lines (own_memory); la línea de origen con mnemotecnia, pendiente |
| `mnemonic-aims` | Forma o significado | sí | Separa las mnemotecnias que salen de la forma del carácter (sus piezas, su aspecto) de los trucos sobre el sentido o el sonido, con dos títulos: «Para recordar la forma» y «Para recordar el significado». | 5, 7 | design «Comentarios» (forma o significado) | comment_provenance_problems (error en check), mnemonic_title |
| `mnemonic-museum-link` | Mnemotecnia enlazada al museo | sí | El título de cada panel de mnemotecnia (la propia, las de otras palabras y la imagen para recordar de un carácter) enlaza al museo de mnemotecnias de la web, y al final lleva «Ver en el museo»; el panel entero no es un enlace. | 7 | design «Tarjetas» (reverso por importancia) | `museum_note`, `museum_link`, `character_lines` (`MUSEUM_URL`) |

## Lecciones

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `lessons` | Libro de lecciones | sí | Las ideas del chino que no se traducen palabra por palabra, como un libro de texto ordenado por nivel HSK (`3-data/lessons.yaml`); cada lote cuelga lo nuevo de una lección o abre una. | 8b | design «Lecciones»; design «Flujo», paso 8b | `load_lessons`, `validate_lessons`, `lesson_book`, `export_lessons` (exportación: `lessons`, `lessonIndex`, `counts.lessons`) |
| `lesson-prose` | Lecciones en prosa | no | La forma antigua: tres a seis párrafos seguidos con los ejemplos dentro de las frases. Apagado: no se escribe prosa nueva; las lecciones que aún están en prosa (`body`) la conservan hasta reescribirlas con `lesson-question`. | 8b | design «Lecciones» (las que aún están en prosa) | `lesson_text_problems`, en las lecciones sin `question`; web `glossed`, `pinyinAfter` |
| `lesson-question` | Cada lección, desde una pregunta | sí | Una pregunta concreta (`question`), el modelo mental (`model`), de dos a seis partes con su cabeza, sus líneas y sus filas del mazo (`parts`, `show`), la trampa (`trap`) y una puerta final opcional (`more`); sin `body`. Una lección, una cosa; cada grupo de cosas parecidas o que chocan, en una sola lección; solo es lección lo que tiene matiz, estructura o choque con el español. | 8b | design «Lecciones» | `validate_lessons` (`lesson_v2_problems`), `lesson_v2_export`, `lesson_panel`; el resto, criterio; web: el cuaderno dibuja la lección por partes |
| `lesson-practice` | Cada lección, practicada | sí | Toda lección tiene al menos una tarjeta especial (calco, matiz, construir, comprensión) que la practica; las nuevas se escriben contra una lección, y las que no tienen ninguna van primero. | 7, 8b | design «Lecciones»; design «Flujo», paso 8b | `check` avisa (`validate_lessons`); criterio al escribirlas |
| `lessons-balance` | Lecciones anidadas y equilibradas | sí | Unidad › apartado › lección, unidades por tipo de idea y cada lección en un apartado; ninguna unidad del doble de la típica sin partir, ningún apartado de una sola lección, cada nivel repartido en varias unidades. El lote reparte cuando `check` avisa y lo apunta en la ficha de control. | 8b, 9 | design «Lecciones»; design «Flujo», paso 8b | `lessons_balance` (avisos en `check`); el reparto, criterio |
| `lesson-shelves` | Lecciones por estanterías | sí | Cuatro bandas y doce estanterías por tipo de idea, cada una con su animal de marca de agua; dentro, apartados y lecciones por nivel. Un mapa cruzado puede llevar colgadas lecciones cortas de parejas con matiz; una pareja sin más, tarjeta de contraste y «No confundir». | 8b | design «Lecciones» | `load_lessons` (`bands`), `lesson_book`, `export_lessons`; web `showShelves` |
| `lesson-panel` | Panel «Lección» en el reverso | sí | Una tarjeta de lección o de frase que comparte algo con una lección (estructura, grupo, entrada clave, frase) lleva su título, su pregunta (o su idea, si aún está en prosa) y el enlace «Ver la lección» a la web; una sola lección, la más concreta, y nunca una de la unidad de los sonidos (`u.sounds`, que habla del tono en general: sigue en la web). La de una palabra no la lleva: lleva su ficha (`back-by-card-kind`). | 7 | design «Tarjetas» (reverso por importancia); design «Lecciones» | `card_lesson`, `lesson_panel`, `card_fields` (`LESSON_URL`), `BACK_KEEP` |
| `conversation-art` | Cada conversación, con su imagen | sí | Una conversación nueva lleva su portada y una cara para cada persona (nunca una inicial); la voz casa con la persona. | 9 | design «Conversaciones» | criterio del agente |
| `conversations-apart` | Las conversaciones, aparte de lo estudiado | sí | Una conversación se escucha entera en su ventana; nunca cuenta como estudiado ni suena en la escucha de fondo. Lo útil de lo que dice llega al mazo por un lote (informe en `gaps`): a una entrada o al desván, con su frase como contexto, o como frase o fórmula; cuenta y suena desde que se estudia su tarjeta. | 3, 9 | design «Conversaciones» | `conversation_words_outside` (informe); criterio del agente |

## Audio

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `tts-doubt` | Si no se puede comprobar cómo lee la voz | Fijar la lectura y seguir | Un polífono o una sílaba suelta que la voz podría leer mal. | 10 | design «Audio» | tts_readings, tts_signature; la elección, criterio |

## Orden de las nuevas

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `class-first-order` | Lo de clase, con más peso | sí | Lo de clase tiene su propia parte de las nuevas (`order-class-share`, casi la mitad), sea del nivel que sea; dentro, por su puntuación, con lo de esta semana algo antes (`order-class-recency`) y lo muy raro de clase al final de lo suyo. | 10 | goal «Qué entra y qué sale primero»; design «Anki» (orden de las nuevas) | `class_share`, `class_queues`, `new_card_order`; sin interruptor propio: siempre encendido |
| `met-first-order` | Lo ya visto, junto a lo de clase | sí | Lo que ya salió en tarjetas estudiadas (de objetivo, de contexto, de ejemplo o como palabra de una frase), sin tener aún una tarjeta estudiada propia, sale delante: 3 de cada 10 de las nuevas que no son de clase, en su orden por puntuación. | 10 | goal «Qué entra y qué sale primero»; design «Anki» | `studied_in`, `met_items`, `new_card_order`, `MET_FIRST_ORDER`, `MET_SHARE` |
| `source-order` | Qué sale antes: el orden de las fuentes | Lo de clase › Tus notas › Lo que añade el agente | El peso de cada fuente en el orden de las nuevas: la primera suma todo el peso de clase (`order-weight-source`), la segunda la mitad y la última nada. Es una señal entre otras (`everyday-first`); se mezclan las habilidades y una tarjeta nunca sale antes que lo que enseña. | 10 | goal «Qué entra y qué sale primero» | `SOURCE_ORDER`, `source_kind`, `item_source` en `order_scores` (`new_card_order`) |
| `everyday-first` | Lo cotidiano primero | sí | Las nuevas salen por lo que sirven: lo de la charla de todos los días (comer, dormir, la hora, la casa, moverse, la salud, presentarse; las funciones de conversación y lo básico pedido, `settings/everyday.json`), lo frecuente al hablar (wordfreq, `sources/wordfreq/`, con suelo para el HSK 1 y 2), lo básico del HSK 1 y 2 y lo que ya se lee con hanzi conocidos. Lo de clase, casi la mitad de las posiciones (`order-class-share`); una palabra de clase muy rara sale al final de lo de clase, después de lo cotidiano y antes que otra igual de rara que no es de clase. `check` avisa si algo raro sale mientras esperan básicos cotidianos de un nivel más bajo (堂姐 antes que 早饭). | 10 | goal «Qué entra y qué sale primero»; design «Anki» (orden de las nuevas) | `order_scores`, `item_signals`, `item_score`, `class_share`, `order_bands`, `new_card_order`; `everyday_order_warnings` en `check` |
| `order-weight-everyday` | Peso de lo cotidiano | 2.0 | Cuánto cuenta que algo sirva en la charla de todos los días: su tema, su función al hablar y lo que entró como lo básico. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `order_scores`, `settings/everyday.json` |
| `order-weight-frequency` | Peso de la frecuencia hablada | 1.0 | Cuánto cuenta lo frecuente que es al hablar; en una frase, su palabra más rara. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `order_scores`, `word_zipf` |
| `order-weight-hsk` | Peso del nivel del HSK | 2.0 | Cuánto cuenta que sea de un nivel básico del HSK (el 1 y el 2, mucho más: `hsk` en settings/everyday.json). | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `order_scores` |
| `order-weight-hanzi` | Peso de los hanzi que ya conoces | 0.5 | Cuánto cuenta que sus hanzi ya salgan en lo estudiado. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `known_hanzi`, `order_scores` |
| `order-weight-source` | Peso de la fuente | 0.05 | Cuánto se adelanta, a igual utilidad, lo de las notas propias (la mitad, según `source-order`) sobre lo que añade el agente; lo de clase tiene su parte (`order-class-share`). | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `item_source`, `item_score` |
| `order-work-share` | Professional and dual-use Chinese | 0.15 | Target share in the pending queue, with independent ranking and variant spacing. | 10 | design | `register_order` |
| `order-class-share` | Parte de lo de clase | 0.45 | La parte de las nuevas que es de clase mientras quede: casi la mitad de cada tramo, en su orden por puntuación. | 10 | design «Anki» (orden de las nuevas) | `class_share`, `new_card_order` (`class_queues`) |
| `order-odd-class-keep` | Lo raro de clase conserva | 0.25 | La parte del peso de clase que conserva una palabra de clase muy rara: basta para ir antes que otra igual de rara que no es de clase, no para adelantar a lo cotidiano. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `item_score` |
| `order-odd-below` | Por debajo, raro | 0.5 | Lo común (cotidiano, frecuencia y nivel, de 0 a 1) por debajo de lo cual algo cuenta como raro. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `commonness`, `item_score` |
| `order-common-above` | Por encima, cotidiano | 0.65 | Lo común por encima de lo cual algo cuenta como cotidiano y lo de clase conserva todo su peso. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `commonness`, `item_score` |
| `order-class-recency` | Lo de clase antiguo, algo después | 0.2 | Cuánto peso de clase pierde lo de una clase antigua: nada lo de esta semana, esta cifra entera lo de hace dos meses o más. | 10 | design «Anki» (orden de las nuevas) | `order_weights`, `item_source` (`CLASS_AGE_DAYS`) |
| `linked-to-class` | Lo que preguntas sobre una palabra de clase | Sí, si la clase es reciente | Si sale con esa clase o por su nivel. | 10 | goal «Qué entra y qué sale primero» | source.with_class (cuenta como clase en `source_kind`); la elección, criterio |
| `interleave-by-skill` | Siempre mezclado | sí | Cualquier tramo de nuevas trae oír, decir, leer y contrastes, en proporción, y la pronunciación repartida. | 10 | goal «Cuánto y en qué proporción»; design «Anki» | `interleave_streams`, `SKILL_TARGETS`, `STREAM_WEIGHT`, `PRON_SHARE` |
| `stage-gap` | Un día entre pasos | 40 | Los pasos de una misma palabra (leer, oír, tonos, decir), y dos contrastes de un mismo grupo, separados las nuevas de un día. | 10 | design «Anki» | `STAGE_GAP` |
| `context-before-card` | Lo que se ve, antes que la tarjeta | sí | Una tarjeta no sale antes que las palabras que enseña escritas en el anverso. | 10 | design «Anki» | `shown_context`, `context_first` |

## Desván

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `attic` | Desván | sí | Lo que no entra pero merece guardarse espera con sus notas y entra cuando algo lo despierta. | 3 | design «Desván» | `attic_awake`, `check`, `close-batch` |
| `class-low-utility` | Lo de clase poco útil | Al desván, por poco útil | Unidades raras, palabras de nicho o de las consignas. | 3 | goal «Filtro de lo que entra»; design «Desván» | criterio del agente |
| `attic-snooze` | Lo que despierta y se aplaza otra vez | A la tercera, entra para oír | Cuántas veces puede aplazarse algo del desván que despierta. | 3 | design «Desván» | pendiente: attic_awake no cuenta los aplazamientos |

## Correcciones

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `no-questions` | Sin preguntas | sí | Lo ambiguo se decide con los criterios escritos y la elección queda en la ficha de control; nunca se pregunta al que aprende. | 2–9 | design «Flujo», paso 6; goal «Cómo se le habla» | criterio; **sin aplicar** en el código (`write_review_doc` y `review_rules` aún hacen y exigen el review con «Sine qua non» y líneas «>») |
| `control-sheet` | Ficha de control | sí | Al cerrar, `2-digests/control-<lote>.md`, una hoja seca con sus apartados fijos, en lugar del review. | 9, 11 | design «Log, ficha de control y estado» | **sin aplicar** (el código escribe y comprueba `1-inbox/review-<lote>.md`) |
| `corrections-via-chat` | Correcciones por el chat | sí | Un código de tarjeta (#K7Q2M) con un comentario en el grupo de chino es una corrección que el lote aplica, al nivel que la resuelve. | 2 | design «Flujo», paso 2 | criterio; `lookup #código` (`card_code`, `cmd_lookup`) |
| `type-wide-fix` | Una corrección que vale para todo un tipo | Todas, si no pide código | Si el fallo de una tarjeta es de todo su tipo, se arreglan todas. | 2 | design «Flujo», paso 2; goal «El sistema se ajusta» | criterio del agente |
| `norm-requests` | Una norma nueva pedida en el chat | Desde ese lote, si no pide código | Desde cuándo vale. | 2 | design «Flujo», paso 2; goal «El sistema se ajusta» | criterio del agente |

## Ritmo y mantenimiento

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `queue-warning` | La cola de nuevas de su nivel | Nunca: solo una cifra | Cuándo es un aviso. Hoy, solo una cifra. | 9 | goal «Cuánto y en qué proporción»; design «Log, ficha de control y estado» | QUEUE_DAYS_MAX, balance_report (hoy avisa desde 21 días: pendiente) |
| `pace-advice` | Consejo de cuántas nuevas abrir al día | Nunca | El ritmo es cosa del que aprende. | 9 | goal «Seguimiento»; design «Seguimiento» | criterio del agente |
| `media-maintenance` | Borrar los audios que ya no usa nada | Sí, lo hace el agente | Cada `MAINTENANCE_EVERY` lotes. | 10b | owner «Mantenimiento» | MAINTENANCE_EVERY; la acción, criterio |
| `fsrs-optimize` | Optimizar FSRS | Sí, lo hace el agente | Cada 10 lotes. | 10b | owner «Decisiones» (FSRS) | criterio del agente |

## Progreso

| id | Título | Valor | Qué hace | Paso | Regla | Lo aplica hoy |
|---|---|---|---|---|---|---|
| `progress-snapshot` | Foto y copia antes de importar | sí | `push` fotografía la programación de cada tarjeta del mazo y guarda una copia (la colección entera con Anki cerrado, el mazo con su progreso con Anki abierto) antes de importar; revisa el `.apkg` y se para si un GUID no sale del ID o un tipo de nota cambia de campos o plantillas. | 10 | design «Lotes disruptivos» | `progress_snapshot`, `backup_collection`, `import_preflight`; `push --dry-run` lo simula sin tocar Anki |
| `auto-restore` | Restaurar lo que se pierda | sí | Antes de sincronizar, `push` compara con la foto y devuelve a su programación lo que la perdió al importar o recolocar. | 10 | design «Lotes disruptivos» | `progress_regressions`, `restore_progress` |
| `stop-before-sync-if-lost` | No sincronizar si algo no vuelve | sí | Si una tarjeta no puede recuperar su programación, `push` se para sin sincronizar con AnkiWeb, y la ficha de control lo pone en «Lo que de verdad importa». | 10 | design «Lotes disruptivos»; design «Log, ficha de control y estado» | `progress_kept` |
| `full-sync-choose-download` | Sincronización completa: qué dirección | Descargar de AnkiWeb | Si Anki pide una sincronización completa, se descarga de AnkiWeb, salvo que se sepa que el dispositivo tiene lo más nuevo. | 10 | owner «Sincronizar sin perder nada» | criterio (el código no elige la dirección: `import_preflight` se para antes de un cambio de esquema que la provocaría) |
| `retire-studied` | Tarjetas estudiadas que una norma deja sobrantes | Se quedan y se mejoran; lo dañino, suspendido | Lo estudiado nunca se borra: se conserva y se mejora en su sitio; lo dañino que no se puede arreglar se suspende. | 10 | design «Lotes disruptivos» | orphans, push --prune (no borra lo estudiado); suspender, criterio |

## Cambios de código pendientes

Lo que necesita el código para que las filas marcadas **sin aplicar** o **parcial** se cumplan. Se hace en una sesión de trabajo sobre el repositorio, con sus pruebas en `tests/`, nunca a mitad de un lote:

1. **Ficha de control en lugar del review** (`control-sheet`, `no-questions`): `plan --doc` escribe `2-digests/control-<lote>.md` con sus apartados (sustituye a `write_review_doc` y a `REVIEW_HEADER`); `close-batch` la exige con sus apartados y sin líneas «>» (sustituye a `review_rules`, `SINE_QUA_NON` y `SINE_QUA_NON_MAX`) y deja de esperar un review en `1-inbox/`; `balance_section` y `orden_section` pasan a la ficha y al log; «Suenan parecido» (`near_review_lines`) y «Falta» dejan de pedir respuesta y pasan a decisiones del agente.
2. ~~**Tarjetas solo para fórmulas**~~ (`cards-for-formulas-only`): hecho el 2026-12-01 (`useful`, `plain_example`, `surplus`); ver `docs/decisions.md`.
3. ~~**Sin diagramas de línea**~~ (`no-line-diagrams`): hecho el 2026-12-04 (`card_fields` ya no dibuja `diagrams_html`; los datos se quedan).
4. ~~**Ningún reverso vacío**~~ (`min-help-panels`): sustituido el 2026-12-11 por `back-by-card-kind` (cada clase de tarjeta lleva lo suyo, sin paneles prestados); ver `docs/decisions.md`.
5. **Mnemotecnia para todo** (`mnemonic-every-item`): `check` avisa de cada palabra o carácter sin mnemotecnia entre lo que el lote añade o toca (hoy `needs_memory` solo cubre los hanzi difíciles).
6. ~~**Respuesta corta**~~ (`short-gradable-answer`): hecho el 2026-12-01 (`nuance_split`, `answer.short`, el aviso en todos los tipos que se puntúan).
7. **Nada personal** (`no-personal-content`): `check` busca en lo versionado una lista local de términos personales (como ya hace con `private/forbidden.txt`), y el lote que lo active limpia lo que encuentre (entre otras, las tarjetas con su nombre en chino).
8. **El código lee `settings/pipeline.json`**: cada símbolo de «Lo aplica hoy» toma su valor del archivo en vez de una constante. Empezado el 2026-12-11 (`setting`: el orden de las nuevas y `back-by-card-kind`); el resto sigue fijo y `check` solo comprueba el archivo.
9. **Cuadrícula de 2 × 2** (`contrast-size`): `stack_html` pone hasta cuatro opciones de un matiz o un contraste en dos filas de dos, en el anverso y en el recuadro del reverso.
10. **Sílaba con varias palabras** (`homophone-syllable`): un tipo de tarjeta nuevo, exigido por `required_cards` para cada sílaba con tres o más palabras del mazo, con `scaffold` y su prueba.
11. **Ejemplos coherentes con los paneles** (`examples-on-back`): `examples_for` prefiere las frases que citan los paneles de la tarjeta, y `check` avisa de un panel que cita una frase que no sale en el reverso.
12. **Aplazamientos del desván** (`attic-snooze`): `snoozes` como lista en `3-data/attic.yaml`, y `attic_awake` mete para oír lo que despierta por tercera vez.
13. ~~**Orden por fuentes**~~ (`source-order`): hecho el 2026-12-05; desde el 2026-12-11, una señal de la puntuación (`item_source`, `everyday-first`).
14. **La cola, solo una cifra** (`queue-warning`): `balance_report` deja de avisar por encima de `QUEUE_DAYS_MAX`.
