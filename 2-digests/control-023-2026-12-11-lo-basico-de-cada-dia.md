# Ficha de control del lote 023-2026-12-11-lo-basico-de-cada-dia

Hoja de cierre. No se contesta. El detalle, en el [log del lote](/2-digests/summary-023-2026-12-11-lo-basico-de-cada-dia.md).

## Lo que de verdad importa

- **Lote grande**: 420 tarjetas nuevas, unos 11 días de nuevas a 40 al día. Es lo que pediste («meter las cosas basiquillas» ya); el resto por temas va en el lote siguiente.
- **Dónde salen**: tarde. Solo 10 de las 420 salen en las 400 primeras nuevas (los diez primeros días): 请进, 喝点什么, 兄弟姐妹, 你是哪里人, 你喜欢这里吗, 你去过西班牙吗, 你什么时候到. La mitad sale después de la nueva 3926, dentro de unos 98 días a 40 al día. Lo de clase (1413 nuevas, unos 35 días) va primero y lo demás entra por el orden de siempre; el orden no se ha tocado en el lote (va abajo, «Para una sesión de trabajo»).
- **Optimizar FSRS sigue tocando** (la última fue el 21 de octubre). Solo se hace a mano en Anki desktop: Opciones del mazo › preajuste «🐉 Chino práctico» › Optimizar.

## Entrada

- Tu pedido en el chat del 11 de diciembre, guardado como `nota-2026-12-11-lo-basico-de-cada-dia.md`: lo básico de un idioma, como en los cursos y exámenes, y después los verbos «como los irregulares en inglés».
- La fuente del lote es ese pedido más el análisis de huecos de la sesión principal: lo que cubren los cursos A1 y A2 (MCER, temas del A2 Key, HSK 1 a 3, lenguaje de supervivencia; 772 elementos, 246 sin estar), las 2000 palabras más frecuentes del chino (wordfreq, con subtítulos; solo las del habla) y una lista de 165 verbos básicos con sus finales (103 ya estaban).
- Este lote: las funciones de conversación (sección 3 del análisis) y los verbos con sus finales (sección 4). El resto por temas (sección 1) y las palabras frecuentes del habla (sección 2), en el lote siguiente.
- Ignorado: nada. No hubo apuntes del grupo de chino.

## Cifras

- Entradas nuevas: 90 (88 palabras y 2 expresiones, 兄弟姐妹 y 没想到; todas para decir) y 3 grupos (las estaciones y las dos series de finales). Del desván: 7.
- Frases nuevas: 120 (106 fórmulas y 14 ejemplos; 118 para decir y 2 para oír; 14 útiles).
- Tarjetas nuevas: 420 (208 de decir, 92 de oír, 90 de leer, 13 de tonos, 11 de sonido del hanzi, 6 matices). Cambiadas: 0. Retiradas: 0.
- Hanzi nuevos en `hanzi.yaml`: 50.
- Audio nuevo: 222 clips.
- Mazo: 5147 tarjetas en los datos (4727 antes del lote).
- Cobertura: HSK 1, 435 de 506 (86,0 %; antes, 429). HSK 2, 232 de 750 (30,9 %; antes, 193).
- Cola de nuevas de su nivel (HSK 2): 3765, unos 94 días a 40 al día; lo de clase, 1413, unos 35 días; en total, 4529 nuevas.
- Carga y equilibrio (14 días): 14 días de estudio, 28 minutos por día, 14 nuevas y 4,9 palabras nuevas por día. Mezcla de las próximas 400 nuevas: oír 25 %, decir 35 %, leer 22 %, otros 18 %.
- Lo que más falla (30 días): 美国 Měiguó al leer (8 de 25), 还要别的吗 y 这个辣吗 al decir (6 de 15 cada una). Decir falla un 14 %, leer un 12 %.
- Mantenimiento: no toca (lote 024, el siguiente). FSRS: toca (arriba).

## Correcciones aplicadas

- Ninguna: no llegaron códigos de tarjeta.

## Decisiones tomadas

- Tema nuevo «Verbos de cada día» (`verbos`), detrás de «Cosas y actividades», para los verbos y sus finales; los temas vecinos estaban en el tope de 60.
- Las dos series pedidas, como grupos `set` largos con `accept_long` (finales de resultado, 14; de dirección, 15): sirven al cuaderno y a las lecciones; en las tarjetas mandan los seis matices.
- Faltan dos lecciones, para la versión nueva de lecciones (rama `lessons-v2`, que este lote no toca): un mapa «¿Qué le pasa al verbo cuando lleva algo detrás?» (resultado frente a dirección) y la pareja «看 / 看见 / 看懂: ¿mirar, ver o entender?».
- 住在 y 放在: sin entrada; son el patrón de `l.place-after-verb`. Entra 我住在马德里.
- 一会儿, 这儿, 那儿, 哪儿: formas con 儿; el mazo usa 一会 (ya estaba), 这里, 那里, 哪里. 一会儿见 entra como 一会见.
- Los días de la semana: sin entradas; se forman con 星期 y el número.
- Niveles fuera de la lista: 听懂, 看懂, 买到, 做完, 吃完, 写完, 拿出来, 站起来, 火车站 y 兄弟姐妹, 1; 马德里, 1 (como 北京).
- Para decir aunque la lista los ponga en HSK 7: 怪不得, 推荐 y 迷路 (`use_reason`).
- Átonos aceptados (`accept_pinyin_mismatch`): 客气 kèqi, 怪不得 guàibude, 差不多 chàbuduō, 拿出来 ná chulai, 站起来 zhàn qilai, 关上 guānshang, y los 来 / 去 / 下 de 上来, 下来, 过来, 过去, 带来, 坐下. 转 zhuàn «dar una vuelta» y 待 dāi «quedarse», con el tono de ese sentido.
- Homófonos sin tonos (diecisiete; 接 / 借 / 街, 带 / 待, 起 / 七 / 骑…): vistos (`alike_seen`); contraste solo si los confundes.
- Significados afinados para no repetir la pregunta: 付 «pagar (el verbo suelto)» frente a 付钱, 起 «levantarse (de la cama)» frente a 起来, 游 «nadar (con un final detrás)» frente a 游泳.
- Desván: entran 发, 怕, 弄, 过来, 推荐 y 出差; 当 sale con el sentido «hacer de».
- Desván, siguen durmiendo (despiertan por un carácter compartido, con su razón escrita): 投票 y 挑选 (basta 选), 欠 (bastan 借 y 还), 足, 留言 y 丈夫 (aún no han salido en clase con su sentido), 怪 (entra entero en 怪不得), 人生 (basta 生活), 看得出来 (complemento potencial), 重复 (ya está 请再说一遍) y 游戏 (otro sentido de 游).
- Avisos de `check` aceptados: (0 errores, 17 avisos): 6 de serie fonética del lote (abajo); 9 lecciones sin tarjeta especial y 2 huecos de 开车 de nivel superior al de 会 y 能, ya presentes antes de este lote.

## Para una sesión de trabajo

- **El orden de las nuevas** (pendiente del lote 022): este lote lo confirma con datos. De las 420 tarjetas de lo básico, 10 salen en los diez primeros días, 17 en las 1000 primeras nuevas y la mitad después de la 3926: las frases de llegar a una ciudad (我昨天刚到北京, 我去机场接你, 请在这里停一下) quedan a unos 98 días. La propuesta del lote 022 sigue en pie: que lo marcado como de cada día (las fórmulas para decir de HSK 1 y 2) se intercale con lo de clase en vez de esperar detrás, sin tocar el progreso.
- **Lote siguiente**: el resto por temas (rutina, casa, ropa y colores, cuerpo y salud, transporte, tiempo libre, sentimientos, gente, teléfono, conectores) y las palabras frecuentes del habla. Le toca además el mantenimiento y la retrospectiva.
- Los avisos de serie fonética del lote (担 / 但, 寄 / 骑 / 椅, 躺 / 堂 / 常, 迷 / 米, 搬 / 盘, 参 / 惨): pistas de sonido posibles para los paneles.
- `close-batch` sigue exigiendo el review del lote, que hoy es solo un enlace.
