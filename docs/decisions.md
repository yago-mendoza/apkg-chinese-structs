# Decisiones

Por qué el sistema es como es. Cada entrada: qué se decidió, por qué, qué se descartó si hubo alternativa y dónde vive hoy la regla. El detalle de cada lote está en su log (`2-digests/`); aquí solo lo que cambia cómo funciona el sistema.

**Qué va aquí y qué no**

- Va: decisiones sobre reglas, formato, flujo, código o configuración, con fecha. Es un registro histórico: no se reescribe. Si una decisión se revoca, se añade una entrada nueva que lo dice y la antigua lleva al final «(revocada: AAAA-MM-DD)».
- No va: la regla en sí (vive en `docs/design.md`, `docs/goal.md` o `docs/owner.md`, en presente y sin historia), el contenido de un lote (su log) ni cifras que caducan (`anki.py gaps`).
- Los documentos de reglas no llevan fechas ni «desde el…»: quien quiera saber cuándo o por qué, viene aquí.

Cuándo y cómo se cambia una regla: `docs/design.md` (cabecera y «Retrospectiva»).

---

### 2026-09-25 · Repositorio público

Se comprobó que el repositorio es público. Nada privado ni ninguna credencial en lo versionado; push a GitHub solo cuando lo pide YAGO. Vive en: `AGENTS.md`, `docs/design.md` («Repositorio y privacidad»). (El push de cada lote, cambiado el 2026-10-31.)

### 2026-09-26 · El modelo redacta; el código calcula

Lo que puede calcularse (tarjetas exigidas, redundancia, audio que falta) lo decide `anki.py` a partir de reglas escritas, no el criterio del agente en cada sesión. Motivo: que un modelo mejor mejore el mazo sin cambiar el sistema, y que nada dependa de que el agente se acuerde. Vive en: `docs/design.md` («Principio», «Garantías»).

### 2026-09-26 · Tarjetas por `use`

Cada entrada declara para qué la necesita el que aprende (`read`, `hear`, `say`, `drop`) y de ahí salen sus tarjetas exigidas. Descartado: decidir tarjetas a mano en cada lote. Vive en: `docs/design.md` («Cobertura»).

### 2026-09-26 · Voz y velocidad del audio

Voz `zh-CN-YunyangNeural`, elegida escuchando muestras por ser clara y estable para fijar tonos; frases al -30 %, palabras sueltas al -40 %, 200 ms de silencio inicial (algunos reproductores cortaban el primer instante: 上午 se oía «shòu»). Descartado por ahora: voces HD (más naturales, menos estables en los tonos). Vive en: `docs/owner.md` (valores), `anki.py` (`AZURE_*`).

### 2026-09-27 · Azure S0

Todo el audio se generó en el nivel de pago S0. Motivo: según las condiciones de Microsoft, solo el audio del nivel de pago puede redistribuirse, y el repositorio y la web lo publican. Región North Europe (West Europe no admitía clientes nuevos). Vive en: `docs/owner.md`, `docs/design.md` («Audio»).

### 2026-09-27 · Ritmo de estudio

20 nuevas y 300 repasos al día como máximo (primero fueron 30; 15 se quedaba corto). Un lote por semana como costumbre, sin obligación. Fijado por `push`, nunca a mano en Anki. Vive en: `docs/owner.md`, `anki.py` (`NEW_PER_DAY`, `REVIEWS_PER_DAY`). (revocada: 2026-10-19)

### 2026-09-27 · Fase de pruebas

Mientras el sistema no sea estable, el progreso se puede reiniciar a petición (`push --reset`). Cuando YAGO lo dé por estable, el progreso se conserva siempre. Vive en: `docs/owner.md`. (revocada: 2026-10-01)

### 2026-09-27 · Los apuntes se versionan

`1-inbox/history/` entra en git: los apuntes no son privados. Lo que sí es privado (grabaciones, citas de libros, fuentes locales) va a `private/`. Vive en: `docs/owner.md`, `docs/design.md` («Repositorio y privacidad»).

### 2026-09-27 · Licencias

MIT para el código y CC BY 4.0 para el contenido, con cita obligatoria y uso comercial permitido. Lo de terceros (`sources/`) conserva su propia licencia. Vive en: `LICENSE`, `LICENSE-CONTENT`, `README.md`.

### 2026-09-27 · Subdecks por tema, no por fecha

Descartado: subdecks por fecha o por lote (cada uno sería un poco de todo). El lote solo queda como procedencia (`source.batch`). Vive en: `docs/design.md` («Anki»).

### 2026-09-27 · La escucha de palabras es dictado tecleado

Las tarjetas de escucha que solo se autoevaluaban pasaron a dictado (escribir lo oído en pinyin o hanzi), con ID nuevo. Motivo: la autoevaluación no fijaba el pinyin. Vive en: `docs/design.md` («Tarjetas»).

### 2026-09-27 · Comentarios redactados, con su original

Lo que se muestra (`text`) va bien escrito; lo que YAGO apuntó queda tal cual en `original`, que nunca sale de `3-data/`. Vive en: `docs/design.md` («Comentarios»).

### 2026-09-27 · Exportación pública

`anki.py export` produce `5-output/dictionary.json`, el contrato con InfraPhysics. Vive en: `docs/design.md` («Exportación pública»).

### 2026-09-27 · El objetivo, un módulo aparte

Todo lo que depende de quién aprende va en `docs/goal.md`; `docs/design.md` dice cómo funciona y no lleva preferencias personales. Motivo: cambiar de persona u objetivo es reescribir un archivo. Vive en: `docs/goal.md`, `docs/design.md`.

### 2026-09-27 · Seguimiento en cada lote

Cada lote cierra con una reflexión acumulativa (nivel, clases, método, avisos), al final del log y al principio del review. Vive en: `docs/design.md` («Seguimiento»).

### 2026-09-29 · Niveles del HSK 3.0 como primera división

El mazo se ordena por nivel y, dentro, por tema. El HSK es la escala, no la meta. Vive en: `docs/design.md` («Niveles»), `docs/goal.md` («Orden»).

### 2026-09-29 · El pinyin por delante

YAGO investigaba los hanzi tras clase y descuidaba el pinyin; lo nuevo se practica primero oyéndolo y diciéndolo, y el análisis de caracteres va de apoyo. Vive en: `docs/goal.md`.

### 2026-09-29 · Hablar se entrena fuera del mazo

YAGO conversa con su profesora y lee en voz alta todo lo que estudia; el mazo no necesita muchas tarjetas de voz alta y la pista de pronunciación no tiene prisa. Vive en: `docs/goal.md`.

### 2026-09-29 · Cómo se explica un carácter

Palabra, ligada o componente siempre; mnemotecnia separada del origen; series fonéticas; conexiones cruzadas; otros niveles marcados con [HSK n]. Vive en: `docs/goal.md`, `check`.

### 2026-09-29 · «En clase», no «Profesora»

El rótulo de las notas de la profesora en las tarjetas es «En clase» (lo pidió YAGO). Vive en: `docs/goal.md`, `anki.py` (`NOTE_KIND`).

### 2026-09-29 · Citas de libros

Solo se retira la copia literal (entre comillas o con su página); la misma idea con otras palabras se queda, sin nombrar la fuente. Vive en: `docs/design.md` («Repositorio y privacidad»).

### 2026-09-29 · Desván

Lo que no entra pero merece guardarse espera con su contexto y vuelve cuando algo lo despierta. Lo propuso YAGO: «lo que no entró no entra, pero se conserva, y el día que coja colores, que lo arrastre». Vive en: `docs/design.md` («Desván»).

### 2026-09-29 · Gramática visible

Categoría gramatical de cada palabra y estructuras de frase con huecos visibles (propuesta de YAGO). Vive en: `docs/design.md` («Gramática»).

### 2026-09-29 · Mantenimiento de Anki cada 4 lotes

Borrar multimedia no utilizada y comprobar la base de datos; el review lo recuerda. Vive en: `docs/owner.md`, `anki.py` (`MAINTENANCE_EVERY`). (revocada en parte: 2026-11-30)

### 2026-09-30 · Grabaciones de clase

Una grabación se transcribe en local (Whisper large-v3, el más preciso para chino; la voz de la profesora separada de la de YAGO) y se usa como contexto del lote, nunca como fuente segura. Ni la grabación ni la transcripción se versionan. Vive en: `docs/design.md` («Grabaciones de clase»), `docs/owner.md` (entorno). (revocada: 2026-11-30)

### 2026-10-01 · Nada de producción libre

Las tarjetas «di una frase con esta estructura» se retiraron: obligaban a inventar sin modelo y no educaban. Cada estructura se practica oponiendo la frase buena a un calco erróneo. Vive en: `docs/goal.md`, `docs/design.md` («Gramática»). (revocada: 2026-10-11)

### 2026-10-01 · Sonar natural y solo mandarín estándar

El objetivo pasa a ser sonar natural, no solo correcto: lo forzado se corrige con ⚠️. Las formas regionales (erhua del norte, cantonés) no entran ni se mencionan: se descartan. Vive en: `docs/goal.md`, `check` (`standard_rules`).

### 2026-10-01 · Lo que se confunde, contrastado

Grupos `soundalike` con tarjeta que se oye; aviso cuando dos palabras suenan igual sin tonos y no comparten grupo; la pareja aparece en los ejemplos del reverso. Vive en: `docs/goal.md`, `docs/design.md` («Datos», «Garantías»).

### 2026-10-01 · Conexiones entre hanzi, calculadas

Un recuadro de «Conexión» como mucho por tarjeta (🔊 da el sonido, 🧩 da el significado, 👀 se parece pero no tiene que ver), solo con caracteres que ya están en el mazo, y calculado con datos abiertos (Make Me a Hanzi, `sources/hanzi/`, LGPL 3: se usan hechos, no su texto, así que el contenido sigue siendo CC BY), no de memoria. El estatus de un carácter dentro de una palabra se dice solo cuando engaña. Vive en: `docs/goal.md` («Cómo se explica un carácter»), `docs/design.md` («Datos», «Garantías»), `anki.py hanzi`.

### 2026-10-01 · Comprensión lectora

YAGO pidió una tarjeta de leer un texto y, al terminar, responder una pregunta sobre lo leído. Tipo `comprehension`: frases del mazo en un párrafo, en hanzi o con el pinyin encima, nunca solo pinyin (el pinyin es su herramienta para fijar sonidos, no algo que quiera leer); la pregunta plegada, en español o en chino. Reutiliza frases con audio, así que no cuesta audio nuevo. Dos o tres por lote. Descartado: textos nuevos escritos para la tarjeta (piden audio y vocabulario sin comprobar). Vive en: `docs/goal.md` («Cómo se practican las frases»), `docs/design.md` («Tarjetas»).

### 2026-10-01 · Cuánto entra por lote

Tres lotes en una semana trajeron unas 900 tarjetas; a 20 nuevas al día eso es más de un mes y medio de nuevas pendientes, y lo de la última clase sale al final. Criterio: lo que entra en un lote tiene que caber en unas dos semanas de estudio; si sobra, primero lo de clase y lo básico, y lo demás con un `use` más bajo o esperando. Descartado: subir las nuevas al día sin que lo decida YAGO, y quitar tipos de tarjeta (cada uno cubre una capacidad distinta). Vive en: `docs/goal.md` («Cuánto entra»). (revocada: 2026-10-02)

### 2026-10-01 · El progreso sobrevive a reimportar y reorganizar (comprobado)

Prueba en el Anki real de YAGO, sobre una tarjeta (`x.read.tianqi`): tras tres repasos (intervalo de 54 días, 3 repasos en el registro), se reimportó dos veces un mazo compilado de nuevo, una con el texto de la tarjeta cambiado y otra con el original, y se movió de subdeck y de vuelta. La nota se actualizó cada vez; tipo, intervalo, vencimiento, facilidad, repasos y registro no cambiaron. Después la tarjeta volvió a nueva. Hasta entonces era una suposición. Vive en: `docs/design.md` («Lotes disruptivos»).

### 2026-10-01 · El review empieza por lo imprescindible

El review creció hasta 159 líneas y el del lote 002 quedó sin una sola respuesta. Se añade arriba «Sine qua non»: lo único que el agente necesita que YAGO conteste, pocas preguntas y con enlace a lo profundo. El resto se queda debajo, porque contestarlo y buscar a partir de ahí es parte de cómo aprende YAGO. Descartado: recortar el review entero. Vive en: `docs/design.md` («Log, review y estado»), `close-batch`. (revocada: 2026-11-30)

### 2026-10-01 · Estado vivo en lugar de releer todo

El seguimiento acumulativo obligaba a releer todos los logs y reviews en cada lote, y eso no escala. Ahora hay un estado vivo (`2-digests/state.md`) que se reescribe en cada lote; cada afirmación lleva enlace al log o review de donde sale. El seguimiento se escribe desde el estado y el último log. Vive en: `docs/design.md` («Seguimiento»), `close-batch`.

### 2026-10-01 · Caja negra del proceso

Git guarda qué cambió, no por qué ni qué costó. Tres registros: este archivo (por qué), una sección «Fricciones del proceso» en cada log (qué estorbó al trabajar) y `private/blackbox.jsonl` (cada orden de `anki.py`, con su duración, errores y avisos; fuera de git). Se leen en la retrospectiva cada 4 lotes. Descartado: registrar todo lo que pasa en el repositorio (ruido, nadie lo lee y riesgo de privacidad en un repositorio público). Vive en: `docs/design.md` («Retrospectiva»).

### 2026-10-01 · `stats` antes que la pista de pronunciación

El sistema medía lo que entra, no lo que se queda. `anki.py stats` lee de Anki (solo lectura, solo este mazo) los fallos y lo que cuesta, y el review lo usa como hueco del siguiente lote. Pasa por delante de la pista de pronunciación. Vive en: `docs/design.md` («Lo que se queda: `stats`»).

### 2026-10-01 · Diseño congelado salvo fallo

El sistema crecía más deprisa que el mazo (59 commits en una semana para 3 lotes). Las reglas cambian solo cuando algo falla en uso real o YAGO lo pide, y los cambios de proceso esperan a la retrospectiva. Vive en: `docs/design.md` («Retrospectiva»).

### 2026-10-01 · Fin de la fase de pruebas

YAGO cierra la fase de pruebas: desde hoy el progreso de Anki se conserva siempre. Ya estaba comprobado que reimportar y reorganizar no lo tocan, y en Anki casi todo estaba como nuevo, así que no se perdía nada. `push --reset` se niega salvo `--force` (`TESTING_PHASE = False`), para que un reinicio no pueda pasar por descuido. Vive en: `docs/owner.md`, `docs/design.md` («Anki»).

### 2026-10-01 · 30 nuevas al día

Con 1.088 nuevas pendientes (unos 54 días a 20 al día), YAGO sube a 30 nuevas al día; los repasos siguen con un máximo de 300. A ritmo estable son unos 150 a 240 repasos al día, unos 40 minutos. Sigue valiendo el criterio de volumen: los próximos lotes, más ligeros. Vive en: `docs/owner.md`, `anki.py` (`NEW_PER_DAY`). (revocada: 2026-10-16)

### 2026-10-02 · Lo fallado vuelve en minutos

YAGO notó que una tarjeta fallada no volvía hasta el día siguiente: el preset tenía un solo paso de 1 día para nuevas y para fallos. Ahora `push` fija pasos de 1 y 10 minutos para las nuevas y de 10 minutos para las falladas, solo en el preset de este mazo. Así se fija en la misma sesión, que es cuando más rinde para un idioma. El límite de nuevas se queda en 30: para un día con más ganas, Estudio personalizado (aumentar las nuevas de hoy) sin subir el límite fijo, que con días irregulares acumularía repasos. Descartado por ahora: activar FSRS, que es un ajuste de toda la colección y afectaría a los otros mazos de YAGO; si lo quiere, lo activa él. Vive en: `docs/owner.md`, `anki.py` (`LEARN_STEPS`, `RELEARN_STEPS`).

### 2026-10-02 · Las nuevas, en el orden calculado

YAGO vio salir 大家 (HSK 2) entre las primeras. Las posiciones estaban bien calculadas, pero el preset recogía las nuevas al azar (notas y tarjetas al azar), así que Anki ignoraba el orden: mezclaba niveles y juntaba tarjetas de una misma palabra. Ahora `push` fija «posición más baja» y «sin reordenar» (comprobado en el código de Anki: gather 1, sort 1); la primera nueva pasó a ser 你好. Vive en: `docs/design.md` («Anki»), `anki.py` (`ensure_limits`).

### 2026-10-02 · Rutina de YAGO

Clases martes y jueves; de 20 a 40 minutos al día, hasta hora y media algunos días; puede hablar en voz alta siempre. Los lotes, mejor justo después de clase, dos a la semana y ligeros. Vive en: `docs/goal.md` («Quién aprende»). (revocada en parte, el ritmo de lotes: 2026-10-19)

### 2026-10-02 · Más comprensión lectora y parejas de tonos

YAGO vio pequeños los tipos minoritarios. Mirados contra su objetivo, y contando lo que ya refuerzan los reversos (985 apariciones de frases de ejemplo, 313 reversos con su grupo de contraste), lo flojo era la comprensión lectora (6 tarjetas; es lo único que entrena leer chino seguido) y los tonos de dos sílabas. Entran 24 tarjetas de comprensión con frases que ya había (sin audio nuevo) y la primera parte de la pista de pronunciación: las 20 parejas de tonos, con dos palabras cada una (27 tarjetas nuevas; las demás ya existían por neutro o sandhi). La «voz alta» ya era grande: las 128 tarjetas «decir» de frases se dicen en voz alta, y ahora `gaps` las cuenta así. Descartado: quitar las lecturas sueltas de palabras de función, que al empezar, en el HSK 1, sí ayudan (lo dijo YAGO). Vive en: `docs/design.md` («Pronunciación», «Cobertura»), `docs/goal.md` («Cómo se practican las frases»).

### 2026-10-02 · El mazo, dentro de «🀄 Chinese»

YAGO movió el mazo en Anki a su carpeta `🀄 Chinese`. Un `push` hecho justo después con la ruta antigua lo devolvió a la raíz (recreó el árbol viejo y movió allí las tarjetas, sin perder progreso); se corrigió `DECK_NAME` a `🀄 Chinese::🐉 Chino práctico`, se recolocaron las 1215 tarjetas y se borró el árbol viejo, ya vacío. Lección: si el mazo se mueve en Anki, primero `DECK_NAME`. Vive en: `anki.py` (`DECK_NAME`), `docs/owner.md`.

### 2026-10-02 · Cada hanzi del mazo tiene su porqué

`3-data/hanzi.yaml` guarda, para cada carácter que aparece en el mazo (también los que solo viven dentro de palabras, como 足 y 球 de 足球), su glosa, su origen redactado con palabras propias (pictograma, ideograma, fonético-semántico o «sin historia: se usa por su sonido»), la forma tradicional cuando la simplificada esconde el dibujo y una confianza (`medium` si el origen es discutido); y `parts`, qué significa cada pieza. Lo calculable (tipo, piezas, cuál da el sonido y cuál el significado, si el sonido se parece) sigue saliendo de `sources/hanzi`; cuando la fuente choca con lo comprobado, la entrada lo corrige con `type`/`phonetic`/`semantic` y su `override` (el porqué), y la ficha muestra lo corregido. La exportación lo lleva como `characters` (el cuaderno web: la ficha flotante y «Sus caracteres»). `check` avisa del hanzi sin porqué y del que sobra. No genera tarjetas: el análisis va de apoyo en el reverso, en la sección «Sus caracteres» («Por qué se escribe así» si la palabra es un solo carácter). Los grupos del reverso pasan a filas por columnas (hanzi, pinyin, significado, pista), sin raya. Pedido por YAGO para que «llegue a la raíz de las cosas». Vive en: `3-data/README.md` (esquema), `docs/goal.md` («Cómo se explica un carácter»), `anki.py` (`export_characters`, `character_lines`).

### 2026-10-02 · La imagen para recordar un hanzi, aparte de su origen

`3-data/hanzi.yaml` admite `memory: {es, en}`: una imagen para recordar el carácter desde su forma de hoy (再 como algo que se pesa dos veces). Se muestra siempre rotulada «Para recordarlo (no es su origen)», en la ficha del cuaderno y en el reverso de las tarjetas de un solo carácter, para que nunca se confunda con la historia de la forma antigua. Los orígenes de confianza media se repasaron a mano: los que la consulta confirmó suben a `high`; donde hay dos lecturas, el texto dice las dos. Vive en: `3-data/README.md`, `anki.py` (`export_characters`, `character_lines`).

### 2026-10-02 · Lo discutido no se cuenta; los componentes dicen la palabra de verdad

YAGO, al ver la ficha de 再 en el cuaderno: «si es discutido, no lo digas»; la imagen para recordarlo, en cambio, le pareció de lo más útil. Un origen con `confidence: medium` y sin corrección comprobada ya no sale ni en el reverso ni en la web (ni su historia ni su tipo); queda la glosa y la imagen para recordar. Además, lo mínimo de cada carácter en el reverso de las palabras: qué significa, una frase y dónde más sale en el mazo (再 → 再说一遍). Los componentes dicen cuál es la palabra de verdad (`real_word`): 目 no es «ojo» al hablar, es 眼睛. Al revisarlo apareció un error de verdad: el mazo decía que 口 suelto es «boca» (al hablar es 嘴) y que 月 es «luna» (es «mes»; la luna es 月亮); corregido, también en la teoría. Las tarjetas de un hanzi solo enseñan qué otros caracteres suenan igual y qué otros sentidos tiene, y la teoría explica que un carácter casi siempre tiene un solo sonido (con los polifónicos como excepción) y una sílaba, muchos caracteres. Vive en: `docs/goal.md` («Cómo se explica un carácter»), `docs/design.md` («Comentarios», «Garantías»), `3-data/theory.yaml` (`t.polyphones`).

### 2026-10-02 · La mejor configuración para su memoria

YAGO pidió la mejor configuración posible y dejó claro que no quiere limitar lo que entra: avanza, aprende cosas laterales y quiere seguir metiéndolas en el diccionario, con Anki en paralelo. Se simularon 120 días con sus hábitos (6 de 7 días, 20 a 40 minutos, un día largo por semana, rachas sin estudiar, dos lotes semanales). Resultados, en tarjetas que recordaría con al menos un 90 % al final: la configuración que tenía (graduar a 7 días, «Fácil» a 14, un fallo a 3 días) se quedaba en un 69 % de acierto en los repasos y unas 840 sabidas; la estándar (1 día, 4, fallo a 1) sube a un 86 % y unas 920; FSRS con retención del 90 %, a un 88 % y unas 1270, con el mismo tiempo. Lo que limita es su tiempo, no el número de nuevas: absorbe unas 12 a 15 al día de media.

Decidido, con los principios de la memoria detrás: el primer repaso al día siguiente, tras dormir; un fallo, también al día siguiente; repasos antes que nuevas, para que un día corto no deje caer lo que ya se aprende; entre los repasos, primero los que más se están olvidando; retención del 90 % (el 85 % ahorra poco y deja bastante menos sabido); FSRS, que programa cada tarjeta según la memoria real en vez de multiplicar por una cifra fija (lo activa YAGO: es para toda la colección). No se limita lo que entra: se prioriza lo que sale, lo que se va a decir antes que lo que se va a oír o solo a reconocer. Revoca «Cuánto entra por lote». Vive en: `anki.py` (`ensure_limits`, `new_card_order`), `docs/goal.md` («Qué entra y qué sale primero»), `docs/design.md` («Anki»), `docs/owner.md`.

### 2026-10-05 · La pareja, rotulada; preguntas que se pueden contestar

YAGO vio en la tarjeta de 十 la frase 我不是中国人，我是西班牙人 y en la de 要 la de 我很喜欢我的工作, y pensó que los ejemplos se elegían mal. Era la regla «lo que se confunde aparece junto»: la frase de la pareja (是, 喜欢) iba mezclada con los ejemplos sin decir por qué. Ahora va aparte, «Para no confundirlo con 是 shì». En el mismo lote pidió: quitar las preguntas que piden describir un sonido («¿cómo suena…?», «la lengua…») y cambiarlas por preguntas con respuesta; tarjetas de oír una sílaba y elegir (shì / chī, sì / cì, zh / z, j / x, -n / -ng), «de lo más importante»; tarjetas de situación con la respuesta hecha (对不起, 没关系, 不客气, 你回来了); el pinyin en las respuestas de matiz; el audio entero en los huecos; y separar el análisis del carácter del uso (comentario `character`). De su review del lote 004: lo tradicional queda fuera (哪里哪里), lo que sale dentro de los ejercicios de clase cuenta como de clase, y un ID repetido detiene `check` y `scaffold`. Notó también que llevaba dos días con solo tarjetas de leer: era cierto (cada paso iba dos temas por detrás del anterior); ahora va uno. Vive en: `anki.py` (`partner_example`, `annotate_pinyin`, `duplicate_ids`), `docs/goal.md` («Filtro de lo que entra», «Cómo se practican las frases»), `docs/design.md` («Tarjetas», «Comentarios»).

### 2026-10-05 · Cada hanzi difícil, con su imagen para recordarlo

YAGO preguntó si el mazo inventa mnemotecnias propias para los hanzi difíciles de recordar, y lo pidió como «importantísimo». No era una norma: solo 30 de 258 caracteres tenían imagen para recordarlo. Ahora lo es: todo hanzi cuyo porqué no ayuda (origen discutido, que no se cuenta, o usado solo por su sonido) lleva una, inventada desde su forma de hoy y rotulada como imagen, nunca como origen; `check` avisa si falta. Se escribieron las 44 que faltaban. Vive en: `docs/goal.md` («Cómo se explica un carácter»), `anki.py` (`needs_memory`), `3-data/hanzi.yaml`.

### 2026-10-06 · Una app para revisar, y la historia por lotes

YAGO quería ver cómo va todo a la vez: abrir las tarjetas del mazo, saber qué entrada respalda cada una y cuándo cambió qué. Como el repositorio trabaja por lotes explícitos (lo que entra en la bandeja se procesa de golpe), el eje del tiempo son los lotes y los ajustes entre lotes, no las horas. La historia no se guarda: sale de git cada vez, porque git ya la tiene entera. Lo único que se guarda es lo que solo YAGO sabe (su visto bueno, sus pedidos), en `records/`, versionado: YAGO lo quiso visible en el repositorio aunque sea público. Las relaciones entre elementos (qué provocó el cambio o el nacimiento de qué) se deducen de los datos donde se puede (una tarjeta nace de su entrada) y se apuntan al atender un pedido; no se inventan. (revocada en parte, la app de revisión: 2026-10-06)

### 2026-10-06 · Materiales de clase, cuaderno de deberes y a qué nivel se arregla

YAGO pidió que cada lote revise la carpeta de materiales de clase, recuerde qué se procesó y resuelva los ejercicios para sacar de las soluciones frases y vocabulario; un documento fijo en el inbox para lo que anota al hacer los deberes; y que ante cada sugerencia se busque el nivel del arreglo (una nota, cómo se muestra, el tipo de tarjeta y, casi nunca, el esquema, sin romper el cuaderno web). Además, `close-batch` comprueba ahora los nombres privados antes de archivar: en el lote 005 los comprobaba después y uno llegó al commit. Vive en: `docs/design.md` («Flujo de un lote»), `anki.py` (`materials`, `HOMEWORK`, `close_batch_plan`), `1-inbox/README.md`. (revocada en parte, el cuaderno de deberes: 2026-10-10; los materiales de clase: 2026-11-30)

### 2026-10-06 · Hanzi sueltos con su sílaba

YAGO propuso asociar hanzi sueltos con su sonido, porque el mazo le hace leer mucho. Para no inflarlo, solo los que salen en dos o más palabras del mazo y no son palabra propia: 34 al empezar (学, 们, 怎, 么, 机…), y más a medida que crece el mazo, que es lo que pidió. El hanzi suelto no lleva audio (la voz sintética leería mal 什 o 么); suenan sus palabras. Vive en: `anki.py` (`char_sound_picks`, tipo `charsound`), `docs/design.md` («Tarjetas»), `docs/goal.md` («Cómo se explica un carácter»).

### 2026-10-06 · Sin app de revisión: solo la historia

La app de revisión del mismo día se quitó. Aquí siempre edita el agente y YAGO no aprueba nada: su opinión llega por la bandeja, así que un visto bueno por tarjeta, los pedidos y el aviso de por revisar duplicaban lo que ya hace el lote. Se queda lo que sí aporta, la historia de cada elemento por lote, escrita en `records/history.json` al cerrar cada lote, para poder ver si un lote se ensaña con unas pocas tarjetas o crea demasiado a partir de una entrada.

### 2026-10-07 · Las expresiones, palabra a palabra

YAGO pidió entender las expresiones hechas a través de las palabras que las forman, con su traducción literal, y no solo de memoria. Ahora toda expresión lleva una línea «Palabra a palabra», y `check` avisa si falta. Vive en: `docs/goal.md` («Cómo se explica un carácter»), `anki.py` (`validate`).

### 2026-10-09 · `push` toca solo las nuevas que cambian de sitio

Tras subir el lote 008, 98 tarjetas que YAGO estaba aprendiendo en el móvil (en sus pasos de minutos; las 29 de HSK 2 y las 20 de HSK 3 que empezó entrando en esos subdecks, y 64 de HSK 1, entre otras) volvieron a nuevas. Ninguna ya aprendida se tocó. La causa probable: el móvil no había sincronizado lo estudiado; en el ordenador seguían nuevas, y `push` les cambió la posición, como a todas las nuevas en cada subida (las numeraba seguidas desde la más baja, así que cualquier inserción o cambio de base las movía todas). Al sincronizar, Anki se quedó con la versión modificada más tarde, la del ordenador. Comprobado: las 131 tarjetas nuevas con repasos en el registro se modificaron todas en la subida del lote 008. Ahora `push` deja quietas las nuevas que ya están en buen orden entre sí, mueve solo las demás a los huecos entre sus vecinas y, cuando tiene que renumerar, deja `NEW_DUE_GAP` entre posiciones para que lo de los lotes siguientes quepa sin desplazar nada; a igualdad, se quedan quietas las primeras de la cola, que son las que se están estudiando. YAGO lo pidió. Además, el procedimiento de sincronización de los dispositivos queda escrito en `docs/owner.md`. Vive en: `anki.py` (`new_due_plan`, `reorder_new`), `docs/design.md` («Anki» y «Garantías»), `docs/owner.md` («Sincronizar sin perder nada»), pruebas en `tests/`.

### 2026-10-09 · Cada cosa, una vez por tarjeta

YAGO pidió una crítica del mazo con lo que le importa (pronunciación intuitiva, el porqué de los hanzi, contrastes) y sin saturar las notas con lo mismo en muchos sitios. Medido sobre las 2150 tarjetas, la tarjeta típica estaba bien (3 o 4 apartados), pero la repetición era sistemática: el apartado «Para no confundirlo con…» salía en 416 tarjetas y su pareja estaba siempre ya en un recuadro encima; 149 de 209 pistas de los recuadros repetían el pinyin o el significado de su fila; 16 hanzi tenían dos imágenes para recordar en la misma tarjeta (casi siempre la suya y la del sistema); 32 tarjetas contrastaban la misma pareja en dos recuadros; y unos 30 comentarios repetían un recuadro. Ahora: la frase de la pareja va en su fila; cada pista dice solo lo que separa (164 reescritas; `check` avisa); su propia imagen, o su análisis del carácter, sustituye a la del sistema en esa tarjeta, sin borrar nada de `hanzi.yaml`; una tarjeta de matiz no repite su respuesta en recuadros, una de contraste trae solo el suyo y un recuadro contenido en otro no se repite; los comentarios que solo repetían un recuadro se quitaron y los que mezclaban se recortaron. La línea de AFI deja las tarjetas: la pronunciación intuitiva la dan las notas en palabras; sigue en el cuaderno y la web. Contó también que en las tarjetas de decir no teclea: responde de cabeza, mira y se puntúa; el 71 % de «Otra vez» es su propia nota, no un efecto de teclear. Vive en: `anki.py` (`partner_example`, `covered_groups_dropped`, `cue_repeats`, `memory_chars`), `docs/design.md` («Ejemplos automáticos», «Grupos», «Garantías»), `3-data/lexicon/`.

### 2026-10-09 · Equilibrio medido: tope por palabra, mezcla de lo que viene y cola

YAGO preguntó si las tarjetas por palabra y las proporciones no deberían estar indicadas y luego comprobadas. Las tarjetas por palabra ya se dirigían al escribir (`use` fija la base y `scaffold` solo genera esa), pero los extras se acumulaban sin tope (十 tenía 10, 要 9) y ninguna proporción estaba escrita. Ahora: el presupuesto es su tiempo y la cifra que se cuida son las palabras nuevas al día; tope de 6 tarjetas por palabra para lo que entre desde hoy (lo anterior lleva progreso y se queda), con `accept_cards` si un extra se justifica; la mezcla se mide en las próximas 400 nuevas, no en el mazo (oír ≥ 1/3, decir ≥ 1/4, leer ≤ 1/4, otros ≤ 1/4; hoy, 40, 28, 15 y 17 %); y la cola de su nivel avisa por encima de 21 días (hoy, 47). Todo sale solo en `stats` y en el review de cada lote. Las primeras cifras reales: unos 14 minutos y 15 nuevas por día de estudio, 9,5 palabras nuevas. Escalonar las tarjetas de decir tras las de leer y escuchar cambia cómo estudia: queda como decisión suya en el próximo review. Vive en: `docs/goal.md` («Cuánto y en qué proporción»), `anki.py` (`balance_report`, `balance_section`, `cards_per_item`), `docs/design.md` («Lo que se queda», «Review», «Garantías»). (revocada en parte: 2026-11-30)

### 2026-10-10 · Tarjetas que se puntúan de cabeza, huecos, parejas que suenan juntas y nuevas siempre mezcladas

El review 008 trajo, en «Tus notas», una crítica del diseño: casi no le salían huecos ni traducciones ni situaciones; las tarjetas de «¿cuándo cada uno?» con seis opciones y un párrafo detrás no se pueden puntuar («bórralas»); las parejas de sílabas sonaban de una en una, sin la otra para comparar («si no puedo contrastar de oído en una misma tarjeta, no me sirve»), y las pasaba con «fácil» sin saberlas; las de «lee en voz alta» con el pinyin delante no aportan, porque ya imita cada audio; la teoría de pronunciación la quiere como preguntas directas y en corto, sin tanto texto debajo; el reverso, de más a menos importante; y el grupo entero de las palabras de pregunta debajo de 谁 «extralimita el propósito de la tarjeta». Después: «el mazo siempre debe estar mezclado en términos de tipo de tarjeta». Visto en Anki: las primeras 100 nuevas no traían ninguna de decir, porque el orden por pasos y temas hacía bloques de un solo tipo. Decidido: las nuevas se mezclan siempre por lo que entrenan, en proporción y calculado sobre las que siguen nuevas (la primera subida lo calculaba con todas, y como casi todas las de leer del principio ya estaban vistas, la pronunciación quedaba en bloque al frente: ahora va en su propia cola, repartida, más o menos 1 de cada 10), con los pasos de una palabra separados un día de estudio (resuelve también la decisión pendiente de escalonar decir tras leer y oír); una tarjeta pide una cosa con respuesta corta (aviso por encima de 160 caracteres), y los 13 matices de párrafo pasan a situaciones y huecos; varios huecos por regla, cada uno en su frase, con las opciones en la consigna; las parejas para oír suenan las dos en la misma tarjeta (las 24 tarjetas de una sílaba pasan a 12 de pareja, más 出 / 去 y el sandhi de 一 y 不); las de «lee en voz alta» de pronunciación pasan a preguntas directas (`x.rule.`) y se añaden vocales para oír y completar; el reverso se ordena por importancia, con hasta tres ejemplos con audio y la sílaba de cada carácter; fuera de su tarjeta, un grupo de más de cuatro no se muestra. Las respuestas por defecto del review 008 que se aplican: nada de un nivel superior en los recuadros (las notas que nombran una palabra de más arriba siguen marcadas con «[HSK n]», 24 de 458, y se pregunta qué hacer con ellas), cuatro o cinco diálogos por lote, «Tus notas» del review como sitio oficial de sus apuntes (`homework-feedback.md` queda como cuaderno opcional) y `sense_level` para fijar el nivel de un sentido (entra 王 apellido). Se borran 56 tarjetas sustituidas; casi ninguna tenía repasos. Vive en: `docs/goal.md` («Cuánto y en qué proporción», «Cómo se practican las frases»), `docs/design.md` («Tarjetas», «Anki», «Datos», «Niveles», «Garantías»), `anki.py` (`new_card_order`, `interleave_streams`, `card_fields`, `validate`). (revocada en parte: 2026-10-11, las preguntas de teoría de pronunciación; 2026-11-30, «Tus notas» del review como sitio de sus apuntes)

### 2026-10-10 · Sin cuaderno de deberes

En el review 008, YAGO contestó que `homework-feedback.md` «se puede borrar»: nunca lo usó y sus apuntes llegan siempre en «Tus notas» del review. El lote 009 lo había dejado como cuaderno opcional; al repasar el review después del cierre se vio que no era lo que pidió. Decidido: se quita el archivo y su manejo en `close-batch`; los apuntes entre clases y de los deberes van en «Tus notas» del review abierto. Vive en: `docs/design.md` («Flujo de un lote»), `1-inbox/README.md`, `anki.py` (`close_batch_plan`). (revocada en parte, «Tus notas» del review: 2026-11-30)

### 2026-10-11 · La teoría de pronunciación sale de las tarjetas

En las notas del review 009, YAGO escribió que había pasado a un cuaderno de papel todo lo que es teoría de pronunciación y que no quiere tarjetas dedicadas a ella ni reversos que se paren en explicar cuándo un tono suena como otro: «erradícalas». Lo de oír, en cambio, sí, y mucho. Pidió además que nada de la lista de reglas que el agente le había resumido en el chat (sandhi de 一 y 不, terceros tonos, aspiración, las tres familias de sibilantes, las vocales, -n y -ng) conste en ninguna tarjeta. Una de esas explicaciones, además, repetía la misma sílaba dos veces en un reverso. Decidido: se borran las 18 preguntas de regla (`x.rule.`) y las tarjetas de teoría de oído (¿con qué tono suena 不?, ¿cuántas sílabas oyes?, ¿cuál lleva soplo?, 你好 escrito frente a oído, y la pareja 一本 / 一个, que pidió borrar, con la de 不是 / 不好); el reverso ya no muestra la regla de las entradas `p.` ni las trampas del pinyin, que se quitan del código; las parejas para oír, los dictados, las vocales para completar y las tarjetas de tonos se quedan, sin la regla; las notas que solo explicaban un cambio de tono se quitan; sus propias pistas de sonido (`sound`) se quedan. Las entradas `p.` siguen en el diccionario (cuaderno y web) y ya no piden tarjeta de decir. Se descartó dejar la explicación al final del reverso, que él había aceptado en una nota anterior: la última nota pide que no conste en ninguna parte. Vive en: `docs/goal.md` («El pinyin por delante», «Cómo se practican las frases»), `docs/design.md` («Pronunciación: pista propia», «Tarjetas», «Cobertura», «Garantías»), `anki.py` (`card_fields`, `required_cards`).

### 2026-10-11 · Construir: producción libre, con material y modelos

YAGO propuso en el chat una tarjeta que le dé unas palabras de alto cruce y le obligue a montar con ellas una o varias frases, y que detrás ponga varias posibles con su audio. Pidió cinco palabras mejor que tres, para mezclar con libertad («no quiero que sea solo ordenar sino realmente usar estas u otras para crear significados»), escenas concretas, cotidianas pero poco habituales (en una tienda, antes de empezar una reunión, en el metro, cenando solo con una mesa al lado), y que sea una tarjeta principal: «es como funciona realmente la cabeza: me sé algunas palabras, pero debo hilarlas para que se acoplen bien al contexto». No retroactiva («al principio era más importante el vocabulario suelto y ahora empezamos a formar frases»), y no le importa que las sesiones se alarguen. Choca con la regla «nada de producción libre», que se escribió porque inventar sin modelo no educa: aquí hay material (palabras que ya sabe) y modelos detrás, así que la regla se cambia y queda solo para lo que no tiene ninguna de las dos cosas. Decidido: tipo `compose`, de 3 a 6 palabras del mazo y al menos dos frases modelo del mazo, cada una con otra mezcla; autoevaluación; las dudas van a «Tus notas»; varias por lote. Vive en: `docs/goal.md` («Cómo se practican las frases»), `docs/design.md` («Tarjetas», «Gramática», «Garantías»), `anki.py` (`compose_rules`, `card_fields`).

### 2026-10-11 · Elegir entre opciones y consignas a la izquierda

YAGO pidió que el texto de las preguntas vaya alineado a la izquierda («me molesta un poco que estén centrados») y poner a-b-c-d-e donde convenga, como en las preguntas de repaso que le hizo el agente en el chat. Decidido: la consigna va a la izquierda en todas las tarjetas, y cualquier tarjeta puede llevar opciones (`prompt.options`, de 2 a 5) con la buena en `answer.choice`; detrás sale la buena con su letra y la respuesta de siempre. Vive en: `docs/goal.md` («Cómo se practican las frases»), `docs/design.md` («Tarjetas», «Garantías»), `anki.py` (`choice_rules`, `card_fields`, `CSS`).

### 2026-10-16 · Lo de clase, primero, sea del nivel que sea

En el review 010, YAGO pidió que lo de clase «primara e importara más que todo el resto de cosas»: lo que viene de las diapositivas, los deberes y sus apuntes de clase tiene que salir en Anki lo antes posible, sin importar el HSK; y se quejaba de que le salían cosas de niveles altos que no había visto en clase (给 y 跟, que en el HSK 3.0 son de nivel 1) mientras lo trabajado en clase no salía. Medido: con el orden por nivel, 年纪, 左右 y 属 (HSK 3), 阿姨 y 有趣 (HSK 4) y 猜 (HSK 5), todo de las clases del 13 y del 15, salían hacia la nueva 2400, unos seis meses después, e incluso 多大 (HSK 1, de clase) tardaba tres. Eligió el orden dentro del bloque: por fecha de clase, de la primera a la última (descartadas: la última clase primero, y solo la última clase delante). Decidido: las tarjetas con algún objetivo de clase (`source.origin` `class` o `class-audio`) salen antes que todo, clase a clase y mezcladas dentro de cada una; después, el resto nivel a nivel. Los apuntes de clase de los lotes 001 y 002 (las hojas del cuaderno del 21 y el 23 de septiembre, y la parte de clase del 29) pasan a `origin: class`. Vive en: `docs/goal.md` («Qué entra y qué sale primero»), `docs/design.md` («Niveles»), `anki.py` (`new_card_order`, `class_date`), pruebas en `tests/`. Es una hipótesis en prueba: `docs/hypotheses.md`. (revocada en parte: 2026-10-19, el orden entre clases)

### 2026-10-16 · Las de oír, retos y menos a menudo

En el review 010, YAGO escribió que las de oír no le gustan: tienen que ser retos («no puro entender 对不起, que lo entiende todo el mundo») y no puede haber tantas, porque ahora tiene que aprender muchas palabras y sus hanzi; más adelante, cuando toque entender más, sí. La primera versión exigía la escucha solo a frases de al menos 8 hanzi o con números, y dejaba fuera 358 tarjetas. La descartaron sus propios ejemplos de buenas escuchas, los dictados con que la profesora empieza cada clase (您贵姓？, 小猫很可爱。, 这个人是不是你的朋友？, 他二十二岁。): son cortos, pero mezclan vocabulario. Decidido: una frase pide tarjeta de escucha salvo que sea una fórmula hecha, toda de expresiones o de palabras de saludo y cortesía (se quitaron 10, ninguna estudiada); `listen` en la frase decide a mano, con motivo; la cola de oír pesa 0,6 al mezclar, así que sale menos a menudo (en las primeras 800 nuevas, del 40 % al 27-31 %) sin borrar nada; y la mezcla objetivo pasa a oír ≥ 1/4 y leer ≤ 1/3. Vive en: `docs/goal.md` («Cuánto y en qué proporción», «Las de oír, retos»), `docs/design.md` («Cobertura»), `anki.py` (`listen_challenge`, `STREAM_WEIGHT`, `SKILL_TARGETS`).

### 2026-10-16 · 20 nuevas al día, palabras de pinyin para oír y el review con contexto

Tres respuestas del mismo review. Ritmo: a la pregunta de la cola (59 días de HSK 1 a 30 al día, cinco meses a su ritmo de 12), eligió subir a 20 nuevas al día; el límite de Anki sigue en 30 y los días de cola se calculan a 20 (`STUDY_PACE`). Palabras de los ejercicios de pinyin (las listas de la 1-2 para oír el tono neutro, las abreviaturas y j q x frente a z c s): «solo para oír», y las útiles de HSK 1 y 2 como palabras normales; nada raro de HSK 4 o 5. Decidido: entran para oír las útiles de HSK 1 y 2 y unas pocas muy cotidianas de HSK 3; las demás esperan en el desván (la única excepción a «lo de clase nunca va al desván») y las literarias o de registro escrito quedan fuera. El review: pidió más contexto en cada punto («de dónde viene, etcétera») y que le dé minilecciones de lo que le falta, «los ruedines de mi profesora». Vive en: `docs/owner.md` («Decisiones»), `docs/goal.md` («Filtro de lo que entra», «Cómo se le habla: el review»), `anki.py` (`STUDY_PACE`). (revocada en parte: 2026-10-19, el ritmo pasa a 30; 2026-11-30, el review)

### 2026-10-16 · Un registro de hipótesis de aprendizaje

YAGO preguntó si hay alguna parte del sistema donde registrar lo que se ha ido corrigiendo porque no funcionaba, para no repetir errores y acumular buenas prácticas o hipótesis de aprendizaje probadas o descartadas. `decisions.md` cuenta qué se decidió y por qué, pero nunca vuelve a juzgar si funcionó; las fricciones y la retrospectiva miden el trabajo, no el aprendizaje. Decidido: `docs/hypotheses.md`, una entrada por hipótesis con cómo se mide y su estado (en prueba, confirmada o descartada), revisada en cada review («¿Funciona?») y cerrada en la retrospectiva. Vive en: `docs/hypotheses.md`, `docs/design.md` («Retrospectiva»).

### 2026-10-16 · Colores por tono en todo el mazo

YAGO contó que lo que más le cuesta es recordar dónde van los tonos, de oído y al ver la palabra. El agente propuso colorear por tono, que el diseño descartaba (los colores solo alineaban hanzi y pinyin), y YAGO lo pidió para todo el mazo y en el momento («SUPER buena idea»). Decidido: cada sílaba del pinyin y su hanzi llevan el color de su tono en todas las tarjetas; el neutro va del color del texto, como pidió («¿el neutro puedes hacerlo blanco?»: blanco de noche, negro de día). Para no adelantar respuestas, un hanzi solo se colorea donde su pinyin ya se ve en ese lado de la tarjeta. El subrayado de colores que alineaba las palabras de una frase pasa a gris, para no competir con los tonos. Vive en: `docs/design.md` («Colores por tono»), `docs/goal.md`, `anki.py` (`tone_color`).

### 2026-10-16 · Antes de subir, el móvil sincronizado

Al revisar con las copias de seguridad de Anki qué había cambiado con el lote 011, se vio que 95 tarjetas estudiadas en el móvil entre el 1 y el 8 de octubre nunca guardaron su progreso, y al sincronizar el 16 pasó lo mismo con 47 estudiadas del 11 al 15. YAGO estudia en el móvil; si el móvil no ha sincronizado, `push` no puede bajar esos repasos, reordena las nuevas en el ordenador y, al sincronizar, Anki se queda con la versión del ordenador (como nueva) y solo guarda el historial. El historial permitió reconstruirlo: 42 de las 47 volvieron con su intervalo y su fecha (`setDueDate` y el intervalo del último repaso), 5 a medio aprender quedaron como nuevas y 2 estudiadas que habían quedado en un subdeck borrado volvieron a su tema. Decidido: antes de cada subida, el agente pide a YAGO que sincronice el móvil y espera a que lo confirme (la sincronización automática no le funciona en el iPhone). Que `push` lo compruebe por sí mismo, y recuperar las 95 de principios de octubre, queda para el lote 012. Vive en: `docs/owner.md` («Sincronizar sin perder nada»).

### 2026-10-19 · La última clase, delante

Con el orden de la primera clase a la última, lo de la semana salía unas siete semanas después: cada clase trae unas 100 tarjetas y hay dos por semana, más de lo que entra a 20 nuevas al día, así que lo último quedaba cada vez más lejos. YAGO lo decidió en el chat del 16 y lo confirmó en el review 011: lo de la clase más reciente sale primero; detrás, lo atrasado, de la primera clase a la última. Cada clase nueva salta delante. Añadió que lo que no es de clase pero va muy ligado a algo de una clase (lo que él apunta en el review a raíz de la clase) puede salir con ella: lo decide el agente con `source.with_class`. Descartado: seguir en orden cronológico. Vive en: `docs/goal.md` («Qué entra y qué sale primero»), `docs/design.md` («Niveles»), `anki.py` (`new_card_order`, `class_date`), pruebas en `tests/`. (revocada en parte: 2026-10-19, las dos colas)

### 2026-10-19 · Oír una frase para decir, solo si es de clase

Dentro del bloque de clase, las de oír seguían siendo un tercio de las nuevas. En el chat del 16 se vio que la tarjeta de decir no entrena lo mismo que la de oír (al girar la de decir ya sabes qué dice; en la de oír hay que descifrarla, como en los dictados de la profesora), así que la de oír no sobra en lo de clase. Decidido, y confirmado en el review 011 («sí, hazlo»): una frase que se practica para decir lleva tarjeta de oír solo si es de clase o si se decide a mano (`listen: true`). Se quitaron 231 tarjetas de oír sin ningún repaso; las 10 que tenían alguno en el historial se quedan con `listen: true` hasta que YAGO diga. La cuenta se hizo con el historial de repasos y no con el estado: una tarjeta que había perdido su progreso parecía nueva. Vive en: `docs/goal.md` («Las de oír, retos»), `docs/design.md` («Cobertura»), `anki.py` (`required_cards`), pruebas en `tests/`.

### 2026-10-19 · 30 nuevas al día

En el review 011 se propuso pasar de 20 a 30 nuevas al día: tiene tiempo y hacer tarjetas le ayuda. YAGO lo eligió al empezar el lote 012. El límite de Anki ya era 30; los días de cola se calculan ahora a 30. Se vuelve a 20 si los repasos pasan de una hora al día o el «Otra vez» pasa del 30 %. Vive en: `docs/owner.md` («Decisiones»), `anki.py` (`STUDY_PACE`). (revocada: 2026-12-04, el ritmo pasa a 40)

### 2026-10-19 · `push` no sube sin el «ya» del móvil

El 16 se vio que dos subidas habían pisado lo estudiado en el móvil sin sincronizar (95 tarjetas del 1 al 8 de octubre y 47 del 11 al 15). La regla de pedir antes a YAGO que sincronice ya estaba escrita; ahora la aplica el código: `push` se niega sin `--phone-synced`, que el agente solo pasa con la confirmación de YAGO. De las 95, al revisarlas con el historial, 33 estaban aprendidas y se recuperaron como repasos para ese día (FSRS vuelve a calcular con su historial); 66 solo habían pasado los pasos de minutos y siguen como nuevas, como las 5 del 16. Y como una tarjeta que perdió su progreso parece nueva, `push --prune` mira ahora el historial: una huérfana con repasos reales no se borra. Vive en: `docs/owner.md` («Sincronizar sin perder nada»), `docs/design.md` («Anki», «Garantías»), `anki.py` (`cmd_push`, `orphans`), pruebas en `tests/test_anki_connect.py`.

### 2026-10-19 · El reverso, en orden y sin notas dobles

En las notas del review 011, YAGO escribió que los bloques del reverso «se apilan sin orden ni concierto», que la mnemotecnia debería ser más clara y decir de qué palabra es, que también hacen falta en las frases, que algunas tarjetas traen dos «NOTA» donde debería haber una (我的错), que en una tarjeta de vocales no puede quedarse sin saber qué significa la palabra y que en el matiz 早上 / 明天 faltan sonidos y las explicaciones de abajo no están equilibradas. Decidido, al nivel que lo arregla para todas: un orden fijo de bloques (en clase, mnemotecnia, cómo suena, notas; el análisis del carácter junto a «Sus caracteres»); la mnemotecnia dice de qué hanzi es y tiene color e icono propios; las notas de una misma entrada salen en un solo bloque, con «Palabra a palabra» delante (60 entradas tenían dos); las mnemotecnias de las palabras de una frase y de los caracteres de una palabra salen también, hasta tres; de una entrada de pronunciación solo salen las pistas de sonido propias (la teoría no va en las tarjetas); y el matiz lleva una fila por palabra con su audio, sin las notas ni los caracteres de solo una. El significado que faltaba en las vocales era un fallo de datos: una coma sin comillas dentro de `{…}` partía el texto, y pasaba en 16 sitios; ahora `check` lo da como error. Vive en: `docs/design.md` («Tarjetas», «Garantías»), `anki.py` (`card_fields`, `spread_mnemonics`, `split_values`), pruebas en `tests/`.

### 2026-10-19 · Una franja del día dibujada

YAGO preguntó si no se podían hacer mini diagramas para entender cosas como 早上 frente a 上午. Decidido: un grupo puede llevar `timeline` (palabra, hora de inicio y de fin) y el reverso dibuja la franja del día, con la palabra que se pregunta resaltada; sale en las tarjetas del grupo y en las de cualquier palabra de la franja. La primera, las partes del día. Vive en: `docs/design.md` («Tarjetas», «Datos»), `anki.py` (`timeline_html`), pruebas en `tests/`. (revocada: 2026-11-30)

### 2026-10-19 · Los deberes son material, no un examen

Los deberes del 13 que YAGO guardó como hechos estaban en blanco. Preguntado, contestó que no los hace para el mazo: son documentos que le da su profesora, el agente los usa para crear tarjetas como si estuvieran resueltos, y resolverlos y corregirlos es cosa de la profesora y de él. Decidido: todo PDF de deberes es material de clase; el agente los resuelve y usa las soluciones, y nunca espera ni pide una copia hecha. Si una copia hecha trae sus respuestas, pueden servir para «Para entender». Vive en: `docs/goal.md` («Las clases y la investigación propia»), `docs/design.md` («Flujo de un lote»).

### 2026-10-19 · Fórmula o ejemplo: diseño, sin aplicar

En sus apuntes del 18, YAGO pidió separar dos clases de frase que hoy solo distingue el archivo en que viven: las fórmulas, que se usan tal cual en muchas situaciones (好久不见, 这个怎么样？), y los ejemplos, que enseñan cómo funciona una palabra (谢谢你的礼物！). Decidido el diseño, a petición suya y con lo que menos mueve: un campo `kind: formula | example` en cada frase; la exportación lo lleva como añadido compatible (`schemaVersion` sigue en 2); `check` da error si el valor no es uno de los dos y avisa de las que falten en cuanto la clasificación empiece. Los temas no se mueven por el `kind`: una fórmula fuera de su situación se propone mover a ese tema, y los ejemplos se quedan donde están. La clasificación de las 600 frases va propuesta en el review 012 y se aplica en el 013, cuando él la corrija. Vive en: `docs/design.md` («Datos»), `anki.py` (`validate`, `export_dictionary`), pruebas en `tests/`.

### 2026-10-19 · Lo de clase, por dos colas

Recién subido el lote 012, YAGO probó el orden con una frase de los deberes del 13 (她看起来很年轻): la clase del 15 iba delante y la del 13, de la misma semana, quedaba al final del bloque atrasado, unos 33 días después. Pidió una solución definitiva, no un remiendo. Las dos alternativas a mano no lo son: «la última semana delante» tiene una frontera arbitraria que vuelve a separar clases vecinas, y «de la más reciente a la más antigua» deja lo antiguo sin salir mientras entre más de lo que estudia (unas 200 tarjetas de clase a la semana frente a unas 210 estudiadas). El problema es que quiere dos cosas a la vez, y una sola cola no las da. Decidido, con su «sí»: lo de clase sale por dos colas mezcladas en proporción fija, 7 de cada 10 de la reciente (de la clase más nueva hacia atrás) y 3 de la atrasada (de la más antigua hacia delante), que se encuentran en el medio; después se vuelve a mezclar por tipo el bloque entero, porque al juntar dos principios de clase se amontonaban las de oír (36 % en las primeras 400, frente al 29 % con la segunda mezcla). Con sus datos, la clase del 13 pasa de empezar hacia la nueva 1000 a la 106, y lo de septiembre sale desde la segunda. Vive en: `docs/goal.md` («Qué entra y qué sale primero»), `docs/design.md` («Niveles», «Garantías»), `anki.py` (`class_queues`, `CLASS_RECENT_SHARE`, `new_card_order`), pruebas en `tests/` (las medianas de las clases recientes van en orden y la más antigua sale entre las 10 primeras).

### 2026-10-19 · Lo que pega de sus consultas

En el review 011, más de la mitad de «Tus notas» eran textos de un asistente: dos exámenes de 20 frases, chuletas de gramática y tablas, de HSK 1 a 5. No había regla: un lote podía meterlo todo y otro nada. En el lote 012 YAGO eligió filtrarlo a HSK 1-2 y, al revisar las directrices, aceptó escribirlo como regla. Decidido: es investigación propia; entra lo de su nivel o uno por encima, con los contrastes y las frases cortas primero; lo de más arriba espera en el desván con su explicación; no adelanta a lo de clase; las explicaciones largas se resumen en una nota, un matiz o un hueco; lo poco natural se corrige o se descarta. Vive en: `docs/goal.md` («Las clases y la investigación propia»).

### 2026-10-19 · Lo que suena parecido, buscado solo

En las notas del review 011, YAGO pidió detectar «de forma sistemática» las palabras del mazo que suenan parecido (休息 / 学习), para contrastarlas. `check` solo vigilaba las idénticas sin tonos (住 / 猪); las parecidas dependían de que él se diera cuenta. Decidido, al revisar las directrices tras el lote 012: el código busca las parejas de palabras para oír o decir con las mismas sílabas salvo una, que solo se separa por un rasgo que a un hispanohablante le cuesta (zh / z / j, ch / c / q, sh / s / x, la aspiración, -n / -ng, u / ü, iu / ue), sin las que ya tienen grupo o pareja para oír; el review trae las 12 más básicas en «Suenan parecido» y él marca las que confunde. No se crean grupos solos: con el mazo creciendo, un contraste que no le hace falta es una tarjeta de más. Hoy salen 42 parejas. Vive en: `docs/goal.md` («Huecos y propuestas»), `docs/design.md` («Log, review y estado», «Pronunciación», «Garantías»), `anki.py` (`near_soundalikes`, `near_review_lines`), pruebas en `tests/`. (revocada en parte, que él marque las que confunde: 2026-11-30)

### 2026-10-19 · Limpieza de las directrices, sin cambiar reglas

Al revisar las directrices tras el lote 012, YAGO aceptó una pasada de limpieza: los documentos habían crecido y una regla vieja contradecía a una nueva (los matices «sin audio»). Una revisión punto por punto (documento contra documento y contra el código) encontró 30 hallazgos; ninguna función de la tabla de garantías falta ni hay referencias rotas. Se aplicaron 27, que no cambian ninguna regla: cifras de ritmo que ya no eran ciertas o eran del dueño (goal.md, design.md, README), restos de «nivel a nivel» y de «la primera clase a la última» frente al orden con lo de clase delante, la tabla de cobertura que daba oír a toda frase para decir, la excepción de las palabras de pinyin al desván, valores del preset repetidos en design.md, el esquema del desván copiado de `3-data/README.md`, porqués en pasado y un pendiente con fecha en design.md, el audio del matiz, enlaces a sus hipótesis desde las reglas que nacen de ellas, puntos repetidos en owner.md, el README en inglés (el `push` a mano, el reverso con AFI y trampas que ya no existen, el ritmo) y una regla de comentarios duplicada en AGENTS.md. Quedan para que decida él tres que cambiarían una regla: separar los pasos de una palabra un día entero a 30 nuevas al día (`STAGE_GAP`), si el agente puede crear un matiz por su cuenta, y cuántos lotes a la semana con su nuevo horario. Vive en: `docs/goal.md`, `docs/design.md`, `docs/owner.md`, `README.md`, `AGENTS.md`.

### 2026-10-19 · Tarjetas sin miedo, lotes cuando los pida y un día entre pasos

Las tres reglas que dejó para él la limpieza de las directrices. **Tarjetas**: «literalmente cualquier tarjeta que veas que es útil para mí, créala, sin intentar ser parco… me ayudas mucho». La regla decía que los extras de una palabra solo entraban con un motivo visto y que el matiz lo pedía él. Decidido: el agente crea toda tarjeta que vea útil (contrastes, matices, huecos, construir, oír las dos) sin esperar a que la pida, y cuenta en el review las que crea por iniciativa propia; el tope por palabra queda como alarma, con «le es útil» como motivo suficiente; lo que vigila la carga son los minutos al día y la mezcla. **Lotes**: «cada vez que te los pida, no va a haber medida»: sin costumbre fija. **Pasos de una palabra**: «lo que creas mejor»: un día de estudio, como se decidió el 2026-10-10; `STAGE_GAP` pasa de 15 a 30, las nuevas de un día a 30 al día, para que la segunda tarjeta llegue cuando recordar ya cuesta. Vive en: `docs/goal.md` («Quién aprende», «Cuánto y en qué proporción»), `docs/design.md` («Cobertura», «Tarjetas»), `docs/owner.md` («Decisiones»), `anki.py` (`STAGE_GAP`).

### 2026-10-20 · Coherencia entre documentos y `close-batch` sin `git add -A`

Una revisión de todos los documentos encontró reglas que decían cosas distintas en sitios distintos, sin cambiar ninguna regla vigente. Las entradas superadas llevan ahora su «(revocada)»; el README ya no recomienda un lote por semana y dice que la subida espera al móvil sincronizado; el flujo de `docs/design.md` pide `gaps` junto a `lookup`, espera el «ya» del móvil antes de `push` y nombra en su sitio los apartados del review que solo vivían en otros documentos («Lo que cambió en tu mazo», «Para entender», «¿Funciona?»). Además, `close-batch` hacía `git add -A`, lo que `AGENTS.md` prohíbe: ahora añade lo ya versionado que cambió y lo nuevo solo dentro de las carpetas del flujo, así que un archivo suelto en la raíz nunca entra en el commit del lote. Vive en: `README.md`, `docs/design.md`, `AGENTS.md`, `anki.py` (`cmd_close_batch`, `BATCH_COMMIT_PATHS`).

### 2026-10-20 · Un apunte archivado, retocado a petición de YAGO

Los apuntes se archivan intactos, pero el repositorio es público y YAGO pidió quitar de un apunte del lote 003 (`sin-fecha_pegado-en-el-chat-2.md`) un comentario suyo entre paréntesis que no aportaba nada al mazo ni a ninguna decisión. Se quitó solo ese paréntesis; la frase en chino que lo acompañaba sigue. El historial de git no se reescribe (rompería las etiquetas `lote-NNN` y la versión que fija infraphysics), así que el texto anterior sigue en el commit de entonces. Es una excepción, no una regla nueva: cualquier otro retoque de un apunte archivado lo pide YAGO.

### 2026-10-21 · FSRS optimizado, cada 10 lotes

La decisión del 2 de octubre dejaba pendiente, «en unas semanas», optimizar FSRS con los repasos de YAGO. El 21 de octubre, con 835 repasos del mazo en el ordenador (unos 420 de un día posterior al primero), lo pulsó él: el optimizador usó 670 y sustituyó los parámetros por defecto. Los tres primeros salen en 0,04 días: una palabra recién vista le dura poco más de una hora, coherente con su 21 % de «Otra vez». Con tan pocos repasos el ajuste es aproximado, así que se repite: YAGO pidió que se le recuerde cada 10 lotes más o menos. Sin reprogramar lo ya programado («Reschedule cards on change» apagado): cada tarjeta adopta los parámetros en su siguiente repaso, sin avalancha. Vive en: `docs/owner.md` (cómo y cuándo), `2-digests/state.md` (el próximo). (revocada en parte: 2026-11-30)

### 2026-10-23 · Fórmula o ejemplo, aplicado; Compras se divide

La clasificación propuesta en el review 012 se aplica tal cual (no corrigió ninguna fila), con sus tres dudas resueltas como proponía: los diálogos y las ristras de números son ejemplos, y las preguntas fijas en tercera persona, fórmulas. Las 638 frases llevan su `kind`; las 63 fórmulas que vivían en un tema que no era su situación se mueven a él con sus 88 tarjetas. A la vez, Compras se divide en «Compras» (tiendas, precios, pesos, entradas) y «Comida y bebida», como se anunció, para que las tarjetas cambien de subdeck una sola vez. Al aplicarlo salió un fallo: el código reconocía una frase porque no tenía `kind`, así que, clasificadas todas, ninguna exigía ya tarjetas, sin aviso; ahora se reconoce por sus segmentos (`is_sentence`), con su prueba. Vive en: `3-data/`, `anki.py` (`is_sentence`, `required_cards`, `cmd_scaffold`).

### 2026-10-23 · El contexto que se ve, antes que la tarjeta

YAGO (inbox del lote 013): le salió el matiz «我都喜欢 y 我什么都喜欢» sin haber visto nunca 喜欢, que solo iba de contexto en sus 58 tarjetas; propuso que una tarjeta no salga antes que su contexto. Decidido, con un matiz que da la medida: cuenta lo que la tarjeta enseña escrito en el anverso (la consigna y sus opciones, el material de construir y el contexto de las que muestran hanzi: huecos, matices, contrastes, estructuras, comprensión), no las palabras que suenan en una de oír ni las que hay que decir en una frase, porque ver frases desde el principio es una regla suya. Al mezclar, una tarjeta espera a que haya salido alguna de cada palabra que enseña si esa palabra está en el mismo tramo; si está en otro (otro nivel), su primera tarjeta se adelanta delante. Descartado adelantar sin más todas las palabras de contexto: leer subía al 43 % de las próximas 400 nuevas y decir bajaba al 14 %. Con la regla dentro de la mezcla, la proporción no cambia y ninguna tarjeta enseña una palabra sin ver. Vive en: `docs/goal.md` («Siempre mezclado»), `docs/design.md` («Anki», «Garantías»), `anki.py` (`shown_context`, `prompt_words_finder`, `interleave_streams`, `context_first`), pruebas en `tests/`.

### 2026-10-23 · Lo que te dicen, en un bocadillo; el chino de matices y contrastes, grande

En las notas del review 012, sobre una tarjeta de situación («Alguien dice algo… «Pekín no hace calor, ¿verdad?»»): que lo que te dicen salga como un bocadillo, con el hanzi y el pinyin grandes, y debajo otro bocadillo con «…», en todas; y sobre 我们下午见吧, que detrás le traduzca lo que le dijeron. Sobre los matices y contrastes: «no las escribas en formato línea, que se ve pequeño», grandes y con una línea solo para «/» entre medio. Decidido: un campo `said` en la consigna (el chino que te dicen; si es una frase del mazo, con su formato y su audio; si no, con `said_es` para traducirlo), que la tarjeta dibuja delante con su audio y detrás con su traducción; las 15 tarjetas donde alguien decía algo, pasadas a él. El chino de la consigna de un matiz y los miembros de un contraste, uno debajo de otro, grandes, con «/» entre medio. Vive en: `docs/design.md` («Tarjetas»), `anki.py` (`card_fields`, `stack_html`, `nuance_pieces`, `said_translation`), `check` y pruebas.

### 2026-10-23 · «Uso real», un recuadro propio

YAGO preguntó si los comentarios de uso coloquial (机票 frente a 飞机票, 吃饭了吗 como saludo) podían tener su propio recuadro. Decidido: un tipo de comentario `usage`, «Uso real», con su color, entre la mnemotecnia y las notas: cómo se dice de verdad, separado de la explicación verificada. Vive en: `docs/design.md` («Comentarios»), `3-data/README.md`, `anki.py` (`card_fields`, CSS).

### 2026-10-23 · La trampa del hueco vacío

YAGO pidió una tarjeta «exactamente como una trampa», un hueco en el que no va nada (大家都＿忙: ni 是 ni hace falta 很). Un hueco tapaba siempre una palabra de la frase. Decidido: un hueco puede ser un sitio vacío detrás de una palabra (`gap_after`), con las opciones en la consigna y «(nada)» entre ellas; `check` exige que esa palabra esté en la frase. Vive en: `docs/design.md` («Tarjetas»), `anki.py` (`render_sentence`, `validate`), pruebas en `tests/`.

### 2026-10-23 · Su nombre en chino, 孟逸辰

YAGO pidió cambiar 雅戈 Yǎgē y 门多萨 Ménduōsà por 孟逸辰 Mèng Yìchén. Cambia la respuesta de las tarjetas, así que van con IDs nuevos: las 13 tarjetas del nombre antiguo se retiran del mazo (en Anki, `--prune` no borra las que tienen repasos) y 门多萨 y 雅戈 quedan descartados con su motivo. Las lecturas de comprensión, el sonido de 多 y los calcos de 叫 y 姓, que lo usaban de ejemplo, pasan al nombre nuevo conservando su ID: lo que preguntan no cambia. Vive en: `3-data/`. (revocada: 2026-11-30)

### 2026-10-26 · Una pregunta, una respuesta

YAGO notaba que las mismas tarjetas le volvían una y otra vez. Una revisión de solo lectura de Anki no encontró notas duplicadas, pero sí tarjetas que para él eran la misma pregunta: dos sentidos de un hanzi con el mismo anverso (两, 又, 早), dos producciones tecleadas con la misma consigna y otra respuesta (忘 / 忘记, 国 / 国家, que le marcaban mal lo bueno), «Dilo en chino» con la misma frase en español y dos tarjetas, y frases hechas tecleadas y dichas a la vez. Y 13 contrastes de oído en que otra opción suena igual que la respuesta (属 / 鼠, 又 / 右), imposibles de acertar oyendo. Decidido, con su respuesta («contesta tú mismo»): dos tarjetas no pueden tener el mismo anverso. Las variantes que significan lo mismo se fusionan (la otra en `also:` o, si es tecleada, en `answer.accept`); los sentidos de un hanzi se distinguen con una colocación en la lectura y se juntan en el dictado; donde hay matiz de verdad (明白了 / 懂了), una tarjeta de matiz; las frases hechas, solo para decirlas (小心 conserva las dos, porque se combina). Los contrastes de homófonos se preguntan por el significado, sin audio. `check` avisa de dos tarjetas con la misma pregunta (`duplicate_prompts`, salvo `same_prompt_ok` con motivo) y da error con un contraste de oído imposible (`homophone_contrasts`). Descartado: avisar de todo contraste con el mismo juego de opciones (妈 / 吗 / 马), porque cada uno entrena un sonido distinto; en su lugar, dos contrastes de un mismo grupo no salen nuevos el mismo día de estudio. Vive en: `docs/design.md` («Tarjetas», «Anki», «Garantías»), `anki.py` (`duplicate_prompts`, `homophone_contrasts`, `interleave_streams`), pruebas en `tests/`.

### 2026-10-26 · Un código en cada tarjeta

YAGO pidió un número para referirse a una tarjeta desde el inbox. Decidido: un código de cinco caracteres en medio de la cabecera (`#K7Q2M`), sacado del ID del ejercicio, así que nunca cambia; `anki.py lookup #K7Q2M` dice qué tarjeta es, y `check` da error si dos coinciden. Descartado: numerarlas en orden, porque el número cambiaría al añadir o quitar tarjetas. Vive en: `docs/design.md` («Tarjetas»), `anki.py` (`card_code`, `card_meta`, `cmd_lookup`).

### 2026-10-26 · El reverso, por importancia y con su aspecto

YAGO pidió que se vea clara la diferencia entre los recuadros: ejemplos, como hasta ahora; las otras formas de decir lo mismo y las familias de palabras, más abajo y con otro aspecto, con su diagrama; lo que solo se parece (hanzi o sonidos parecidos), lo último; fuera «Mismo sonido», porque ya lo separa su tarjeta de contraste; y que «por qué se escribe así» cede ante la mnemotecnia propia, porque también es una forma de recordarlo. Y la nota, con aspecto de nota y un título que diga de qué va. Decidido: «Otras formas de decirlo» (lo de `also:`) sale en su propio recuadro; las familias (`set`, `pattern`, `phonetic`) y los diagramas, en uno con borde azul; los grupos `visual`, `homophone` y `soundalike`, al final; si la entrada o el carácter tiene mnemotecnia propia, no se muestra su análisis («El carácter», el tipo y la fórmula del carácter); el comentario `linguistic` se titula «Uso y significado · 了» y tiene su recuadro de nota. En el cuaderno todo se queda. Vive en: `docs/design.md` («Tarjetas», «Comentarios»), `anki.py` (`card_fields`, `character_lines`, `note_section`, CSS).

### 2026-10-26 · Los matices suenan delante; varias respuestas en una tecleada

YAGO pidió el audio de cada frase de un matiz en el anverso, no solo detrás. Decidido: cada trozo en chino de la consigna lleva su audio delante, salvo los calcos que la tarjeta compara (`prompt.no_audio`: 我是高兴 no debe sonar como si fuera chino) y los componentes, que la voz sintética no lee. Y una tarjeta tecleada acepta otras respuestas igual de buenas (`answer.accept`), para fusionar sin marcar mal lo bueno. Vive en: `docs/design.md` («Tarjetas»), `anki.py` (`nuance_audio_pieces`, `required_audio`, `INPUT_JS_BACK`).

### 2026-10-26 · Diagramas siempre que aclaren algo

YAGO dijo que la franja del día de 早上 le gusta y pidió el nombre debajo de cada barra, un eje de tiempo para 要…了, 了, 过 y compañía, y un diagrama para los pesos de menor a mayor; y como norma, poner un diagrama siempre que aclare algo, sin cortarse. Decidido: la franja lleva el nombre de cada palabra debajo de su barra; un grupo puede llevar además una escala (`scale`: de menos a más, con su etiqueta, como 克 → 两 → 斤 → 公斤) y un eje de tiempo (`aspect`: de -3 a 3, con 0 en el momento en que se habla); salen en el recuadro del grupo y en las tarjetas de cada palabra dibujada; `check` da error si una referencia no existe o un punto se sale del eje. Al redactar cualquier entrada o tarjeta, la pregunta fija es si un diagrama la aclararía. Vive en: `docs/goal.md` («Cómo se practican las frases»), `docs/design.md` («Tarjetas», «Garantías»), `docs/hypotheses.md`, `anki.py` (`diagrams_html`, `scale_html`, `aspect_html`, `diagram_rules`). (revocada: 2026-11-30)

### 2026-10-26 · Con FSRS, los días los decide FSRS

Al investigar por qué le volvían las tarjetas, se vio que `docs/owner.md` decía que «Fácil» en una nueva da 4 días, y con FSRS da 2: los parámetros optimizados el 21 parten de una estabilidad inicial de 0,04 días, coherente con su 21 % de «Otra vez». No es un fallo: con FSRS, los ajustes de graduación no cuentan. Se corrige el documento y no se toca la configuración; la próxima optimización (hacia el lote 022) ajustará con más repasos. Vive en: `docs/owner.md`.

### 2026-10-26 · Comprobar en Anki que lo nuevo funciona, en cada lote

YAGO pidió que, además de escribir las prácticas nuevas en los documentos, cada lote compruebe que los sistemas funcionan. Decidido: un paso fijo tras subir (10b del flujo): leer de Anki las tarjetas cambiadas y una muestra de cada mecanismo nuevo o tocado, y revisar con `stats` que no haya repeticiones raras ni intervalos que no cuadren con los botones; lo que falle, al lote o a «Fricciones del proceso». Vive en: `docs/design.md` («Flujo de un lote»).

### 2026-10-31 · «Para entender», también en las tarjetas

YAGO pidió que los comentarios de los reviews (lo que falla, las observaciones de teoría, los consejos) estén en las tarjetas, como las mnemotecnias, en recuadros informativos, y que una línea separe la respuesta y su contraste de lo demás. Decidido: un comentario nuevo, `tip`, rotulado «Para entender» 💡, el primero bajo una línea que separa la respuesta, el contraste de la propia tarjeta y los ejemplos de la ayuda (lo de clase, las mnemotecnias, las notas…). Las minilecciones de los reviews 011 a 014 pasan a sus entradas (salvo la teoría de pronunciación, que sigue fuera de las tarjetas), y desde ahora cada «Para entender» del review se guarda además así. En el review, cada minilección empieza por 💡. Vive en: `docs/goal.md` («Cómo se practican las frases», «Cómo se le habla»), `docs/design.md` («Comentarios», «Tarjetas», «Garantías»), `anki.py` (`notes_html`, `HELP_RANK`, CSS) y el cuaderno web.

### 2026-10-31 · Lo opcional, entre paréntesis; los clasificadores, con su recuadro

YAGO pidió poner entre paréntesis lo opcional (el 今年 de las frases de edad, el 是…的 de 他是一九九五年出生的) y que el audio lo lea entero, y un aspecto propio para los clasificadores, «como un atajo de teclado en markdown». Decidido: un trozo de frase con `optional: true` sale entre paréntesis y algo más apagado; el audio dice la frase entera (no cambia ni se regenera) y, al escribirla, vale con ello o sin ello. Todo trozo cuya entrada es un clasificador lleva un recuadro dentro de la línea. Las dos cosas, en Anki, en el cuaderno web y en la exportación. Vive en: `docs/goal.md`, `docs/design.md` («Datos», «Garantías»), `3-data/README.md`, `anki.py` (`render_sentence`, `sentence_shown`, `sentence_core`, `CLASSIFIERS`, `INPUT_JS_BACK`).

### 2026-10-31 · Un diálogo, turno a turno

YAGO pidió que la tarjeta de oír de un diálogo no suene de un tirón, sino turno a turno, con una marca de quién habla, para entenderlo como conversación; el audio entero sigue sirviendo como ejemplo en otras tarjetas. Decidido: un diálogo lleva `speakers` (quién dice cada oración); en su tarjeta de oír, cada turno suena aparte con su marca (🗣️ A, 🗣️ B), y detrás sale turno a turno con su traducción. Vive en: `docs/goal.md`, `docs/design.md` («Datos»), `anki.py` (`dialogue_turns`, `required_audio`). **Revocada el 2026-12-04**: ya no hay diálogos en el mazo; cada turno es su frase (ver «Un turno por frase», 2026-12-04).

### 2026-10-31 · Otras formas de decirlo que suenan igual; el sonido de un hanzi, sin explicación en la respuesta

YAGO vio dos tarjetas cuyo «Otras formas de decirlo» repetía la respuesta: 你猜她多大？ y 你猜他多大？ suenan igual. Decidido: `also` es para lo que se dice de otra forma; `check` avisa si suena igual, y la diferencia de escritura va en una nota. Y en la tarjeta del sonido de 洗 la explicación («Sale en…») estaba dentro de la respuesta: ahora la respuesta es solo la sílaba, y dónde sale va en su recuadro, cada palabra con una frase suya. Vive en: `docs/design.md` («Tarjetas»), `anki.py` (`validate`, `card_fields`).

### 2026-10-31 · La lectura de los polífonos, fijada en su entrada

Propuesto en los lotes 013 y 014, sin respuesta en contra. Decidido: una entrada cuyo sentido la voz lee mal lleva `tts` (pinyin SAPI); todo audio que la contiene se genera con esa lectura fijada, y el manifiesto guarda cuál se usó, para regenerar si cambia. Empieza con 哦 ò suelto y 得 děi. Vive en: `docs/design.md` («Audio»), `anki.py` (`tts_readings`, `cmd_audio`).

### 2026-10-31 · Un repaso de calidad cada pocos lotes

YAGO pidió «un contador interno» que cada pocos lotes compruebe que no hay redundancias y que cada cosa está en su nivel, y que antes de crear lo que pide se mire si ya existe. Decidido: `anki.py audit` lista lo que `check` no puede dar por error (frases casi iguales, tarjetas del mismo tipo con los mismos objetivos, niveles escritos a mano para lo que ya está en la lista, otras formas que suenan igual), y la retrospectiva lo repasa cada `MAINTENANCE_EVERY` lotes; lo que pide en sus notas se busca primero con `lookup` (ya era el paso 3 del flujo) y el log dice qué ya existía. Vive en: `docs/design.md` («Retrospectiva», «Garantías»), `anki.py` (`audit_report`).

### 2026-10-31 · La web lee el mazo de GitHub, no de jsDelivr

jsDelivr dejó de servir el repositorio al pasar de 50 MB (el `.apkg` solo pesa 60): servía unos archivos y negaba otros. Decidido, en InfraPhysics: la página y su cuaderno leen la exportación y el audio de `raw.githubusercontent.com`, en el commit al que apunta `main`, con la copia propia como respaldo; se ponen al día solos tras cada push, sin volver a fijar el lote. El workflow `publish`, que purgaba jsDelivr, ya no hace falta. Vive en: `docs/design.md` («Repositorio y privacidad»).

### 2026-10-31 · Cada lote se sube a GitHub al cerrarlo

YAGO: «cada vez que tengas un batch, haz lo necesario para que esté en GitHub y InfraPhysics lo tenga accesible, siempre». La web y su cuaderno leen el mazo de `main` en GitHub, así que un lote sin subir no existe para ellos. Decidido: `close-batch`, tras el commit y la etiqueta, sube los dos; si falla, el lote queda cerrado en local y lo dice. Cualquier otro push sigue esperando a que YAGO lo pida. Se quita el workflow `publish`, que purgaba jsDelivr y ya no servía. Vive en: `AGENTS.md`, `docs/design.md` («Flujo de un lote», «Repositorio y privacidad»), `anki.py` (`cmd_close_batch`).

### 2026-11-01 · Pedir el lote ya confirma el móvil; el registro de estudio lo manda anki.py

YAGO: «no uso Anki en el ordenador, nunca; solo en el iPhone, y sincronizo en el iPhone. Cuando pido el lote, mi móvil siempre ya ha sincronizado». Dos cambios. El agente ya no pregunta por el móvil antes de `push`: la petición del lote es la confirmación que `--phone-synced` registra (el código sigue exigiendo la marca); si YAGO dice que estudió entre medias, se espera. Y como el complemento de la web solo actúa al sincronizar desde la ventana de Anki del ordenador, que YAGO nunca usa, la web se quedó días sin su registro (del 27 al 31 de octubre); ahora `anki.py` lo manda tras cada sincronización con AnkiWeb (`stats` al empezar el lote, `push` al acabar), con el script de la propia web. Vive en: `docs/owner.md`, `docs/design.md` («Flujo de un lote», «Anki»), `anki.py` (`send_study_log`).

### 2026-11-01 · El mazo compilado, como release de cada lote

Una revisión vio que `5-output/chino-practico.apkg` crecía unos 7 MB por lote (36 MB en el lote 010, 69,5 en el 015) y que GitHub rechaza cualquier archivo de más de 100 MB: en cuatro o cinco lotes, el push de `close-batch` habría fallado, y con él todos los siguientes, porque el commit ya estaría hecho. Decidido: el `.apkg` deja de versionarse; `close-batch` lo publica como release del lote en GitHub (`gh release create lote-NNN`), la exportación dice dónde (`deck.url`, la última release) y la web lo descarga de allí. Además, `close-batch` se para antes del commit si un archivo pasa de 95 MB. Las versiones antiguas siguen en la historia; no se reescribe. Vive en: `docs/design.md` («Flujo de un lote», «Repositorio y privacidad»), `anki.py` (`DECK_URL`, `_gh`, `cmd_close_batch`), `.gitignore`.

### 2026-11-01 · El orden de nuevas lo pone un complemento propio

La versión de AnkiConnect instalada el 16 de octubre se niega a cambiar la posición de una tarjeta («Use native scheduling commands for protected state») y no tiene ninguna acción para recolocar nuevas. `push` no miraba la respuesta de cada acción de un `multi`, así que decía «2111 recolocadas» y no se movía ninguna: desde entonces el orden de nuevas (lo de clase primero, nivel a nivel, mezclado) no llegaba a Anki, y 351 nuevas estaban en la posición 0, delante de todo. Decidido: un complemento del repositorio (`tools/anki-order`, instalado como `chino_practico_order`) pone las posiciones con el código de Anki; `push` se las pasa por un archivo, espera su respuesta y dice si falta o si rechazó algo. El complemento solo toca la posición de nuevas de este mazo. Y toda llamada `multi` mira ya cada respuesta (`anki_multi`). El primer orden de verdad se aplica en el próximo lote, con el móvil sincronizado: recolocar las 2111 marca esas tarjetas como modificadas. Vive en: `docs/design.md` («Anki»), `docs/owner.md`, `anki.py` (`reposition_new_cards`, `anki_multi`), `tools/anki-order/`.

### 2026-11-06 · En un contraste, cada opción con su frase

YAGO, en el review 015, sobre #912EZ (el contraste de 进 / 近 / 今 / 斤): «cards como esta deberían tener ejemplos acordes, no de una sola». El reverso traía la frase de una sola pareja, la que tocaba por el ID; las demás filas, ninguna, porque 今 y 近 no tienen frases propias (se usan en 今年, 最近). Decidido: en su propia tarjeta de contraste, cada opción lleva una frase en su fila; si no tiene frases propias, una de una palabra del mazo que la lleva; nunca de un nivel superior ni con la respuesta dentro, que la delataría. En las demás tarjetas sigue una sola pareja, para no convertir el reverso en una lista. Vive en: `docs/design.md` («Integración de lo nuevo», «Garantías»), `anki.py` (`member_examples`).

### 2026-11-06 · Ver el tono en color, confirmado

La retrospectiva del lote 016 cierra la hipótesis: las tarjetas de tonos fallan un 9 % (34 % en el lote 014, 44 % en el 013) y decir, un 16 % (64 % en el lote 011). La regla no cambia; la hipótesis pasa a confirmada. Vive en: `docs/hypotheses.md`, `docs/goal.md` («Los tonos, también por color»).

### 2026-11-09 · El mazo, dentro de «🌐 Language»

YAGO ordenó todos sus mazos de Anki en cinco familias; este va en `🌐 Language`, junto a sus mazos de español, inglés y francés (que viven en atrio, no aquí). Las 3975 tarjetas se movieron en Anki a `🌐 Language::🀄 Chino práctico` con sus subdecks y su preset (`🐉 Chino práctico`), sin perder progreso, y `DECK_NAME` cambió a esa ruta para que el siguiente `push` no las devuelva a la antigua (lo que pasó el 2026-10-02). La carpeta `🀄 Chinese` de Anki se queda solo con mazos públicos descargados, que no son de este proyecto.

### 2026-11-11 · La gráfica de la web, por lotes

YAGO, al ver un hueco el 1 de noviembre en «Cómo crece el mazo»: «deberían ser los lotes». La gráfica iba por días con algún cambio, y un día de ajustes sueltos (5 tarjetas corregidas, ninguna nueva) salía como una barra vacía, como si fuera un lote. Decidido: la exportación añade `historyBatches`, una fila por etiqueta `lote-NNN` con lo que cambió desde la anterior (así los ajustes entre dos lotes cuentan en el siguiente, y dos lotes cerrados el mismo día, como el 007 y el 008, no se juntan), y la web dibuja una barra por lote, «lote 16» con su fecha; si una exportación antigua no lo trae, sigue por días. `history` no cambia de forma. Vive en: `docs/design.md` («Repositorio y privacidad»), `anki.py` (`batch_history`), infraphysics (`DeckActivity.tsx`).

### 2026-11-11 · El complemento de orden recibe el mazo de anki.py

En la primera subida del lote 017 el complemento `tools/anki-order` rechazó las 3943 nuevas: llevaba escrito el nombre «🐉 Chino práctico», y desde el 9 de noviembre el mazo se llama `🌐 Language::🀄 Chino práctico` (`DECK_NAME` ya se había cambiado; el complemento, no). El orden de nuevas no se aplicó. Ahora `push` pone el nombre del mazo en la petición y el complemento solo toca nuevas de ese mazo, y solo si su nombre acaba en «Chino práctico» (la salvaguarda de no tocar otros mazos sigue en el complemento). Así, mover el mazo en Anki pide cambiar solo `DECK_NAME`. Regla: `docs/design.md`, «Anki»; prueba: `NewCardOrderAddon`.


### 2026-11-11 · Conversaciones enteras, fuera de las tarjetas

YAGO quería su diálogo del restaurante entero, seguido y con una voz por persona, para recorrerlo en la web como estudio; el lote 017 lo había partido en frases sueltas y recortado según las normas del mazo (这儿 por 这里, fuera AA, 支付宝, 推荐, 炒面). YAGO: «que sea la que teníamos, no la recortada», y que no sea una tarjeta. Decidido: un tipo de dato aparte, `3-data/conversations/`, con el guion tal cual y sin las reglas del mazo; cada persona con su voz de Azure (yo Yunyang, la camarera Xiaoxiao, el compañero Yunxi), su audio en un manifiesto propio por voz y texto, y `export` las lleva a la web. Las frases sueltas del lote 017 siguen siendo las tarjetas. El mismo día YAGO añadió la entrada: la camarera pregunta si es para tomar allí o para llevar, y él dónde sentarse («ahí está bien, gracias»); y hacia el final, llevarse lo que sobra (打包). Lo mismo pasó al mazo sin abrir lote: 带走 como palabra y 在这里吃还是带走？ para pedir, y 打包 con sus consignas ceñidas a envolver lo que sobra, para que «para llevar» a secas no pida una u otra. Vive en: `docs/design.md` («Conversaciones»), `anki.py` (`load_conversations`, `validate_conversations`, `export_conversations`, `cmd_audio`), infraphysics (`Conversation.tsx`).

### 2026-11-23 · La explicación de un matiz, frase a frase

YAGO, en sus notas del review 017, sobre el matiz de 不 / 没: «tienes que coger la explicación y dividirla o ponerla mejor, porque así en párrafo no se entiende nada». Se arregla al nivel de cómo se muestra, para todas las tarjetas de matiz a la vez y sin tocar los datos: el reverso parte la explicación tras cada punto (o signo de cierre) seguido de mayúscula, y nunca dentro de lo que va entre paréntesis (el pinyin que añade `annotate_pinyin`). En el mismo lote pidió «mejores paneles en las que ya existen» en vez de más tarjetas: lo que trae una consulta suya va, siempre que se pueda, como comentario en la entrada que explica (y sale en todas sus tarjetas), y solo lo que es una confusión concreta pasa a tarjeta de matiz o de contraste. Vive en: `docs/design.md` («Tarjetas», matiz con pinyin), `anki.py` (`answer_lines`, `answer_lines_html`), prueba `NuanceLines`.

### 2026-11-24 · El orden ideal de estudio, como propuesta

YAGO generó una secuencia de curso: el orden ideal de estudio del HSK 1-9 por hanzi (cada paso estrena un carácter y, detrás, todo lo que ya se puede leer). Se incorpora como capa de propuesta, no como objetivo: «Huecos y propuestas» pasa de **[pendiente]** a calculado. `anki.py orden` cruza el orden con el mazo (solo lectura) y da la frontera de cobertura (por hanzi, y por pinyin en los polífonos), las próximas palabras óptimas y los huecos gratis (legibles ya con los hanzi conocidos, sin carta); lo conocido se recalcula contra el mazo de ahora, no contra las columnas «Ya las sabes / Tus hanzi» del origen (una foto vieja). La detección de «lo legible» es genérica y con la fuente de palabras enchufable (`readable_uncovered`): hoy el orden del HSK, mañana una lista de frecuencia o CC-CEDICT con palabras fuera del HSK, sin rehacer la lógica. El orden es CC-CEDICT (CC BY-SA, incompatible con la CC BY del repositorio) y vive solo en local (`private/orden-hsk/`); nada se copia a lo versionado. Descartado volcarlo al mazo: el HSK es la escala, no la meta. Vive en: `docs/design.md` («Huecos y propuestas»), `anki.py` (`load_orden`, `deck_known_hanzi`, `readable_uncovered`, `orden_cross`, `cmd_orden`, `orden_section`), prueba `OrdenIdeal`. (revocada en parte: 2026-11-30)

### 2026-11-24 · La pastilla de nivel distingue HSK de nivel estimado

YAGO vio que la cabecera de la tarjeta ponía «HSK n» para todas las palabras, también para las que no están en la lista oficial y tienen nivel estimado: «HSK 3» en una palabra no-HSK engaña, no es HSK 3. Decidido: la pastilla dice «HSK n» solo si la palabra está en la lista oficial, y «Nivel n» (sin «HSK», con el borde a trazos) si el nivel es estimado, con la misma señal que ya separa oficial de estimado (`nivel::estimado`). De paso, la pastilla pasa a leerse mejor: pastilla con borde del color del nivel, el tipo y el código en gris apagado detrás, para que el nivel destaque. La web reusa el `cardCss` del mazo, así que el estilo propaga sola. Vive en: `docs/design.md` («Tarjetas», pastilla de nivel), `anki.py` (`card_meta`, `card_level_estimated`, `CSS`).

### 2026-11-24 · Fórmula, ejemplo o compose: el criterio, escrito

YAGO trajo (lote 019) muchísimas fórmulas y ejemplos del curso y pidió dejar escrito el criterio para que el sistema clasifique cada frase por sentido común. Ya existían el campo `kind: formula | example` (diseñado el 2026-10-19, aplicado el 2026-10-23) y la carta `compose` (2026-10-11); lo que faltaba era el criterio escrito. Decidido: **fórmula** es un trozo fijo que se dice tal cual, sin huecos que varíen (我吃饱了, 我什么都吃, 我吃饭了), y gana sus cartas de producir o reconocer según su `use`; **ejemplo** ilustra una palabra o una estructura con un contenido que no se dice verbatim (这是一家饭店, 他做的饭很好吃), va de contexto en el reverso y no tiene carta propia; un **patrón generativo** con un hueco que rellena el que aprende (我喜欢吃__, 我要一杯__, 我最喜欢__) no se vuelca como muchos ejemplos sueltos, sino que se agrupa en una sola carta `compose`. Es un criterio de propuesta, no un volcado: el agente juzga frase a frase, coherente con `use`, el desván y `docs/goal.md`. No cambia el código. Vive en: `docs/design.md` («Datos», Frases). (revocada en parte, el ejemplo nunca con tarjeta: 2026-11-30)

### 2026-11-24 · Cada lote propone sus conversaciones, y el dueño las conserva o las borra

Las conversaciones enteras (`3-data/conversations/`) pasan de ser una pieza suelta que se aprueba antes de construir a una propuesta de cada lote. Norma: cada lote propone libremente las conversaciones que vea en su material —ninguna, una o unas pocas, a criterio del agente, sin cuota—, temáticas y armadas casi todas con vocabulario que el que aprende ya tiene o de nivel bajo, con algún toque un poco más alto, metiendo las palabras, expresiones y reacciones nuevas del lote en una escena cotidiana. Se crean directas; un orquestador externo (GGUF) se las acerca al dueño por correo, que las conserva o las borra. Proponer una es barato y reversible, así que ante la duda se propone (`docs/goal.md`: construir primero, explicar después). Vive en: `docs/design.md` («Conversaciones»).

### 2026-11-24 · Conversaciones largas y ricas: el estándar de restaurante, aplicado

Se reescribieron `tiempo-libre` y `tomar-algo`, que se habían quedado cortas, a la medida de riqueza de `restaurante` (escena entera, varias escenas internas, ~50-60 frases, con reacciones, giros y varios sentidos sobre vocabulario que YAGO ya domina), según la norma de `docs/design.md` («Conversaciones»).

### 2026-11-29 · Una red bajo cada `push`: foto, copia, comparación y sin sincronizar si algo se pierde

YAGO: «haz lo que sea pero no me pierdas progreso jamás». Revisado con el registro de repasos de la web (`reviews.json` de InfraPhysics, 29 de noviembre): de las 465 tarjetas que la web marcaba como reiniciadas al importar, 383 nunca tuvieron una respuesta (solo el olvido registrado de la fase de pruebas), 26 se reiniciaron a propósito en la fase de pruebas (`push --reset` del 26 y el 29 de septiembre y la prueba del 1 de octubre; Anki lo registró: 241, 558 y 1 olvidos) y 56 perdieron de verdad su programación sin registro: 51 estudiadas en el móvil del 5 al 8 de octubre y 5 el 15, todas en sus pasos de minutos, las de los lotes 008 y 011 ya contados aquí. La fecha que les ponía la web (23 de noviembre) es la de su último cambio, el orden de nuevas del lote 018, no la del reinicio. La importación no reinicia nada: el GUID sale del ID, cada tipo de nota tiene una sola plantilla y AnkiConnect importa sin tocar las tarjetas que ya existen. Lo que reinicia es la sincronización cuando el ordenador modificó una tarjeta que el móvil estudiaba sin haber subido. Decidido (en la rama `keep-progress`, pendiente del «sí» de YAGO): `push` fotografía la programación y guarda una copia antes de importar, revisa el `.apkg` (GUID, tipos de nota), compara antes de sincronizar, restaura lo que se pueda y, si algo no vuelve, se para sin sincronizar. `push --dry-run` y `progress` son solo lectura. La primera simulación contra el Anki real (29 de noviembre, solo lectura) vio 4601 tarjetas, 429 con progreso, ninguna nota nueva, ningún paro ni aviso, y las mismas 56 sin registro. Vive en: `anki.py` («el progreso no se pierde»), `docs/design.md` («Lotes disruptivos», «Garantías»), `tests/test_progress.py`.

### 2026-11-30 · Una sola entrada: el grupo de chino, en texto

YAGO: «no quiero que transcribas fotos, el grupo de chino solo pondré texto»; de los materiales de clase de Drive, «ignóralo, todo eso se quitará de allí, solo el grupo de chino»; de las grabaciones, «ignóralo, ya no serán relevantes». Decidido: la única entrada son los textos del grupo de chino de WhatsApp (`1-inbox/wa-*.md`, con «Notas de Yago» y «Material citado»), y por el mismo chat llegan sus correcciones, con el código de la tarjeta. Las fotos, los materiales de clase y las grabaciones dejan de ser entrada; su código (`anki.py materials`, `tools/class_audio.py`) se queda en el repositorio, apagado. Revoca «Grabaciones de clase» (2026-09-30) y la parte de los materiales de clase de 2026-10-06. Vive en: `docs/design.md` («Flujo de un lote», pasos 1 y 2; «Grabaciones de clase (retirada)»), `docs/owner.md` («Quién estudia y cómo»), `1-inbox/README.md`, `docs/norms.md` («Entrada»).

### 2026-11-30 · Sin preguntas: una ficha de control en lugar del review

YAGO: «el lote debería saber ya qué hacer»; «lo ambiguo no tiene que preguntarlo, tiene que saberlo». En lugar del review, con su «Sine qua non» y una línea «>» para contestar bajo cada punto, «una ficha aburrida de control, como un burócrata», que puede leer y que no pregunta nada. Y los cambios de reglas, del esquema o de las tarjetas los hace el agente: «tú deberías poder alterar el esquema o las cards o whatever». Decidido: lo ambiguo se decide con los criterios escritos (la lista oficial y `sources/`, el mazo, `stats`, `docs/goal.md`; ante la duda, lo prudente: lo dudoso no entra o espera en el desván) y cada elección queda en la ficha de control (`2-digests/control-<lote>.md`), que señala solo lo que de verdad importa (normalmente, nada). Desaparecen los apartados que pedían respuesta: las parejas que suenan parecido reciben tarjeta según `stats`, y la frase que falta para una palabra la escribe el agente. Las reglas, el esquema y los tipos de tarjeta se cambian en sesiones de trabajo sobre el repositorio, no a mitad de un lote. El review 019, que quedó abierto, se lee en el lote 020 como un apunte más y es el último. El código aún escribe y exige el review (`write_review_doc`, `review_rules`): se cambia en la siguiente sesión de trabajo. Revoca «El review empieza por lo imprescindible» (2026-10-01) y, en parte, 2026-10-10 y «Sin cuaderno de deberes» («Tus notas» del review), 2026-10-16 (el review) y «Lo que suena parecido, buscado solo» (2026-10-19, que él marque las que confunde). Vive en: `docs/design.md` («Flujo de un lote», «Log, ficha de control y estado», «Retrospectiva»), `docs/goal.md` («Cómo se le habla: sin preguntas», «El sistema se ajusta», «Huecos y propuestas»), `AGENTS.md`, `docs/norms.md` («Decidir y rendir cuentas»).

### 2026-11-30 · Nada personal en las tarjetas

YAGO pidió que no haya nada personal en las tarjetas, ni en las mnemotecnias ni en las notas (anclas del tipo «me recuerda porque yo soy…», su nombre, su nombre en chino), y que quede como norma: «no sólo cambiarlo, sino que debería quedar como norma permanente». Decidido: nada sobre el que aprende en ninguna parte del contenido; lo útil de un apunte personal se redacta en genérico y lo personal se queda fuera, también de `original`; para presentarse, nombres corrientes inventados. Motivo: el mazo, el cuaderno y la web son públicos, y un ancla personal no le sirve a nadie más. Revoca «Su nombre en chino» (2026-10-23): las tarjetas que lo usan se corrigen cuando el código lo detecte o un lote las toque. Vive en: `docs/design.md` («Comentarios», «Flujo de un lote», paso 5), `docs/goal.md` («Cómo se explica un carácter»), `AGENTS.md`, `docs/norms.md` (`no-personal-content`).

### 2026-11-30 · Mnemotecnia para todo y ningún reverso vacío

YAGO pidió, como norma permanente, una mnemotecnia sugerida para cada palabra y carácter nuevo (los lotes habían dejado de ponerlas) y que ninguna tarjeta deje el reverso vacío, con al menos dos paneles de ayuda. Decidido: cada palabra y carácter nuevo lleva una mnemotecnia sugerida por el agente, genérica y viva (sobre el hanzi, el sonido o el significado), y cada entrada antigua que un lote toca la recibe si no la tiene; la imagen de los hanzi difíciles (2026-10-05) queda como el mínimo. Y toda tarjeta lleva al menos dos paneles de ayuda bajo la línea: una frase que no tiene propios muestra los de sus palabras más difíciles (mnemotecnia, uso, caracteres). Hoy el código solo avisa de los hanzi difíciles sin imagen (`needs_memory`) y una frase solo hereda mnemotecnias (`spread_mnemonics`): el resto va en la siguiente sesión de trabajo. Vive en: `docs/design.md` («Comentarios», «Tarjetas», «Flujo de un lote», paso 7), `docs/goal.md` («Cómo se practican las frases», «Cómo se explica un carácter»), `docs/norms.md` (`mnemonic-every-item`, `min-help-panels`).

### 2026-11-30 · Nunca un párrafo como respuesta

YAGO volvió a ver «cards con parrafones de strings como respuesta», lo que ya había pedido quitar: las de «¿cuándo cada uno?» con seis opciones y un párrafo detrás («bórralas», review 008, 2026-10-10) y la explicación del matiz que «así en párrafo no se entiende nada» (review 017, 2026-11-23). La regla existía, pero solo se vigilaba en matices y situaciones, y en el matiz la explicación seguía siendo la respuesta. Decidido, como norma permanente: delante del reverso, una respuesta corta que se puntúa de cabeza, en cualquier tipo de tarjeta; el porqué, en un panel, una frase por línea; lo que solo se contesta con un párrafo se parte en situaciones o huecos, y una tarjeta antigua así se rehace al tocarla. Vive en: `docs/design.md` («Tarjetas», «Respuesta corta, explicación en un panel»), `docs/goal.md` («Una respuesta que se puede puntuar»), `docs/norms.md` (`short-gradable-answer`).

### 2026-11-30 · Sin diagramas de línea en las tarjetas

YAGO: «no me gustan las cards en las que pones ese diagrama como de línea». Son los tres diagramas de un grupo que el reverso dibuja en el recuadro de su familia: la franja del día (`timeline`), la escala de menos a más (`scale`) y el eje de tiempo (`aspect`). Decidido: ninguna tarjeta los dibuja; lo que aclaraban va en palabras, en la pista de cada miembro de la familia (早上 «de 5 a 9») y, si hace falta más, en un «Para entender» con una frase por miembro. Los datos se quedan en los grupos y `check` los sigue validando, por si el cuaderno o la web los dibujan algún día. La hipótesis de que un dibujo explicaba mejor queda descartada. Revoca «Una franja del día dibujada» (2026-10-19) y «Diagramas siempre que aclaren algo» (2026-10-26). `card_fields` aún los dibuja: se quita en la siguiente sesión de trabajo. Vive en: `docs/design.md` («Tarjetas»), `docs/goal.md` («Cómo se practican las frases»), `docs/hypotheses.md`, `docs/norms.md` (`no-line-diagrams`).

### 2026-11-30 · Tarjetas para las fórmulas; los ejemplos, de ejemplo

YAGO: «solo quiero que aparezcan [en tarjetas] si son fórmulas… hay algunos ejemplos que no son tan conversacionales como las fórmulas pero siguen siendo útiles tipo "¿dónde puedo ir a comer?"… a decisión del agente». Decidido: las fórmulas tienen tarjetas; un ejemplo, solo si el agente juzga que sirve por sí solo en la vida real, con su motivo; los demás ejemplos no tienen tarjeta y sirven de ejemplo en las tarjetas de sus palabras, en el cuaderno, en la web y en la escucha de fondo. El criterio de 2026-11-24 ya decía que un ejemplo no tiene tarjeta, pero el código nunca lo aplicó: `required_cards` no mira `kind`. Se aplicará con la red de seguridad del progreso: `push --prune` no borra ninguna tarjeta con repasos (`orphans`). Revoca en parte «Fórmula, ejemplo o compose» (2026-11-24). Vive en: `docs/design.md` («Datos»), `docs/goal.md` («Cómo se practican las frases»), `docs/norms.md` (`cards-for-formulas-only`).

### 2026-11-30 · Las normas, como interruptores

YAGO: «las normas las quiero claras, porque me harán falta en GGUF.OS, en settings del chino; el pipe del chino será un pipe construido a partir de qué toggles estén puestos». Decidido: un registro, `docs/norms.md`, con cada norma del flujo como un interruptor de nombre fijo (en inglés, kebab-case), su título, su valor por defecto, qué hace, en qué paso actúa, dónde vive la regla y qué código la aplica hoy (o que aún no la aplica). La regla sigue viviendo en un solo sitio, su documento; el registro la nombra. Lo de clase primero se queda, porque le gusta, y pasa a ser uno de esos ajustes (`class-first-order`). Que el código lea los interruptores de un archivo de ajustes queda pendiente, para cuando exista la página de ajustes. Vive en: `docs/norms.md`, `AGENTS.md`, `docs/design.md` (cabecera).

### 2026-11-30 · La red del progreso, aceptada

YAGO, ante la red de seguridad del progreso que esperaba en la rama `keep-progress` (2026-11-29): «claro que sí». Se une a la rama principal tal cual: foto y copia antes de cada importación, revisión del `.apkg`, comparación y restauración antes de sincronizar, y ningún `sync` si una tarjeta no recupera su programación; `push --dry-run` y `progress` siguen siendo solo lectura salvo `progress --transfer VIEJO NUEVO --apply`. Con la ficha de control en lugar del review, un `push` que se para por progreso perdido va a su apartado «Lo que de verdad importa». Las cuatro piezas pasan a ser interruptores: `progress-snapshot`, `auto-restore` y `stop-before-sync-if-lost`, encendidos, y `full-sync-choose-download`, como pauta. Vive en: `anki.py` («el progreso no se pierde»), `docs/design.md` («Lotes disruptivos», «Garantías», «Flujo de un lote», paso 10), `docs/norms.md` («El progreso no se pierde»), `tests/test_progress.py`.

### 2026-11-30 · Lecciones: el mazo, como un libro de texto

YAGO: «organízalo como un libro de texto de chino», ordenado por HSK. Decidido: un archivo nuevo, `3-data/lessons.yaml`, con las ideas del chino que no se traducen palabra por palabra (72 lecciones en 12 unidades por tipo de idea, cada una con su explicación en pocas líneas, en español y en inglés, y sus ejemplos del mazo) y lo que el mazo toca poco o nada (`gaps`). No son tarjetas: se leen en la web y se practican con las tarjetas que ya existen. Lo que se puede calcular no se escribe: el nivel de una lección es el más alto de sus entradas clave, por la regla de siempre (`level_of`), y el orden del libro es nivel, unidad y posición, así que el libro empieza por todo lo de HSK 1. La exportación añade `lessons`, `lessonIndex` y `counts.lessons` sin cambiar la forma de lo que ya había, así que `EXPORT_SCHEMA` sigue en 2 (la web solo lee el esquema que conoce). El mismo día, dos normas más. Las tarjetas especiales (calco, matiz, construir, comprensión) son «importantísimas» y muy cercanas a las lecciones: cada lección lleva las suyas (`conceptCards`), el índice va en las dos direcciones, toda lección tiene que tener al menos una que la practique (`check` avisa) y las nuevas se escriben contra una lección. Y el libro se mantiene «en equilibrio, organizado por tipos, por niveles, bien anidado»: unidad › apartado › lección, cada lección en un apartado, sin unidades desbocadas ni apartados de una lección, y el lote reparte cuando `check` avisa. Al aplicarlo, las ocho unidades sin apartados recibieron los suyos y «La acción en el tiempo» (14 lecciones) se repartió en cuatro: hecha o cambiada, en marcha, lo que no pasó, y otra vez, todavía, primero (el apartado de una sola lección, «Ordenar acciones», se juntó con el de los adverbios). El borrador ponía de ejemplo de nombre y de saludo el nombre en chino del que aprende; por «Nada personal» (2026-11-30) se cambió por nombres inventados (王小明, 王阿姨). Vive en: `docs/design.md` («Lecciones», «Flujo de un lote», paso 8b), `3-data/README.md`, `docs/norms.md` (`lessons`, `lesson-practice`, `lessons-balance`), `anki.py` (`load_lessons`, `validate_lessons`, `lessons_balance`, `lesson_book`, `export_lessons`), `tests/test_lessons.py`.

### 2026-11-30 · Un panel «Lección» en el reverso, enlazado a la web

YAGO: «una buena orden sería crear para las cards un panel de lesson que relacionara la card con la lesson, y hubiera link en el panel a la lesson completa en la web». Decidido: toda tarjeta que comparte algo con una lección (una estructura, un grupo, una entrada clave, una frase, una entrada) lleva arriba de la ayuda el panel «Lección», con el título, la idea en una línea y «Ver la lección», que abre la lección en el cuaderno de la web (`#leccion=<id>`; esa ruta la construye la web). Una sola lección por tarjeta, la más concreta; a igualdad, la que el libro pone antes. Solo cambia el contenido del reverso, así que el GUID y el progreso no cambian; llega a Anki con el siguiente `push`. Cubre también lo que se había pensado para las tarjetas especiales (que su reverso dijera de qué lección es). Vive en: `docs/design.md` («Tarjetas», «Lecciones»), `docs/norms.md` (`lesson-panel`), `anki.py` (`card_lesson`, `lesson_panel`, `card_fields`).

### 2026-11-30 · Las mnemotecnias enlazan al museo de la web

YAGO: «un panel de card con mnemotecnia debería tener link al museo de mnemotecnias; también podría ser link el panel». Decidido: el título de cada panel de mnemotecnia (la de la entrada y las de otras palabras de la tarjeta) es un enlace al museo de mnemotecnias del cuaderno web, en la entrada de su hanzi (`#museo=<hanzi>`), y el panel acaba con un «Ver en el museo» discreto; la imagen para recordar de un carácter, en «Sus caracteres», lleva el mismo «Ver en el museo». Descartado: hacer enlace el panel entero, que en Anki del móvil impide seleccionar el texto. Vive en: `docs/design.md` («Tarjetas», reverso por importancia), `docs/norms.md` (`mnemonic-museum-link`), `anki.py` (`museum_note`, `museum_link`, `character_lines`).

### 2026-11-30 · Respuestas a las 36 preguntas

Las preguntas que los lotes 001 a 019 repetían, juntas en un cuestionario de 36, para que el lote decida solo y no vuelva a preguntar (`docs/goal.md`, «Cómo se le habla: sin preguntas»). YAGO las contestó todas; lo que escribió con sus palabras se resume entre comillas. Cada respuesta es ahora una regla en su documento y un ajuste de `settings/pipeline.json` (su `id` entre paréntesis):

- **Entrada.** Es de clase solo lo que marca «clase» (`class-recognition`). La fecha de un apunte, «lo que te diga yo»; si no dice nada, la del mensaje, porque lo apuntado «suele ser del día que lo mando, o alrededor de una semana antes» (`class-date`). Las páginas del curso transcritas por un asistente son clase, pero el asistente «trae mucha cosa»: se contrastan con lo que ya hay y solo entra lo comprobable y nuevo (`course-transcriptions`). Todas las profesoras son «clase» (`teachers`). Un apunte incompleto (manda a menudo pinyin, hanzi o traducción a medias) se completa por deducción, «eres un LLM, trata de deducir»; si no sale nada, fuera, sin línea en la ficha (`unclear-notes`).
- **Qué entra.** Las básicas de una familia, para decir (`family-use`). Un hueco temático por lote, con una regla calculable que no frene el vocabulario: «cuidado con la prioridad, porque a lo mejor es más importante seguir progresando con vocabulario» (`thematic-gaps`). La jerga, para oír si llega en una frase: «es súper importante sonar natural» (笑死我了, 太厉害了), y él mandará más (`slang`). Apps y marcas, como palabras normales (`brands-apps`). De una lista pegada, las naturales y útiles, descompuestas una a una: lo que es una recombinación de lo que el mazo ya tiene, o tiene ya un ejemplo que satisface, se descarta o va al desván, y una nueva solo sustituye a un ejemplo si es mejor; «es un trabajo arduo, pero debes hacerlo bien» (`pasted-lists`).
- **Niveles.** El HSK 1 que falta, 20 por lote, primero los huecos gratis (`hsk1-remaining`), así que el orden por hanzi pasa de proponer a elegir (`hanzi-order-suggestions`); el HSK 2 por frecuencia, solo con la cola por debajo de 60 días (`hsk2-frequency`).
- **Frases.** Sus frases sueltas se corrigen y entran (`own-sentences`); las de primera persona sin datos que identifiquen son de cualquiera y se quedan (`first-person`); las frases nuevas, solo con lo que ya domina (`reinforce-weak`; cambiada el 2026-12-01, ver abajo).
- **Tarjetas.** «Diferenciar X de Y» da la tarjeta que pide su parecido (`differentiate`). Hasta cuatro opciones en un matiz o un contraste, pero «en una matriz 2 × 2, no unas encima de otras» (`contrast-size`). La tarjeta de sílaba con 3 o más palabras (`homophone-syllable`). Las de oír, como están (`listening-too-easy`). Lo que más falla, hueco o contraste más un panel (`most-failed`).
- **El reverso y las mnemotecnias.** Un «Para entender» por cada cosa que lo pida (`explanation-panels`). Tres ejemplos, y los mismos en los paneles: «coherencia» (`examples-on-back`). El tono dentro de la mnemotecnia cuando no fuerce (`tone-in-mnemonic`). La mnemotecnia primero y el origen en una línea solo si ayuda: un «ayuda fonética» a secas «no ayuda, desayuda» (`mnemonic-and-origin`).
- **Audio.** Si no se puede comprobar, se fija la lectura y se sigue (`tts-doubt`).
- **Orden de las nuevas.** Clase, después sus notas, después lo que añade el agente; y el orden de esos tramos, como una lista que pueda arrastrar en los ajustes, «como cuando ajustas pantallas en display del PC», explicando que no es 100 % determinista (`source-order`, que sustituye a la pregunta `own-notes-priority`). Lo que pregunta sobre una palabra de clase, con esa clase si es de las dos últimas semanas (`linked-to-class`).
- **Desván.** Lo de clase poco útil, al desván (`class-low-utility`); lo que despierta, a la tercera entra para oír (`attic-snooze`).
- **Correcciones.** Si el fallo es de todo un tipo y se arregla en los datos, todas en ese lote (`type-wide-fix`); una norma de contenido pedida en el chat vale desde ese lote; la que pide código, en la siguiente sesión (`norm-requests`).
- **Ritmo y mantenimiento.** La cola, solo una cifra (`queue-warning`); nunca consejos de cuántas nuevas abrir (`pace-advice`); los audios sin usar y la optimización de FSRS los hace el agente (`media-maintenance`, `fsrs-optimize`).
- **Progreso.** Solo se retiran las tarjetas sobrantes sin repasos (`retire-studied`), y, acordado con él el mismo día, lo estudiado que una norma deja sobrante se queda y se mejora en su sitio; lo dañino que no tiene arreglo se suspende, nunca se borra.

Y una petición general: «cualquier cosa que pongamos aquí luego la quiero explicada en settings, cómo se podría ajustar del prompt». Decidido: `settings/pipeline.json` es la fuente única de las normas como ajustes, en el orden del flujo, cada una con qué hace y por qué importa, su tipo (interruptor, elección, número u orden), su valor, sus opciones con su efecto, qué la aplica, si es determinista y la frase exacta que llevan las instrucciones del agente para cada valor; `docs/norms.md` la refleja en tablas y `check` avisa si los dos no coinciden. Lo que el código aún no hace queda marcado **[pendiente]** en su documento (la cuadrícula de 2 × 2, la tarjeta de sílaba, los ejemplos coherentes con los paneles, contar los aplazamientos del desván, el orden por fuentes). Revoca en parte «Mantenimiento de Anki cada 4 lotes» (2026-09-29), «Equilibrio medido» (2026-10-09, el aviso de cola), «FSRS optimizado, cada 10 lotes» (2026-10-21, el recordatorio) y «El orden ideal de estudio, como propuesta» (2026-11-24). Vive en: `docs/goal.md`, `docs/design.md`, `docs/owner.md`, `docs/norms.md`, `settings/pipeline.json`, `settings/README.md`, `AGENTS.md`, `anki.py` (`validate_settings`).

### 2026-11-30 · Quién escribió cada cosa, y mnemotecnias de forma o de significado

YAGO quiere ver qué mnemotecnias y explicaciones escribió él y cuáles el agente. Decidido: todo comentario lleva `by` (`yago` o `agent`) y toda imagen para recordar un carácter, `memory_by`; `check` da error si falta. Para lo que ya había se fijó con una regla escrita: de YAGO, lo que lleva `original`, lo de clase (`teacher`), sus pistas de sonido (`sound`) y lo que aparece tal cual en sus apuntes archivados (sin contar lo que pegó de un asistente ni lo que escribió el agente en los reviews); lo demás, del agente. Así salieron 108 mnemotecnias suyas y 23 del agente, y de las 272 imágenes de `hanzi.yaml`, 271 del agente y 1 suya. Una que sea suya y salga como del agente se corrige por el chat con el código de la tarjeta. Y las mnemotecnias se separan por lo que buscan (`aim`): la forma del carácter, sus piezas y su aspecto (`shape`, 109), o un truco sobre el sentido o el sonido (`meaning`, 22: 没关系, 可以, 可爱, 马…), clasificadas una a una; la imagen de un carácter es siempre de forma. En la tarjeta, el título del panel lo dice («Para recordar la forma» o «Para recordar el significado») y lleva una marca discreta, «tuya» o «del agente»; la exportación lleva `by` y `aim` en las notas y `memoryBy` y `memoryAim` en los caracteres, que la web usa en lugar de adivinarlo. Vive en: `docs/design.md` («Comentarios»), `3-data/README.md`, `docs/norms.md` y `settings/pipeline.json` (`provenance-mark`, `mnemonic-aims`), `anki.py` (`comment_provenance_problems`, `by_mark`, `mnemonic_title`, `public_notes`, `export_characters`).

### 2026-12-01 · Frases que refuerzan lo que cuesta, y cada tarjeta explica lo que trae de nuevo

Dos normas de contenido pedidas en el chat, aplicadas desde el lote 020 (`norm-requests`).

- **Reforzar al escribir frases** (`reinforce-weak`, de «solo lo que ya domina» a «una o dos por frase»). YAGO, 30 de noviembre: que las palabras nuevas traigan ejemplos «reforzando palabras que me hayan costado o que ya controle, para no perderlas, y así introducir más suavemente las nuevas». Cada frase nueva lleva una sola palabra nueva y reutiliza una o dos que falla o que ya domina. Sustituye a la respuesta del cuestionario de ese mismo día. Regla: `docs/goal.md`, «Cómo se practican las frases» (reutilizar).
- **Lo raro o nuevo, explicado** (`explain-the-new`, nueva). YAGO, 29 de noviembre, con #D3NWE (可以打包吗): «las cards deben explicar lo raro o nuevo que introduzcan». Y el 24, con #7SCTM: «si una card no tiene paneles abajo, desconfianza». Toda tarjeta explica en un panel lo que trae de raro (打 en 打包, el 了 de 太…了). Mientras el código no saque la explicación de un matiz de su respuesta (`short-gradable-answer`, pendiente), el lote la escribe como líneas de «Uso y significado» en el propio ejercicio, una frase por línea, y deja la respuesta en una línea. Regla: `docs/goal.md`, «Cómo se practican las frases» (el reverso).

### 2026-12-01 · Tarjetas solo para las fórmulas, el porqué de un matiz en su panel y las mnemotecnias suyas en dorado

Sesión de trabajo sobre el código tras el lote 020, antes de la revisión general de las tarjetas.

- **Tarjetas solo para las fórmulas** (`cards-for-formulas-only`, pedida en el cuestionario del 30 de noviembre). Un ejemplo ya no exige tarjetas: `required_cards` las pide solo a las fórmulas y al ejemplo marcado `useful: true` con `useful_reason` (sirve por sí solo en la vida real); oír un ejemplo, solo si se decidió a mano (`listen: true`). `anki.py surplus` lista las que así sobran, con y sin repasos y de clase o no; `surplus --retire` quita de `3-data/` las que nunca se estudiaron y `push --prune --force` borra sus notas. El día de hoy, antes de la revisión: 992 sobrantes, 916 sin repasos y 76 con repasos, que se quedan y se mejoran (`retire-studied`).
- **El porqué de un matiz, en su panel** (`short-gradable-answer`). Un matiz lleva delante una línea que se puntúa (`answer.short`, o su primera frase) y el resto en el panel «Por qué», una frase por línea; `check` avisa de cualquier respuesta que se puntúa por encima de `ANSWER_MAX`.
- **Lo suyo en dorado, lo del agente sin marca** (`provenance-mark`). YAGO, 1 de diciembre: «las [mnemotecnias] que sean mías ponlas en un panel un poco dorado… las que sean del agente, pues las pones tal cual, sin añadir “by the agent”». Las mnemotecnias van en verde y las suyas en dorado, con «tuya», como en el cuaderno web; los paneles de lección, en un rojo suave. Y «tradúcelas al inglés»: sus 111 mnemotecnias llevan `text_en`, que la exportación da como `textEn` (sus 4 imágenes de `hanzi.yaml` ya eran bilingües).
- **Avisos que se dan por vistos.** Dos palabras que suenan igual y ya se miraron sin pedir contraste llevan `alike_seen` en una de ellas, y `check` deja de repetir el aviso. El aviso de redundancia cuenta el grupo: dos contrastes de una palabra en grupos distintos no son la misma tarjeta.

Vive en: `docs/design.md` («Frases», «Respuesta corta», «Quién lo escribió»), `docs/norms.md`, `settings/pipeline.json`, `3-data/README.md`, `anki.py` (`plain_example`, `required_cards`, `surplus_exercises`, `cmd_surplus`, `nuance_split`, `by_mark`, `mnemonic_kind`, `public_notes`, `standard_rules`).

### 2026-12-01 · Revisión general: los dictados de clase se quedan, y nada suyo en las frases

Revisión general de todas las tarjetas con las normas nuevas, pedida por YAGO el 1 de diciembre («cuando termines hagas esa revisión global de las cards de anki, siguiendo las nuevas normas… y quitar esas 774… cards de ejemplos»).

- **Los dictados de clase se quedan** (`class-dictations`). Con `cards-for-formulas-only`, unas 180 frases de clase sin estudiar se quedaban sin su tarjeta de oír, y `docs/goal.md` dice que las frases de clase sirven de dictado. Decidido por el agente con ese criterio, sin preguntar: un ejemplo de clase que mezcla vocabulario (`listen_challenge`) conserva su tarjeta de oír; la de decir sobra. Una frase lo pierde a mano con `listen: false`.
- **Nada suyo en las frases** (`no-personal-content`). Su nombre chino y su apellido salen del mazo (los ejemplos usan 王明, 王, 大卫); sus datos reales (año y día de nacimiento, edades de la familia) pasan a valores neutros con su audio nuevo, y los audios con su nombre se borran. Los IDs que llevan su nombre se quedan: el ID es el progreso.

Vive en: `docs/design.md` («Frases»), `anki.py` (`required_cards`).

### 2026-12-01 · Cada conversación con su portada y sus caras, y la voz que casa con la persona

YAGO, al ver la conversación del taxi sin imagen: «tienes que ponerle fondo, fíjate que todas llevan imagen, eso apúntatelo como norma estética». Decidido: una conversación nueva no se da por terminada sin su portada y la cara de cada persona que habla (interruptor `conversation-art`), y su voz de Azure casa con la persona (preguntó si en el taxi hablaba una chica: las dos voces, Yunyang y Yunxi, son de hombre). La del taxi recibe portada y cara del taxista.

Vive en: `docs/design.md` («Conversaciones»), `settings/pipeline.json`.

### 2026-12-01 · Todo el reverso lleva al cuaderno, dos maneras de subir cambios y la marca de las mnemotecnias

YAGO, al repasar las tarjetas del lote: «me gustaría que todo en la Anki card fuera clickable… ¿puede estar interesado en saber más de este componente, de la palabra en general…? que esas cosas sean clickables, sin que necesariamente haya un link explícito, y lleven a la página: no a mnemotecnia necesariamente, al notebook».

- **Enlaces implícitos al cuaderno** (`card-links-notebook`). En el reverso, cada palabra, carácter o pieza con ficha en el cuaderno web enlaza a ella, con el sentido de la tarjeta, y la traducción de cada frase enlaza a la frase. Sin texto ni aspecto de enlace: se sigue leyendo como la tarjeta. Las palabras de un ejemplo llevan a la palabra y su traducción a la frase: así se llega a las dos cosas sin enlaces anidados. El anverso no enlaza (adelantaría la respuesta). Lo hace el código sobre el HTML ya coloreado, así que no cambia ningún dato, GUID ni ID.
- **Arreglo fuera de lote.** YAGO: «el repo de chino debe tener eso: forma de hacer un commit de cartas y recargarlas con AnkiConnect, por así decir, sin afectar ni añadir lote, y otro que sea lote». Existía solo de hecho (las sesiones de trabajo); queda escrito como camino propio y con su orden, `anki.py ship`: `check`, cuaderno, exportación y `push` con su red de seguridad, y los pasos de git impresos para darlos a mano. Nunca numera, etiqueta ni toca el inbox. Descartado que `ship` haga el commit solo: el commit de un arreglo lo revisa quien lo hizo, archivo a archivo.
- **La marca de las mnemotecnias.** A petición suya, cada panel de mnemotecnia lleva de marca de agua su dibujo pasado a vector (`docs/assets/mnemonic-mark.svg`, el mismo archivo para la web), dentro del CSS para que funcione sin conexión.

Vive en: `docs/design.md` («Tarjetas», «Comentarios», «Arreglo fuera de lote»), `anki.py` (`notebook_links`, `cmd_ship`, `mnemonic_mark_css`), `settings/pipeline.json`.

### 2026-12-02 · Su mnemotecnia en verde, la marca más grande y las escenas en tres idiomas

Arreglo fuera de lote, pedido por el dueño del mazo.

- **Su mnemotecnia, en verde como en la web** (`provenance-mark`). En la web sus mnemotecnias salen en un panel verde más hondo y en la tarjeta salían en dorado; ahora la tarjeta hace lo mismo que la web (los colores `--mine-wash` y `--mine-line` del cuaderno, en los dos temas). Sustituye a «Lo suyo en dorado» del 2026-12-01; «tuya» y lo del agente sin marca siguen igual, y las demás mnemotecnias, con su verde a trazos.
- **La marca de las mnemotecnias, más grande y saliéndose del panel** («aunque quede overflowing»; sustituido el mismo día: ahora el borde del panel la corta, ver la entrada siguiente). De 88 a 140 px, en la esquina de abajo a la derecha y sin que el panel la corte; `.box` aísla las capas para que quede debajo de todo texto, y a la derecha no sale más que el margen de la tarjeta, para que el móvil no se desplace de lado. Sigue siendo un solo dibujo en el CSS: la exportación lleva el CSS de las tarjetas y una copia de más ya pesó en el registro de estudio de la web.
- **Los títulos de escena de las conversaciones, en inglés y en chino** (`scene_en`, `scene_zh`; en la exportación, `sceneEn` y `sceneZh`), para que la web los ponga en el idioma de su interfaz. `check` da error si falta alguno.

Vive en: `docs/design.md` («Comentarios», «Conversaciones», «Garantías»), `docs/norms.md`, `settings/pipeline.json`, `anki.py` (`mnemonic_mark_css`, `validate_conversations`, `export_conversations`), `3-data/conversations/`.

### 2026-12-02 · La marca de las mnemotecnias, cortada por el borde del panel

Arreglo fuera de lote, pedido por el dueño del mazo al verla en el móvil: la marca se salía del panel y quería que el borde la cortara. Sigue de 140 px en la esquina de abajo a la derecha, pero el panel la corta (`overflow: hidden`, que sigue su esquina redonda) y aísla sus capas, así que queda encima de su fondo y debajo de su texto. Sustituye a «saliéndose del panel» de la entrada anterior, del mismo día.

Vive en: `anki.py` (`mnemonic_mark_css`), `docs/design.md` («Comentarios»), `tests/test_anki.py`.

### 2026-12-04 · 40 nuevas al día y lo ya visto, junto a lo de clase

Arreglo fuera de lote. El dueño se nota muy por delante del mazo: de 866 palabras, 722 tenían todas sus tarjetas aún nuevas y 251 de ellas ya le habían salido en tarjetas que estudió (de objetivo o de contexto, o como palabra de una frase que vio). Y promete más ritmo: «te juro que a partir de hoy me pongo a hacer 40 al día».

- **40 nuevas al día** (`NEW_PER_DAY`, y `STUDY_PACE` para los días de cola). `STAGE_GAP` sigue al ritmo, como se decidió el 2026-10-19: de 30 a 40, un día de estudio entre los pasos de una palabra. Los repasos siguen con un máximo de 300: a 40 nuevas son unos 200 a 320 al día, y lo que pase del límite espera al día siguiente; se sube si llega a menudo. Se vuelve a 30 si los repasos pasan de una hora o el «Otra vez», del 30 %. Sustituye al ritmo de 30 del 2026-10-19.
- **Lo ya visto, junto a lo de clase** (interruptor `met-first-order`, nuevo). Una nueva cuyos objetivos ya salieron en tarjetas estudiadas, sin tener aún una estudiada propia, sale en la parte delantera: de cada 10, 3 de lo ya visto (`MET_SHARE`) y 7 de lo de clase, y entre lo ya visto, nivel a nivel. Lo calcula `push` con la foto que ya hace antes de importar (`studied_in`, `met_items`), sin llamadas de más a Anki; el complemento de orden no cambia. Descartado ponerlo detrás de todo lo de clase: con unas 1.300 nuevas de clase, lo ya visto habría esperado más de un mes; y delante de lo de clase, que rompería «lo de clase, antes que nada». Hipótesis en prueba.
- **GGUF.OS, a la vez.** El dueño: «si alguna vez cambia algo relevante de cómo se estructura Anki, debería cambiarse también el settings de eso en GGUF, tipo ajustes por tipo de panel también y esa clase de cosas, pormenorizadas». Queda como regla de trabajo, con la lista de lo que hay que cambiar.

Vive en: `docs/owner.md` («Decisiones», «Lo que lo refleja en GGUF.OS»), `docs/goal.md` («Qué entra y qué sale primero»), `docs/design.md` («Niveles», «Anki», «Garantías»), `docs/norms.md`, `settings/pipeline.json`, `docs/hypotheses.md`, `AGENTS.md`, `anki.py` (`NEW_PER_DAY`, `STUDY_PACE`, `STAGE_GAP`, `MET_FIRST_ORDER`, `MET_SHARE`, `studied_in`, `met_items`, `new_card_order`, `cmd_push`, `push_dry_run`).

### 2026-12-04 · Un número por tarjeta: las ristras de cifras, partidas

Arreglo fuera de lote. YAGO, al oír una tarjeta de oír con seis números seguidos: «en listening hay una con un string de números enorme, de 4 a 6 números complicados… me gustaría partirla. Está bien tener cards de números, incluso alguna en listening, pero no una con 5 números seguidos».

- **La norma** (`one-number-per-card`, nueva). Una tarjeta de oír o de decir lleva un solo número, o una unidad natural que se oye como una sola cosa (una hora, una fecha, un año, un precio, un teléfono). `check` da error si una frase o una respuesta en chino encadena dos o más números sueltos (trozos entre pausas hechos solo de cifras y de sus unidades), salvo `accept_number_run` con motivo. Un diálogo con dos precios separados por lo que se dice entre ellos (十五块。有点贵……十二块。) no es una ristra.
- **Las ristras, partidas.** Los dictados de cifras del lote 010 (decenas, centenas, grandes, decimales, años) y las tres horas de la clase del 15 de octubre pasan a una frase por número, con su audio. Solo tienen tarjeta las que enseñan algo distinto de lo que el mazo ya tenía: 41, 608 (零 en medio), 10 005 (un solo 零), 2026 como cantidad frente al año, 3,5 y 0,8 (la coma es 点), el año 2008 (cifra a cifra) y las tres horas. Se quedan fuera, por repetidos: 53, 22, 72, 99 y 18 (decena, 十 y unidad, como 41; las edades y los tonos de números ya traen varios), 105 (ya tiene tarjeta como precio), 200 (两 delante, como 两千块), 320 y 999 (como 990), 3500 (como 8600), 12,3 (como 3,5), 1988 (como 1980) y 十一 y 十亿 (ya en su pareja de oír).
- **El teléfono, una sola cosa.** 幺三八，零二幺五，六九四三 se oye y se dicta entero, en grupos de 3, 4 y 4: se queda con `accept_number_run`, como contar del uno al diez.
- **Las tarjetas viejas, mejoradas en su sitio** (`retire-studied`). Ninguna de las catorce tarjetas de esos dictados tenía repasos en Anki (comprobado el 2026-12-04, solo lectura), pero el móvil puede tener alguno sin subir y una nota quitada quedaría huérfana sin `--prune`. Así que las doce que cambian conservan su ID y pasan a un solo número: las de oír y decir de cada dictado, al número que lo representa; el hueco de 点, a 3,5; el dictado de horas, a 9:55. Solo tres tarjetas nuevas, de oír: 2026, 10:05 y 17:08. Ninguna nota se borra.
- **GGUF.OS.** Ninguna de sus pantallas lista las normas de contenido (lee límites, pasos y orden de `anki.py`), así que no cambia nada allí.

Vive en: `docs/goal.md` («Cómo se practican las frases»), `docs/design.md` («Garantías»), `docs/norms.md`, `settings/pipeline.json`, `3-data/README.md`, `anki.py` (`number_run`, `number_run_rules`), `3-data/sentences/`, `3-data/exercises/`, `tests/test_anki.py`.

### 2026-12-04 · Un turno por frase: los minidiálogos, partidos

Arreglo fuera de lote. YAGO: «las frases o cards que son diálogos, tipo “¿vas solo o con amigos? > voy con amigos”, son minidiálogos que deberías partir. Pon en las normas que esto no puede entrar: las partes separadas sí, pero no como pregunta-respuesta. Tendrás que rehacer el mazo y asegurarte de que no vuelva a pasar».

- **La norma** (`one-turn-per-card`, nueva), junto a `one-number-per-card` bajo un mismo principio: una tarjeta, una cosa que oír o decir. Una frase es lo que dice una sola persona: nunca una pregunta con su respuesta ni un intercambio entre dos. Varias oraciones seguidas de la misma persona sí son un turno. `check` da error si una frase lleva `speakers`, si su traducción lleva una raya por turno o si una pregunta va seguida de más texto sin `accept_one_speaker` con motivo (`turn_problem`, `turn_rules`). Cinco frases de una sola persona lo llevan (你说什么？再说一遍。, el monólogo 你是谁？不对。…, dos del camarero o del anfitrión y 你明天有时间吗？我们一起去游泳吧！).
- **Revoca «Un diálogo, turno a turno»** (2026-10-31): sin diálogos en el mazo, `dialogue_turns`, la tarjeta de oír por turnos, sus turnos en la exportación (`turns`) y la excepción de su respuesta larga se quitan. Las conversaciones enteras siguen en `3-data/conversations/`, para la web: son el único sitio con varias personas, y no dan tarjetas.
- **Los 33 diálogos, partidos.** Los 25 con `speakers` y 8 sin ellos pero con una raya por turno (对不起！没关系。, 谢谢！不客气。, 可以吗？可以。, 你叫什么名字？我叫大卫。, 你猜他多大了？…, 你的朋友是哪年出生的？…, 这个杯子多少钱？…, 你觉得今天的天气怎么样？…). Cada turno es su frase, con su traducción en los dos idiomas y su audio (el que ya tenía cada turno; 9 nuevos): 60 frases nuevas, y los turnos que ya eran una frase del mazo se reutilizan. 对不起, 没关系, 谢谢, 不客气 y 可以 ya son entradas con todas sus tarjetas: no tienen frase propia. Cada turno gana las tarjetas de su `use`, `kind` y `useful`: casi todos son ejemplos sin tarjeta; los de clase que mezclan vocabulario llevan su dictado (`class-dictations`, 8 tarjetas de oír nuevas), y 可以吗？ es una fórmula para decir.
- **Las tarjetas viejas** (`retire-studied`). Cuatro de oír tenían repasos (las de 你一个人去…, 你好，我找人…, 你猜他多大了…, 你叫什么名字…; leído el 2026-12-04): conservan su ID y su progreso y preguntan un solo turno. Las otras 24 de oír, sin repasos, hacen lo mismo, para no dejar notas huérfanas (borrarlas pediría `--prune`); cada una pasa al turno que más vocabulario mezcla, y sus notas se reescriben para hablar solo de él. La de decir 可以吗？可以。 pasa a 可以吗？. Se retiran de `3-data/`, sin repasos, las de decir 对不起！没关系。 y 谢谢！不客气。 (lo cubren sus entradas) y la comprensión que leía 不好意思，我来晚了。对不起！没关系。; sus tres notas siguen en Anki hasta un `push --prune` que decida el dueño.
- **Queda abierto**: las otras comprensiones lectoras que se leen como un diálogo («Lee el diálogo en voz alta»), hechas de frases de un solo turno, y las situaciones con lo que te dicen en un bocadillo (`said`); la norma no las toca.

Vive en: `docs/goal.md` («Cómo se practican las frases»: una tarjeta, una cosa), `docs/design.md` («Datos», «Respuesta corta», «Todo el reverso lleva al cuaderno», «Exportación», «Garantías»), `docs/norms.md`, `settings/pipeline.json`, `3-data/README.md`, `anki.py` (`turn_problem`, `turn_rules`; fuera `dialogue_turns`), `3-data/sentences/`, `3-data/exercises/`, `3-data/lessons.yaml`, `tests/test_anki.py`.

### 2026-12-04 · Pinyin en los paneles, lo útil para decir y series pequeñas

De los apuntes del lote 021 (del 2 al 4 de diciembre); el código, en una sesión de trabajo antes del lote. Tres normas nuevas:

- **Pinyin en los paneles** (`pinyin-in-panels`). YAGO: «Incluye siempre el hanzi acompañado del pinyin con sus tonos, incluso en los ejemplos, componentes y explicaciones». Hasta hoy solo lo llevaban la respuesta de un matiz y su «Por qué»; el resto de paneles (Para entender, Uso y significado, Uso real, mnemotecnias, conexión, la explicación y las pistas de los grupos) mostraba los hanzi sueltos, sin tono y sin color. Ahora `card_fields` los pasa todos por `annotate_pinyin`, que pone el pinyin detrás de cada trozo en chino una vez por panel, con la lectura del mazo (palabra a palabra: 朋友 péngyou) y la de las entradas de la tarjeta para sus polífonos (得 děi). Se arregla de paso un fallo de `annotate_pinyin`: una palabra en español detrás de un hanzi («约 es quedar») contaba como su pinyin y lo dejaba sin él. No se toca ningún comentario guardado: el pinyin se pone al montar la tarjeta.
- **Lo útil, también para decir** (`useful-say`). YAGO, ante 我看不到你 y 我觉得不是: «frases como esta deberían tener cards de traducción es→chino»; y ante 那是什么: «que me obligue a traducirla es→chino… traducir es importante». Un ejemplo útil que dirías tú lleva `use: say` y gana su tarjeta de español a chino; solo se queda para oír si lo dice otro, con `use_reason`. `check` avisa de los demás (`useful_hear_only`). Arreglo de tipo (`type-wide-fix`): de los 40 ejemplos útiles solo de oír, 27 pasan a decir (下雨了, 我还没吃饭, 我不去了, 你说错了…) y 13 se quedan de oír con su motivo (precios, horas y fechas que te dicen, lo que dice el camarero, la presentación entera de clase, 这跟你没关系 por brusco).
- **Series pequeñas en los paneles** (`series-panels`). YAGO, ante 好, 更好, 最好 y 别的: «u should do panels with this kind of comparisons… little sets… internal rule». Sustituye, para las series (`set`), a «se crean cuando el que aprende ya conoce un miembro o los ha confundido, nunca por adelantado», que sigue valiendo para los contrastes de forma y de sonido. El agente crea la serie en cuanto el mazo tiene dos miembros, de hasta `GROUP_ROWS_MAX`, para que salga en el reverso de cada uno. `check` avisa de una serie más larga, que no sale en ninguna tarjeta (`oversized_sets`); las ocho que había (saludos de interés, formas de decir sí, palabras de pregunta, tratamientos, querer y gustar, aspecto, clasificadores, zodiaco) se quedan enteras para el cuaderno con `accept_long`, y el lote 021 crea las series pequeñas que él pidió.
- **GGUF.OS.** Ninguna de sus pantallas lista las normas de contenido ni pinta paneles, así que no cambia nada allí.

Vive en: `docs/goal.md` («Cómo se practican las frases»: tarjetas para las fórmulas, el reverso), `docs/design.md` («Datos», «Tarjetas», «Garantías»), `docs/norms.md`, `settings/pipeline.json`, `anki.py` (`annotate_pinyin`, `run_pinyin`, `_pinyin_follows`, `useful_hear_only`, `oversized_sets`, `card_fields`), `3-data/sentences/`, `3-data/lexicon/` (`accept_long`), `tests/test_anki.py` (`PinyinInPanels`).

### 2026-12-04 · Revisión del mazo: sin diagramas, tonos realizados, duplicados fuera y lecciones repartidas

Arreglo fuera de lote, a partir de una revisión de solo lectura del mazo ya compilado; cada punto se comprobó contra los datos y lo que no se sostenía se descartó.

- **Sin diagramas de línea, aplicado** (`no-line-diagrams`, decidido el 2026-11-30). `card_fields` ya no dibuja `diagrams_html`: en el mazo compilado salían en 24 notas la franja del día y en 55 la escala. Los datos (`timeline`, `scale`, `aspect`) se quedan y `check` los sigue validando; el tramo o el valor ya estaba en la pista de cada miembro (上午 «de 8 a 12», 斤 «500 g») y el de 早上, en su nota. Prueba: `NoLineDiagrams`.
- **不 y 一, con el tono que se dice** (convención del mazo: `sandhi` y el pinyin realizado, como 不用 búyòng, 一样 yíyàng o 好久不见 bú jiàn). Quedaban fuera de ella 19 trozos de frases: 9 不 delante de cuarto tono escritos bù (不对, 不太, 不贵, 不是, 不累, 不辣, 不热), 9 一下 escritos yīxià y el 一份 de 我要一份饺子 escrito yì; y 8 entradas con sus 23 respuestas tecleadas: 不客气, 不用谢, 不过, 一下, 一点, 一点点, 一起 y 一边 (las respuestas de sus tarjetas de tonos y dictados pasan a 245, 244, 24, 24, 43, 433, 43 y 41; ninguna tenía repasos). Ahora `check` da error si un 不 o un 一 no lleva el tono que se dice (`sandhi_rules`), salvo al contar o numerar (一九八七, 第一, 一月) o átono. Con 一起 y 一边 fuera de la pareja 1-3 y 1-1, `tone_pair_picks` pide dos tarjetas de tonos nuevas, 商场 y 今天. Prueba: `SandhiSpelling`.
- **Duplicados fuera, sin perder progreso** (todo lo retirado tenía 0 repasos, comprobado con `stats`). Las frases 生日快乐！, 小心！, 太好了！ y 还有呢？ son su expresión tal cual: pasan a `use: hear` (太好了 además `listen: false`, se oye en su entrada) y sus 4 tarjetas de decir se retiran con `surplus --retire`. 最近怎么样, 最近忙吗, 你还好吗, 没什么 y 这个怎么样 no eran duplicados: su tarjeta de la frase es la única de decir de la expresión, y se quedan. 吃饭了吗 pasa a `use: say`, y su tarjeta de decir es la de la frase (`x.produce.chifan-le-ma` apunta también a `e.chifanlema`). Se retiran tres matices repetidos (`x.nuance.youdian-yidian`, `xianzai-jintian`, `yici-yibian`; quedan `yidian-youdian`, `jintian-xianzai`, `ci-bian`) y cuatro grupos que estaban dentro de uno mayor (`g.de-de` en `g.de-de-de`, `g.dian-dian` en `g.dian-electric`, `g.wan-wan` en `g.wan-wan-wan`, `g.zuo-zuo` en `g.zuo-do`); sus siete tarjetas de contraste conservan el ID y pasan al grupo mayor (店 y 坐, por el significado y sin audio, porque allí tienen homófono). Las lecciones que citaban `g.de-de` citan `g.de-de-de`.
- **La expresión, entera dentro de la frase.** Nueve frases partían en palabras una expresión que el mazo tiene como entrada; ahora su trozo apunta a la entrada: 你好吗, 你呢 (dos frases), 吃饭了吗, 最近怎么样 (dos), 最近忙吗, 这个怎么样 y 生日快乐. Se quedan partidas, porque una tarjeta pregunta por una pieza suelta: 我很好，你呢 (ejemplo del 呢 de la estructura y su hueco), 你还好吗 (hueco de 还), 太好了 (estructura 太…了 y su hueco), 你觉得这个怎么样 (marco 你觉得…怎么样) y las de 你们吃饭了吗 (pregunta literal, no saludo). 我没错 se deja como estaba. `x.compose.fiesta-edad` pide 你呢 en vez de 呢 suelto.
- **Frases que sonaban a traducción, corregidas en su sitio** (mismo ID cuando tienen tarjetas; audio nuevo con Azure). 我常去这里 → 我常来这里 («vengo aquí a menudo»); 我喜欢中国的食物，比如牛肉 → 我喜欢中国菜，比如饺子; 你有时间的时候，给我打电话 → 你有时间给我打电话吧; 我会在家附近喝咖啡 → 我去家附近喝杯咖啡 (el 会 de predicción queda en 我觉得明天会下雨); 这个电脑很老了 (老 no se dice de un aparato) → 我爸爸老了; 他得到了一个好工作 → 他找到了一份好工作, y 得到 se queda con 我得到了很多帮助. 请再说两遍 y 我知道怎么游泳，但是我不会游泳 salen del mazo (sin tarjetas propias; el hueco de 遍 pasa, con su ID, a 这本书我看了两遍). 你想让我帮你吗 pasa a oírse: para ofrecer ayuda se dice 你要我帮你吗, con 20 repasos; su tarjeta de decir, que aún no estaba en Anki, se retira. Traducciones: 我来！你等一下 «¡Deja, lo hago yo! Espera un momento»; 你喝水吗 «¿Quieres agua?»; 我明天再学习中文 «Ya estudiaré chino mañana»; 我好了 «Ya estoy listo». Las frases de 15 a 18 caracteres son ejemplos sin tarjeta: no se tocan.
