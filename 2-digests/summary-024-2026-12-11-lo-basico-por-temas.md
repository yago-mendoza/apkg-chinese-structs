<!-- LOG del lote: qué entró, qué no y por qué, correcciones y reorganizaciones. Histórico: no se reescribe; los cambios posteriores se añaden al final. Para opinar: el review del inbox. -->

# Log del lote 024-2026-12-11-lo-basico-por-temas

Sigue tu pedido del lote 023: «meter las cosas basiquillas», en dos lotes seguidos si quedaba grande. El 023 metió las funciones de conversación y los verbos; este mete lo básico por temas que faltaba de los cursos A1 y A2, cada palabra con una frase corta que dirías tal cual. La entrada es `nota-2026-12-11-lo-basico-por-temas.md`, que remite al pedido y al análisis de huecos del lote 023. Le toca además el mantenimiento y la retrospectiva (cada cuatro lotes).

## Cambios en el sistema

Ninguno en `anki.py`, en las normas, en los temas ni en los paneles.

## Palabras y frases nuevas

Cada palabra entra con una frase para decir; los temas, por lo útil que es en el día:

- **La casa y la rutina**: 出门 (我现在出门), 洗衣服, 刷牙, 醒 (你醒了吗？), 钥匙 (我的钥匙呢？), 灯 (请开灯), 楼上 y 楼下 (我在楼下等你), 脏. Y la frase 我今天在家 y 吃饭前要洗手.
- **La hora y los días**: 白天, 今晚 (今晚你有空吗？), 天天.
- **El tiempo**: 暖和, 凉快, 太阳, 阴天, 度 (今天三十度), y una serie de calor a frío: 热, 暖和, 凉快, 冷.
- **Comer**: 点菜 (我们可以点菜了吗？), 味道 (味道怎么样？), 甜, 尝 (你尝尝！), 青菜.
- **Compras y ropa**: 打折, 袋子 (要袋子吗？ para oír; 不要袋子，谢谢 para decir), 快递 (我的快递到了), 裤子, 外套.
- **El cuerpo y cómo estás**: 困 (我困了), 发烧, 药 (你吃药了吗？), 头 (我头有点疼), 牙 (我牙疼), 难过 (别难过), 害怕, 无聊, 讨厌.
- **Moverse por la ciudad**: 出租车, 公交车, 自行车, 地铁站, 护照, 行李 (我的行李呢？), 出发 (我们几点出发？), 迟到 (对不起，我迟到了), 堵车, 往 (一直往前走), 路口, 马路, 对面, 银行, 公园, 城市, 图书馆.
- **Estudio, ocio y conectores**: 容易, 简单, 生词, 逛街, 歌, 不对, 可是, 而且, 就是 (很好，就是有点贵).
- **Primero lo parecido, luego el matiz**: tres tarjetas de matiz, 容易 / 简单, 可是 / 但是 y 怕 / 害怕.

## Del desván

Nada: lo que despierta este lote se queda (ver la ficha).

## No entró, y por qué

- **在家**: se forma con 在 y 家; ya estaba 家里, y una tarjeta propia repetía su pregunta. Entra la frase 我今天在家.
- **干什么**: ya estaba, con su frase 你在干什么？
- **El resto de la lista**: los colores para decir, más cuerpo y familia, el teléfono y las palabras frecuentes del habla que faltan. Quedan para cuando las pidas o salgan en clase: la cola de nuevas ya es larga (abajo).

## Reorganización

Ninguna.

## Retrospectiva

**Hipótesis** (`docs/hypotheses.md`): sin cambios de veredicto. Datos de 30 días: decir falla un 14 %, leer un 12 %, oír un 5 %, matices un 6 %, contrastes un 5 %, tonos un 0 % (23 repasos), comprensión un 0 % (15), construir un 0 % (4). «Lo de clase primero» sigue sin medirse por separado, y ya tiene un coste a la vista: lo básico del lote 023 sale detrás de todo lo de clase.

**Fricciones de los lotes 020 a 023** (`anki.py retro`): lo que más se repite son (1) los avisos que vuelven en cada orden sin ser de este lote (los huecos de 开车, 144 veces; las respuestas cambiadas desde el lote 021, 51 veces cada una); (2) los choques de ID con palabras del mismo pinyin, en todos los lotes; (3) la lentitud: `check` tarda unos 4 minutos y `push` unos 5; (4) el material del asistente mezclado con lo tuyo en el inbox.

**Calidad** (`anki.py audit`): 89 parejas de frases casi iguales, casi todas a propósito (sí y no, con y sin 了, 来 / 上来 / 下来); 9 grupos de tarjetas del mismo tipo con los mismos objetivos, también variantes buscadas. Dos niveles puestos a mano en algo que la lista ya trae, 帅哥 y 户: se quitan (los dos son HSK 4, el mismo nivel).

**Mantenimiento de Anki**: borrar los audios que ya no usa nada se hace en la ventana de Anki (Herramientas › Comprobar multimedia); queda en la ficha.

## Fricciones del proceso

- **Choques con lo que ya estaba**: 度 y 药 tenían ya su ID natural (读 y 要), y dos frases coincidían con otras (地铁站在哪里, 你在干什么): sufijo o frase nueva.
- **Una tarjeta repetida**: 在家 y 家里 daban la misma pregunta; 在家 deja de ser palabra y queda en su frase.
- **Homófonos sin tonos**: ocho más (往 / 王 / 忘, 醒 / 行 / 星, 尝 / 常 / 唱…), vistos.
- **Lentitud**: `check` tarda unos 4 minutos; `push` y `close-batch`, unos 10 cada uno.

## Seguimiento

**Nivel.** HSK 1: 443 de 506 (87,5 %; antes, 435). HSK 2, tu nivel de trabajo: 256 de 750 (34,1 %; antes, 232). Con los dos lotes de lo básico, el HSK 2 sube de 193 a 256.

**Dónde salen.** Como en el lote 023: tarde. 3 de las 274 tarjetas nuevas salen en los diez primeros días; la mitad, a unos 104 días. Lo de clase va primero y lo demás espera. Meter más básico, con este orden, solo alarga la cola; cambiarlo es trabajo de código, para una sesión aparte.

**Tu método.** 29 días de 30, 28 minutos y 14 nuevas al día en las dos últimas semanas. 10 % de «Otra vez» y 90 % de retención. Decir sigue siendo lo que más falla (14 %); leer, un 12 %.

**Avisos.** Toca el mantenimiento de Anki (borrar audios sin usar) y optimizar FSRS, los dos a mano en Anki desktop. La cola de nuevas son ya unos 120 días.
