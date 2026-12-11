# sources/wordfreq

Frecuencia de uso de las palabras del mazo y de la lista del HSK 3.0, para ordenar las nuevas (interruptor `everyday-first`, `docs/design.md`, «Anki»). Es una señal, no una fuente: nada entra al mazo por estar aquí.

- `zh-zipf.tsv`: una fila por palabra, `hanzi` y `zipf` (log10 de apariciones por mil millones de palabras: el 的 ronda 7,8, una palabra de todos los días pasa de 4,5 y una rara queda por debajo de 3,5). La primera línea dice la versión y la fecha.
- Origen: [wordfreq](https://github.com/rspeer/wordfreq) 3.1.1, `zipf_frequency(palabra, "zh")`, que mezcla subtítulos, webs, redes y Wikipedia: lo más cercano a la frecuencia hablada que da una lista abierta. Generado con `tools/word_frequency.py` (que trae la regla de las expresiones de tres hanzi o más) sobre `3-data/`, el desván y `sources/hsk/hsk3.tsv`.
- Licencia: los datos de wordfreq son [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (Robyn Speer y colaboradores; incluye datos de SUBTLEX, OpenSubtitles, Wikipedia y otros, citados en su README). Este archivo derivado se distribuye con la misma licencia, aparte del contenido del mazo (CC BY 4.0), y se cita así.
- Una palabra que no está aquí (entró después de generarlo) toma una frecuencia estimada por su nivel del HSK (`FREQ_BY_LEVEL` en `anki.py`). Para ponerlo al día, el agente lo vuelve a generar y anota aquí la versión si cambia.
