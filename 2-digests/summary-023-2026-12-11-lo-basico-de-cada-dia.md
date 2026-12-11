<!-- LOG del lote: qué entró, qué no y por qué, correcciones y reorganizaciones. Histórico: no se reescribe; los cambios posteriores se añaden al final. Para opinar: el review del inbox. -->

# Log del lote 023-2026-12-11-lo-basico-de-cada-dia

Un lote sin apuntes del grupo: lo pediste en el chat. Querías lo básico de un idioma, lo que ponen los cursos y los exámenes: presentarte y preguntar al otro, interesarte por él, pedir que te hablen más despacio, llegar a una ciudad nueva o recibir a alguien en la tuya, sobrevivir de viaje, la hora y los días. Y después, los verbos, «como los irregulares en inglés, que son muy importantes». Tu pedido está en `nota-2026-12-11-lo-basico-de-cada-dia.md`, con el análisis de huecos de la sesión principal: lo que cubren los cursos A1 y A2 (MCER, A2 Key, HSK 1 a 3, lenguaje de supervivencia), las 2000 palabras más frecuentes del chino hablado y una lista de 165 verbos básicos con sus finales. Este lote mete las funciones de conversación y los verbos; el resto, por temas (rutina, casa, ropa, cuerpo, tiempo libre, sentimientos…), va al lote siguiente.

## Cambios en el sistema

Ninguno en `anki.py`, en las normas ni en los paneles. Un tema nuevo, «Verbos de cada día» (`verbos`), detrás de «Cosas y actividades»: los temas de alrededor estaban en el tope de 60 y los verbos con sus finales piden sitio propio. En Anki es un subdeck más; los que van detrás cambian de número.

## Las funciones de conversación, como frases

Cada función entra como frase para decir, con las palabras que la hacen posible. Lo que el mazo ya tenía (认识你很高兴, 你是哪国人？, 请说慢一点, 我听不懂, 这是什么意思？, 我刚到, 我请客, 慢走…) no se repite.

- **Presentarte y preguntar al otro**: 你是哪里人？, 我是从马德里来的, 我住在马德里, 我的中文不太好, 哪里哪里！ (ante un elogio), 加个微信吧！, 你有兄弟姐妹吗？, 你结婚了吗？ y la salida con gracia, 你猜！
- **Interesarte por el otro**: 你喜欢这里吗？, 你平时喜欢做什么？, 周末你一般做什么？, 你去过西班牙吗？
- **Manejar el idioma**: 你可以讲慢一点吗？, 你能写一下吗？, 我听懂了, 我不太明白, 你看懂了吗？
- **Llegar a una ciudad nueva**: 我昨天刚到北京, 这是我第一次来中国, 我要在这里待一个星期, 我是来旅游的 / 来出差的, 这里有什么好玩的地方？, 你有什么推荐的吗？, 附近有超市吗？, 去火车站怎么走？, 远不远？, 要多长时间？, 我迷路了, 可以帮我拍照吗？
- **Descubrir y reaccionar**: 我发现这里的人很热情, 原来是这样！, 没想到这么好吃！, 怪不得你的中文这么好！, 这里的菜太好吃了！, 跟西班牙不一样 / 差不多。
- **Recibir a alguien**: 欢迎来马德里！, 你什么时候到？, 我去机场接你, 我带你去转转, 你想去哪里？, 请进！, 随便坐！, 别客气！, 喝点什么？, 我给你带来了一点东西, 到了告诉我。
- **Sobrevivir de viaje**: 可以用微信吗？, 可以付现金吗？, 这里能上网吗？, 密码是多少？, 这里可以充电吗？, 请在这里停一下, 我头疼, 我感冒了, 药店在哪里？
- **La hora y los días**: 几点见？, 你几点睡觉？, 我一般十一点睡觉, 你几点起？, 一会见！, 前天 y 后天 (后天见！), y las cuatro estaciones como serie (春天, 夏天, 秋天, 冬天).

## Los verbos y sus finales

El chino no conjuga: lo que en inglés son los verbos irregulares aquí es un puñado de verbos básicos y los finales que llevan detrás, y qué verbo lleva qué final se aprende uno a uno. De la lista de 165, el mazo tenía 103; entran todos los que faltaban, cada uno con una frase corta de todos los días.

- **Verbos** (tema «Verbos de cada día», salvo los que tienen tema propio): 躺, 借, 讲, 结束, 搬, 修, 交, 发, 选, 跳, 游, 起, 遇到, 碰到, 变, 成, 当, 算 (算了！), 管 (别管我), 搞, 弄, 掉, 丢, 听说, 以为, 发现. Con su tema: 担心, 怕, 哭, 相信, 希望 en «Cómo estás»; 付, 存, 赚, 换, 收, 寄 en «Compras»; 接, 带, 停, 转 y 待 en «Orientarse»; 练 en «Trabajo»; 参加 en «Tiempo libre»; 生活 en «Casa».
- **Finales de resultado**, una serie (`g.result-complements`): 听懂, 看懂, 买到, 做完, 吃完, 写完, 学会 y 关上, junto a los que ya estaban (看见, 看到, 听见, 找到, 记住, 打开).
- **Finales de dirección**, otra serie (`g.direction-complements`): 上来, 下来, 过来, 过去, 拿出来, 带来, 坐下 y 站起来, junto a 回来, 回去, 出来, 出去, 进来, 进去 y 起来.
- **El sitio detrás del verbo** (住在, 放在): no entran como palabras, porque el mazo ya los trata como patrón (`l.place-after-verb`); entra la frase 我住在马德里.
- **Primero lo parecido, luego el matiz**: seis tarjetas de matiz para los pares que se confunden: 看 / 看见 / 看懂, 遇到 / 碰到, 怕 / 担心, 以为 / 觉得, 待 / 住 y 换 / 变. Y el mismo orden en las notas de 讲 (frente a 说), 客气 (别客气 frente a 不客气) y 以为.

## Del desván

Despiertan y entran, porque ahora llegan con su frase: 发 fā (发微信), 怕 pà (别怕), 弄 nòng (你帮我弄一下这个), 过来 guòlai, 推荐 tuījiàn (你有什么推荐的吗？) y 出差 chūchāi. 当 dāng sale del desván con otro sentido, «hacer de» (我想当老师); el de «cuando» queda en su nota.

## No entró, y por qué

- **一会儿 yíhuìr**: el mazo usa la forma sin 儿 (一会, ya estaba); 一会儿见 entra como 一会见.
- **这儿, 那儿, 哪儿**: igual, formas con 儿 del norte; el mazo usa 这里, 那里, 哪里.
- **Los días de la semana (星期一…)**: se forman con 星期 y el número, como los meses; ya están 星期 y 星期天.
- **WiFi**: no se escribe en hanzi; la pregunta entra como 这里能上网吗？ y 密码是多少？
- **El resto de la lista por temas** (rutina, casa, ropa y colores, cuerpo y salud, transporte, tiempo libre, sentimientos, gente, teléfono, conectores) y las palabras frecuentes del habla que faltan: van al lote siguiente.

## Reorganización

- Tema nuevo «Verbos de cada día» (`verbos`), detrás de «Cosas y actividades». Los subdecks que van detrás cambian de número; `push` recoloca las tarjetas sin tocar su progreso.
- «Cortesía» llega al tope de 60 con 客气.

## Fricciones del proceso

- **Choques de nombres**: seis IDs naturales ya estaban ocupados por otra palabra con el mismo pinyin (躺 con 汤, 变 con 遍, 管 con 关, 搞 con 高, 收 con 瘦, 练 con 脸): llevan sufijo (`w.tang.lie`…).
- **Homófonos sin tonos**: diecisiete de los verbos suenan como palabras que ya estaban (接, 借 y 街; 带 y 待; 起, 七 y 骑…). Se marcan como vistos (`alike_seen`); contrastes, solo si los confundes.
- **Lentitud**: `check` tarda unos 4 minutos.

## Seguimiento

**Nivel.** HSK 1: 435 de 506 (86,0 %; antes, 429). HSK 2, tu nivel de trabajo: 232 de 750 (30,9 %; antes, 193). Es el mayor salto del HSK 2 en un lote.

**Dónde salen.** Lo básico entra en el mazo, pero sale tarde: 10 de las 420 tarjetas nuevas aparecen en los diez primeros días (请进, 喝点什么, 你是哪里人, 你去过西班牙吗…); la mitad, después de la nueva 3926, dentro de unos tres meses a 40 al día. Lo de clase va primero y el resto espera en el orden de siempre. Cambiar el orden es trabajo de código, para una sesión aparte; está en la ficha.

**Tu método.** 29 días de 30, 28 minutos y 14 nuevas al día en las dos últimas semanas. 10 % de «Otra vez» y 90 % de retención. Decir sigue siendo lo que más falla (14 %), con 还要别的吗 y 这个辣吗 en cabeza; leer, un 12 %, con 美国.

**Avisos.** Optimizar FSRS sigue tocando, a mano en Anki desktop. La cola de tu nivel ya son unos 94 días de nuevas: entra más de lo que se estudia.
