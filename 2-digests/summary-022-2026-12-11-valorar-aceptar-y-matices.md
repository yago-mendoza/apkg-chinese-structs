<!-- LOG del lote: qué entró, qué no y por qué, correcciones y reorganizaciones. Histórico: no se reescribe; los cambios posteriores se añaden al final. Para opinar: el review del inbox. -->

# Log del lote 022-2026-12-11-valorar-aceptar-y-matices

Seis días de grupo de chino (del 5 al 10 de diciembre, 73 apuntes tuyos), exportados a mano desde el chat porque el puente de WhatsApp sigue parado, y tu nota del 9 sobre las tarjetas de traducción. Casi todo son consultas tuyas a un asistente: los matices de 行 xíng, 还 hái, 的 de y 吧 ba, la certeza (不一定 bù yídìng, 可能 kěnéng), 都 dōu con palabras de pregunta, 呢 ne, y varias mnemotecnias tuyas. Esta vez no hay parte de clase. Pediste además, en el encargo del lote, que la familia de 行 quede cubierta de verdad, que se empiece por lo parecido y luego se matice, y que se mire por qué 堂姐 tángjiě sale antes que 早饭 zǎofàn o 睡觉 shuìjiào.

## Cambios en el sistema

Ninguno en `anki.py`: este lote solo escribe datos y documentos. Entrada en `docs/decisions.md` (2026-12-11, «Primero lo parecido, luego el matiz; las fórmulas que dirías, para decir»).

- **Primero lo parecido, luego el matiz** (`alike-then-nuance`, nueva). Lo que se parece se presenta junto y se explica primero por lo que comparte, como modelo mental, y después por lo que separa a cada uno. Vale para los grupos, los matices, los «Para entender» y las lecciones. Es criterio del agente; ningún código lo comprueba. Vive en `docs/goal.md` («Cómo se practican las frases»), `docs/norms.md` y `settings/pipeline.json`, así que sale en la página de ajustes de GGUF.OS.
- **Las fórmulas que dirías, para decir** (amplía `useful-say`). Tu nota del 9: «necesitan card de traducción todas». Toda fórmula o expresión corta que dirías pasa a decir y gana su tarjeta de español a chino; para oír queda solo lo que dice otro (请慢用 qǐng màn yòng, 慢走 màn zǒu, 你们想好了吗？ nǐmen xiǎng hǎo le ma).

## La familia de 行, de punta a punta

Lo pediste el 6, el 7 y el 9 («APROBACIÓN VS ELOGIAR EL COCHE ES LO PERFECTO PARA RECORDAR»). Cada matiz está comprobado con diccionarios y gramáticas abiertas (Chinese Grammar Wiki, Wiktionary, CC-CEDICT); lo que solo decía el asistente y no se pudo confirmar no entra como regla. La escala de valoraciones, por ejemplo, se da como orientativa: ninguna fuente fija un orden exacto.

**Lo que comparten.** Dos grupos nuevos empiezan por la idea común. 行 y sus respuestas: 行 «vale, sirve», 不行 bù xíng «no puede ser», 行吧 xíng ba «bueno, vale», sin ganas, y 行了 xíng le «ya está; basta». Valorar algo, de menos a más: 还好 hái hǎo, 还不错 hái búcuò, 挺好的 tǐng hǎo de y 太好了 tài hǎo le.

**Entradas nuevas.** 不行 bù xíng, 行吧 xíng ba y 行了 xíng le (esta, para oír); 挺 tǐng «bastante», que suele cerrar con 的; 不太 bú tài «no muy», sin 了; 还好 hái hǎo «no está mal» y, aparte, 还好 «menos mal» (se practica en su frase); 还不错 hái búcuò «está bastante bien».

**Frases nuevas, casi todas para decir.** 今天不行，明天吧 jīntiān bù xíng, míngtiān ba «hoy no puedo; mañana, ¿vale?»; 我不行了 wǒ bù xíng le «ya no puedo más»; 这样行吗？ zhèyàng xíng ma; 我不知道这样行不行 wǒ bù zhīdao zhèyàng xíng bu xíng «no sé si así vale»; 也行，都行吧 yě xíng, dōu xíng ba (la de las camisetas); 行吧，明天见 xíng ba, míngtiān jiàn; 你可以的！ nǐ kěyǐ de y 你一定可以的！ nǐ yídìng kěyǐ de; 你真行！ nǐ zhēn xíng; 都可以 dōu kěyǐ; 挺好的 tǐng hǎo de; 不太行 bú tài xíng; 还好吧 hái hǎo ba; 还好没事 hái hǎo méi shì «menos mal que no ha pasado nada»; 还早呢！ hái zǎo ne; 谢谢，还得学呢 xièxie, hái děi xué ne. Para oír: 行了，别说了 xíng le, bié shuō le «vale ya, no sigas» y 你的中文说得挺好的！ nǐ de Zhōngwén shuō de tǐng hǎo de.

**Matices nuevos**, cada uno abre con lo común: 行 / 不错 búcuò / 还行 hái xíng con el coche; 还好 / 还行 / 还不错; 我可以进去吗 wǒ kěyǐ jìnqu ma frente al calco 我行进去吗 (solo 可以 kěyǐ va delante de un verbo); 好吧 hǎo ba / 行吧; 你可以 / 你可以的 / 你一定可以 (的 reafirma, 一定 dice certeza); 不太一样 bú tài yíyàng / 太不一样了 tài bù yíyàng le; 都对了 dōu duì le / 都不错 dōu búcuò.

**Situaciones.** La de las camisetas: en una tienda te enseñan la cuarta, y contestas 也行，都行吧. Y además: hoy no puedes y propones mañana; animar a una amiga antes de una entrevista; el amigo que te arregla el ordenador; te elogian el chino; el hotel (挺好的); el ordenador que va regular (不太行); la película que no te convenció (还好吧); el móvil que se cae y no se rompe (还好没事); «¿té o café?» (都可以).

**Huecos con opciones**: ¿挺, 太 o 不太?; ¿不太, 太 o 很 hěn?; ¿行吧, 行了 o 不行?

**Notas en lo que ya tenías.** 行 (aprobar frente a elogiar; de una persona, «capaz», 你真行, que también se dice con ironía), 不错 (不错了 búcuò le «ya está bastante bien»), 吧 (también cede: 好吧, 行吧, 都行吧, 还好吧), 还 (con una valoración, «dentro de lo que cabe»; con 比 bǐ, «aún más»), 可以 (delante del verbo; 可以啊 kěyǐ a también elogia), el 的 del final (你可以的, 他会来的 tā huì lái de, 没事的 méi shì de).

**Lecciones.** Nuevas: «行: sirve, vale y ya no puedo más» (en «Una palabra, muchos usos») y «Valorar algo: de 不行 a 太好了» (en las escalas). Ampliadas con un párrafo: «还 y 还是» (还 rebaja, 还好 «menos mal», 还早呢) y «Decir que sí con ganas y que no con tacto» (好吧, 行吧, 都行吧 y 你可以的).

## Tus notas, en sus tarjetas

- **不一定 bù yídìng, 可能不 kěnéng bù y 不可能 bù kěnéng** (el 5): matiz nuevo, un párrafo en la lección de la certeza y la frase 他不一定来，所以你不用等他 tā bù yídìng lái, suǒyǐ nǐ búyòng děng tā. Con 他会来的 «vendrá, ya verás», que pediste el 9 como lección.
- **对吧 duì ba frente a 真的 zhēn de** (el 7: «hay card que contraste… deberia»): matiz nuevo y su «Para entender» en 对吧.
- **Palabra de pregunta + 都 dōu** (el 5: «IMPORTANTÍSIMA PARA LECCIÓN»): un párrafo en la lección de 什么都 shénme dōu con 谁都可以来 shéi dōu kěyǐ lái, 我哪里都不想去 wǒ nǎlǐ dōu bù xiǎng qù y el 不是 bú shì que cambia el alcance (你不是什么都想吃).
- **得 děi se niega con 不用 búyòng** (el 7): matiz nuevo con el calco 我不得工作 y su nota en 得.
- **你觉得什么 / 你觉得呢 / 你觉得怎么样** nǐ juéde shénme / ne / zěnmeyàng (el 9): matiz nuevo, con la que suena rara sin audio.
- **一般 yìbān y 一边 yìbiān** (el 9): su «Para entender» en 一般 y la frase 我一般一边吃饭，一边看电视 wǒ yìbān yìbiān chīfàn, yìbiān kàn diànshì.
- **收到 shōudào** (el 7): su uso real, con 明白了 míngbai le para una explicación.
- **笑死我了 xiào sǐ wǒ le** (el 9): el molde, con 累死我了 lèi sǐ wǒ le y 饿死我了 è sǐ wǒ le, en su uso real.
- **Las comidas con 饭 fàn** (el 10): 早饭 zǎofàn, 午饭 wǔfàn y 晚饭 wǎnfàn, con 早餐 zǎocān [HSK 2] en la nota.
- **Hanzi que confundes**: 笑 xiào / 等 děng / 笔 bǐ, los tres con el bambú ⺮ arriba (grupo de la vista, el 5 y el 8); 踢 tī / 汤 tāng (el 7), la misma mitad derecha.
- **Tus mnemotecnias**, con tus palabras: 慢 màn (el señor de las piernas cruzadas y el palo), 给 gěi (el chinito que trae cosas), 和 hé (el árbol que pasa por un agujero), 喝 hē (la boca y la cisterna), 玩笑 wánxiào «jugarrisa» y 频 pín en 视频 shìpín (los cables que repiten). La de 马上 mǎshàng (el caballo) ya estaba.
- **Tus frases**: 这个菜有猪肉的吗？ zhège cài yǒu zhūròu de ma (⚠️ 猪肉版的 → 猪肉的: 版 bǎn es la versión de un libro o de una app), 你是说你家还是我家？ nǐ shì shuō nǐ jiā háishi wǒ jiā, 你的名字很好听 nǐ de míngzi hěn hǎotīng, 有的人喜欢游泳，有的人不喜欢 yǒude rén xǐhuan yóuyǒng, yǒude rén bù xǐhuan y 我最喜欢的是游泳 wǒ zuì xǐhuan de shì yóuyǒng.
- **Tu nota del 9** sobre las tarjetas de traducción: 40 frases y 6 expresiones pasan a decir (好冷！ hǎo lěng, 我开玩笑的！ wǒ kāi wánxiào de, 我要那个 wǒ yào nàge, 明天再说 míngtiān zài shuō, 快上车！ kuài shàngchē, 对啊 duì a, 不用谢 bú yòng xiè, 哎呀 āiyā, 马马虎虎 mǎmǎhūhū, 大家好 dàjiā hǎo, 下午好 xiàwǔ hǎo…), y 您好 nín hǎo, 你们好 nǐmen hǎo y 老师好 lǎoshī hǎo ganan su tarjeta de producir. 对吧 y 什么时候 shénme shíhou ya se dicen en un hueco de frase, que es como se practican las palabras gramaticales.

## Correcciones de tarjetas

- **#FNG41** (我听不见 wǒ tīng bu jiàn / 我不听 wǒ bù tīng): añade 我没听见 wǒ méi tīngjiàn «no lo he oído», cuando estabas distraído. Mismo ID; entrada nueva 听见 tīngjiàn y la frase 对不起，我没听见.
- **#EWH6P** (contraste 话 huà / 花 huā, con dos repasos): pediste borrarla. Como tiene progreso, no se borra (`retire-studied`): se suspende en Anki y sale de tu cola. Si la quieres fuera del todo, se borra a mano en Anki.

## HSK 1 de todos los días

Catorce palabras de HSK 1 que faltaban, elegidas por la vida diaria: 早饭 zǎofàn, 午饭 wǔfàn, 晚饭 wǎnfàn, 面包 miànbāo, 钱包 qiánbāo, 车站 chēzhàn, 打车 dǎchē, 门口 ménkǒu, 左边 zuǒbian, 右边 yòubian, 好听 hǎotīng, 是不是 shì bu shì, 看病 kànbìng y 听见 tīngjiàn. Cada una con su mnemotecnia y una frase para decir (我在门口等你 wǒ zài ménkǒu děng nǐ, 厕所在右边 cèsuǒ zài yòubian, 我的钱包呢？ wǒ de qiánbāo ne, 我们打车去吧 wǒmen dǎchē qù ba, 你是不是累了？ nǐ shì bu shì lèi le…).

## Del desván

- **散步 sànbù** despierta con 晚饭 y entra: 我们去散步吧！ wǒmen qù sànbù ba «¡vamos a dar un paseo!», con su nota de 走走 zǒuzou.
- **小区 xiǎoqū** despierta con 门口 y sigue esperando: HSK 7 y solo salió en un ejercicio de pinyin.
- **Entran a esperar**: 骗 piàn (你骗我, HSK 5), 居然 jūrán (居然会说中文, HSK 5) y 善良 shànliáng (con 友善 yǒushàn; HSK 4 y 7).

## No entró, y por qué

- **Las tablas largas del asistente**: la familia de 收 shōu (收钱, 收拾, 收入…), los complementos de 来 lái, 视力 / 视频 / 音频 y 频率, y la matriz de 行 / 好 / 可以 con 的, 啊, 吧, 还, 也 y 都. Lo de todos los días ya está en el mazo o entra con la familia de 行; lo demás es HSK 4 o más.
- **Tus frases numeradas del 10**: casi todas recombinan palabras que ya tienes, sin nada nuevo que practicar. Entran tres (都可以, 你的名字很好听, 你是说你家还是我家). ⚠️ 我会允许我自己喝可乐 suena forzado; lo natural es 跟朋友在一起的时候，我会喝一点可乐 gēn péngyou zài yìqǐ de shíhou, wǒ huì hē yìdiǎn kělè.
- **你太晚了 nǐ tài wǎn le** (el 10): ⚠️ para «llegas tarde» se dice 你来晚了 nǐ lái wǎn le; 太晚了 solo valora la hora. **你早啊 nǐ zǎo a**: 早 zǎo ya está como saludo. Ninguna de las dos suma tarjeta.
- **哪里哪里 nǎli nǎli** ante un elogio: suena anticuado; entra 谢谢，还得学呢.
- **假 jiǎ frente a 健 jiàn** (el 8: «el jiâ del jiao de gimnasio»): no se pudo saber con seguridad qué dos hanzi confundes. Si es 健 de 健身房 jiànshēnfáng con otro, dilo en el review con los dos hanzi.

## Reorganización

- **Temas llenos.** «Describir», «Cortesía» y «Cosas» pasaban de 60 entradas. Lo nuevo de valorar (还好, 还不错, 挺, 不太 y su grupo) va a «Cómo estás»; 行吧 y 行了, junto a 好吧 en «Unir frases»; 好听 y 散步, a «Tiempo libre»; 听见, a «Entender y preguntar».
- 看病 kànbìng y 车站 chēzhàn afinan su significado para no coincidir con 看医生 kàn yīshēng y 站 zhàn.

## Fricciones del proceso

- **El puente de WhatsApp sigue parado**: el chat llegó como exportación a mano, y hubo que cortar por la fecha del último apunte del lote 021 (4 de diciembre, 17:29).
- **Casi todo el material es del asistente**, con tablas pegadas como texto. Separar lo tuyo (preguntas, peticiones, mnemotecnias, frases) de lo que solo explica lleva tiempo.
- **Las peticiones de paneles** (familias de palabras compuestas con 院 yuàn, 视 shì o 电 diàn; un panel con lo natural y lo raro): los paneles no se tocan en este lote. Se apuntan para una sesión de trabajo.
- **Lentitud**: `check` tarda unos 4 minutos.

## Seguimiento

**Nivel.** HSK 1: 429 de 506 (84,8 %; antes, 415). HSK 2, tu nivel de trabajo: 193 de 750 (25,7 %; antes, 186).

**Por qué 堂姐 sale antes que 早饭.** Lo de clase va primero, sea cual sea su nivel o su uso: 堂姐 tángjiě (HSK 3, para oír, de la clase del 4) es más o menos la nueva número 72. 睡觉 shuìjiào, de tus notas del lote 003 y HSK 1, espera a que salgan las nuevas de clase (1391), con las que solo se mezcla lo ya visto: su primera tarjeta es más o menos la 436. Y 早饭 ni estaba: el HSK 1 que faltaba entraba por el orden de los hanzi, sin mirar la vida diaria. Este lote mete catorce de esas palabras; el orden de las nuevas no se ha tocado, y la propuesta está en la ficha de control.

**Tu método.** 29 días de 30, y en las dos últimas semanas unos 28 minutos al día (antes, 18) y 14 nuevas al día (antes, 6): el salto a 40 nuevas al día del 4 de diciembre se nota. 10 % de «Otra vez» y 90 % de retención. Decir sigue siendo lo que más falla (14 %), con 还要别的吗 y 这个辣吗 en cabeza; leer, un 12 %, con 美国. Lo que más rinde sigue siendo preguntar por el matiz entre formas parecidas (行 / 可以, 还好 / 还行, 对吧 / 真的): ahora cada una de esas preguntas empieza por lo que comparten.

**Avisos.** Optimizar FSRS toca ahora, a mano en Anki desktop. A 40 nuevas al día, la cola de tu nivel son unos 83 días, y lo de clase, unos 35.
