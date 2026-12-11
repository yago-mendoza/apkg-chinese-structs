# Hipótesis de aprendizaje

Lo que creemos que ayuda a aprender a quien estudia con este mazo, cómo se comprueba y qué salió. Sirve para no repetir errores y para acumular lo que funciona.

**Qué va aquí y qué no**

- Va: una hipótesis sobre el aprendizaje (qué tarjeta, qué orden o qué forma de explicar le funciona), con fecha, de dónde sale, cómo se mide y su estado. Al cambiar de estado se añade la fecha y la prueba; lo anterior no se reescribe.
- No va: la regla que resulta (vive en `docs/goal.md` o `docs/design.md`, que enlazan aquí), por qué se decidió (`docs/decisions.md`), las fricciones del trabajo del agente (los logs y la retrospectiva) ni cifras sueltas sin una hipótesis detrás.

**Estados**: 🧪 en prueba · ✅ confirmada · ❌ descartada. La retrospectiva juzga las que ya se pueden juzgar, con `stats` y con lo que él diga en el chat, y las cierra (`docs/design.md`, «Retrospectiva»).

## En prueba

### 🧪 Lo de clase primero rinde más que ir nivel a nivel

- **Desde**: lote 011 (2026-10-16). **De dónde**: review 010, «lo que viene de clase debe aparecer lo antes posible, sin importar el HSK».
- **Cómo se mide**: en `anki.py stats`, el porcentaje de «Otra vez» en lo de clase frente al resto, y lo que diga en el review sobre si llega a clase con lo de la semana ya visto.
- **Lote 016 (2026-11-06)**: aún sin medir: `stats` no separa lo de clase del resto. El review 016 propone que lo haga.
- **Regla**: `docs/goal.md`, «Qué entra y qué sale primero».
- **Lote 012 (2026-10-19)**: lo de clase sale por dos colas, la reciente (7 de cada 10) y la atrasada (3 de cada 10). Se mide igual, y además si lo de la semana le sale antes de la clase siguiente y si la cola de clase baja.
- **Lote 024 (2026-12-11)**: sigue sin medir por separado. Y tiene un coste que ya se ve: lo de clase (1413 nuevas, unos 35 días) va delante de todo, y lo básico de cada día del lote 023 queda detrás (la mitad de sus 420 tarjetas, a unos 98 días). El orden, para una sesión de trabajo.
- **2026-12-11**: las dos colas se sustituyen por una puntuación (`everyday-first`): lo de clase pesa más, pero lo muy raro de clase sale tras lo cotidiano que falta. Se mide igual, y además si lo cotidiano básico (早饭, 睡觉) deja de quedarse atrás. **Ver**: `docs/decisions.md`, 2026-12-11.

### 🧪 Menos tarjetas de oír, y más difíciles, no le quitan oído

- **Desde**: lote 011 (2026-10-16). **De dónde**: review 010, «las de oír deben ser desafíos» y «no puede haber tantas».
- **Cómo se mide**: el porcentaje de «Otra vez» en las de oír en las próximas semanas, frente al 24 % general del lote 010, y los ejercicios de escucha de los deberes.
- **Lote 016 (2026-11-06)**: oír falla un 6 % (21 de 336), muy por debajo del 24 % del lote 010. El review pregunta si se le hacen fáciles.
- **Regla**: `docs/goal.md`, «Las de oír, retos».
- **Lote 012 (2026-10-19)**: fuera de lo de clase, las frases que se practican para decir ya no llevan tarjeta de oír (231 menos).
- **Lote 024 (2026-12-11)**: oír falla un 5 % (14 de 275), estable desde el lote 016 (6 %). Sigue en prueba: el dato dice que no se pierde oído, pero no si las de oír se han vuelto fáciles.

### 🧪 Construir (palabras y escena, con modelos detrás) enseña a hilar frases

- **Desde**: lote 010 (2026-10-11). **De dónde**: su propuesta en el chat.
- **Cómo se mide**: lo que diga cuando empiecen a salirle y las frases suyas que apunte en «Tus notas».
- **Regla**: `docs/goal.md`, «Cómo se practican las frases».

### 🧪 Contrastar sin rodeos lo que se confunde lo fija

- **Desde**: lote 003 (2026-10-01). **De dónde**: sus apuntes.
- **Cómo se mide**: `stats` sobre los contrastes que más falla. 他 / 她 / 它 sigue fallándose (4 de 7 en el lote 010): si no mejora, pasar a pareja para oír con su frase.
- **Lote 012 (2026-10-19)**: entran cinco parejas que solo separa el tono (还 / 嗨, 鱼 / 雨, 晚 / 完 / 万, 没 / 每, 六 / 留) y los contrastes que pidió (吧 / 呢, 休息 / 学习, 青 / 请, 讠 / 辶, 喝 / 渴, 真的 / 正在).
- **Lote 016 (2026-11-06)**: los contrastes fallan un 5 % (4 de 87). Entran nueve grupos más de lo que solo separa el tono o suena igual (姓 / 行, 懂 / 动, 茶 / 差, los tres gōng, los tres de…).
- **Regla**: `docs/goal.md`, «Lo que se confunde, contrastado sin rodeos».
- **Lote 024 (2026-12-11)**: los contrastes fallan un 5 % (4 de 73) y los matices un 6 % (3 de 51), estables desde el lote 016.

### 🧪 Sus propias mnemotecnias, en todas partes, le ayudan a recordar

- **Desde**: lote 012 (2026-10-19). **De dónde**: lo pidió en el chat del 16 y en el review 011 («la parte de mnemotecnia debería ser más clara», «en las frases, el bloquecito de cada mnemotecnia»).
- **Cómo se mide**: el «Otra vez» de las palabras con mnemotecnia propia frente a las que no la tienen, y lo que diga en el review.
- **Regla**: `docs/design.md`, «Tarjetas» (reverso).
- **2026-11-30**: se amplía a todo: cada palabra y carácter nuevo lleva una mnemotecnia sugerida por el agente, genérica y nunca personal, y toda tarjeta, al menos dos paneles. Se mide igual, con las que el agente sugiere frente a las que no tienen ninguna. **Ver**: `docs/decisions.md`, 2026-11-30.
- **2026-12-11**: en todas partes no: la tarjeta de una palabra lleva la suya en su ficha, y la de una frase ya no lleva las de sus palabras (`back-by-card-kind`). Se mide igual, en las tarjetas de palabra. **Ver**: `docs/decisions.md`, 2026-12-11.

### 🧪 Una pregunta por tarjeta: sin anversos iguales, no parece que las tarjetas se repitan

- **Desde**: lote 014 (2026-10-26). **De dónde**: su nota del review 013 («no dejan de repetírseme las mismas aunque les dé +21 d») y la revisión de Anki: no había notas duplicadas, pero sí anversos iguales y muchas tarjetas de una misma sílaba (妈 / 吗 / 马) en días seguidos.
- **Cómo se mide**: si deja de notar repeticiones; que `check` no avise de anversos iguales; y en `stats`, el «Otra vez» de las tarjetas fusionadas frente al de antes.
- **Regla**: `docs/design.md`, «Tarjetas» (una pregunta, una respuesta) y «Anki» (orden de nuevas).

### 🧪 La minilección en la tarjeta ayuda más que solo en el review

- **Desde**: lote 015 (2026-10-31). **De dónde**: su nota del review 014: «que los comentarios de los reviews… los incorpores en las tarjetas, recuadros informativos teóricos educativos».
- **Cómo se mide**: el «Otra vez» de las entradas con «Para entender» (再说一遍, 左右, 斤, 哪, 还是…) antes y después, en `stats`, y lo que diga del recuadro 💡.
- **Regla**: `docs/design.md`, «Comentarios» y «Tarjetas» (reverso).

### 🧪 Lo ya visto, delante, pone el mazo a su altura

- **Desde**: 2026-12-04, fuera de lote. **De dónde**: el dueño se nota muy por delante del mazo; de 866 palabras, 722 tenían todas sus tarjetas nuevas y 251 de ellas ya le habían salido en tarjetas estudiadas. «Te juro que a partir de hoy me pongo a hacer 40 al día».
- **Cómo se mide**: en `stats`, el «Otra vez» de las primeras tarjetas de lo ya visto frente al de las demás nuevas (debería ser más bajo), y si dice que el mazo ya no va por detrás de lo que sabe.
- **Regla**: `docs/goal.md`, «Qué entra y qué sale primero».
- **Lote 024 (2026-12-11)**: 561 palabras y frases ya vistas salen junto a lo de clase; su «Otra vez» frente al de las demás nuevas aún no se separa en `stats`.

## Confirmadas

### ✅ Ver el tono en color le ayuda a recordarlo

- **Desde**: 2026-10-16, entre los lotes 011 y 012. **De dónde**: le cuesta recordar el tono de cada palabra; lo propuso el agente y él lo pidió para todo el mazo.
- **Cómo se mide**: en `anki.py stats`, el «Otra vez» de las tarjetas de tonos y de decir en las próximas semanas, frente al 64 % de «Otra vez» al decir del lote 011, y lo que diga en el review.
- **Regla**: `docs/goal.md`, «Los tonos, también por color».
- **Lote 016 (2026-11-06), confirmada**: las tarjetas de tonos fallan un 9 % (4 de 46), frente al 34 % del lote 014 y el 44 % del 013; decir, un 16 % (64 % en el lote 011). Pocos repasos de tonos, pero dos lotes seguidos por debajo del 10 %, y él no ha pedido quitarlo.

### ✅ Cada tarjeta, una sola cosa con respuesta corta

- **Desde**: lote 009 (2026-10-10). Las tarjetas de «¿cuándo cada uno?» con seis opciones y un párrafo detrás no se podían puntuar: las pasaba sin saberlas. Partidas en situaciones y huecos, dejó de pedir que se borraran. **Regla**: `docs/goal.md`, «Una respuesta que se puede puntuar». **2026-11-30**: aún quedaban tarjetas con un párrafo como respuesta; la regla pasa a todos los tipos, con la explicación en un panel (`docs/decisions.md`, 2026-11-30).

### ✅ Oír las dos sílabas en la misma tarjeta, no una sola

- **Desde**: lote 009 (2026-10-10). Con una sola sílaba no tenía con qué comparar y las pasaba con «fácil»; con las dos sonando juntas, sí distingue. **Regla**: `docs/goal.md`, «Oír las dos y elegir».

### ✅ Elegir entre opciones con letra, para lo que se decide por la situación

- **Desde**: lote 010 (2026-10-11). Lo pidió él tras las preguntas de repaso del chat. **Regla**: `docs/goal.md`, «Elegir entre opciones».

## Descartadas

### ❌ La teoría de pronunciación en tarjetas ayuda a pronunciar

- **Del lote 005 al 010**. Las preguntas de regla y las explicaciones de los reversos no le ayudaban: la teoría la estudia en un cuaderno de papel y del mazo solo quiere oír. Se quitaron en el lote 010. **Ver**: `docs/decisions.md`, 2026-10-11.

### ❌ Una tarjeta de oír es un reto si la frase es larga

- **Lote 011, el mismo día**. Sus ejemplos de buenas escuchas (您贵姓？, 他二十二岁。) son cortos: lo que hace buena una escucha es que mezcle vocabulario y no sea una fórmula hecha. **Ver**: `docs/decisions.md`, 2026-10-16.

### ❌ Leer en voz alta con el pinyin delante

- **Del lote 001 al 009**. Ya imita cada audio del mazo; con el pinyin delante no aporta. **Ver**: `docs/decisions.md`, 2026-10-10.

### ❌ Un dibujo explica mejor que una nota lo que se reparte en el tiempo

- **Desde**: lote 012 (2026-10-19). **De dónde**: review 011, «¿no podrías currarte mini diagramas que ayuden a entender?», con 早上 y 上午.
- **Cómo se mide**: si deja de confundir 早上 y 上午 en `stats` y lo que diga de la franja.
- **Lote 014 (2026-10-26)**: le gusta el diagrama de 早上 y pide el nombre debajo de cada barra; y que haya diagramas siempre que aclaren algo. Se amplía a escalas (pesos, intensidad, frecuencia) y al eje de tiempo de 要…了, 了, 过, 在 y 已经. Se mide igual: los fallos de 了 / 过 / 要…了 y de los pesos en `stats`, y lo que diga.
- **Lote 016 (2026-11-06)**: 上午 sigue fallando (4 de 18).
- **2026-11-30, descartada**: «no me gustan las cards en las que pones ese diagrama como de línea». Ninguna tarjeta lleva ya la franja, la escala ni el eje de tiempo; lo que aclaraban va en palabras. **Ver**: `docs/decisions.md`, 2026-11-30; regla en `docs/design.md`, «Tarjetas» (sin diagramas de línea).
