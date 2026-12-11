r"""Genera sources/wordfreq/zh-zipf.tsv: la frecuencia de uso de cada palabra del mazo y de la lista del HSK 3.0, en
la escala Zipf de wordfreq (log10 de apariciones por mil millones de palabras: 7 es «的», 3 es rara). Es una señal
del orden de las nuevas (`everyday-first`, `docs/design.md`, «Anki»), congelada: `anki.py` no importa wordfreq.

    <python con wordfreq y jieba> tools\word_frequency.py [otra-carpeta-3-data ...]

wordfreq no está en .venv (no hace falta para compilar ni para comprobar): se usa un Python aparte que lo tenga
(`pip install wordfreq jieba`). Las carpetas extra (opcional) añaden las palabras de otro 3-data, por ejemplo el de un
lote en marcha. Una expresión de tres hanzi o más que wordfreq parte en varias palabras (好久不见 → 好久 不见) toma la
frecuencia de su parte más rara si sale más alta que la del conjunto: la del conjunto castiga cada palabra añadida y
hunde las fórmulas. Una palabra de dos hanzi partida en dos (堂姐 → 堂 姐) es un compuesto raro: se queda con la suya.
"""
import datetime
import sys
from importlib.metadata import version
from pathlib import Path

import yaml
from wordfreq import tokenize, zipf_frequency

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sources" / "wordfreq" / "zh-zipf.tsv"
HAN = lambda s: any("㐀" <= c <= "鿿" for c in s)


def words_in(data):
    """Los hanzi de las entradas, las piezas de las frases y el desván de una carpeta 3-data."""
    out = set()
    for folder in ("lexicon", "sentences"):
        for path in sorted((data / folder).glob("*.yaml")):
            doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            for e in doc.get("entries") or []:
                if e.get("hanzi"):
                    out.add(e["hanzi"])
            for s in doc.get("sentences") or []:
                out.update(g["text"] for g in s.get("segments") or [] if g.get("text"))
    attic = data / "attic.yaml"
    if attic.exists():
        doc = yaml.safe_load(attic.read_text(encoding="utf-8")) or {}
        out.update(i["hanzi"] for i in doc.get("items") or [] if i.get("hanzi"))
    return out


def zipf(word):
    whole = zipf_frequency(word, "zh")
    parts = [t for t in tokenize(word, "zh") if HAN(t)]
    if len(word) >= 3 and len(parts) > 1:
        whole = max(whole, min(zipf_frequency(t, "zh") for t in parts))
    return whole


def main(extra):
    words = words_in(ROOT / "3-data")
    for folder in extra:
        words |= words_in(Path(folder))
    hsk = (ROOT / "sources" / "hsk" / "hsk3.tsv").read_text(encoding="utf-8").splitlines()[1:]
    words |= {line.split("\t")[2] for line in hsk if line.strip()}
    words = sorted(w for w in words if HAN(w))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# wordfreq {version('wordfreq')}, zipf_frequency(palabra, 'zh'), {datetime.date.today()}",
             "hanzi\tzipf"]
    lines += [f"{w}\t{zipf(w):.2f}" for w in words]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT).as_posix()}: {len(words)} palabras")


if __name__ == "__main__":
    main(sys.argv[1:])
