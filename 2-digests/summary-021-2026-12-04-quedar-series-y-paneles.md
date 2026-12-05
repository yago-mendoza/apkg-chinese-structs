<!-- LOG del lote: qué entró, qué no y por qué, correcciones y reorganizaciones. Histórico: no se reescribe; los cambios posteriores se añaden al final. Para opinar: el review del inbox. -->

# Log del lote 021-2026-12-04-quedar-series-y-paneles

Tres días de grupo de chino (2, 3 y 4 de diciembre, 28 apuntes tuyos). Dos partes de clase: la transcripción de las páginas de tu curso que pegaste el 3 y tus notas de la clase del 4, las dos marcadas «clase». El resto son consultas tuyas a un asistente, con tres códigos de tarjeta y varias peticiones de norma («PARA ANKI», «Incluye siempre el hanzi acompañado del pinyin», las frases útiles para decir, las series pequeñas en los paneles). Pediste además que esta vez los paneles de todas las tarjetas salieran mejor y más al grano: es el hilo de todo el lote.

## Cambios en el sistema

Las tres normas se hicieron en una sesión de trabajo antes del lote (`anki.py`, documentos y pruebas, con su propio commit) y el lote las aplica a los datos. Entrada en `docs/decisions.md` (2026-12-04, «Pinyin en los paneles, lo útil para decir y series pequeñas»).

- **Pinyin en los paneles** (`pinyin-in-panels`, nueva): lo pediste el 4 a las 02:19 («Incluye siempre el hanzi acompañado del pinyin con sus tonos, incluso en los ejemplos, componentes y explicaciones»). Todo panel del reverso (Para entender, Uso y significado, Uso real, En clase, mnemotecnias, la conexión, la explicación y las pistas de los grupos) pone ahora el pinyin detrás de cada trozo en chino, una vez por panel, con la lectura del mazo y coloreado por tono. Vale para todas las tarjetas a la vez, no solo para las nuevas. De paso se arregló un fallo: una palabra en español detrás de un hanzi («约 es quedar») contaba como su pinyin y lo dejaba sin él.
- **Lo útil, también para decir** (`useful-say`, nueva): lo pediste el 4 a las 00:46 con 那是什么 («que me obligue a traducirla es→chino») y antes con 我看不到你 y 我觉得不是. Un ejemplo útil que dirías tú gana su tarjeta de decir. Arreglo de tipo: de los 40 ejemplos útiles que solo eran para oír, 27 pasan a decir (下雨了, 我还没吃饭, 我不去了, 你说错了…) y 13 se quedan para oír con su motivo (lo que te dice el camarero, precios y horas que te dicen, 这跟你没关系 por brusco). Los que ya tenían tarjeta de oír la conservan. 那是什么, 我看不到你 y 我觉得不是 ya tenían la suya.
- **Series pequeñas en los paneles** (`series-panels`, nueva): lo pediste ante 好, 更好 y 最好 («u should do panels with this kind of comparisons… little sets… internal rule»). El agente crea la serie en cuanto el mazo tiene dos miembros, de hasta cuatro, y sale en el reverso de cada miembro. Las ocho series largas que ya había (saludos, formas de decir sí, palabras de pregunta, tratamientos, querer y gustar, aspecto, clasificadores, zodiaco) se quedan enteras para el cuaderno. Este lote crea once series nuevas (abajo).

## Tus notas, en sus tarjetas

- **#2YDF2** (我们下次再约: «sin 再 el significado es prácticamente el mismo»): 再 pasa a opcional en la respuesta (vale 我们下次约) y tu frase sobre por qué con 再 suena más natural es un apunte tuyo en el reverso.
- **#Y0C7X** (约, el 4 a las 12:20, 改天再约吧 desglosado): un apunte tuyo en 约 con el molde 改天 / 回头 / 有空 / 等一下 + 再 + verbo. La categoría de 约 pasa de «adverbio» a «verbo».
- **Y07CX** (el 2, «约你见面 no es redundante»): ese código no existe; por el contenido es la misma tarjeta, 约. Tu explicación es su «Uso real» tuyo: 约你 + plan (约你吃饭, 约你喝咖啡, 约你看电影).
- **Contraste 床上 / 上床** (el 4 a las 02:17): matiz nuevo y la serie «上 delante o detrás» (上床 / 床上, 上车 / 车上).
- **yi ban / yi wan / yi bian** (el 3, «CONTRASTE»): la serie de 一般 / 一边 gana a 一边 y la explicación de los sonidos; 一万 se nombra en ella.
- **应该 / 得 / 必须** (el 3): serie nueva, con el registro de cada uno.
- **几点 / 什么点 / 哪点** (el 3): ya cubierto (几点 tiene sus tarjetas); entra la serie 点 / 小时 / 分钟.
- **我很少喝酒。喝酒的时候，我一般喝啤酒。平时我喝水** («PERFECTA PARA CONTRASTAR»): tres frases para decir, y 很少 entra en la serie de frecuencia, con su escala.
- **健 / 见 / 间 y 房 / 间** (el 2): 健康 entra con la nota de que 健 y 见 suenan igual; la serie de las estancias (房间, 洗手间, 厨房, 客厅) con lo que separa a 房, 间 y 厅; 我们明天在健身房见 para decir.
- **又 / 再 de futuro** (el 2 a las 21:42): 明天我又要上班了, 明天我想再去健身房 y 星期五我又不能来上课了, para decir, con «又: otra vez ocurre; 再: volver a hacerlo» en el matiz 再 / 又.
- **放心，我没事** (el 2): fórmula para decir.
- **老师，这样怎么样 / 这样对吗** (el 2): las dos, para decir.
- **工作 / 上班** (el 2): una línea tuya de sonido en 工作.
- **还是想去 / 还想去** (el 4 a las 16:52): matiz nuevo.
- **Resultativos y los dos 了** (el 4, de 02:21 a 02:33): matices 看了这本书 / 看完这本书了 y 没听懂 / 听不懂; 我买机票了 para decir; la lección de resultativos, ampliada (看完, 收到, 没听懂).
- **你几点出生的** (el 4 a las 09:55): entra como 你是几点出生的, con una línea en 小时 sobre 点 frente a 小时.
- **Tu mnemotecnia de 打包** (el 4 a las 09:56, «MNEMOTECNIA :::»): es la mnemotecnia de 打包, tuya.
- **Tu imagen de 游** (el viaje por el océano): la mnemotecnia del carácter, tuya.
- **好的，收到了，我看一下** («might be nice theory to extract here»): fórmula para decir, con 收到 nuevo (收 + 到, como los resultativos).
- **Las frases del 4 a las 17:29** («frases útiles la verdad»): 你想让我说什么, 我看看，让我想想, 我真的不知道, 我需要帮助, 你会说英语吗 y 我用英语说吧 (tu 我会用英文说, con una sola palabra para «inglés»), todas para decir.
- **«PARA ANKI»** (el 4 a las 02:19): las familias y comparaciones de tu nivel entran como series y matices (abajo); el pinyin en todo, como norma; las etimologías reales van en «Por qué se escribe así» y las imágenes inventadas, como mnemotecnia, separadas.
- **Tu pregunta de las 01:26** (las fórmulas raras): respuesta en «Seguimiento».

## Palabras y frases nuevas

Por temas. 🃏 = con tarjeta.

**De la clase del 4** (personas, presentarse, trabajo): 🃏 好朋友 hǎo péngyou, 🃏 留学生 liúxuéshēng, 🃏 学医 xué yī, 🃏 女士 nǚshì, 🃏 看医生 kàn yīshēng, 🃏 视频 shìpín, 🃏 喂 wèi; 男士 nánshì y 教师 jiàoshī, para oír. Frases: 🃏 这是我的好朋友, 🃏 他是我最好的朋友, 🃏 我好了, 🃏 请给我一杯水, 🃏 这个怎么读, 🃏 你的工作是什么, 🃏 我得去医院, 🃏 我得去看医生, 🃏 我很想你们, 🃏 我在家里工作, 🃏 我工作不太忙, 🃏 我最近真的很忙, 🃏 她在北京工作, 🃏 她在外国大学教中文, 🃏 他还没回家; para oír, 她是中国留学生, 你介绍一下她, 你再介绍一次, 她在家里给妈妈打视频, 你真忙, 这位女士是我的老师.

**De las páginas del curso** (págs. 13 a 15; las 2 a 12 ya entraron en los lotes 017 y 019): 🃏 运动 yùndòng, 🃏 骑 qí, 🃏 羊肉 yángròu, 🃏 计划 jìhuà, 🃏 方便 fāngbiàn, 🃏 旅游 lǚyóu y 🃏 好玩 hǎowán (despiertan del desván), 🃏 还有呢 hái yǒu ne; para oír, 安排 ānpái, 水平 shuǐpíng y 认为 rènwéi. Frases de los modelos de la profesora: 🃏 我以前喜欢骑马, 🃏 我更喜欢羊肉, 🃏 我经常做饭, 🃏 我可能去游泳, 🃏 你去过哪些国家, 🃏 这个周末有什么计划, 🃏 好玩吗, 🃏 还有呢, 🃏 好吧，走吧 y 🃏 你做饭太有水平了 (una de sus tres frases comodín, con el orden en el reverso: el elogio va al final).

**Quedar** (saludos, tiempo): 🃏 约会 yuēhuì, 🃏 有空 yǒu kòng. Frases: 🃏 我想约你吃饭, 🃏 我约了朋友, 🃏 我们约个时间吧, 🃏 改天再聊吧, 🃏 有空再聊吧, 🃏 我们明天在健身房见, 🃏 我在等你.

**Casa y salud** (casa, estados): 🃏 厨房 chúfáng, 🃏 客厅 kètīng, 🃏 上床 shàngchuáng, 🃏 床上 chuángshang, 🃏 健康 jiànkāng; 视力 shìlì y 哎呀 āiyā, para oír. Frases: 🃏 我要上床睡觉了, 🃏 你应该多喝水, 🃏 我有点累, 🃏 好累啊, 🃏 他怎么了, 🃏 放心，我没事.

**Trabajo y fiestas** (trabajo): 🃏 放假 fàngjià, 🃏 加班 jiābān, 🃏 收到 shōudào. Frases: 🃏 明天放假, 🃏 我今天要加班, 🃏 明天我又要上班了, 🃏 好的，收到了，我看一下.

**Entender** (entender): 🃏 英语 Yīngyǔ, con 🃏 你会说英语吗 y 🃏 我用英语说吧; 🃏 我没听懂, 🃏 我需要帮助, 🃏 你想让我说什么.

**Familia**: 堂姐 tángjiě y 表姐 biǎojiě, para oír, en la serie de primas.

**Ropa** (compras): 🃏 合适 héshì y 🃏 适合 shìhé, con 🃏 这件衣服很合适 y 🃏 这件衣服很适合你.

**Frecuencia**: 🃏 很少 hěn shǎo, con tus tres frases.

Caracteres nuevos en `hanzi.yaml`, con su porqué y, si hace falta, una imagen para recordar: 厅, 厨, 合, 呀, 哎, 喂, 堂, 士, 康, 收, 适, 频, 划, 排, 旅, 计, 运, 骑.

## Matices, series y contrastes nuevos

- **Matices** (6): 床上 / 上床; 适合 / 合适; 看了 / 看完了; 真的很忙 / 真忙 / 很忙; 还是想去 / 还想去; 没听懂 / 听不懂. Respuesta en una línea y el porqué debajo.
- **Series nuevas** (`series-panels`, 11): 约, 见 y 见面; 好的, 行, 可以 y 没问题; 想, 要, 想要 y 需要; 应该, 得 y 必须; 昨天, 今天 y 明天; 好, 更好 y 最好; 休息, 请假 y 放假; las estancias; 上 delante o detrás; 点, 小时 y 分钟; y las primas. Ampliadas: frecuencia (很少) y 一般 / 一边.
- **Contraste de sonido**: 教师 jiàoshī / 教室 jiàoshì, con sus dos tarjetas.
- **Sin contraste** (se dan por vistos): 喂 wèi / 位 wèi y 骑 qí / 七 qī; no se confunden en la práctica.

Volumen: 232 tarjetas nuevas (94 de decir, 75 de oír, 38 de leer, 10 de sonido del hanzi, 6 matices, 6 de tonos, 3 contrastes); 9 tarjetas antiguas cambian. Además, las 27 de decir de la norma `useful-say`, en la sesión de trabajo. Entradas nuevas: 38 (30 palabras y 8 expresiones) y 12 grupos. Frases nuevas: 88 (26 fórmulas y 62 ejemplos, 38 de ellos útiles; los demás, ejemplos sin tarjeta propia o para oír). Mazo: 4500 tarjetas en los datos. Audio: 137 clips nuevos.

## Los paneles, mejor y más al grano

Lo que pediste para todas las tarjetas, en concreto:

- **Pinyin y color en todos los paneles.** Antes, en 约, «Uso real»: «约 es quedar para verse: 下次再约 «ya quedamos otro día», 约朋友吃饭…». Ahora: «约 (yuē) es quedar para verse: 下次再约 (xiàcì zài yuē) «ya quedamos otro día», 约朋友吃饭 (yuē péngyou chīfàn)…», cada sílaba con su color de tono. Lo mismo en las pistas de las series («我会说中文 (wǒ huì shuō Zhōngwén)») y en las conexiones (跟: «艮 (gěn) … 足 (zú)»).
- **Series en el reverso.** 好的, 行, 可以 y 没问题 llevan en su reverso la serie entera, cada uno con lo que lo separa («好的: el más neutro», «行: oral y rápido», «可以: da permiso», «没问题: te ofreces con ganas»); igual 好 / 更好 / 最好 y las estancias.
- **Pistas que solo separan.** Las pistas de las series nuevas dicen solo lo que distingue a cada miembro (厨房: «厨 "guisar" + 房»), sin repetir el significado de la fila.
- **Lo que más fallas, con una pista nueva**: 我们一起去吧, 你要我帮你吗, 你太忙了, 中国有多大, 这个辣吗 (decir) y 美国 (leer, 8 fallos de 22), cada uno con un «Para entender» de una o dos líneas sobre lo que suele fallar. 跟 lleva una línea de uso (跟他说 / 对他说).
- **Sin huecos.** Cada palabra nueva trae su mnemotecnia y una nota de lengua; cada carácter nuevo, su porqué. Las notas escritas en frases se movieron a la tarjeta de la frase, porque el reverso no las pintaba.

## Lecciones

- **Ampliadas** (ninguna nueva): resultativos (看完, 收到, 没听懂), el 了 de acción hecha y el de cambio, 让, cuándo y dónde antes del verbo (frecuencia), 再 y 又, 很 y el grado (太有水平了 al final), A no A, 想 y 要, 可以 y 得 (应该 / 得 / 必须), verbos con su objeto (约 / 见面, 休息 / 请假 / 放假), 是…的, respuestas hechas (好的 / 行 / 可以 / 没问题, 好吧，走吧, 还有呢), 更 y 最, palabras de dos piezas (las estancias, 上床 / 床上, 适合 / 合适), el verbo sin tiempo (昨天 / 今天 / 明天), números sin verbo (点 / 小时 / 分钟), saludar y tratar (primas), mismo sonido (教师 / 教室), 还 y 过 (你去过哪些国家).

## Del desván

- **Despiertan y entran**: 旅游 y 好玩, con frase de clase.
- **Despiertan y siguen esperando**: 专家 y 手术 (llegó 看医生, pero son otro tema), 操场 (llegó 运动) y 酒店 (llegó 旅游, aún sin frase de hotel).
- **Entran a esperar**: 办公室, 饭馆, 卧室 (de las estancias del 2), 通常 y 偶尔 (de tu lista de frecuencia), 当 y 花费 (de las páginas del curso).
- **Salen del desván porque entran**: 女士 y 加班.

## No entró, y por qué

- **Las tablas largas del asistente** (更衣间, 试衣间, 淋浴间, 储物间, 单人间, 双人间, 书房, 病房, 药房, 机房, 客房, 婚房; 健壮, 健全): HSK 4 a 6 y sin frase tuya. De esa lista entra lo de todos los días (厨房, 客厅; 房间 y 洗手间 ya estaban).
- **Nombres de personas**: ni el tuyo de la clase (我叫…) ni el de la etiqueta de cierre. El repositorio es público.
- **Una palabra malsonante** de la clase del 4: fuera.
- **金融** (pág. 14): de tu trabajo, y HSK 5.
- **绝了** (pág. 11): argot; 太厉害了 y 太棒了 ya lo dicen.
- **问问他们可不可以去**: entra como 我得问问他们我能不能去; 可 suelto no tiene entrada y 能不能 es lo natural aquí.
- **Lo que solo recombinaba palabras que ya tienes** (los modelos largos de las páginas 13 y 14, buena parte de las 24 frases del 4): no suma tarjetas; sus estructuras ya están en las lecciones.

## Reorganización

- **Temas llenos**: 视频 pasa a «Tiempo libre», 收到 a «Cortesía» y 健康 a «Cómo estás»; «Describir» y «Cosas» siguen en 60 entradas.
- Dos matices van al tema de su palabra (还是想去 a «Conectores», 看了 / 看完了 a «Tiempo»).
- 你能帮我吗 no entra: era la misma pregunta que 你可以帮我吗, ya con tarjeta. 改天再聊吧 y 请给我一杯水 cambian su anverso para no coincidir con 我们下次再聊 y 我要一杯水.

## Fricciones del proceso

- **El inbox mezcla tus notas con mucho material del asistente**: el archivo del 4 tiene unas 3.500 líneas, casi todo tablas pegadas como texto con tabuladores. Se escapan cosas: las páginas 13 a 15 del curso (pegadas el 3, dentro de otra consulta) casi se quedan fuera; entraron al final, tras comprobar contra el archivo qué páginas habían llegado ya.
- **Un código de tarjeta que no existe** (Y07CX): se resolvió por el contenido.
- **`lookup` no busca frases por su hanzi**, solo por ID o por palabra: para saber si 我看不到你 ya estaba hizo falta un índice aparte.
- **No hay un escritor de YAML con el estilo de la casa**: los guiones del lote metieron comentarios con una sangría distinta de la del archivo (rompían el YAML) y una frase con un ID que ya existía (门开着). El cargador y `check` lo cazaron.
- **Las notas de una frase no salen en ninguna tarjeta**: `comments` en `sentences/` existe en el esquema, pero el reverso no lo pinta.
- **Una prueba ligada a los datos** (`test_surplus_lists_example_cards…`) falló al pasar frases de oír a decir: su tarjeta de oír pasaba a sobrante. Se resolvió con `listen: true` y su motivo en 26 frases.
- **El cierre archiva cualquier archivo del inbox**, también dos borradores de review de los lotes 019 y 020 sin seguimiento; se apartaron durante el cierre y se devolvieron.
- **Lentitud**: `check` tarda de 1 a 3 minutos, y las pruebas de dos clases, de 5 a 10.

## Seguimiento

**Nivel.** HSK 1: 415 de 506 (82,0 %; antes, 414). HSK 2, tu nivel de trabajo: 186 de 750 (24,8 %; antes, 173).

**Las clases.** Dos partes esta semana. La del 4: presentar a alguien (这是我的好朋友, 留学生, 女士), el trabajo (在北京工作, 不太忙, 在家里工作), el médico y el teléfono (看医生, 喂, 视频). Las páginas del curso: charlar de aficiones, comida, fines de semana y viajes con conectores (因为, 所以, 但是, 有时候…有时候, 先…然后, 如果…就) y tres frases comodín. Encaja con tu nivel: casi todo es HSK 1 y 2, y empuja a hablar con frases enteras. Convendría pedirle que dicte los modelos largos (我觉得跑步很有意思…): ya tienes todas sus palabras.

**Tu método.** 29 días de 30, unos 18 minutos al día y unas 6 nuevas (antes, 4). 10 % de «Otra vez» y 90 % de retención. Decir sigue siendo lo que más falla (16 %), sobre todo las frases con 吧 y 帮; leer, un 13 %, con 美国 en cabeza. Lo que funciona: preguntar el porqué de una forma (约你见面, 床上 / 上床, 又 / 再) en vez de memorizar la traducción; cada una de esas preguntas es ahora un matiz o una serie.

**Tu pregunta de las 01:26** (si se capturan bien las fórmulas raras). Una fórmula entra con tarjeta si la dirías tal cual (好吧，走吧, 还有呢, 我看看，让我想想, 你做饭太有水平了), y lo que tiene de raro va en su reverso. Las combinaciones que reutilizan palabras de forma inesperada (上床 / 床上, 好玩, 打包, 约你见面, 收到) se explican en un matiz, una serie o un «Para entender». Lo que solo recombina palabras que ya tienes no suma tarjetas. Este lote revisó con ese criterio todo lo que llegó; lo que no entró está arriba, con su motivo.

**Avisos.** A 40 nuevas al día, la cola de tu nivel son unos 80 días. El lote no sube a Anki hasta que confirmes que el móvil está sincronizado.

## Cambios posteriores

### Revisión 2026-12-05: explicaciones que faltaban

Lo pediste el 5: «HABIA MUCHA EXPLICACION Y CONTRASTE QUE DEBERIA HABER SIDO PANEL… LOS PANELES TAMBIEN SON PARA EXPLICAR CONTRASTES». Se repasaron los tres archivos del lote, línea a línea, y salieron 71 puntos: 65 explicaciones o contrastes (cuatro estaban repetidos y se juntaron: 从来不 cónglái bù, 一直 yìzhí / 总是 zǒngshì, el potencial 听得懂 tīngdedǒng y 我好了 wǒ hǎo le) y 6 de vocabulario. Norma nueva para que no vuelva a pasar: `explanations-to-panels` (`docs/norms.md`, paso 3 de `docs/design.md`, decisión del 2026-12-05).

**Cifras.** explicaciones: 65, en panel 60, al desván 2, fuera 3 con motivo. Notas nuevas: 47 en palabras y series, 19 en tarjetas. Entradas nuevas: 4 y 1 serie. Frases nuevas: 12. Tarjetas nuevas: 40 (31 estándar y 9 matices). Audio nuevo: 29 clips. Lecciones: 1 nueva y 11 ampliadas. Desván: 12 nuevas, 3 motivos corregidos y 1 rescatada.

**Notas en el reverso.** Casi todas son tuyas (lo que pegaste, resumido, con el texto original guardado):
- Tiempo: 以前 yǐqián y 曾经 céngjīng; 刚 gāng y 刚才 gāngcái; 最近 zuìjìn; 现在 xiànzài, 目前 mùqián y 暂时 zànshí; 以后 yǐhòu, 将来 jiānglái y 后来 hòulái («te llamo luego» es 我一会给你打电话); 最后 zuìhòu y 终于 zhōngyú; 每次…都 měi cì… dōu; 仍然 réngrán en 还 hái; la duración detrás del verbo en 多久 duōjiǔ; 几点 jǐ diǎn y 哪一点 nǎ yì diǎn.
- Frecuencia: 很少 hěn shǎo y 从来不 / 从来没…过; 有时候…有时候 y 偶尔 ǒu'ěr; 总是 frente a 一直.
- Uso y contrastes: 除了…都不 chúle… dōu bù; 只 zhǐ, dónde va (de clase) y 只能 zhǐ néng; 太有水平了 / 太厉害了 (de clase); 改天 gǎitiān, 有空 y 回头 como «cuándo»; 约 yuē con 下午 y con 我们 / 我; 间 jiān, 面 miàn y 里 lǐ; 上班 shàngbān, que se abre, y 班上; 地方 dìfang y 里; 行 xíng, «¿te va?» (tu mnemotecnia); cómo corregirte al hablar en 意思 yìsi; 为什么不 para proponer; 觉得 / 感到; 一个人 / 孤单; 一口水 yì kǒu shuǐ; 帮我买 / 给我买; 舒服 / 不好意思; 哦 ó al final; 我想 + frase, «creo que»; 听得懂; 找了 / 找到了; 哎呀 āiyā en tres registros; 饭店 / 饭馆 / 餐厅.
- Series: 好吗, 行吗, 可以吗 sin 的 (好的吗 pregunta por una cualidad); el registro de 必须 bìxū; 我们下午见吧 ya es quedar; 间 jiān frente a 健 / 见 jiàn; 从来不 en la serie de frecuencia.
- Tarjetas: 这样怎么样 / 这样对吗; 我们下午见吧; y la construcción pivote (兼语句 jiānyǔjù) en las diez tarjetas con 请, 让 o 约 + persona + verbo.

**Traducciones corregidas.** 放心，我没事 fàngxīn, wǒ méi shì: «Tranquilo, no me pasa nada» (没事 niega que haya un problema). 我好了 wǒ hǎo le: «Ya estoy bien» (de clase: «me he recuperado»). 我去健身 wǒ qù jiànshēn: «Me voy al gimnasio», con la pista del hábito (每天, 经常). 再 zài / 又 yòu: el matiz y la lección dejan de hablar de pasado y futuro; 又, «otra vez ocurre»; 再, «volver a hacerlo».

**Palabras, serie y frases.** 刚才 gāngcái, 一直 yìzhí (del desván), 一会 yíhuì (el 一会儿 del HSK 1, sin erhua) y 休假 xiūjià, para oír, en la serie 休息 / 请假 / 休假 / 放假. Serie nueva de certeza: 可能 kěnéng, 会 huì y 一定 yídìng. Frases para decir: 你刚才说什么？, 我一直在学中文。, 我一会给你打电话。, 我没看到你。, 除了咖啡，我什么都不喝。; de clase (págs. 10 a 12), 下次一起啊！, 有空一起吃饭？, 你也喜欢喝茶啊？, 你觉得中国怎么样？, 你来北京多久了？ y 你以后想住在中国吗？; para oír, 他在休假。.

**Matices nuevos (9).** 很少 / 一般 / 平时 con tu frase de la cerveza («PERFECTA PARA CONTRASTAR»); 一直 / 总是; 几点 frente a 什么点; 刚 / 刚才; 次 cì en 再…一次, 下次 y 上次; 看不到 / 没看到; 找了 / 找到了; 好的 / 好了; 一下 / 一会.

**Lecciones.** Nueva: «Poder o no conseguirlo: 听得懂, 看不到» (el complemento potencial, que pediste como lección; sale de los huecos). 让 ràng pasa a «让, 请 y 约: la persona en medio hace lo que sigue», con la construcción pivote. Ampliadas: 找了 / 找到了 en la del resultado, 我去健身 en «El verbo no cambia», 一下 / 一会, 有时候…有时候, encontrar algo en común y cerrar la charla en las respuestas hechas, las seis raíces de sitio (房, 间, 室, 厅, 店, 家), la duración y el tema delante (这本书，我很喜欢), palabra de pregunta + 都不, y 上班 abierto.

**Caracteres.** 游 yóu: se fundió con 遊 al simplificar, por eso 游戏 lleva agua. 气 qì: su familia (天气, 空气, 生气, 客气). 直 zhí: su porqué, que faltaba.

**Al desván, con su idea en la nota.** 曾经, 目前, 将来, 仍然, 后来, 当然, 游戏, 把, 感到, 方法, 其实 y 回头. 通常 y 偶尔 tenían un motivo contradictorio («ya lo cubren»); ahora dicen qué matiz guardan. 把 bǎ espera su lección (sigue en los huecos).

**Fuera, y por qué.**
- La razón de que 一般 y 一半 suenen distinto es teoría de pronunciación: va al cuaderno, en la regla de 一 (`no-pronunciation-theory`).
- Una sección de lecciones de «palabras que lían» por HSK: no se hizo. La tarjeta ya trae su «No confundir» y sus series, y una lista aparte repetiría las lecciones.
- La familia de 戏, 孩子 / 女孩子, 探望, 躺上三年 y los caracteres sueltos (痒, 躺, 咳嗽): poco valor ahora.
- Sin tarjeta, con la idea en una nota: 暂时, 从不 y 孤单 (HSK 5 o más); 只能 y 每次 (combinan palabras que ya tienes).
- Sin tarjeta ni nota: 打招呼 (HSK 7, de una nota a mano sin frase); 看懂, que funciona como 听懂; 是吗？为什么？ y 改天聊 (ya están 是吗, 为什么 y 改天再聊吧).
