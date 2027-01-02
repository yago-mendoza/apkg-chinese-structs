"""Consulta, validación, cobertura, audio y compilación del mazo de chino.

Uso:
    python anki.py lookup <hanzi|pinyin|significado> [más…]   varias búsquedas, una sola carga
    python anki.py hanzi <caracteres>      piezas, sonido y significado de cada carácter, y sus conexiones en el mazo
    python anki.py plan [--doc <lote>]     tarjetas exigidas que faltan; --doc escribe 1-inbox/review-<lote>.md
    python anki.py gaps                    reparto del mazo y pendientes
    python anki.py stats [--days N]        lo que más se falla en Anki (solo lectura, solo este mazo)
    python anki.py retro [--batches N]     retrospectiva: fricciones de los últimos lotes y caja negra
    python anki.py audit                   repaso de calidad: frases casi iguales, tarjetas repetidas, niveles a mano
    python anki.py check
    python anki.py notebook                regenera 4-notebook/ desde 3-data/
    python anki.py attic [<lote>]          el desván: lo que espera y lo que despiertan las entradas del lote
    python anki.py scaffold [--write]      tarjetas estándar para lo que falta (sin --write, solo las lista)
    python anki.py export                  5-output/dictionary.json: diccionario público versionado
    python anki.py materials               materiales de clase aún sin procesar (solo con el registro local)
    python anki.py close-batch <lote> [--dry-run]  archiva review leído y apuntes; cuaderno; commit y etiqueta
    python anki.py ship --phone-synced [--no-sync] [--dry-run]  arreglo fuera de lote: check, cuaderno, export, push
    python anki.py audio [--dry-run]
    python anki.py build [--allow-missing-audio]
    python anki.py push --phone-synced [--allow-missing-audio] [--no-sync] [--prune] [--reset]
    python anki.py push --dry-run          qué haría la importación (solo lectura; no abre Anki)
    python anki.py progress [--transfer VIEJO NUEVO [--apply]]  progreso perdido sin registro; trasladarlo

No llama a ningún LLM. `audio` usa la red (Azure Speech) y nunca repite audios
ya guardados en 3-data/audio/. `push` compila, importa en Anki desktop (abriéndolo si
hace falta) mediante el complemento AnkiConnect, ajusta plantillas, límites y orden de
nuevas, y sincroniza con AnkiWeb.
"""

import argparse
import collections
import datetime
import hashlib
import html
import itertools
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

import yaml
from dragonmapper.transcriptions import pinyin_to_ipa

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "3-data"                    # fuente de verdad, mantenida por el agente
THEMES = DATA / "themes.yaml"             # temas en orden de aprendizaje
KINDS = {"lexicon": "entries", "sentences": "sentences", "exercises": "exercises"}  # carpeta → clave; un archivo por tema
MEDIA = DATA / "audio"                  # MP3 generados; no regenerar
AUDIO_MANIFEST = MEDIA / "index.yaml"
CONVERSATIONS = DATA / "conversations"    # conversaciones enteras, guion tal cual: datos para la web, no tarjetas
CONV_AUDIO_MANIFEST = MEDIA / "conversations.yaml"   # su audio, por voz y texto (una persona, una voz)
SITUATIONS = DATA / "situations"          # algo que me dicen y tres maneras de contestar: el modo Responder de la web
SIT_AUDIO_MANIFEST = MEDIA / "situations.yaml"   # su audio en chino, por voz y texto
ES_AUDIO_MANIFEST = MEDIA / "spanish.yaml"       # el audio en español (significados, frases, situaciones), por texto
INBOX = ROOT / "1-inbox"                  # apuntes en bruto de YAGO
HISTORY = INBOX / "history"                # lo que pasó por el inbox, archivado tal cual por lote
CLASS_AUDIO = ROOT / "private" / "class-audio"  # grabaciones de clase y su transcripción: solo local
MATERIALS = ROOT / "private" / "class-materials.json"   # solo local: dónde están los materiales de clase y qué se procesó
RECORDING_EXTS = {".mp3", ".mp4", ".m4a", ".wav", ".ogg", ".opus", ".aac", ".flac", ".webm", ".mkv", ".mov"}
DIGESTS = ROOT / "2-digests"              # histórico de cada lote
NOTEBOOK = ROOT / "4-notebook"            # cuaderno de consulta por temas, generado
OUTPUT = ROOT / "5-output"                # lo que sale: mazo y futuras exportaciones
APKG = OUTPUT / "chino-practico.apkg"
# The compiled deck is not versioned (it grows about 7 MB a batch and GitHub refuses files over 100 MB): close-batch
# publishes it as its batch's GitHub release, and the export points at the latest one.
REPO_SLUG = "yago-mendoza/apkg-chinese-structs"
DECK_URL = f"https://github.com/{REPO_SLUG}/releases/latest/download/{APKG.name}"
ANKI_CONNECT = "http://127.0.0.1:8765"

# Identidades estables: no cambiarlas nunca, o Anki verá un mazo/modelo nuevo.
GUID_NAMESPACE = "apkg-chinese-structs"
# Ruta completa del mazo en Anki: desde el 2026-11-09 YAGO lo guarda en su familia «🌐 Language», junto a sus mazos de
# español, inglés y francés, que no son de este proyecto (antes, en «🀄 Chinese::🐉 Chino práctico»). Subdecks por nivel
# y tema: "🌐 Language::🀄 Chino práctico::HSK 1::02 Saludos y despedidas".
DECK_NAME = "🌐 Language::🀄 Chino práctico"
DECK_ID_BASE = 1_758_800_000_000         # ID del subdeck = base + hash estable del id del tema
MODEL_TYPED_ID = 1_758_800_101
MODEL_SELF_ID = 1_758_800_102
AUDIO_PREFIX = "acs_"
MODEL_TYPED_NAME = "Chino práctico (tecleada)"
MODEL_SELF_NAME = "Chino práctico (autoevaluación)"
DECK_PRESET = "🐉 Chino práctico"          # preset propio: nunca tocar el de otros mazos
NEW_PER_DAY, REVIEWS_PER_DAY = 40, 300
TESTING_PHASE = False      # fase de pruebas cerrada (docs/owner.md): `push --reset` se niega salvo --force
LEARN_STEPS = [1.0, 10.0]  # minutos: una nueva vuelve en la misma sesión antes de pasar a días
RELEARN_STEPS = [10.0]     # minutos: una tarjeta fallada vuelve en la misma sesión, no al día siguiente
NEW_GATHER_LOWEST_POSITION, NEW_SORT_NONE = 1, 1   # enums de Anki (deck_config.proto): por posición, sin barajar
# Programación (docs/decisions.md, 2026-10-02, «La mejor configuración»): lo aprendido hoy se repasa mañana, tras
# dormir (graduar a 1 día; «Fácil», 4); un fallo vuelve mañana, no a los 3 días; primero los repasos y luego las
# nuevas, para que un día corto no deje caer lo que ya se aprende; y entre los repasos, primero lo que más se está
# olvidando. Con FSRS (lo activa YAGO en Anki), la retención deseada.
GRADUATING_DAYS, EASY_DAYS = 1, 4
LAPSE_MIN_DAYS = 1
REVIEWS_BEFORE_NEW = 1                  # enum REVIEW_MIX_AFTER_REVIEWS: las nuevas, después de los repasos
REVIEW_ORDER_AT_RISK_FIRST = 7          # enum REVIEW_CARD_ORDER_RETRIEVABILITY_ASCENDING
DESIRED_RETENTION = 0.90
THEME_MAX, THEME_MIN = 60, 3               # entradas por tema: por encima, ¿dividir?; por debajo, ¿juntar?
GROUP_ROWS_MAX = 4                         # filas de un recuadro de grupo fuera de su propia tarjeta
EXAMPLES_MAX = 3                           # frases de ejemplo al dar la vuelta a una tarjeta de palabra
PRUNE_MAX = 10                             # más huérfanas que esto: `push --prune` se niega sin --force

AZURE_VOICE = os.environ.get("AZURE_SPEECH_VOICE", "zh-CN-YunyangNeural")
# Más despacio que lo normal: más claro para aprender tonos. Las palabras sueltas, aún más.
AZURE_RATE = "-30%"
AZURE_RATE_WORD = "-40%"
AZURE_LEAD_MS = 200        # silencio inicial: algunos reproductores cortan el primer instante
AZURE_FORMAT = "audio-24khz-96kbitrate-mono-mp3"
AZURE_TIER = "S0"          # nivel de pago desde 2026-09-27: el audio generado puede distribuirse
# La voz española de la escucha de fondo (Traducir y Responder en la web). Sin <prosody> ni <break>, que Azure cobra
# como caracteres: el silencio inicial y el volumen se ponen en local con ffmpeg (ES_GAIN_DB iguala su sonoridad a la
# del chino, medida con loudnorm).
ES_VOICE = "es-ES-ElviraNeural"
ES_PREFIX = "aes_"
ES_GAIN_DB = -3.0          # Elvira sale unos 3,3 LU por encima del chino del mazo (medido el 2027-01-02)
TTS_EUR_PER_MILLION = 16.0  # precio de la voz neuronal, redondeado hacia arriba: solo para estimar antes de gastar
AUDIO_MAX_EUR = 0.5         # `audio` se para si lo que va a generar costaría más, salvo con --max-eur

TONE_MARKS = {
    "a": "āáǎà", "e": "ēéěè", "i": "īíǐì",
    "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ",
}
UNMARK = {m: (v, t + 1) for v, ms in TONE_MARKS.items() for t, m in enumerate(ms)}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------- datos

def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_themes():
    return load_yaml(THEMES).get("themes", [])


def load():
    """Entradas, frases y ejercicios de todos los temas, en el orden de themes.yaml. El tema de cada
    elemento es el archivo en que vive (3-data/<carpeta>/<tema>.yaml): se añade en memoria como `theme`."""
    out = {key: [] for key in KINDS.values()}
    for th in load_themes():
        for folder, key in KINDS.items():
            path = DATA / folder / f"{th['id']}.yaml"
            if path.exists():
                for item in load_yaml(path).get(key, []):
                    item["theme"] = th["id"]
                    out[key].append(item)
    CLASSIFIERS.clear()
    CLASSIFIERS.update(e["id"] for e in out["entries"] if pos_of(e) == "clasificador")
    LOADED.clear()
    LOADED.update(entries={id(e) for e in out["entries"]}, exercises=out["exercises"])
    return out["entries"], out["sentences"], out["exercises"]


LOADED = {}   # lo último que cargó `load`: las tarjetas del mazo, para los paneles que citan otras tarjetas


def loaded_exercises(eby):
    """Las tarjetas del mazo si `eby` es el que cargó `load` (sus entradas son las mismas), o []: los datos hechos a
    mano de una prueba no ven las tarjetas del mazo."""
    ids = LOADED.get("entries") or set()
    return LOADED.get("exercises", []) if eby and id(next(iter(eby.values()))) in ids else []


def baseline_exercises():
    """Ejercicios en la última etiqueta lote-NNN (el estado tras el último lote), o None si no hay git o etiqueta.
    Sirve para detectar IDs desaparecidos y preguntas cambiadas con el mismo ID."""
    import subprocess
    def git(*args):
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        return r.stdout if r.returncode == 0 else None
    tags = (git("tag", "--list", "lote-*", "--sort=-v:refname") or "").split()
    if not tags:
        return None
    # Las etiquetas anteriores a la renumeración (lote-001) guardan los datos en 4-data/.
    files = []
    for folder in (f"{DATA.name}/exercises", "4-data/exercises"):
        files = (git("ls-tree", "-r", "--name-only", tags[0], folder) or "").split()
        if files:
            break
    out = {}
    for f in files:
        text = git("show", f"{tags[0]}:{f}")
        for ex in (yaml.safe_load(text or "") or {}).get("exercises", []):
            out[ex["id"]] = ex
    return tags[0], out


def stray_data_files():
    """Archivos de datos cuyo nombre no es ningún tema: su contenido no se cargaría."""
    ids = {t["id"] for t in load_themes()}
    return [f.relative_to(ROOT).as_posix() for folder in KINDS for f in (DATA / folder).glob("*.yaml")
            if f.stem not in ids]


def load_manifest():
    if AUDIO_MANIFEST.exists():
        return load_yaml(AUDIO_MANIFEST).get("audio", {})
    return {}


def save_manifest(manifest):
    MEDIA.mkdir(exist_ok=True)
    with open(AUDIO_MANIFEST, "w", encoding="utf-8") as f:
        f.write("# Procedencia de cada audio. Generado por `anki.py audio`.\n")
        yaml.safe_dump({"audio": manifest}, f, allow_unicode=True, sort_keys=True)


# ---------------------------------------------------------------- conversaciones

def load_conversations():
    """Las conversaciones enteras (3-data/conversations/<id>.yaml): el guion de YAGO tal cual, frase a frase y en
    orden, con quién dice cada una y una voz de Azure por persona. Son datos para oírlas seguidas en la web, no
    tarjetas: no pasan las reglas del mazo (mandarín estándar, sin marcas ni letras latinas, palabras en el léxico)."""
    if not CONVERSATIONS.exists():
        return []
    return [load_yaml(f) | {"_file": f.name} for f in sorted(CONVERSATIONS.glob("*.yaml"))]


def conversation_lines(c):
    return [x for x in c.get("lines", []) if x.get("who")]


def conversation_words_outside(convs, entries, attic):
    """Lo que dicen las conversaciones y el mazo no tiene, ni como entrada ni en el desván (norma
    `conversations-apart`): [(palabra, ids de conversación, una frase donde sale)], en orden de aparición. Las
    conversaciones nunca cuentan como estudiado; su vocabulario llega a las tarjetas por un lote, y este informe es
    la lista de lo que hay para llevar. Cada frase se corta por la palabra más larga (hasta 6 hanzi) que conozcan el
    mazo, el desván o la lista del HSK 3.0; sale lo que no es del mazo ni del desván: una palabra del HSK, o un
    trozo que nadie conoce (palabra fuera de lista o nombre), que el lote decide. Los nombres de quien habla, no."""
    have = {e["hanzi"] for e in entries if e.get("hanzi")} | {a["hanzi"] for a in attic if a.get("hanzi")}
    known = have | set(hsk_levels())
    names = {sp.get("zh") for c in convs for sp in (c.get("speakers") or {}).values() if isinstance(sp, dict)}
    out = {}

    def note(w, c, line):
        if w and w not in have and w not in names:
            hit = out.setdefault(w, [[], line])
            if c not in hit[0]:
                hit[0].append(c)

    for c in convs:
        for x in conversation_lines(c):
            t, i, run = x.get("hanzi", ""), 0, ""
            while i < len(t):
                if not ("一" <= t[i] <= "鿿"):
                    note(run, c["id"], x["hanzi"]); run, i = "", i + 1
                    continue
                m = next((k for k in range(min(6, len(t) - i), 0, -1) if t[i:i + k] in known), 0)
                if m:
                    note(run, c["id"], x["hanzi"]); run = ""
                    note(t[i:i + m], c["id"], x["hanzi"]); i += m
                else:
                    run, i = run + t[i], i + 1
            note(run, c["id"], x["hanzi"])
    return [(w, ids, line) for w, (ids, line) in out.items()]


def conversation_audio(convs):
    """Lo que hay que oír: {(voz, texto)}. Un mismo texto dicho por dos personas son dos audios."""
    return {(c["speakers"][x["who"]]["voice"], x["hanzi"]) for c in convs for x in conversation_lines(c)
            if x["who"] in (c.get("speakers") or {}) and x.get("hanzi")}


def conv_key(voice, text):
    return f"{voice}|{text}"


def load_conv_manifest():
    return load_yaml(CONV_AUDIO_MANIFEST).get("audio", {}) if CONV_AUDIO_MANIFEST.exists() else {}


def save_conv_manifest(manifest):
    MEDIA.mkdir(exist_ok=True)
    with open(CONV_AUDIO_MANIFEST, "w", encoding="utf-8") as f:
        f.write("# Audio de las conversaciones (3-data/conversations/), por «voz|texto». Generado por `anki.py audio`.\n")
        yaml.safe_dump({"audio": manifest}, f, allow_unicode=True, sort_keys=True)


def validate_conversations(convs, require_audio=True):
    errors = []
    for c in convs:
        name, speakers = c["_file"], c.get("speakers") or {}
        if not c.get("id") or Path(name).stem != c["id"]:
            errors.append(f"conversations/{name}: el `id` tiene que ser el nombre del archivo")
        for k, sp in speakers.items():
            if not (sp or {}).get("voice"):
                errors.append(f"conversations/{name}: la persona «{k}» no tiene `voice`")
        for n, x in enumerate(c.get("lines", []), 1):
            if x.get("scene"):
                # El título de escena, en los tres idiomas de la web: `scene` (español), `scene_en` y `scene_zh`.
                if not str(x.get("scene_en") or "").strip() or han_only(str(x.get("scene_en"))):
                    errors.append(f"conversations/{name}, línea {n}: la escena «{x['scene']}» no tiene `scene_en` "
                                  "(su título en inglés, sin hanzi)")
                if not han_only(str(x.get("scene_zh") or "")):
                    errors.append(f"conversations/{name}, línea {n}: la escena «{x['scene']}» no tiene `scene_zh` "
                                  "(su título en chino)")
            if x.get("scene") or x.get("stage"):
                continue
            if x.get("who") not in speakers:
                errors.append(f"conversations/{name}, línea {n}: «{x.get('who')}» no está en `speakers`")
            for field in ("hanzi", "pinyin", "es"):
                if not x.get(field):
                    errors.append(f"conversations/{name}, línea {n}: falta `{field}`")
        if not conversation_lines(c):
            errors.append(f"conversations/{name}: no tiene frases")
    if require_audio:
        manifest = load_conv_manifest()
        for voice, text in sorted(conversation_audio(convs)):
            item = manifest.get(conv_key(voice, text))
            if not item:
                errors.append(f"audio de conversación sin generar: {voice} · {text}")
            elif not (MEDIA / item["file"]).exists():
                errors.append(f"audio de conversación registrado pero ausente: {item['file']}")
    return errors


def export_conversations(convs):
    """Para la web: cada conversación con sus personas, y cada frase con su audio (ruta en el repo). Un título de
    escena lleva `scene` (español) y, para la web en otro idioma, `sceneEn` y `sceneZh`."""
    manifest = load_conv_manifest()
    out = []
    for c in convs:
        speakers = c["speakers"]
        lines = []
        for x in c.get("lines", []):
            if x.get("who"):
                item = manifest.get(conv_key(speakers[x["who"]]["voice"], x["hanzi"]))
                x = x | {"audio": (MEDIA / item["file"]).relative_to(ROOT).as_posix() if item else None}
            if x.get("scene"):
                x = {k: v for k, v in x.items() if k not in ("scene_en", "scene_zh")} | (
                    {"sceneEn": x["scene_en"]} if x.get("scene_en") else {}) | (
                    {"sceneZh": x["scene_zh"]} if x.get("scene_zh") else {})
            lines.append(x)
        out.append({"id": c["id"], "title": c.get("title") or {}, "speakers": speakers, "lines": lines})
    return out


# ---------------------------------------------------------------- situaciones

SIT_OUTSIDE_MAX = 1          # palabras fuera del mazo que admite una situación
SIT_NUMERALS = set("零一二三四五六七八九十百千万两几")


def load_situations():
    """Las situaciones (3-data/situations/<tema>.yaml): algo que me dicen, lo que quiero contestar (mi intención, en
    español) y tres maneras de decirlo (fácil, normal, nativa). Datos para el modo Responder de la escucha de fondo de
    la web: no son tarjetas y no cuentan como estudiado. El tema es el archivo."""
    if not SITUATIONS.exists():
        return []
    return [x | {"_file": f.name, "theme": f.stem} for f in sorted(SITUATIONS.glob("*.yaml"))
            for x in (load_yaml(f).get("situations") or [])]


def deck_lexicon(entries):
    """hanzi → la primera entrada del mazo que se escribe así (la que abre la web), sin grupos ni estructuras."""
    out = {}
    for e in entries:
        if e.get("hanzi") and e.get("use") != "drop" and e.get("kind") not in ("group", "structure", "pronunciation"):
            out.setdefault(e["hanzi"], e["id"])
    return out


def segment_known(text, known, deck=()):
    """Los trozos de hanzi de `text`, cortados con las palabras de `known` (hasta 6 hanzi): el corte que deja menos
    hanzi sin palabra conocida, luego el de menos trozos (una palabra que el mazo no tiene no se parte en piezas suyas:
    面条 sigue siendo una palabra) y, a igualdad, el de menos palabras fuera de `deck` (十分钟 es 十 + 分钟 y no
    十分 + 钟). Lo que nadie conoce sale como un trozo entero (varios hanzi desconocidos seguidos son una palabra). Las
    cifras seguidas valen como una palabra si el mazo tiene cada una. La puntuación se salta."""
    deck = set(deck)
    num = lambda w: len(w) > 1 and all(c in SIT_NUMERALS and c in known for c in w)
    out = []
    for run in re.findall(r"[一-鿿]+", text or ""):
        n = len(run)
        # best[i][u]: ((desconocidos, trozos, fuera), corte) para run[:i]; u = el último trozo es desconocido
        best = [[None, None] for _ in range(n + 1)]
        best[0][0] = ((0, 0, 0), [])
        put = lambda i, u, cand: (best[i][u] is None or cand[0] < best[i][u][0]) and best[i].__setitem__(u, cand)
        for i in range(n):
            for u in (0, 1):
                if best[i][u] is None:
                    continue
                (unk, segs, fuera), cut = best[i][u]
                for k in range(1, min(6, n - i) + 1):
                    w = run[i:i + k]
                    if w in known or num(w):
                        outside = 0 if w in deck or (num(w) and all(c in deck for c in w)) else 1
                        put(i + k, 0, ((unk, segs + 1, fuera + outside), cut + [w]))
                c = run[i]
                if u:
                    put(i + 1, 1, ((unk + 1, segs, fuera), cut[:-1] + [cut[-1] + c]))
                else:
                    put(i + 1, 1, ((unk + 1, segs + 1, fuera + 1), cut + [c]))
        out += min((b for b in best[n] if b), key=lambda b: b[0])[1]
    return out


def situation_texts(s):
    return [(s.get("line") or {}).get("hanzi") or ""] + [(a or {}).get("hanzi") or "" for a in s.get("answers") or []]


def situation_words(s, lex, known):
    """(ids de las palabras del mazo que usa, palabras fuera del mazo), en orden de aparición y sin repetir. Cortado
    con el mazo, el desván y la lista del HSK, para que una palabra que el mazo no tiene (面条) no pase por sus piezas
    (面, 条); un número cuenta como del mazo si lo son sus cifras."""
    ids, outside = [], []
    for t in situation_texts(s):
        for w in segment_known(t, known, lex):
            if w in lex:
                if lex[w] not in ids:
                    ids.append(lex[w])
            elif all(ch in SIT_NUMERALS and ch in lex for ch in w):
                for ch in w:
                    if lex[ch] not in ids:
                        ids.append(lex[ch])
            elif w not in outside:
                outside.append(w)
    return ids, outside


def situation_known(entries):
    return set(deck_lexicon(entries)) | {a["hanzi"] for a in load_attic() if a.get("hanzi")} | set(hsk_levels())


# Lecturas que pypinyin no da y se dicen: 喂 al teléfono es wéi.
SIT_TONE_OK = {"喂": {"wei2"}}


def sit_pinyin_issue(hanzi, reading):
    """Por qué el pinyin de una frase no cuadra con pypinyin, sílaba a sílaba (None si cuadra). Cada hanzi admite
    cualquiera de sus lecturas (长 cháng o zhǎng, 还 hái o huán), el neutro y el tono que se dice de 不 y 一; un 儿
    fundido (diǎnr) vale; la puntuación no cuenta."""
    from pypinyin import Style, pinyin
    marked = compact(re.sub(r"[^\w]", "", unicodedata.normalize("NFC", reading or "")))
    chars = [c for c in hanzi or "" if "一" <= c <= "鿿"]
    if not chars:
        return None
    whole = pinyin("".join(chars), style=Style.TONE3, heteronym=True, neutral_tone_with_five=True, v_to_u=True)
    pos, bad = 0, []
    for n, c in enumerate(chars):
        opts = set(whole[n]) | set(pinyin(c, style=Style.TONE3, heteronym=True, neutral_tone_with_five=True, v_to_u=True)[0])
        bare = sorted({o.rstrip("12345") for o in opts}, key=len, reverse=True)
        if c == "儿" and marked[pos:pos + 1] == "r" and not any(strip_tones(marked[pos:pos + len(b)]) == b for b in bare):
            pos += 1
            continue
        hit = next((b for b in bare if strip_tones(marked[pos:pos + len(b)]) == b), None)
        if hit is None:
            return f"«{reading}» no se alinea con {hanzi} (en {c})"
        seg = marked[pos:pos + len(hit)]
        tone = next((UNMARK[ch][1] for ch in seg if ch in UNMARK), 5)
        if not (tone == 5 or f"{hit}{tone}" in opts or c in "不一" or f"{hit}{tone}" in SIT_TONE_OK.get(c, ())):
            bad.append(f"{c} {hit}{tone}")
        pos += len(hit)
    if pos != len(marked):
        return f"«{reading}» tiene sílabas de más para {hanzi}"
    return f"tono distinto de pypinyin en {', '.join(bad)}" if bad else None


def situation_audio_zh(sits):
    """Lo que hay que oír en chino: {(voz, texto)}: lo que me dicen con la voz de quien lo dice, las respuestas con la
    mía (la del mazo)."""
    out = set()
    for s in sits:
        voice = (s.get("speaker") or {}).get("voice")
        if voice and (s.get("line") or {}).get("hanzi"):
            out.add((voice, s["line"]["hanzi"]))
        out |= {(AZURE_VOICE, a["hanzi"]) for a in s.get("answers") or [] if (a or {}).get("hanzi")}
    return out


def situation_audio_es(sits):
    return {spoken_es(t) for s in sits for t in [(s.get("context") or {}).get("es"), (s.get("intention") or {}).get("es")]
            + [(a or {}).get("es") for a in s.get("answers") or []] if t}


def validate_situations(sits, entries, require_audio=True):
    errors, warnings, seen = [], [], set()
    lex, known = deck_lexicon(entries), situation_known(entries)
    for s in sits:
        where = f"situations/{s['_file']}, {s.get('id')}"
        if not str(s.get("id") or "").startswith("sit."):
            errors.append(f"situations/{s['_file']}: una situación sin `id` sit.<tema>.<nombre>")
        elif s["id"] in seen:
            errors.append(f"{where}: `id` repetido")
        seen.add(s.get("id"))
        for k in ("context", "intention"):
            for lang in ("es", "en"):
                if not (s.get(k) or {}).get(lang):
                    errors.append(f"{where}: falta `{k}.{lang}`")
        sp = s.get("speaker") or {}
        for k in ("voice", "es", "en", "zh"):
            if not sp.get(k):
                errors.append(f"{where}: falta `speaker.{k}`")
        parts = [("line", s.get("line") or {})] + [(f"answers[{n}]", a or {}) for n, a in enumerate(s.get("answers") or [])]
        if len(s.get("answers") or []) != 3:
            errors.append(f"{where}: tiene que llevar tres respuestas (fácil, normal, nativa)")
        for name, x in parts:
            for k in ("hanzi", "pinyin", "es", "en"):
                if not x.get(k):
                    errors.append(f"{where}: falta `{name}.{k}`")
            if x.get("hanzi") and x.get("pinyin"):
                issue = sit_pinyin_issue(x["hanzi"], x["pinyin"])
                if issue:
                    warnings.append(f"{where}, {name}: {issue}")
        ids, outside = situation_words(s, lex, known)
        if len(outside) > SIT_OUTSIDE_MAX:
            errors.append(f"{where}: {len(outside)} palabras fuera del mazo ({'、'.join(outside)}); como mucho {SIT_OUTSIDE_MAX}")
        if (s.get("words") or []) != ids or (s.get("outside") or []) != outside:
            errors.append(f"{where}: `words` u `outside` sin poner al día (`anki.py situations`)")
    if require_audio:
        zh, es = load_sit_manifest(), load_es_manifest()
        for voice, text in sorted(situation_audio_zh(sits)):
            item = zh.get(conv_key(voice, text))
            if not item or not (MEDIA / item["file"]).exists():
                errors.append(f"audio de situación sin generar: {voice} · {text}")
        for text in sorted(situation_audio_es(sits)):
            item = es.get(text)
            if not item or not (MEDIA / item["file"]).exists():
                errors.append(f"audio en español sin generar: {text}")
    return errors, warnings


def cmd_situations():
    """Pone al día `words` y `outside` de cada situación (lo calcula el código, no se escribe a mano) y dice lo que
    queda fuera del mazo."""
    entries, _, _ = load()
    lex, known = deck_lexicon(entries), situation_known(entries)
    total, over = 0, 0
    for f in sorted(SITUATIONS.glob("*.yaml")) if SITUATIONS.exists() else []:
        text = f.read_text(encoding="utf-8")
        data = yaml.safe_load(text) or {}
        for s in data.get("situations") or []:
            ids, outside = situation_words(s, lex, known)
            s["words"], s["outside"] = ids, outside
            total += 1
            if len(outside) > SIT_OUTSIDE_MAX:
                over += 1
                print(f"  {f.stem} · {s.get('id')}: fuera del mazo {'、'.join(outside)}")
        lead = "".join(l + "\n" for l in text.splitlines()[:next((n for n, l in enumerate(text.splitlines()) if not l.startswith("#")), 0)])
        f.write_text(lead + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    print(f"{total} situaciones; {over} con más de {SIT_OUTSIDE_MAX} palabra fuera del mazo.")
    return 1 if over else 0


def load_sit_manifest():
    return load_yaml(SIT_AUDIO_MANIFEST).get("audio", {}) if SIT_AUDIO_MANIFEST.exists() else {}


def load_es_manifest():
    return load_yaml(ES_AUDIO_MANIFEST).get("audio", {}) if ES_AUDIO_MANIFEST.exists() else {}


def save_manifest_as(path, manifest, note):
    MEDIA.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {note} Generado por `anki.py audio`.\n")
        yaml.safe_dump({"audio": manifest}, f, allow_unicode=True, sort_keys=True)


def spoken_es(text):
    """Lo que dice la voz española de un significado o una traducción: sin lo que va entre paréntesis o corchetes (las
    notas para leer), «;» como pausa, «solo/a» como «solo», y un hanzi suelto (dos 斤) en pinyin sin tonos. Si sin
    la nota no queda ninguna palabra, se dice la nota."""
    from pypinyin import Style, lazy_pinyin
    t = re.sub(r"\s*\([^)]*\)|\s*\[[^\]]*\]", "", text or "")
    t = re.sub(r"(\w)o/a\b", r"\1o", t).replace(";", ",").replace("«", "").replace("»", "")
    t = re.sub(r"[㐀-鿿]+", lambda m: " ".join(lazy_pinyin(m.group(0), style=Style.NORMAL)), t)
    t = re.sub(r"\s+([,.!?:])", r"\1", re.sub(r"\s+", " ", t)).strip(" ,;:")
    if not re.search(r"[^\W\d_]", t):
        # Nada que decir fuera de la nota (吗: «¿…? (convierte la frase en pregunta…)»): se dice la nota.
        t = re.sub(r"[()\[\]¿?…]", "", text or "").strip(" ,;:")
    return t


def deck_audio_es(entries, sentences):
    """Los textos en español que necesita la escucha de fondo del mazo: el significado de cada palabra y expresión con
    audio, y la traducción de cada frase con audio. {texto hablado}."""
    manifest = load_manifest()
    out = set()
    for e in entries:
        if e.get("use") != "drop" and entry_type(e) in ("word", "charword", "expression") and e.get("hanzi") in manifest:
            if (e.get("meaning") or {}).get("es"):
                out.add(spoken_es(e["meaning"]["es"]))
    for x in sentences:
        if x.get("use") != "drop" and sentence_text(x) in manifest and (x.get("translation") or {}).get("es"):
            out.add(spoken_es(x["translation"]["es"]))
    return out


def es_key(text):
    raw = json.dumps([text, ES_VOICE, AZURE_LEAD_MS, AZURE_FORMAT, AZURE_TIER, ES_GAIN_DB], ensure_ascii=False, sort_keys=True)
    return ES_PREFIX + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16] + ".mp3"


def azure_tts_es(text, key, region):
    """La voz española, sin etiquetas que se cobren; el silencio inicial y la ganancia, en local (ffmpeg)."""
    ssml = (f"<speak version='1.0' xml:lang='es-ES'><voice name='{ES_VOICE}'>{html.escape(text)}</voice></speak>")
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", data=ssml.encode("utf-8"),
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                 "X-Microsoft-OutputFormat": AZURE_FORMAT, "User-Agent": "apkg-chinese-structs"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in.mp3", Path(tmp) / "out.mp3"
        src.write_bytes(raw)
        # ffmpeg ha fallado alguna vez sin motivo en una tanda larga: se reintenta en local, sin volver a pagar.
        for attempt in range(3):
            done = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af",
                                   f"adelay={AZURE_LEAD_MS}:all=1,volume={ES_GAIN_DB}dB", "-ar", "24000", "-ac", "1",
                                   "-b:a", "96k", str(dst)])
            if done.returncode == 0:
                return dst.read_bytes()
            time.sleep(1 + attempt)
        raise RuntimeError(f"ffmpeg no pudo procesar la voz española de «{text[:40]}»")


def export_situations(sits, entries):
    """Para la web: cada situación con sus textos, las palabras del mazo que usa (`words`, ids) y las de fuera
    (`outside`), las mismas solo de lo que me dicen (`lineWords`, `lineOutside`: la web la da por mía si ahí hay como
    mucho una que no he estudiado; las respuestas son lo que se aprende), y la ruta de cada audio: el chino de lo que me
    dicen y de cada respuesta, el español del contexto, de la intención y de cada respuesta."""
    zh, es = load_sit_manifest(), load_es_manifest()
    lex, known = deck_lexicon(entries), situation_known(entries)

    def path(item):
        return (MEDIA / item["file"]).relative_to(ROOT).as_posix() if item else None

    def es_of(text):
        return path(es.get(spoken_es(text))) if text else None

    out = []
    for s in sits:
        sp, line = s.get("speaker") or {}, s.get("line") or {}
        out.append({
            "id": s["id"], "theme": s["theme"],
            "context": s.get("context") or {}, "contextAudio": es_of((s.get("context") or {}).get("es")),
            "speaker": {k: sp.get(k) for k in ("zh", "es", "en")},
            "line": {k: line.get(k) for k in ("hanzi", "pinyin", "es", "en")}
                    | {"audio": path(zh.get(conv_key(sp.get("voice"), line.get("hanzi"))))},
            "intention": s.get("intention") or {}, "intentionAudio": es_of((s.get("intention") or {}).get("es")),
            "answers": [{k: a.get(k) for k in ("hanzi", "pinyin", "es", "en")}
                        | {"audio": path(zh.get(conv_key(AZURE_VOICE, a.get("hanzi")))), "audioEs": es_of(a.get("es"))}
                        for a in s.get("answers") or []],
            "words": s.get("words") or [], "outside": s.get("outside") or []})
        out[-1]["lineWords"], out[-1]["lineOutside"] = situation_words({"line": line}, lex, known)
    return out


def billable_zh(text):
    """Caracteres que cobra Azure por un audio chino del mazo: cada hanzi cuenta dos, y cuentan <break> y <prosody>."""
    tags = len(f"<break time='{AZURE_LEAD_MS}ms'/><prosody rate='{audio_rate(text)}'></prosody>")
    return sum(2 if "一" <= c <= "鿿" else 1 for c in text) + tags


# ---------------------------------------------------------------- pinyin

def numeric_to_marked(text):
    """ni3 hao3 -> nǐ hǎo; xie4 xie5 -> xiè xie. Acepta v o u: para ü."""
    def syllable(m):
        body, tone = m.group(1).replace("u:", "ü").replace("v", "ü"), m.group(2)
        tone = int(tone) if tone else 5
        if tone == 5:
            return body
        low = body.lower()
        if "a" in low:
            i = low.index("a")
        elif "e" in low:
            i = low.index("e")
        elif "ou" in low:
            i = low.index("o")
        else:
            i = max(low.rfind(v) for v in "iouü")
        if i < 0:
            return body
        return body[:i] + TONE_MARKS[low[i]][tone - 1] + body[i + 1:]
    return re.sub(r"([a-zA-Zü:]+)([1-5]?)", syllable, text)


def tones_to_numeric(hanzi, digits):
    """什么 + 25 -> shen2 me5, para comprobar una respuesta de solo tonos."""
    from pypinyin import Style, lazy_pinyin
    chars = "".join(c for c in hanzi or "" if "一" <= c <= "鿿")
    syllables = lazy_pinyin(chars, style=Style.NORMAL, v_to_u=True)
    if not chars or len(syllables) != len(digits):
        return None
    return " ".join(s + d for s, d in zip(syllables, digits))


def syllable_tones(hanzi, reading):
    """[(sílaba, tono)] alineando el pinyin escrito con las sílabas de pypinyin; tono 5 = neutro.
    Un 儿 fundido con la sílaba anterior (哪儿 nǎr) se devuelve como ('r', 'erhua'). None si no alinea."""
    from pypinyin import Style, lazy_pinyin
    chars = "".join(c for c in hanzi or "" if "一" <= c <= "鿿")
    if not chars or not reading:
        return None
    marked, out, pos = compact(reading), [], 0
    for hz, bare in zip(chars, lazy_pinyin(chars, style=Style.NORMAL, v_to_u=True)):
        seg = marked[pos:pos + len(bare)]
        if strip_tones(seg) == bare:
            tone = next((UNMARK[c][1] for c in seg if c in UNMARK), 5)
            out.append((bare, tone))
            pos += len(bare)
        elif hz == "儿" and marked[pos:pos + 1] == "r":
            out.append(("r", "erhua"))
            pos += 1
        else:
            return None
    return out if pos == len(marked) else None


def tone_traps(hanzi, reading):
    """Motivos por los que la pronunciación real se aparta del tono de cita: neutro, 3+3, 不/一."""
    syl = syllable_tones(hanzi, reading)
    if not syl or len(syl) < 2:
        return set()
    chars = [c for c in hanzi if "一" <= c <= "鿿"]
    tones = [t for _, t in syl]
    traps = set()
    if any(t == 5 for t in tones[1:]):
        traps.add("neutro")
    if any(a == 3 and b == 3 for a, b in zip(tones, tones[1:])):
        traps.add("3+3")
    if any(c in "不一" and i + 1 < len(tones) for i, c in enumerate(chars)):
        traps.add("不/一")
    return traps          # el erhua (哪儿 nǎr) lo trata la pista de pronunciación, no la tarjeta de dígitos


def ipa(hanzi, reading):
    """Transcripción fonética (AFI) del tono de cita, calculada del pinyin. Vacía si no alinea."""
    syl = syllable_tones(hanzi, reading)
    if not syl:
        return ""
    parts = [f"{s}{t}" for s, t in syl if t != "erhua"]
    out = pinyin_to_ipa(" ".join(parts))
    if any(t == "erhua" for _, t in syl):                  # 哪儿: la ɻ va dentro de la sílaba, antes del tono
        out = re.sub(r"([˥˦˧˨˩]+)$", r"ɻ\1", out, count=1) if re.search(r"[˥˦˧˨˩]$", out) else out + "ɻ"
    return out


def strip_tones(text):
    return "".join(UNMARK.get(c, (c,))[0] for c in unicodedata.normalize("NFC", text))


def compact(text):
    return re.sub(r"[\s'·\-]", "", unicodedata.normalize("NFC", text).lower())


def pypinyin_readings(hanzi):
    """Todas las lecturas con tono que propone pypinyin (combinando heterónimos)."""
    from pypinyin import Style, pinyin
    chars = [c for c in hanzi if "一" <= c <= "鿿"]
    options = pinyin(chars, style=Style.TONE, heteronym=True) if chars else []
    combos = itertools.islice(itertools.product(*options), 64)
    return {"".join(c) for c in combos}


def matches_but_neutral(hanzi, reading):
    """True si el pinyin coincide con pypinyin sílaba a sílaba salvo en las que se escriben neutras (眼睛 yǎnjing):
    el neutro del habla es legítimo, pero un error en otra sílaba no se deja pasar."""
    from pypinyin import Style, pinyin
    mine = syllable_tones(hanzi, reading)
    chars = [c for c in hanzi if "一" <= c <= "鿿"]
    if not mine or len(mine) != len(chars):
        return False
    options = pinyin("".join(chars), style=Style.TONE3, heteronym=True, neutral_tone_with_five=True)
    return all(t == 5 or f"{syl}{t}" in opts for (syl, t), opts in zip(mine, options))


def pinyin_warning(hanzi, reading):
    if not hanzi or not reading:
        return None
    known = pypinyin_readings(hanzi)
    if not known or compact(reading) in known:
        return None
    if compact(strip_tones(reading)) in {strip_tones(k) for k in known}:
        return f"tono de «{reading}» distinto de pypinyin ({' / '.join(sorted(known))})"
    return f"«{reading}» no coincide con pypinyin ({' / '.join(sorted(known))})"


# ---------------------------------------------------------------- colores por tono

# Cada sílaba con el color de su tono, en el pinyin y en su hanzi (YAGO, 2026-10-16: «colores por tono en todo el
# mazo»). Un hanzi solo se colorea donde su pinyin se ve en el mismo lado de la tarjeta: así el color nunca adelanta
# un tono que la tarjeta pregunta (el anverso de 你好 en una de tonos sigue en negro). Se aplica al final de
# `card_fields`, sobre el HTML ya hecho: las parejas hanzi/pinyin de las tarjetas y, en el texto, «你好 (nǐ hǎo)».
TONE_CLASS = {1: "t1", 2: "t2", 3: "t3", 4: "t4", 5: "t5"}
HZ_CLASSES = r"(?:hz|hanzi|hanzi small|vs-hz|ch-hz)"
PY_CLASSES = r"(?:py|pinyin|vs-py|ch-py)"
_HZ_THEN_PY = re.compile(r'(<(span|div|b) class="' + HZ_CLASSES + r'">)([^<]*)(</\2>\s*<(?:span|div) class="'
                         + PY_CLASSES + r'">)([^<]*)')
_PY_THEN_HZ = re.compile(r'(<(span|div) class="' + PY_CLASSES + r'">)([^<]*)(</\2>\s*<(?:span|div|b) class="'
                         + HZ_CLASSES + r'">)([^<]*)')
# Un hanzi en negrita o en su span y el pinyin detrás, en el texto («<b>眼睛</b> yǎnjing», «<span class="hz">汉</span> hàn»).
_HZ_TAG_THEN_TEXT = re.compile(r'(<(b|span)(?: class="hz")?>)([㐀-鿿]+)(</\2>)(\s*\(?)([^<]*)')
_HZ_IN_TEXT = re.compile(r"([㐀-鿿]+)(\s*\(?)([^㐀-鿿<]*)")
_TAG = re.compile(r"(<[^>]+>)")


def tone_syllables(hanzi, reading, strict=True):
    """[(sílaba, tono)] de cada hanzi de `hanzi` según el pinyin escrito (5 neutro; un 儿 fundido, 哪儿 nǎr, lleva el
    de su sílaba), o None si no alinean. Un pinyin sin ninguna tilde es neutro (个 ge, 的 de) salvo con `strict`, que
    entonces lo exige también a pypinyin: «ni hao» sin tildes, la pregunta de una tarjeta de tonos, no es neutro."""
    reading = html.unescape(reading or "")
    letters = "".join(c for c in unicodedata.normalize("NFC", reading) if c.isalpha())
    if not letters:
        return None
    if strict and not any(c in UNMARK for c in letters.lower()) and not _all_neutral(hanzi):
        return None
    syl = _syllable_tones_cached(hanzi, letters)
    if not syl or len(syl) != sum(1 for c in hanzi if "㐀" <= c <= "鿿"):
        return None
    out = []
    for bare, t in syl:
        out.append((bare, (out[-1][1] if out else None) if t == "erhua" else t))
    return out


@__import__("functools").lru_cache(maxsize=None)
def _all_neutral(hanzi):
    """True si todas las sílabas de `hanzi` son neutras para pypinyin (吗 ma, 们 men): su pinyin va sin tildes."""
    from pypinyin import Style, lazy_pinyin
    chars = "".join(c for c in hanzi if "㐀" <= c <= "鿿")
    return bool(chars) and all(s.endswith("5") for s in lazy_pinyin(chars, style=Style.TONE3,
                                                                       neutral_tone_with_five=True))


@__import__("functools").lru_cache(maxsize=None)
def _syllable_tones_cached(hanzi, letters):
    """Como `syllable_tones`, pero probando todas las lecturas de cada hanzi (谁 shéi, 得 děi, 长 cháng): el pinyin
    escrito decide cuál es."""
    found = syllable_tones(hanzi, letters)
    if found:
        return found
    from pypinyin import Style, pinyin
    chars = [c for c in hanzi if "㐀" <= c <= "鿿"]
    options = [sorted(set(o), key=len, reverse=True)
               for o in pinyin(chars, style=Style.NORMAL, heteronym=True, v_to_u=True)]
    marked = compact(letters)

    def walk(i, pos):
        if i == len(chars):
            return [] if pos == len(marked) else None
        for bare in options[i] + (["r"] if chars[i] == "儿" else []):
            seg = marked[pos:pos + len(bare)]
            if strip_tones(seg) == bare:
                tone = "erhua" if bare == "r" and chars[i] == "儿" else next((UNMARK[c][1] for c in seg if c in UNMARK), 5)
                rest = walk(i + 1, pos + len(bare))
                if rest is not None:
                    return [(bare, tone)] + rest
        return None
    return walk(0, 0)


def _tone_span(text, tone):
    return f'<span class="{TONE_CLASS[tone]}">{text}</span>' if tone else text


def color_hanzi(hanzi, syl):
    """`hanzi` (escapado) con cada carácter en el color de su sílaba."""
    out, k = [], 0
    for c in hanzi:
        if "㐀" <= c <= "鿿":
            out.append(_tone_span(c, syl[k][1]))
            k += 1
        else:
            out.append(c)
    return "".join(out)


def color_pinyin(reading, syl):
    """`reading` (escapado) con cada sílaba en el color de su tono; espacios, apóstrofos y signos quedan igual."""
    text = html.unescape(reading)
    out, k, buf, need = [], 0, "", len(syl[0][0]) if syl else 0
    for c in unicodedata.normalize("NFC", text):
        if c.isalpha() and k < len(syl):
            buf += c
            if len(buf) == need:
                out.append(_tone_span(esc(buf), syl[k][1]))
                k, buf = k + 1, ""
                need = len(syl[k][0]) if k < len(syl) else 0
        else:
            if buf:
                out.append(esc(buf))
                buf = ""
            out.append(esc(c))
    out.append(esc(buf))
    return "".join(out)


def _pinyin_prefix(hanzi, text):
    """La parte de `text` (el texto que sigue a un hanzi) que es su pinyin: tantas palabras como alineen con él."""
    words = text.split(" ")
    for k in range(1, min(len(words), len(hanzi) + 1) + 1):
        cand = " ".join(words[:k])
        core = cand.rstrip(" ),.;:·")
        syl = tone_syllables(hanzi, core) if core else None
        if syl:
            return core, syl
    return None, None


def _color_text_node(text):
    def pair(m):
        hz, sep, rest = m.groups()
        core, syl = _pinyin_prefix(hz, rest)
        if not syl:
            return m.group(0)
        return color_hanzi(hz, syl) + sep + color_pinyin(core, syl) + rest[len(core):]
    return _HZ_IN_TEXT.sub(pair, text)


def strip_tone_spans(html_text):
    """El HTML sin los colores de tono (para comparar contenido)."""
    return re.sub(r'<span class="t[1-5]">([^<]*)</span>', lambda m: m.group(1), html_text or "")


def strip_notebook_links(html_text):
    """El HTML sin los enlaces implícitos al cuaderno (`a.nb`; para comparar contenido)."""
    return re.sub(r'<a class="nb" href="[^"]*">(.*?)</a>', lambda m: m.group(1), html_text or "", flags=re.S)


def tone_color(html_text):
    """Colores por tono en el HTML de una tarjeta: primero las parejas hanzi/pinyin de las plantillas; después, en el
    texto, cada hanzi seguido de su pinyin. Lo que no alinea se queda como estaba."""
    if not html_text:
        return html_text

    # El pinyin grande (`.pinyin`, el de la pregunta o la respuesta) sin tildes puede ser una pregunta de tonos; el de
    # una palabra en una frase o en un recuadro siempre lleva sus tildes, así que ahí sin tildes es neutro.
    loose = lambda tag: 'class="pinyin"' not in tag

    def hz_py(m):
        open_hz, _, hz, mid, py = m.groups()
        syl = tone_syllables(hz, py, strict=not loose(mid))
        return m.group(0) if not syl else open_hz + color_hanzi(hz, syl) + mid + color_pinyin(py, syl)

    def py_hz(m):
        open_py, _, py, mid, hz = m.groups()
        syl = tone_syllables(hz, py, strict=not loose(open_py))
        return m.group(0) if not syl else open_py + color_pinyin(py, syl) + mid + color_hanzi(hz, syl)

    def tag_text(m):
        open_hz, _, hz, close, sep, rest = m.groups()
        core, syl = _pinyin_prefix(hz, rest)
        if not syl:
            return m.group(0)
        return open_hz + color_hanzi(hz, syl) + close + sep + color_pinyin(core, syl) + rest[len(core):]

    out = _PY_THEN_HZ.sub(py_hz, _HZ_THEN_PY.sub(hz_py, html_text))
    out = _HZ_TAG_THEN_TEXT.sub(tag_text, out)
    # En el texto suelto, fuera de las etiquetas (y de lo ya coloreado: un hanzi dentro de su span va solo).
    return "".join(part if part.startswith("<") else _color_text_node(part) for part in _TAG.split(out))


# ---------------------------------------------------------------- consultas

def sentence_shown(s):
    """La frase como se lee en un texto (cuaderno, review): lo opcional, entre paréntesis. El audio y la comparación
    de lo escrito usan `sentence_text`, sin paréntesis."""
    out = ""
    for g in s.get("segments", []):
        out += f"({g['text']})" if g.get("optional") else g["text"]
    return out


def optional_variants(s):
    """Las otras respuestas buenas de una frase con partes opcionales: sin cualquiera de ellas, en hanzi y en pinyin
    (我(是)二零零零年出生(的) vale sin 是, sin 的 o sin los dos). [] si no tiene."""
    opt = [i for i, g in enumerate(s.get("segments", [])) if g.get("optional")]
    out = []
    for k in range(1, len(opt) + 1):
        for drop in itertools.combinations(opt, k):
            segs = [g for i, g in enumerate(s["segments"]) if i not in drop]
            out += ["".join(g["text"] for g in segs), " ".join(g["pinyin"] for g in segs if g.get("pinyin"))]
    return out


def sentence_core(s):
    """La frase sin lo opcional: otra respuesta igual de buena al escribirla."""
    return "".join(g["text"] for g in s.get("segments", []) if not g.get("optional"))


# Un turno por frase (`one-turn-per-card`, YAGO 2026-12-04): una frase es lo que dice una sola persona. Un diálogo
# («¿Vas solo o con amigos? —Voy con amigos.») se parte en sus turnos, cada uno su frase; las conversaciones enteras
# viven aparte, en 3-data/conversations/, para la web.
TURN_DASH = re.compile(r"(?:^|\s)—\S")
QUESTION_THEN_MORE = re.compile(r"[？?][^？?！!。]*\S.*[\u3400-\u9fff]")


def turn_problem(s):
    """Por qué esta frase parece llevar más de un turno (dos personas), o None. `speakers` o una traducción con una
    raya por turno lo dicen seguro; una pregunta seguida de más texto, casi: si es de una sola persona (你说什么？再说
    一遍。), lleva `accept_one_speaker` con su motivo."""
    if s.get("speakers"):
        return "lleva `speakers`: es un diálogo"
    tr = s.get("translation") or {}
    if any(len(TURN_DASH.findall(tr.get(k) or "")) >= 2 for k in ("es", "en")):
        return "su traducción lleva una raya por turno: es un diálogo"
    if QUESTION_THEN_MORE.search(sentence_text(s)) and not s.get("accept_one_speaker"):
        return ("una pregunta seguida de más texto: si contesta otra persona, es un diálogo; si es de la misma, "
                "`accept_one_speaker` con motivo")
    return None


def turn_rules(sentences, errors):
    """`one-turn-per-card`: error por cada frase que lleva más de un turno."""
    for s in sentences:
        reason = s.get("accept_one_speaker")
        if reason is not None and not (isinstance(reason, str) and reason.strip()):
            errors.append(f"{s['id']}: accept_one_speaker necesita su motivo")
            continue
        why = turn_problem(s)
        if why:
            errors.append(f"{s['id']}: {why}. Una frase es el turno de una sola persona, nunca una pregunta con su "
                          "respuesta: partirla en una frase por turno")


def sentence_text(s):
    return "".join(seg["text"] for seg in s.get("segments", []))


def sentence_pinyin(s):
    return " ".join(seg["pinyin"] for seg in s.get("segments", []) if seg.get("pinyin"))


# Estructuras: plantillas de frase con huecos visibles, «{S} + 很 + {Adj}». Los huecos son estos; cada uno admite
# unas categorías (para comprobar los ejemplos) y lleva su color en las tarjetas y en la web.
SLOTS = {
    "S": ("sujeto", {"pronombre", "sustantivo", "nombre-propio"}),
    "N": ("sustantivo", {"sustantivo", "pronombre", "nombre-propio"}),
    "V": ("verbo", {"verbo"}),
    "Adj": ("adjetivo", {"adjetivo"}),
    "Num": ("número", {"numero"}),
    "Nombre": ("nombre", {"nombre-propio", "sustantivo"}),
    "Lugar": ("lugar", {"nombre-propio", "sustantivo"}),
    "Tiempo": ("tiempo", {"sustantivo"}),
    "Frase": ("frase", set()),            # una frase entera: cualquier categoría
}
SLOT_RE = re.compile(r"^\{([A-Za-z]+)\}$")


def pattern_tokens(pattern):
    """[(clase, texto)] de una plantilla: ("slot", "Adj"), ("fixed", "很") o ("punct", "？"). Las piezas van
    separadas por « + »; la puntuación final puede ir pegada a la última."""
    out = []
    for raw in (pattern or "").split(" + "):
        raw = raw.strip()
        tail = ""
        while raw and raw[-1] in "？?。！!":
            raw, tail = raw[:-1], raw[-1] + tail
        m = SLOT_RE.match(raw)
        if m:
            out.append(("slot", m.group(1)))
        elif raw:
            out.append(("fixed", raw))
        if tail:
            out.append(("punct", tail))
    return out


def render_pattern(st, eby):
    """HTML de una plantilla: las piezas fijas con su pinyin, los huecos como cajas de color con su nombre."""
    pinyin = {eby[r]["hanzi"]: eby[r].get("pinyin", "") for r in st.get("refs", []) if r in eby}
    parts = []
    for kind, text in pattern_tokens(st.get("pattern")):
        if kind == "slot":
            parts.append(f'<span class="slot slot-{esc(text)}"><span class="py">&nbsp;</span>'
                         f'<span class="hz">{esc(SLOTS.get(text, (text,))[0])}</span></span>')
        elif kind == "fixed":
            parts.append(f'<span class="seg is-fixed"><span class="py">{esc(pinyin.get(text, ""))}</span>'
                         f'<span class="hz">{esc(text)}</span></span>')
        else:
            parts.append(f'<span class="seg"><span class="py"></span><span class="hz">{esc(text)}</span></span>')
    return '<div class="sent pattern">' + '<span class="plus">+</span>'.join(parts) + "</div>"


def han_only(text):
    """Solo los hanzi de un texto (sin puntuación, pinyin ni espacios)."""
    return re.sub(r"[^一-鿿]", "", text or "")


def calque_options(ex, st, sby):
    """[(hanzi, pinyin)] de la frase buena y el calco de una estructura, en orden barajado pero estable."""
    from pypinyin import Style, pinyin
    con = st.get("contrast") or {}
    right = sby.get(con.get("right"))
    opts = []
    if right:
        opts.append((sentence_text(right), " ".join(g["pinyin"] for g in right["segments"] if g.get("pinyin"))))
    if con.get("wrong"):
        hz = con["wrong"]
        opts.append((hz, " ".join(x[0] for x in pinyin(han_only(hz), style=Style.TONE))))
    return sorted(opts, key=lambda o: hashlib.sha1((ex["id"] + o[0]).encode()).hexdigest())


def standalone(e):
    """yes | rare | no | None. YAML lee yes/no sin comillas como booleanos."""
    v = e.get("standalone")
    return {True: "yes", False: "no"}.get(v, v) if v is not None else None


def char_status(e):
    """«palabra», «ligada» o «componente»: cómo se usa un carácter (None si no es un carácter suelto)."""
    if e.get("kind") == "component":
        return "componente"
    if e.get("kind") in ("character", "word") and len(e.get("hanzi") or "") == 1:
        return "ligada" if standalone(e) in ("no", "rare") else "palabra"
    return None


STATUS_TEXT = {"palabra": "Palabra: se usa sola.", "ligada": "Ligada: solo dentro de palabras.",
               "componente": "Componente: solo como parte de otros caracteres; no es una palabra."}


def status_text(e):
    """El «Qué es» de un carácter. Un componente cuyo hanzi también es palabra suelta (口, 女, 月) lo dice, con `as_word`."""
    st = char_status(e)
    w = e.get("as_word")
    if st == "componente" and w:
        return (f"Componente aquí: como parte de otros caracteres. Suelto también es palabra: "
                f"{e.get('hanzi')} {w.get('pinyin') or e.get('pinyin')} «{w.get('es')}».")
    return STATUS_TEXT.get(st)


def free_words_containing(e, entries):
    """Palabras registradas que contienen el hanzi de una entrada ligada."""
    h = e.get("hanzi")
    return [w for w in entries if h and w is not e and w.get("kind") in ("word", "expression")
            and h in (w.get("hanzi") or "")]


def exercise_roles(ex, sentences_by_id, entries_by_id=None):
    """{entry_id: rol} para cada aparición de una entrada en un ejercicio."""
    roles = {}
    group = (entries_by_id or {}).get(ex.get("group"))
    if group:
        roles[group["id"]] = "grupo"
        for m in group.get("members", []):
            roles[m["ref"]] = "contexto"
    for sid in ex.get("reveal", []):
        for seg in sentences_by_id.get(sid, {}).get("segments", []):
            if seg.get("ref"):
                roles.setdefault(seg["ref"], "ejemplo")
    sid = ex.get("sentence")
    if sid:
        for seg in sentences_by_id.get(sid, {}).get("segments", []):
            if seg.get("ref"):
                roles[seg["ref"]] = "contexto"
    for rid in ex.get("refs", []):
        roles.setdefault(rid, "referencia")
    for cid in ex.get("context", []):
        roles[cid] = "contexto"
    for tid in ex.get("targets", []):
        roles[tid] = "objetivo"
    return roles


# ---------------------------------------------------------------- cobertura
#
# Cada entrada y frase declara `use`: para qué la necesita YAGO. Escalera read ⊂ hear ⊂ say, o
# excepción con motivo (`use_reason`): lista explícita (`[read]`, `[hear]`…), `context` (solo dentro
# de frases, sin tarjeta propia) o `drop` (descartada). De ahí se derivan las tarjetas exigidas; lo
# que falta lo lista `plan` y `check` lo convierte en error.

USE_LADDER = {"read": {"read"}, "hear": {"read", "hear"}, "say": {"read", "hear", "say"}}
MODALITIES = {"read", "hear", "say"}
ROLES = {"content", "function"}
CARD_LABELS = {
    "read": "lectura", "listen": "escucha", "produce": "producción", "produce-sentence": "producción en frase",
    "tones": "tonos", "speak": "voz alta", "contrast": "contraste", "recognize": "reconocimiento",
    "pattern": "estructura",
}


def use_modalities(item):
    u = item.get("use")
    if isinstance(u, list):
        return set(u)
    return set(USE_LADDER.get(u, ()))


def use_label(item):
    u = item.get("use")
    return "/".join(u) if isinstance(u, list) else str(u)


def groups_by_member(entries):
    out = {}
    for g in entries:
        if g.get("kind") == "group":
            for m in g.get("members", []):
                out.setdefault(m.get("ref"), []).append(g)
    return out


TONE_PAIR_WORDS = 2      # palabras con tarjeta de tonos por cada pareja de tonos
TONE_PAIRS = [f"{a}-{b}" for a in "1234" for b in "12345"]   # 1-1 … 4-4 y cada tono seguido de neutro (5)


def tone_pair(item):
    """Pareja de tonos de una palabra o expresión de dos sílabas («3-4», «2-5»), por el tono de cita; None si no."""
    if item.get("kind") not in ("word", "expression"):
        return None
    syl = syllable_tones(item.get("hanzi"), item.get("pinyin"))
    if not syl or len(syl) != 2 or any(t == "erhua" for _, t in syl) or syl[0][1] == 5:
        return None
    return f"{syl[0][1]}-{syl[1][1]}"


CHAR_SOUND_MIN_WORDS = 2   # un hanzi sin palabra propia en el mazo que sale en tantas palabras tiene tarjeta de sonido


def char_sound_picks(entries):
    """Hanzi sueltos para asociar con su sílaba (YAGO, 2026-10-06): los que salen en CHAR_SOUND_MIN_WORDS o más palabras
    del mazo para oír o decir y no son ya palabra propia (好 tiene su tarjeta; 学, de 学生 y 学习, no). Crece solo con el
    mazo. {hanzi: {"words": [ids], "readings": [pinyin de cita, sin repetir]}}. Un hanzi que el mazo lee de dos maneras
    (便 pián en 便宜, biàn en 方便) no la tiene: suelto pediría las dos lecturas a la vez, y cada una se aprende en sus
    palabras (`one-meaning-per-card`, YAGO 2026-12-11)."""
    from pypinyin import Style, pinyin as py
    own = {e["hanzi"] for e in entries if e.get("hanzi") and len(e["hanzi"]) == 1 and use_modalities(e)
           and e.get("kind") in ("word", "expression", "character")}
    found, byid = {}, {e["id"]: e.get("hanzi") for e in entries}
    for e in entries:
        if e.get("kind") not in ("word", "expression") or not use_modalities(e) & {"hear", "say"}:
            continue
        chars = [c for c in e.get("hanzi") or "" if "一" <= c <= "鿿"]
        syl = syllable_tones(e.get("hanzi"), e.get("pinyin"))
        if len(chars) < 2 or not syl or len(syl) != len(chars):
            continue
        for ch, (bare, tone) in zip(chars, syl):
            if ch in own or tone == "erhua":
                continue
            cands = [c for c in py(ch, style=Style.TONE, heteronym=True)[0] if strip_tones(c) == bare]
            if not cands:
                continue
            same = [c for c in cands if next((UNMARK[x][1] for x in c if x in UNMARK), 5) == tone]
            reading = (same or cands)[0] if tone != 5 and ch not in "不一" else cands[0]
            item = found.setdefault(ch, {"words": [], "readings": []})
            # Dos sentidos de una palabra (应该 «deber» y «seguramente») son una sola palabra para el hanzi.
            if e["id"] not in item["words"] and e["hanzi"] not in {byid[w] for w in item["words"]}:
                item["words"].append(e["id"])
            if reading not in item["readings"]:
                item["readings"].append(reading)
    return {ch: v for ch, v in found.items() if len(v["words"]) >= CHAR_SOUND_MIN_WORDS and len(v["readings"]) == 1}


def tone_pair_picks(entries):
    """Pista de pronunciación: por cada pareja de tonos, las TONE_PAIR_WORDS palabras de dos sílabas (para oír o
    decir, sin nombres propios) que llevan tarjeta de tonos; primero las que ya la piden por neutro o sandhi, luego
    las de nivel más bajo."""
    levels, eby, cands = hsk_levels(), {e["id"]: e for e in entries}, {}
    for e in entries:
        pair = tone_pair(e) if use_modalities(e) & {"hear", "say"} and pos_of(e) != "nombre-propio" else None
        if pair:
            cands.setdefault(pair, []).append(e)
    picks = set()
    for words in cands.values():
        words.sort(key=lambda e: (not tone_traps(e["hanzi"], e["pinyin"]), level_of(e["id"], eby, {}, levels) or 99,
                                  e["id"]))
        picks |= {e["id"] for e in words[:TONE_PAIR_WORDS]}
    return picks


FORMULA_THEMES = {"saludos", "cortesia"}   # las fórmulas de saludo y cortesía: se entienden sin esfuerzo


def listen_challenge(sentence, eby):
    """Si oír esta frase sirve de algo (YAGO, review 010: «las de oír deben ser desafíos, no lo obvio; no puro
    entender 对不起»). Lo es una frase que mezcla vocabulario, aunque sea corta, como las que dicta la profesora al
    empezar la clase (您贵姓？, 这个人是不是你的朋友？); no lo es una fórmula hecha, toda de expresiones o de palabras
    de saludo y cortesía (谢谢！不客气。). `listen: true | false` en la frase decide a mano, con `listen_reason`."""
    if "listen" in sentence:
        return bool(sentence["listen"])
    refs = [s["ref"] for s in sentence.get("segments", []) if s.get("ref")]
    return not refs or not all(r.startswith("e.") or (eby.get(r) or {}).get("theme") in FORMULA_THEMES for r in refs)


def is_sentence(item):
    """Una frase se reconoce por sus segmentos: su `kind` dice si es fórmula o ejemplo (lote 013), no qué entrada es."""
    return "segments" in item


def plain_example(sentence):
    """Una frase de ejemplo que no gana tarjeta propia: `kind: example` sin `useful: true`."""
    return sentence.get("kind") == "example" and sentence.get("useful") is not True


def useful_hear_only(s):
    """Un ejemplo útil que no se practica para decir y no dice por qué (`useful-say`)."""
    return (s.get("kind") == "example" and s.get("useful") is True and "say" not in use_modalities(s)
            and not s.get("use_reason"))


def oversized_sets(entries):
    """Series (`basis: set`) de más de GROUP_ROWS_MAX miembros: no salen en el reverso de ninguna tarjeta de sus
    miembros (`series-panels`); se parten en series pequeñas que sí salen."""
    return [g for g in entries if g.get("kind") == "group" and g.get("basis") == "set"
            and len(g.get("members", [])) > GROUP_ROWS_MAX and not g.get("accept_long")]


def required_cards(item, groups_of, tone_picks=frozenset(), eby=None):
    """Tarjetas que exige una entrada o frase según su `use`, su tipo y su rol. `tone_picks`: las palabras elegidas
    para cubrir las parejas de tonos (tone_pair_picks); `eby`, las entradas, para saber si una frase es una fórmula."""
    kind, mods, req = item.get("kind"), use_modalities(item), set()
    if is_sentence(item) and plain_example(item):
        # Solo las fórmulas tienen tarjetas por sí mismas (`cards-for-formulas-only`): un ejemplo va de ejemplo en el
        # reverso de sus palabras, en el cuaderno y en la escucha de fondo. Gana las de su `use` si se marca
        # `useful: true` (sirve por sí solo en la vida real, con `useful_reason`); oírlo, si se decidió a mano
        # (`listen: true`). Una frase de clase que sirve de dictado (mezcla vocabulario) conserva su tarjeta de oír
        # aunque sea un ejemplo (`class-dictations`, docs/goal.md): la de decir sí sobra.
        if item.get("listen") is True:
            req.add("listen")
        elif ("listen" not in item and "hear" in mods and listen_challenge(item, eby or {})
              and (item.get("source") or {}).get("origin") in CLASS_ORIGINS):
            req.add("listen")
        return req
    if is_sentence(item):                               # frase (su `kind` es fórmula o ejemplo, no un tipo de entrada)
        # Oír una frase que ya se practica para decir, solo si es de clase (YAGO, review 011): al girar la de decir ya
        # suena, pero descifrarla sin saber qué dice es otro ejercicio, el de los dictados de la profesora.
        if "hear" in mods and listen_challenge(item, eby or {}) and (
                "say" not in mods or "listen" in item or (item.get("source") or {}).get("origin") in CLASS_ORIGINS):
            req.add("listen")
        if "say" in mods:
            req.add("produce")
    elif kind in ("word", "expression"):
        if "read" in mods:
            req.add("read")
        if "hear" in mods:
            req.add("listen")
        if "say" in mods:
            req.add("produce-sentence" if item.get("role") == "function" else "produce")
        if mods & {"hear", "say"} and (tone_traps(item.get("hanzi"), item.get("pinyin")) or item.get("id") in tone_picks):
            req.add("tones")
    elif kind in ("character", "component"):
        in_contrast = any(g.get("basis") in ("visual", "homophone", "soundalike") for g in groups_of.get(item.get("id"), []))
        if mods and not in_contrast:
            req.add("recognize")
    elif kind == "structure":
        if mods & {"hear", "say"}:
            req.add("pattern")
    elif kind == "pronunciation":
        # Se practica de oído, nunca como teoría (docs/goal.md, «El pinyin por delante»): decirla no pide tarjeta
        # de regla.
        if mods & {"hear", "say"}:
            req.add("listen")
    if mods:
        for g in groups_of.get(item.get("id"), []):
            if g.get("basis") in ("visual", "homophone", "soundalike"):
                req.add("contrast")
    return req


def satisfied(ex):
    """Qué exigencias cubre un ejercicio para cada uno de sus objetivos."""
    t, audio = ex.get("type"), (ex.get("prompt") or {}).get("audio")
    return {
        "read": {"read", "recognize"},
        "listen": {"listen"},
        "tones": {"tones", "listen"} if audio else {"tones"},
        "produce": {"produce"},
        "derive": {"produce"},
        "cloze": {"produce", "produce-sentence"},
        "speak": {"speak"},
        "contrast": {"contrast", "recognize"},
        "components": {"recognize"},
        "nuance": {"nuance"},          # matiz o confusión concreta: nunca exigido, lo pide YAGO en el review
        "pattern": {"pattern"},        # elegir entre la frase buena y su calco
        "comprehension": {"comprehension"},   # leer un texto corto y responder: nunca exigido, a mano
        "charsound": set(),            # un hanzi suelto y su sílaba: lo exige char_sound_picks, no las entradas
        "compose": {"compose"},        # construir con unas palabras en una escena: nunca exigido, a mano
    }.get(t, set())


def coverage(entries, sentences, exercises):
    """[(elemento, exigidas, cubiertas)] para cada entrada (salvo grupos) y frase."""
    groups_of = groups_by_member(entries)
    have = {}
    for ex in exercises:
        for tid in ex.get("targets", []):
            have.setdefault(tid, set()).update(satisfied(ex))
    picks, eby = tone_pair_picks(entries), {e["id"]: e for e in entries}
    return [(it, required_cards(it, groups_of, picks, eby), have.get(it["id"], set()))
            for it in entries + sentences if it.get("kind") != "group"]


def osmosis_gaps(entries, sentences):
    """Palabras `say` o `context` que no aparecen en ninguna frase. Las expresiones no: ya son frases."""
    in_sentence = {seg.get("ref") for s in sentences for seg in s.get("segments", [])}
    return [e for e in entries if e.get("kind") == "word"
            and ("say" in use_modalities(e) or e.get("use") == "context") and e["id"] not in in_sentence]


def cmd_lookup(queries):
    """Una o varias búsquedas con una sola carga del mazo (cargarlo es lo lento: unos 20 s)."""
    queries = [queries] if isinstance(queries, str) else list(queries)
    data = load()
    rc = 0
    for q in queries:
        if len(queries) > 1:
            print(f"\n===== {q}")
        rc = _lookup_one(q, *data) or rc
    return rc


def _lookup_one(query, entries, sentences, exercises):
    sby = {s["id"]: s for s in sentences}
    eby = {e["id"]: e for e in entries}
    # El código de una tarjeta (#K7Q2M, el de su cabecera): qué ejercicio es y qué pregunta.
    code = query.strip().lstrip("#").upper()
    by_code = {card_code(ex["id"]): ex for ex in exercises}
    if len(code) == CODE_LEN and code in by_code:
        ex = by_code[code]
        print(f"#{code} → [{ex['id']}] {ex['type']} · tema: {ex.get('theme')} · objetivos: {', '.join(ex.get('targets', []))}")
        print(f"  consigna: {(ex.get('prompt') or {}).get('text', '')}")
        return 0
    q = unicodedata.normalize("NFC", query.strip().lower())
    q_marked = compact(numeric_to_marked(q)) if re.search(r"[a-z][1-5]", q) else compact(q)
    q_plain = compact(strip_tones(q_marked))

    def matches(e):
        if q in (e.get("hanzi") or "") or q == e.get("id"):
            return True
        py = compact(e.get("pinyin") or "")
        if py and (q_marked == py or q_plain == strip_tones(py)):
            return True
        text = " ".join(str(v) for v in (e.get("meaning") or {}).values())
        text += " " + (e.get("title") or "")
        return bool(q) and q in text.lower()

    found = [e for e in entries if matches(e)]
    if not found:
        print(f"Sin entradas para «{query}».")
    for e in found:
        print(f"\n[{e['id']}] {e['kind']}  {e.get('hanzi', e.get('title', ''))}  {e.get('pinyin', '')}")
        if e.get("meaning"):
            print("  " + " | ".join(f"{k}: {v}" for k, v in e["meaning"].items()))
        if e.get("use") or e.get("theme"):
            print(f"  use: {use_label(e)}" + (f" ({e['use_reason']})" if e.get("use_reason") else "")
                  + (f" · {e['role']}" if e.get("role") else "") + f" · tema: {e.get('theme')}")
        if standalone(e):
            print(f"  se usa solo: {standalone(e)}")
            if standalone(e) != "yes":
                print("  aparece en: " + (", ".join(w["hanzi"] for w in free_words_containing(e, entries))
                                          or "ninguna palabra registrada"))
        if e.get("relations"):
            print("  relaciones: " + ", ".join(e["relations"]))
        if e.get("kind") == "group":
            print(f"  {e.get('basis')}: {e.get('explanation', '')}")
            for m in e.get("members", []):
                print(f"    {eby.get(m['ref'], {}).get('hanzi', m['ref'])}  {m.get('cue', '')}")
        groups = [g for g in entries if g.get("kind") == "group"
                  and any(m["ref"] == e["id"] for m in g.get("members", []))]
        if groups:
            print("  grupos: " + ", ".join(f"{g['id']} ({g.get('basis')})" for g in groups))
        for c in e.get("comments", []):
            print(f"  comentario ({c.get('kind')}, {'privado' if c.get('private', True) else 'público'}): {c.get('text')}")
        rows = [(ex["type"], ex["id"], exercise_roles(ex, sby, eby)[e["id"]])
                for ex in exercises if e["id"] in exercise_roles(ex, sby, eby)]
        for t, xid, role in sorted(rows):
            print(f"  {t:8} {xid:28} {role}")
        uses = [s["id"] for s in sentences if any(seg.get("ref") == e["id"] for seg in s["segments"])]
        if uses:
            print("  frases: " + ", ".join(uses))
    # El desván: lo que no entró, con su contexto.
    for a in load_attic():
        text = " ".join([a.get("hanzi") or "", (a.get("meaning") or {}).get("es", "")] + a.get("links", []))
        py = compact(a.get("pinyin") or "")
        if (q and q in text.lower()) or (py and (q_marked == py or q_plain == strip_tones(py))):
            print(f"\n[desván {a['id']}] {a['hanzi']}  {a.get('pinyin', '')}  {a['meaning'].get('es', '')} · "
                  f"tema: {a.get('theme')} · despierta con: {', '.join(a.get('links', []))}")
            print(f"  no entró: {a.get('reason')}")
            for n in a.get("notes", []):
                print(f"  nota: {n.get('text')}")
    # Palabras de frases aún no registradas que coinciden.
    loose = {f"{seg['text']} {seg.get('pinyin', '')}".strip() for s in sentences for seg in s["segments"]
             if not seg.get("ref") and seg.get("pinyin") and q and
             (q in seg["text"] or q_plain == compact(strip_tones(seg["pinyin"])))}
    if loose:
        print("\nEn frases, sin entrada: " + ", ".join(sorted(loose)))


PRIMARY = {"read": "lectura", "listen": "escucha", "tones": "tonos", "produce": "producción",
           "derive": "producción", "cloze": "producción", "speak": "voz alta", "contrast": "contraste",
           "components": "componentes", "nuance": "matiz", "pattern": "estructura", "comprehension": "comprensión",
           "charsound": "sonido del hanzi", "compose": "construir"}
GENERATED = "<!-- Generado por `anki.py notebook` desde 3-data/. No editar: se rehace en cada lote. -->"
REVIEW_HEADER = ("<!-- REVIEW: para opinar. Debajo de cada punto hay una línea «>»: escribe lo que quieras (sí, no, "
                 "un matiz, una duda, una frase, una corrección). Lo que escribas entra en el siguiente lote; lo que "
                 "dejes vacío se queda como está. Puedes añadir puntos al final. El log completo del lote está en "
                 "2-digests/summary-{batch}.md. -->")
LOG_HEADER = ("<!-- LOG del lote: qué entró, qué no y por qué, correcciones y reorganizaciones. Histórico: no se "
              "reescribe; los cambios posteriores se añaden al final. Para opinar: el review del inbox. -->")


LEVEL_PASS = 0.8     # un nivel se da por superado con el 80 % de su vocabulario (más el juicio sobre las estructuras)


THEORY = DATA / "theory.yaml"
HANZI_NOTES = DATA / "hanzi.yaml"         # el porqué de cada carácter del mazo y qué significa cada pieza (cuaderno web)
ATTIC = DATA / "attic.yaml"


def load_attic():
    """El desván (3-data/attic.yaml): lo que no entró (avanzado o poco conectado), con todo su contexto, esperando a
    que algo de un lote lo despierte. No genera tarjetas ni se exporta."""
    if not ATTIC.exists():
        return []
    return (yaml.safe_load(ATTIC.read_text(encoding="utf-8")) or {}).get("items", []) or []


ATTIC_NEAR = 0.6     # a partir del 60 % de un nivel, lo que espera de ese nivel en el desván se propone para cerrarlo


def attic_link_hits(link, hanzi):
    """Un enlace de un solo hanzi solo despierta con esa palabra exacta (猫 no despierta con 小猫, 进 no con 请进); uno
    de varios, también dentro de otra palabra (颜色 despierta con 颜色好看)."""
    return bool(link) and (link == hanzi if len(link) == 1 else link in hanzi)


def attic_awake(attic, new_entries, entries=None, snoozed_for=None):
    """[(elemento, motivo)]: lo del desván que despierta en un lote, por tres vías deterministas:
    1. una entrada nueva del lote es uno de sus `links` (ver attic_link_hits);
    2. una entrada nueva contiene su hanzi (日 despierta con 生日);
    3. su nivel está a punto de cerrarse: el mazo cubre ya el ATTIC_NEAR de ese nivel (lo que espera ayuda a cerrarlo).
    `snooze: <lote>` (con `snooze_reason`) lo deja dormir en ese lote: se decidió que aún no, y queda escrito."""
    levels = hsk_levels()
    near = {lv for lv, have, total in level_coverage(entries)
            if have / total >= ATTIC_NEAR} if entries is not None else set()
    out = []
    for a in attic:
        if snoozed_for and a.get("snooze") == snoozed_for:
            continue
        why = None
        for e in new_entries:
            h = e.get("hanzi") or ""
            hit = next((l for l in a.get("links", []) if h and attic_link_hits(l, h)), None)
            if hit:
                why = f"llega {h}"
                break
            if h and a.get("hanzi") and len(h) > len(a["hanzi"]) and a["hanzi"] in h:
                why = f"{h} contiene {a['hanzi']}"
                break
        lv = levels.get(a.get("hanzi")) or a.get("level")
        if not why and lv in near:
            why = f"el HSK {lv} ya pasa del {int(ATTIC_NEAR * 100)} %"
        if why:
            out.append((a, why))
    return out


def batch_attic_awake(batch):
    """Lo que despierta en un lote con sus entradas nuevas (las que llevan source.batch de ese lote)."""
    entries, _, _ = load()
    new = [e for e in entries if (e.get("source") or {}).get("batch") == batch]
    return attic_awake(load_attic(), new, entries, snoozed_for=batch)


def attic_rules(attic, entries, errors, warnings):
    """Cada elemento del desván, completo; nada que ya esté en el mazo."""
    levels = hsk_levels()
    in_deck = {e.get("hanzi") for e in entries if e.get("hanzi")}
    seen = set()
    hanzi_seen = set()
    for a in attic:
        aid = a.get("id") or f"{a.get('hanzi')}"
        if aid in seen:
            errors.append(f"attic.yaml: {aid} repetido")
        seen.add(aid)
        if a.get("hanzi") in hanzi_seen:
            errors.append(f"attic.yaml: {a.get('hanzi')} está dos veces: junta sus notas en un solo elemento")
        hanzi_seen.add(a.get("hanzi"))
        if a.get("snooze") and not a.get("snooze_reason"):
            errors.append(f"attic.yaml: {aid} con snooze sin snooze_reason")
        for c in a.get("notes", []):
            if c.get("text") and (c["text"][:1].islower() or c["text"].rstrip()[-1:] not in ".!?»)"):
                warnings.append(f"attic.yaml: {aid}: nota mal redactada (mayúscula y punto): «{c['text'][:40]}»")
        for f in ("id", "hanzi", "pinyin", "theme", "reason", "source"):
            if not a.get(f):
                errors.append(f"attic.yaml: {aid} sin {f}")
        if not (a.get("meaning") or {}).get("es"):
            errors.append(f"attic.yaml: {aid} sin meaning.es")
        if not a.get("links"):
            errors.append(f"attic.yaml: {aid} sin links (qué palabras lo despiertan)")
        if not levels.get(a.get("hanzi")) and not a.get("level"):
            errors.append(f"attic.yaml: {aid} no está en la lista del HSK: pon level y level_reason")
        if a.get("hanzi") in in_deck:
            warnings.append(f"attic.yaml: {aid} ({a.get('hanzi')}) ya está en el mazo: bórralo del desván")


def load_theory():
    """Términos de teoría (3-data/theory.yaml): se leen en el cuaderno; no generan tarjetas."""
    if not THEORY.exists():
        return []
    return (yaml.safe_load(THEORY.read_text(encoding="utf-8")) or {}).get("terms", [])



# ---------------------------------------------------------------- ajustes del flujo
#
# settings/pipeline.json: cada norma del flujo de un lote como un ajuste (la fuente única de la página de ajustes y de
# las instrucciones del agente). docs/norms.md la refleja en tablas. El código lee los valores del orden de las nuevas
# y `back-by-card-kind` (`setting`); de los demás, `check` solo comprueba que el archivo está bien formado y que
# coincide con docs/norms.md.

SETTINGS = ROOT / "settings" / "pipeline.json"
NORMS_DOC = ROOT / "docs" / "norms.md"
SETTING_TYPES = ("toggle", "choice", "number", "order")


def load_settings():
    """settings/pipeline.json, o {} si no existe."""
    return json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}


def validate_settings(data=None, norms_text=None):
    """(errores, avisos) de settings/pipeline.json. Errores: un id repetido, un grupo o un tipo que no existe, un
    valor que su tipo no admite, una frase para las instrucciones que falta. Avisos: una norma de docs/norms.md que no
    está en el archivo, o al revés."""
    data = load_settings() if data is None else data
    if not data:
        return [], []
    errors, warnings = [], []
    where = "settings/pipeline.json"
    groups = {g.get("id") for g in data.get("groups") or []}
    seen = set()
    for s in data.get("settings") or []:
        sid, kind, value, frag = s.get("id"), s.get("type"), s.get("value"), s.get("promptFragment") or {}
        if sid in seen:
            errors.append(f"{where}: {sid} repetido")
        seen.add(sid)
        if s.get("group") not in groups:
            errors.append(f"{where}: {sid}: el grupo {s.get('group')} no existe")
        if kind not in SETTING_TYPES:
            errors.append(f"{where}: {sid}: tipo «{kind}» desconocido")
            continue
        for field in ("title", "explain", "enforcedBy"):
            if not s.get(field):
                errors.append(f"{where}: {sid}: falta `{field}`")
        if kind == "toggle":
            if not isinstance(value, bool):
                errors.append(f"{where}: {sid}: un interruptor vale true o false")
            keys = {"true", "false"}
        elif kind == "choice":
            options = [o.get("value") for o in s.get("options") or []]
            if value not in options or s.get("default") not in options:
                errors.append(f"{where}: {sid}: `value` y `default` tienen que ser una de sus opciones")
            keys = set(options)
        elif kind == "number":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                errors.append(f"{where}: {sid}: un número vale un número")
            keys = {"*"}
        else:
            items = [i.get("value") for i in s.get("items") or []]
            if sorted(value or []) != sorted(items):
                errors.append(f"{where}: {sid}: `value` tiene que ordenar exactamente sus `items`")
            keys = {"*"}
        missing = sorted(k for k in keys if not frag.get(k))
        if missing:
            errors.append(f"{where}: {sid}: falta la frase para las instrucciones (`promptFragment`) de {', '.join(missing)}")
    if norms_text is None:
        norms_text = NORMS_DOC.read_text(encoding="utf-8") if NORMS_DOC.exists() else ""
    in_norms = set(re.findall(r"^\| `([a-z0-9-]+)` \|", norms_text, re.M))
    for sid in sorted(in_norms - seen):
        warnings.append(f"docs/norms.md: {sid} no está en {where} (docs/norms.md lo refleja)")
    for sid in sorted(seen - in_norms):
        warnings.append(f"{where}: {sid} no tiene su fila en docs/norms.md")
    return errors, warnings


# ---------------------------------------------------------------- lecciones
#
# Un libro de texto hecho con lo que ya está en el mazo (3-data/lessons.yaml): unidades por tipo de idea, apartados y
# lecciones, cada una con su explicación corta y sus ejemplos del mazo. No son tarjetas. Lo que se calcula no se
# escribe: el nivel de una lección es el más alto de sus entradas clave (`key`, por `level_of`), el orden del libro es
# nivel, unidad y posición dentro de la unidad, y sus tarjetas especiales (calco, matiz, construir, comprensión) salen
# de lo que comparten con ella. Ver docs/design.md, «Lecciones».

LESSONS = DATA / "lessons.yaml"
LESSON_CARD_TYPES = ("pattern", "nuance", "compose", "comprehension")   # las tarjetas especiales, en este orden
LESSON_LANGS = ("es", "en")
LESSON_URL = "https://infraphysics.net/side-quests/chinese/notebook#leccion="
MUSEUM_URL = "https://infraphysics.net/side-quests/chinese/notebook#museo="
# Enlaces implícitos al cuaderno (interruptor `card-links-notebook`): en el reverso, cada palabra, carácter o pieza del
# mazo lleva a su ficha (#e=<entrada>, #e=c:<carácter>, #e=p:<pieza>) y la traducción de una frase, a la suya
# (#e=f:<frase>). Las rutas son las del cuaderno web (su `openEntry`).
NOTEBOOK_URL = "https://infraphysics.net/side-quests/chinese/notebook#e="
NOTEBOOK_LINKS = True
# Cuánto comparte una tarjeta con una lección, de lo más concreto a lo menos: la lección la nombra (`cards`), practica
# una de sus estructuras, uno de sus grupos, una de sus entradas clave, una de sus frases, una de sus demás entradas.
LESSON_MATCH = {"named": 6, "structure": 5, "group": 4, "key": 3, "example": 2, "entry": 1}
LESSON_PRACTICE_MIN = LESSON_MATCH["example"]   # desde aquí, una tarjeta especial practica la lección
LESSONS_FLAT_MAX = 10       # más lecciones sin apartados en una unidad: se parte (`lessons-balance`)
# Lecciones v2 (interruptor `lesson-question`, 2026-12-11): una lección con `question` parte de una pregunta concreta y
# se escribe como modelo, partes y trampa, sin `body`. Cuántas partes y cuántas líneas lleva cada bloque.
LESSON_PARTS = (2, 6)
LESSON_LINES = {"model": (1, 3), "text": (1, 3), "trap": (1, 2)}
LESSON_STYLE = [   # (patrón, qué evitar): avisos de estilo en los textos de las lecciones
    (re.compile(r"[—–]"), "una raya (— o –); usar coma, dos puntos o punto"),
    (re.compile(r"→|←|->|<-|=>"), "una flecha; decirlo con palabras"),
    (re.compile(r", (no|not) (un|una|el|la|los|las|lo|a|an|the)\b", re.I), "la forma «X, no Y»; decir lo que es"),
    (re.compile(r"\bno\b[^.;:]*, sino\b|\brather than\b", re.I), "la forma «no X, sino Y»; decir lo que es"),
    (re.compile(r"我叫[^…，。,.\s]|\b[Mm]e llamo [A-ZÁÉÍÓÚ]|\b[Mm]y name is [A-Z]"),
     "un nombre como si fuera el del que aprende; para presentarse, «我叫…» o un nombre inventado en tercera persona"),
]


def load_lessons():
    """{units, lessons, gaps} de 3-data/lessons.yaml, o vacío si no existe."""
    if not LESSONS.exists():
        return {"bands": [], "units": [], "lessons": [], "gaps": []}
    data = yaml.safe_load(LESSONS.read_text(encoding="utf-8")) or {}
    return {k: data.get(k) or [] for k in ("bands", "units", "lessons", "gaps")}


def lesson_sets(les, eby):
    """Lo que una tarjeta puede compartir con la lección, de lo más concreto a lo menos: [(fuerza, ids)]."""
    sents = set(les.get("examples") or []) | {s for st in les.get("structures") or []
                                               for s in (eby.get(st) or {}).get("examples") or []}
    return [(LESSON_MATCH[kind], set(ids or [])) for kind, ids in (
        ("structure", les.get("structures")), ("group", les.get("groups")), ("key", les.get("key")),
        ("example", sents), ("entry", les.get("entries")))]


def lesson_match(ex, les, eby, sets=None):
    """Cuánto comparte la tarjeta `ex` con la lección `les` (LESSON_MATCH), 0 si nada. `sets`: los de lesson_sets,
    si ya están calculados."""
    if ex.get("id") in (les.get("cards") or []):
        return LESSON_MATCH["named"]
    hit = set(ex.get("targets") or []) | set(ex.get("refs") or []) | {ex.get("group"), ex.get("sentence")}
    for score, ids in sets or lesson_sets(les, eby):
        if hit & ids:
            return score
    return 0


def lesson_levels(lessons, eby, sby, levels):
    """{lección: (nivel, estimado, porqué)}: el más alto de sus entradas clave, o `level_override` con su motivo."""
    out = {}
    for les in lessons:
        if les.get("level_override"):
            lv = int(les["level_override"])
            out[les["id"]] = (lv, True, f"Nivel {lv}: {str(les.get('level_reason') or '').rstrip('.')}.")
            continue
        lv = []
        for k in les.get("key") or []:
            e = eby.get(k) or {}
            if (e.get("hanzi") or e.get("pattern") or k) in [h for _, h, _ in lv]:
                continue
            lv.append((level_of(k, eby, sby, levels) or 0, e.get("hanzi") or e.get("pattern") or k,
                       e.get("kind") not in ("structure", "pronunciation", "group") and level_estimated(e, levels)))
        level = max((v for v, _, _ in lv), default=0) or None
        top = [x for x in lv if x[0] == level]
        estimated = bool(top) and all(est for _, _, est in top)
        why = f"{'Nivel' if estimated else 'HSK'} {level}: lo fija {top[0][1]}" if top else "sin nivel"
        if len(lv) > 1:
            why += " (" + ", ".join(f"{h} {'nivel' if est else 'HSK'} {v}"
                                    for v, h, est in sorted(lv, key=lambda t: -t[0])) + ")"
        out[les["id"]] = (level, estimated, why)
    return out


def lesson_book_order(data, lv):
    """{lección: puesto en el libro}: nivel, luego unidad, luego su posición en la unidad."""
    unit_pos = {u["id"]: n for n, u in enumerate(data["units"], 1)}
    ranked = sorted(data["lessons"], key=lambda les: (lv[les["id"]][0] or 99, unit_pos.get(les.get("unit"), 99),
                                                      les.get("order") or 0))
    return {les["id"]: n for n, les in enumerate(ranked, 1)}


_LESSON_CACHE = {}
# Unidades que no salen en el panel «Lección» del reverso (`lesson-panel`, 2026-12-04): la de los sonidos habla del
# tono y de las sílabas en general, y casando por las sílabas de una palabra tapaba la lección que de verdad la explica.
# Sigue en la web, en el libro.
LESSON_PANEL_SKIP_UNITS = {"u.sounds"}


def card_lesson(ex, eby, sby=None):
    """La lección de una tarjeta, una sola (la más concreta; a igualdad, la que el libro pone antes), o None. Para el
    panel «Lección» del reverso; las unidades de LESSON_PANEL_SKIP_UNITS no cuentan. Se calcula una vez por
    diccionario de entradas."""
    ctx = _LESSON_CACHE.get(id(eby))
    if not ctx or ctx[0] is not eby:
        data = load_lessons()
        lv = lesson_levels(data["lessons"], eby, sby or {}, hsk_levels())
        ctx = (eby, [(les, lesson_sets(les, eby)) for les in data["lessons"]
                     if les.get("unit") not in LESSON_PANEL_SKIP_UNITS], lesson_book_order(data, lv))
        _LESSON_CACHE.clear()
        _LESSON_CACHE[id(eby)] = ctx
    _, lessons, book = ctx
    best = max(((lesson_match(ex, les, eby, sets), -book[les["id"]], les) for les, sets in lessons),
               key=lambda t: t[:2], default=(0, 0, None))
    return best[2] if best[0] else None


def lesson_panel(ex, eby, sby, lang="es"):
    """«Lección»: el título y la pregunta (o, sin ella, la idea) de la lección de la tarjeta, con el enlace a la
    lección entera en la web."""
    les = card_lesson(ex, eby, sby)
    if not les:
        return ""
    title = (les.get("title") or {}).get(lang) or (les.get("title") or {}).get("es") or ""
    # Una lección v2 se presenta por su pregunta; las demás, por su idea en una línea.
    head = les.get("question") or les.get("one_line") or {}
    line = head.get(lang) or head.get("es") or ""
    url = LESSON_URL + urllib.parse.quote(les["id"], safe=".-")
    return (f'<h4><a href="{esc(url)}">Lección · {esc(title)}</a></h4><p>{esc(line)}</p>'
            f'<p class="note-more"><a href="{esc(url)}">Ver la lección</a></p>')


def museum_link(hz):
    """El enlace al museo de mnemotecnias de la web, en la entrada de ese hanzi."""
    return MUSEUM_URL + urllib.parse.quote(hz or "", safe="")


COMMENT_BY = {"yago": "tuya", "agent": "del agente"}       # quién escribió un comentario (`by`) y su marca
MNEMONIC_AIM = {"shape": "Para recordar la forma", "meaning": "Para recordar el significado"}   # `aim` de una mnemotecnia


def by_mark(by):
    """La marca discreta de quién lo escribió (interruptor `provenance-mark`): «tuya» en lo que escribió él; lo del
    agente va sin marca (YAGO, 2026-12-01: «las del agente, tal cual, sin añadir by the agent»)."""
    return f' <span class="by by--yago">{COMMENT_BY["yago"]}</span>' if by == "yago" else ""


def mnemonic_kind(c):
    """La clase del panel de una mnemotecnia: la suya, en su panel verde hondo (`note--mine`); la del agente, la de
    siempre."""
    return "mnemonic mine" if c.get("by") == "yago" else "mnemonic"


def mnemonic_title(c, hz, py=""):
    """El título de un panel de mnemotecnia según su `aim`: la forma (sus piezas, su aspecto) o el significado (un
    truco sobre el sentido o el sonido)."""
    head = MNEMONIC_AIM.get(c.get("aim"), "Mnemotecnia")
    return " · ".join(x for x in (head, f"{hz} {py}".strip()) if x)


def comment_provenance_problems(items):
    """(errores, avisos): todo comentario dice quién lo escribió (`by`: yago o agent) y toda mnemotecnia a qué apunta
    (`aim`: shape o meaning); un comentario con `original` lo escribió él."""
    errors, warnings = [], []
    for it in items:
        for c in it.get("comments", []):
            if c.get("by") not in COMMENT_BY:
                errors.append(f"{it['id']}: comentario sin `by` (yago o agent): «{(c.get('text') or '')[:40]}»")
            elif c.get("original") and c["by"] != "yago":
                warnings.append(f"{it['id']}: comentario con `original` (lo escribió él) y `by: {c['by']}`")
            if "text_en" in c and not (isinstance(c["text_en"], str) and c["text_en"].strip()):
                errors.append(f"{it['id']}: `text_en` es la versión en inglés del comentario, un texto")
            if (c.get("kind") == "mnemonic" and c.get("by") == "yago" and c.get("private", True) is False
                    and not c.get("text_en")):
                warnings.append(f"{it['id']}: mnemotecnia suya sin `text_en` (la web en inglés la necesita)")
            if c.get("kind") == "mnemonic" and c.get("aim") not in MNEMONIC_AIM:
                errors.append(f"{it['id']}: mnemotecnia sin `aim` (shape o meaning): «{(c.get('text') or '')[:40]}»")
    return errors, warnings


def museum_note(title, body_html, hz, by=None):
    """Un panel de mnemotecnia con el título enlazado al museo y, al final, un «Ver en el museo» discreto. El panel
    entero no es un enlace: en Anki del móvil, eso impide seleccionar el texto. `by`: quién la escribió."""
    url = esc(museum_link(hz))
    return (f'<h4><a href="{url}">{esc(title)}</a>{by_mark(by)}</h4>{body_html}'
            f'<p class="note-more"><a href="{url}">Ver en el museo</a></p>')


# ---------------------------------------------------------------- enlaces al cuaderno

def notebook_link(key, kind=None):
    """La dirección de una ficha del cuaderno web: una entrada (`kind` None), un carácter (c), una pieza (p) o una
    frase (f)."""
    return NOTEBOOK_URL + urllib.parse.quote(f"{kind}:{key}" if kind else key, safe=".-_:")


_NB_KIND_RANK = {"word": 0, "expression": 1, "character": 2, "component": 3}
_NB_CACHE = {}


def notebook_index(eby):
    """Lo que el cuaderno tiene ficha, como lo exporta `export_dictionary`: hanzi → ids de entrada (la principal
    primero: palabra, expresión, carácter, componente; a igualdad, la que va antes en los datos), los caracteres del
    mazo, las piezas de esos caracteres que no son carácter del mazo, y el largo máximo de una entrada."""
    key = (id(eby), len(eby))
    if key in _NB_CACHE:
        return _NB_CACHE[key][1]
    entries = [e for e in eby.values() if e.get("use") != "drop" and e.get("hanzi")
               and e.get("kind") not in ("group", "structure", "pronunciation")]
    words = {}
    for n, e in sorted(enumerate(entries), key=lambda x: (_NB_KIND_RANK.get(x[1].get("kind"), 9), x[0])):
        words.setdefault(e["hanzi"], []).append(e["id"])
    chars = {c for e in entries for c in e["hanzi"] if "一" <= c <= "鿿"}     # las claves de `deck_chars`
    db, pieces = hanzi_db(), set()
    for ch in chars:
        d = db.get(ch) or {}
        et = d.get("etymology") or {}
        pieces.update(pieces_of(d.get("decomposition")))
        pieces.update(x for x in (et.get("semantic"), et.get("phonetic")) if x)
    out = (words, chars, pieces - chars, max((len(h) for h in words), default=1))
    _NB_CACHE.clear()
    _NB_CACHE[key] = (eby, out)          # con el diccionario: su id no se reutiliza mientras esté aquí
    return out


def notebook_hints(ex, eby, sby, sids=()):
    """hanzi → id de entrada con el sentido de esta tarjeta: sus objetivos y su contexto, y lo que señalan los trozos de
    sus frases (`ref`). Así 会 lleva a «saber hacer» o a «reunión» según la tarjeta."""
    hints = {}
    for t in list(ex.get("targets", [])) + list(ex.get("context", [])):
        if (e := eby.get(t)) and e.get("hanzi"):
            hints.setdefault(e["hanzi"], t)
    ids = [ex.get("sentence")] + list(ex.get("targets", [])) + list(ex.get("reveal", [])) + list(ex.get("also", [])) + list(sids)
    for sid in ids:
        for g in (sby.get(sid) or {}).get("segments", []):
            if g.get("ref") in eby and g.get("text"):
                hints.setdefault(g["text"], g["ref"])
    return hints


_NB_UNIT = re.compile(r'(<span class="t[1-5]">[㐀-鿿]</span>)|(<[^>]+>)|(&#?\w+;)|([㐀-鿿])|([^<&㐀-鿿]+|&)')
_NB_HZ = re.compile(r"[㐀-鿿]")


def notebook_links(html_text, eby, hints=None):
    """El HTML de un reverso con cada palabra, carácter o pieza del mazo enlazada a su ficha del cuaderno, con el
    aspecto del texto (`a.nb`). Va al final, sobre el HTML ya coloreado: un hanzi en su color sigue en su color. Las
    palabras se reconocen de izquierda a derecha, la más larga primero; lo que ya es un enlace, un guion o un estilo
    se deja como está."""
    if not NOTEBOOK_LINKS or not html_text:
        return html_text
    words, chars, pieces, longest = notebook_index(eby)
    hints = {h: i for h, i in (hints or {}).items() if h in words and i in words[h]}
    out, run, skip = [], [], 0

    def target(i):
        for n in range(min(longest, len(run) - i), 0, -1):
            w = "".join(ch for _, ch in run[i:i + n])
            if w in words:
                return n, notebook_link(hints.get(w) or words[w][0])
        ch = run[i][1]
        return 1, (notebook_link(ch, "c") if ch in chars else notebook_link(ch, "p") if ch in pieces else None)

    def flush():
        i = 0
        while i < len(run):
            n, url = target(i)
            frag = "".join(f for f, _ in run[i:i + n])
            out.append(f'<a class="nb" href="{esc(url)}">{frag}</a>' if url else frag)
            i += n
        run.clear()

    for m in _NB_UNIT.finditer(html_text):
        span, tag, ent, hz, text = m.groups()
        if (span or hz) and not skip:
            run.append((m.group(0), _NB_HZ.search(m.group(0)).group(0)))
            continue
        flush()
        if tag:
            low = tag.lower()
            if re.match(r"<(a|script|style)[\s>]", low):
                skip += 1
            elif re.match(r"</(a|script|style)\s*>", low):
                skip = max(0, skip - 1)
        out.append(m.group(0))
    flush()
    return "".join(out)


def sentence_tr(s, lang, text=None, cls=""):
    """La traducción de una frase bajo ella (o `text`, lo que la tarjeta dice de ella), enlazada a la frase en el
    cuaderno (`card-links-notebook`)."""
    text = esc((s.get("translation") or {}).get(lang) if text is None else text)
    div = f'<div class="{cls}">' if cls else "<div>"
    if NOTEBOOK_LINKS and text and s.get("use") != "drop":
        return f'{div}<a class="nb" href="{esc(notebook_link(s["id"], "f"))}">{text}</a></div>'
    return f"{div}{text}</div>"


def lesson_book(data, entries, sentences, exercises):
    """Las lecciones con lo calculado: nivel y su porqué, orden del libro, tarjetas que las entrenan y sus tarjetas
    especiales; las unidades con sus apartados; y el índice de cada entrada, frase y tarjeta especial a sus
    lecciones. Devuelve (unidades, lecciones, índice)."""
    eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
    lv = lesson_levels(data["lessons"], eby, sby, hsk_levels())
    book = lesson_book_order(data, lv)
    unit_pos = {u["id"]: n for n, u in enumerate(data["units"], 1)}
    xpos = {x["id"]: n for n, x in enumerate(exercises)}
    touching = {}   # id de entrada o frase → las tarjetas que lo tocan (objetivo, referencia, grupo o frase)
    for x in exercises:
        for i in set(x.get("targets") or []) | set(x.get("refs") or []) | {x.get("group"), x.get("sentence")}:
            if i:
                touching.setdefault(i, []).append(x)
    xby = {x["id"]: x for x in exercises}
    links = {}   # tarjeta especial → {lección: fuerza}
    out = []
    for les in data["lessons"]:
        concept = set(les.get("structures") or []) | set(les.get("groups") or []) | set(les.get("examples") or [])
        sets = lesson_sets(les, eby)
        candidates = {x["id"]: x for _, ids in sets for i in ids for x in touching.get(i, [])}
        candidates.update({i: xby[i] for i in les.get("cards") or [] if i in xby})
        training, special = set(), []
        for x in sorted(candidates.values(), key=lambda x: xpos[x["id"]]):
            score = lesson_match(x, les, eby, sets)
            hit = set(x.get("targets") or []) | set(x.get("refs") or []) | {x.get("group"), x.get("sentence")}
            if x["type"] in LESSON_CARD_TYPES and score >= LESSON_PRACTICE_MIN:
                links.setdefault(x["id"], {})[les["id"]] = score
                special.append((LESSON_CARD_TYPES.index(x["type"]), -score, xpos[x["id"]], x["id"]))
                training.add(x["id"])
            elif hit & concept:
                training.add(x["id"])
        level, estimated, why = lv[les["id"]]
        row = {"id": les["id"], "unit": les.get("unit"), "section": les.get("section"),
               "position": les.get("order"), "order": book[les["id"]], "after": les.get("after") or [],
               "title": les.get("title") or {}, "oneLine": les.get("one_line") or {},
               "body": {} if les.get("question") else les.get("body") or {},
               "level": level, "levelEstimated": estimated, "levelWhy": why,
               "key": les.get("key") or [], "examples": les.get("examples") or [],
               "entries": list(dict.fromkeys((les.get("key") or []) + (les.get("entries") or []))),
               "structures": les.get("structures") or [], "groups": les.get("groups") or [],
               "theory": les.get("theory") or [],
               "cardsTraining": len(training), "conceptCards": [i for *_, i in sorted(special)]}
        row.update(lesson_v2_export(les))
        out.append(row)
    out.sort(key=lambda r: r["order"])
    out_units = []
    for u in data["units"]:
        mine = [r for r in out if r["unit"] == u["id"]]
        lvs = [r["level"] for r in mine if r["level"]]
        # La banda y el animal de cada estantería (`lesson-shelves`, 2026-12-05): la portada de las lecciones las
        # agrupa por banda y pone el animal de marca de agua.
        out_units.append({"id": u["id"], "order": unit_pos[u["id"]], "band": u.get("band"), "mark": u.get("mark"),
                          "title": u.get("title") or {},
                          "oneLine": u.get("one_line") or {}, "intro": u.get("intro") or {},
                          "sections": [{"id": s["id"], "title": s.get("title") or {}, "oneLine": s.get("one_line") or {},
                                        "groups": s.get("groups") or [],
                                        "lessons": [r["id"] for r in sorted(mine, key=lambda r: r["position"] or 0)
                                                    if r["section"] == s["id"]]}
                                       for s in u.get("sections") or []],
                          "level": min(lvs) if lvs else None, "lessonCount": len(mine),
                          "levels": {str(k): lvs.count(k) for k in sorted(set(lvs))}})
    index = {}
    for r in out:   # en el orden del libro: la primera lección de cada id es la que la presenta
        for i in r["entries"] + r["structures"] + r["groups"] + r["examples"]:
            index.setdefault(i, [])
            if r["id"] not in index[i]:
                index[i].append(r["id"])
    for x_id, ls in links.items():   # una tarjeta especial: primero la lección con la que más comparte
        index[x_id] = sorted(ls, key=lambda lid: (-ls[lid], book[lid]))
    return out_units, out, index


def lesson_v2_export(les):
    """Los campos de una lección v2 (`lesson-question`): la pregunta, el modelo, las partes, la trampa y la puerta
    final; {} si la lección aún está en prosa."""
    if not les.get("question"):
        return {}
    lines = lambda v: {lang: list((v or {}).get(lang) or []) for lang in LESSON_LANGS}
    pair = lambda v: {lang: (v or {}).get(lang) or "" for lang in LESSON_LANGS}
    return {"question": pair(les["question"]), "model": lines(les.get("model")),
            "parts": [{"head": pair(p.get("head")), "text": lines(p.get("text")), "show": list(p.get("show") or [])}
                      for p in les.get("parts") or []],
            "trap": lines(les["trap"]) if les.get("trap") else None,
            "more": pair(les["more"]) if les.get("more") else None}


def export_lessons(entries, sentences, exercises):
    """Lo que la exportación lleva de las lecciones: ({units, lessons}, lessonIndex)."""
    data = load_lessons()
    if not data["lessons"]:
        return {"units": [], "lessons": []}, {}
    units, lessons, index = lesson_book(data, entries, sentences, exercises)
    bands = [{"id": b["id"], "title": b.get("title") or {}, "oneLine": b.get("one_line") or {}} for b in data.get("bands") or []]
    return {"bands": bands, "units": units, "lessons": lessons}, index


def lesson_text_problems(where, value, langs=LESSON_LANGS):
    """(errores, avisos) de un texto {es, en} de una lección: falta un idioma, o choca con el estilo."""
    errors, warnings = [], []
    value = value if isinstance(value, dict) else {}
    for lang in langs:
        text = value.get(lang)
        if not text or (isinstance(text, list) and not all(text)):
            errors.append(f"{where}: falta el texto en `{lang}`")
            continue
        for line in text if isinstance(text, list) else [text]:
            plain = re.sub(r"«[^»]*»|\"[^\"]*\"", "", str(line))   # una glosa entre comillas no cuenta
            for pattern, what in LESSON_STYLE:
                if pattern.search(plain):
                    warnings.append(f"{where} ({lang}): {what}: «{line}»")
    if isinstance(value.get("es"), list) and isinstance(value.get("en"), list) and len(value["es"]) != len(value["en"]):
        warnings.append(f"{where}: `es` y `en` no tienen las mismas líneas")
    return errors, warnings


def lessons_balance(data, book):
    """Avisos de equilibrio (`lessons-balance`): unidad › apartado › lección, cada lección en un apartado; ninguna
    unidad mucho mayor que las demás sin partir; ningún apartado de una sola lección (salvo `keep`); los apartados
    seguidos dentro de su unidad; y cada nivel repartido en más de dos unidades."""
    import statistics
    warnings = []
    by_unit = {u["id"]: [les for les in data["lessons"] if les.get("unit") == u["id"]] for u in data["units"]}
    sizes = [len(v) for v in by_unit.values() if v]
    median = statistics.median(sizes) if sizes else 0
    for u in data["units"]:
        ls = sorted(by_unit[u["id"]], key=lambda les: les.get("order") or 0)
        sections = u.get("sections") or []
        flat = [les["id"] for les in ls if not les.get("section")]
        if flat:
            warnings.append(f"lessons.yaml: {u['id']}: {len(flat)} lección(es) sin apartado ({', '.join(flat[:3])}"
                            f"{'…' if len(flat) > 3 else ''}); cada lección va en un apartado (`lessons-balance`)")
        if len(flat) > LESSONS_FLAT_MAX:
            warnings.append(f"lessons.yaml: {u['id']}: {len(flat)} lecciones sin apartados; partirla en apartados")
        if median and len(ls) > 2 * median and len(sections) < 2:
            warnings.append(f"lessons.yaml: {u['id']}: {len(ls)} lecciones, más del doble que la unidad típica "
                            f"({median:g}); partirla en apartados o en dos unidades")
        for s in sections:
            n = sum(1 for les in ls if les.get("section") == s["id"])
            if n == 1 and not s.get("keep"):
                warnings.append(f"lessons.yaml: {s['id']}: un apartado de una sola lección; juntarlo con otro o "
                                "completarlo (o `keep: <motivo>` mientras tanto)")
            elif n == 0:
                warnings.append(f"lessons.yaml: {s['id']}: un apartado sin lecciones")
        seq = [les.get("section") for les in ls if les.get("section")]
        runs = [s for n, s in enumerate(seq) if n == 0 or seq[n - 1] != s]
        if len(runs) != len(set(runs)):
            warnings.append(f"lessons.yaml: {u['id']}: un apartado está partido por otro; sus lecciones van seguidas "
                            "(`order`)")
    level_units = {}
    for les in data["lessons"]:
        level_units.setdefault(book[les["id"]], set()).add(les.get("unit"))
    for level, units in sorted(level_units.items(), key=lambda t: t[0] or 99):
        count = sum(1 for les in data["lessons"] if book[les["id"]] == level)
        if count >= 3 and len(units) <= 2:
            warnings.append(f"lessons.yaml: nivel {level}: sus {count} lecciones están en solo {len(units)} "
                            "unidad(es); repartir por tipo de idea")
    return warnings


def lesson_v2_problems(where, les, eby, sby):
    """(errores, avisos) de una lección v2 (`lesson-question`): pregunta, modelo y partes en `es` y `en`, entre
    LESSON_PARTS partes con su cabeza, sus líneas y sus filas; cada fila (`show`) existe y está ya en la lección (una
    frase, en `examples`; una entrada, en `key` o `entries`), para que la relación con las tarjetas siga igual; sin
    `body`. La trampa puede faltar, con aviso; el número de líneas de cada bloque, también aviso."""
    errors, warnings = [], []

    def text(label, value, span=None):
        e, w = lesson_text_problems(f"{where} {label}", value)
        errors.extend(e)
        warnings.extend(w)
        if span and not e:
            lo, hi = span
            for lang in LESSON_LANGS:
                got = value[lang]
                n = len(got) if isinstance(got, list) else 1
                if not isinstance(got, list):
                    errors.append(f"{where} {label}: `{lang}` va como lista de líneas")
                elif not lo <= n <= hi:
                    warnings.append(f"{where} {label} ({lang}): {n} líneas; van de {lo} a {hi}")

    if les.get("body"):
        errors.append(f"{where}: una lección con `question` no lleva `body` (sus partes lo sustituyen)")
    text("question", les.get("question"))
    text("model", les.get("model"), LESSON_LINES["model"])
    parts = les.get("parts") or []
    lo, hi = LESSON_PARTS
    if not isinstance(parts, list) or not lo <= len(parts) <= hi:
        errors.append(f"{where}: una lección con `question` lleva de {lo} a {hi} partes (`parts`)")
        parts = parts if isinstance(parts, list) else []
    examples = set(les.get("examples") or [])
    entries = set(les.get("key") or []) | set(les.get("entries") or [])
    for n, part in enumerate(parts, 1):
        part = part if isinstance(part, dict) else {}
        text(f"parts[{n}] head", part.get("head"))
        text(f"parts[{n}] text", part.get("text"), LESSON_LINES["text"])
        show = part.get("show") or []
        if not show:
            errors.append(f"{where} parts[{n}]: falta `show` (las filas que enseña)")
        for i in show:
            if str(i).startswith("s."):
                if i not in sby:
                    errors.append(f"{where} parts[{n}]: la frase {i} no existe")
                elif i not in examples:
                    errors.append(f"{where} parts[{n}]: la frase {i} no está en `examples`")
            elif i not in eby:
                errors.append(f"{where} parts[{n}]: la entrada {i} no existe")
            elif i not in entries:
                errors.append(f"{where} parts[{n}]: la entrada {i} no está en `key` ni en `entries`")
    if les.get("trap"):
        text("trap", les["trap"], LESSON_LINES["trap"])
    else:
        warnings.append(f"{where}: sin `trap`; solo si de verdad no hay trampa clásica")
    if les.get("more"):
        text("more", les["more"])
    return errors, warnings


def validate_lessons(data, entries, sentences, exercises):
    """(errores, avisos) de 3-data/lessons.yaml. Errores: un id que no existe, ids o posiciones repetidos, una
    lección sin clave o con menos de dos ejemplos y entradas, un texto sin `es` o `en`, una lección v2 mal formada
    (`lesson_v2_problems`). Avisos: el estilo, un nivel
    forzado sin motivo, el equilibrio (`lessons-balance`) y una lección sin ninguna tarjeta especial que la practique
    (`lesson-practice`)."""
    errors, warnings = [], []
    if not data["lessons"]:
        return errors, warnings
    eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
    xids = {x["id"] for x in exercises}
    theory = {t["id"] for t in load_theory()}
    unit_ids, section_ids = set(), {}

    def text(where, value):
        e, w = lesson_text_problems(where, value)
        errors.extend(e)
        warnings.extend(w)

    for u in data["units"]:
        if u.get("id") in unit_ids:
            errors.append(f"lessons.yaml: unidad {u.get('id')} repetida")
        unit_ids.add(u.get("id"))
        for field in ("title", "one_line", "intro"):
            text(f"lessons.yaml: {u.get('id')} {field}", u.get(field))
        for s in u.get("sections") or []:
            if s.get("id") in section_ids:
                errors.append(f"lessons.yaml: apartado {s.get('id')} repetido")
            section_ids[s.get("id")] = u.get("id")
            for field in ("title", "one_line"):
                text(f"lessons.yaml: {s.get('id')} {field}", s.get(field))
            for g in s.get("groups") or []:
                if (eby.get(g) or {}).get("kind") != "group":
                    errors.append(f"lessons.yaml: {s.get('id')}: el grupo {g} no existe")
    seen, positions = set(), {}
    lesson_ids = {les.get("id") for les in data["lessons"]}
    for les in data["lessons"]:
        lid = les.get("id") or "?"
        where = f"lessons.yaml: {lid}"
        if not str(lid).startswith("l."):
            errors.append(f"{where}: el id de una lección empieza por «l.»")
        if lid in seen:
            errors.append(f"{where}: id repetido")
        seen.add(lid)
        if les.get("unit") not in unit_ids:
            errors.append(f"{where}: la unidad {les.get('unit')} no existe")
        if les.get("section") and section_ids.get(les["section"]) != les.get("unit"):
            errors.append(f"{where}: el apartado {les['section']} no es de la unidad {les.get('unit')}")
        if not isinstance(les.get("order"), int):
            errors.append(f"{where}: falta `order` (su posición en la unidad)")
        elif (les.get("unit"), les["order"]) in positions:
            errors.append(f"{where}: la posición {les['order']} de {les.get('unit')} ya es de "
                          f"{positions[(les.get('unit'), les['order'])]}")
        else:
            positions[(les.get("unit"), les["order"])] = lid
        if les.get("question") is not None:
            for field in ("title", "one_line"):
                text(f"{where} {field}", les.get(field))
            e, w = lesson_v2_problems(where, les, eby, sby)
            errors.extend(e)
            warnings.extend(w)
        else:
            for field in ("title", "one_line", "body"):
                text(f"{where} {field}", les.get(field))
        if not les.get("key"):
            errors.append(f"{where}: falta `key` (las entradas que fijan su nivel)")
        for i in (les.get("key") or []) + (les.get("entries") or []):
            if i not in eby:
                errors.append(f"{where}: la entrada {i} no existe")
        for i in les.get("structures") or []:
            if (eby.get(i) or {}).get("kind") != "structure":
                errors.append(f"{where}: la estructura {i} no existe")
        for i in les.get("groups") or []:
            if (eby.get(i) or {}).get("kind") != "group":
                errors.append(f"{where}: el grupo {i} no existe")
        for i in les.get("examples") or []:
            if i not in sby:
                errors.append(f"{where}: la frase {i} no existe")
            elif sby[i].get("use") == "drop":
                warnings.append(f"{where}: la frase {i} está descartada (`use: drop`) y no sale en la web")
        for i in les.get("theory") or []:
            if i not in theory:
                errors.append(f"{where}: el término de teoría {i} no existe")
        for i in les.get("cards") or []:
            if i not in xids:
                errors.append(f"{where}: la tarjeta {i} no existe")
        for i in les.get("after") or []:
            if i not in lesson_ids:
                errors.append(f"{where}: `after` nombra {i}, que no es una lección")
        if len(les.get("examples") or []) + len(set(les.get("key") or []) | set(les.get("entries") or [])) < 2:
            errors.append(f"{where}: hace falta al menos dos ejemplos o entradas")
        if les.get("level_override") and not les.get("level_reason"):
            warnings.append(f"{where}: `level_override` sin `level_reason`")
    if errors:
        return errors, warnings
    _, book, _ = lesson_book(data, entries, sentences, exercises)
    order = {r["id"]: r["order"] for r in book}
    for r in book:
        if not r["conceptCards"]:
            warnings.append(f"lessons.yaml: {r['id']}: ninguna tarjeta especial (calco, matiz, construir, comprensión) "
                            "la practica (`lesson-practice`)")
        for a in r["after"]:
            if order[a] > r["order"]:
                warnings.append(f"lessons.yaml: {r['id']}: va después de {a} (`after`), pero el libro la pone antes")
    warnings += lessons_balance(data, {r["id"]: r["level"] for r in book})
    return errors, warnings


def deck_coverage(entries):
    """Por nivel (en el orden de level_coverage): palabras de la lista que están en el mazo, con cualquier `use`."""
    levels = hsk_levels()
    have = {e.get("hanzi") for e in entries if e.get("kind") in ("word", "expression") and e.get("use") != "drop"}
    return [sum(1 for w, lv in levels.items() if lv == level and w in have) for level in LEVELS]


def level_coverage(entries):
    """[(nivel, palabras de la lista que el mazo entrena para oír o decir, total del nivel)], nivel a nivel."""
    levels = hsk_levels()
    trained = {e.get("hanzi") for e in entries if e.get("kind") in ("word", "expression")
               and use_modalities(e) & {"hear", "say"}}
    totals, have = {}, {}
    for hanzi, lv in levels.items():
        totals[lv] = totals.get(lv, 0) + 1
        have[lv] = have.get(lv, 0) + (hanzi in trained)
    return [(lv, have[lv], totals[lv]) for lv in sorted(totals)]


def cmd_gaps():
    """Reparto del mazo: cada tarjeta cuenta una vez, por lo que practica."""
    from collections import Counter
    entries, sentences, exercises = load()
    manifest = load_manifest()
    sby = {s["id"]: s for s in sentences}
    # «Decir» una frase es decirla en voz alta (escribirla es opcional): cuenta como voz alta, no como producción.
    by_skill = Counter("voz alta" if ex.get("type") == "produce" and (ex.get("targets") or [None])[0] in sby
                       else PRIMARY.get(ex.get("type"), ex.get("type")) for ex in exercises)
    print(f"{len(exercises)} tarjetas (registrado no equivale a aprendido).\n")
    for skill, n in by_skill.most_common():
        print(f"  {skill:12} {n:4}  {100 * n / len(exercises):5.1f} %")
    have_tones = {t for ex in exercises if ex.get("type") == "tones" for t in ex.get("targets", [])}
    pairs = {}
    for e in entries:
        if e["id"] in have_tones and tone_pair(e):
            pairs.setdefault(tone_pair(e), []).append(e["hanzi"])
    lacking = [p for p in TONE_PAIRS if p not in pairs]
    print(f"\nParejas de tonos con tarjeta: {len(pairs)} de {len(TONE_PAIRS)}"
          + (f"; faltan {', '.join(lacking)} (no hay palabras así en el mazo)" if lacking else ""))
    print()
    print("Cobertura del HSK 3.0 (palabras de la lista que el mazo entrena para oír o decir):")
    for lv, have, total in level_coverage(entries):
        print(f"  {level_label(lv):8} {have:4} de {total:4}  {100 * have / total:5.1f} %")
    uses = Counter(use_label(e) for e in entries if e.get("kind") in ("word", "expression"))
    print("\nPalabras y expresiones por use: " + ", ".join(f"{u} {n}" for u, n in uses.most_common()))
    missing = sum(len(req - have) for _, req, have in coverage(entries, sentences, exercises))
    print(f"Tarjetas exigidas que faltan: {missing}" + ("  (ver `plan`)" if missing else ""))
    osm = osmosis_gaps(entries, sentences)
    print(f"Sin frase de contexto (ósmosis): {len(osm)}" + (f" → {', '.join(e['hanzi'] for e in osm)}" if osm else ""))
    pending = sorted(t for t in required_audio(entries, sentences, exercises) if t not in manifest)
    print(f"Audio pendiente: {len(pending)}" + (f" → {', '.join(pending)}" if pending else ""))
    loose = sorted({seg["text"] for s in sentences for seg in s["segments"]
                    if not seg.get("ref") and seg.get("pinyin")})
    if loose:
        print("Palabras en frases sin entrada: " + ", ".join(loose))
    # Cualquier archivo cuenta como apunte pendiente, con o sin extensión; salvo el README y lo que deja el agente.
    raw = sorted(f.name for f in INBOX.iterdir() if f.is_file() and f.name != "README.md"
                 and not f.name.startswith(("summary-", "review-"))) if INBOX.exists() else []
    print(f"Inbox sin procesar: {len(raw)}" + (f" → {', '.join(raw)}" if raw else ""))
    attic, lv = load_attic(), hsk_levels()
    outside = conversation_words_outside(load_conversations(), entries, attic)
    print(f"Palabras de las conversaciones fuera del mazo y del desván: {len(outside)}"
          + (f" → {', '.join(w for w, _, _ in outside)}" if outside else "")
          + ("  (cada lote lleva las útiles a una entrada o al desván: `conversations-apart`)" if outside else ""))
    if attic:
        from collections import Counter
        by = Counter(lv.get(x.get("hanzi")) or x.get("level") for x in attic)
        oldest = min(str((x.get("source") or {}).get("date", "")) for x in attic)
        print(f"Desván: {len(attic)} esperando (" + ", ".join(f"HSK {k}: {n}" for k, n in sorted(by.items()))
              + f"); lo más antiguo, del {oldest}")
    for g in sorted(INBOX.glob("review-*.md")) if INBOX.exists() else []:
        print(f"Review: {g.name} (editable; entra en el próximo lote junto con los apuntes)")



# ---------------------------------------------------------------- scaffold
#
# Tarjetas estándar para lo que `plan` dice que falta, siempre con el mismo formato. El agente revisa y
# ajusta después lo que pide criterio (consignas ambiguas, explicaciones). Lo que no es mecánico
# (pronunciación, componentes, frases que aún no existen) se lista como «a mano».

TONE_PROMPT = "Escribe el tono de cada sílaba (1–4, 5 = neutro)."
TONE_PROMPT_AUDIO = "Escucha y escribe el tono de cada sílaba (1–4, 5 = neutro)."


def to_numeric(hanzi, reading):
    """你好 + nǐ hǎo -> ni3 hao3; 哪儿 + nǎr -> nar3. None si no alinea."""
    syl = syllable_tones(hanzi, reading)
    if not syl:
        return None
    out = []
    for bare, tone in syl:
        if tone == "erhua":
            out[-1] = out[-1][:-1] + "r" + out[-1][-1]
        else:
            out.append(f"{bare}{tone}")
    return " ".join(out)


def cloze_sentence(iid, candidates, sby, eby, exercises):
    """La frase de una tarjeta de hueco, por regla fija: ninguna otra tarjeta de hueco la usa ya; su nivel no pasa del
    de la palabra; primero las frases para decir (say) y, entre ellas, la más corta; a igualdad, la de ID menor."""
    levels = hsk_levels()
    used = {x.get("sentence") for x in exercises if x.get("type") == "cloze"}
    mine = level_of(iid, eby, sby, levels) or 99

    def rank(sid):
        lv = level_of(sid, eby, sby, levels) or 0
        return (sid in used, lv > mine, sby[sid].get("use") != "say", len(sentence_text(sby[sid])), sid)
    return min(candidates, key=rank)


def scaffold_exercises(entries, sentences, exercises, today):
    """([(tema, ejercicio)], [(id, exigencia, motivo)]): tarjetas estándar para lo que falta, y lo que pide criterio."""
    sby = {x["id"]: x for x in sentences}
    eby_all = {e["id"]: e for e in entries}
    ids = {x["id"] for x in exercises}
    base = baseline_exercises()
    if base:
        ids |= set(base[1])
    containing = {}
    for sent in sorted(sentences, key=lambda t: t.get("use") != "say"):
        for seg in sent.get("segments", []):
            if seg.get("ref"):
                containing.setdefault(seg["ref"], []).append(sent["id"])

    def new_id(base):
        cand, n = base, 2
        while cand in ids:
            cand, n = f"{base}-{n}", n + 1
        ids.add(cand)
        return cand

    def make(base, theme, **kw):
        ex = {"id": new_id(base), "added": today, "lang": "es"}
        ex.update(kw)
        ex["comments"] = []
        return theme, ex

    def answer(it, typed=None):
        a = {"hanzi": it["hanzi"], "pinyin": it["pinyin"], "meaning": (it.get("meaning") or {}).get("es", "")}
        return ({"typed": typed} | a) if typed else a

    groups_of = groups_by_member(entries)
    made, manual = [], []
    for it, req, have in coverage(entries, sentences, exercises):
        iid, kind, theme = it["id"], it.get("kind"), it.get("theme")
        short = iid.split(".", 1)[1]
        for need in sorted(req - have):
            if is_sentence(it):                                         # frase
                ctx = list(dict.fromkeys(g["ref"] for g in it["segments"] if g.get("ref")))
                es = it["translation"]["es"]
                if need == "listen":
                    made.append(make(f"x.listen.{short}", theme, type="listen", sentence=iid, targets=[iid], context=ctx,
                                     skills=["listening", "comprehension"],
                                     prompt={"text": "Escucha. ¿Qué significa?", "audio": True}, answer={"meaning": es}))
                elif need == "produce":
                    made.append(make(f"x.produce.{short}", theme, type="produce", sentence=iid, targets=[iid],
                                     context=ctx, skills=["production", "speaking"],
                                     prompt={"text": f"Dilo en chino, en voz alta: «{es}»"}, answer={"meaning": es}))
                continue
            if kind == "structure":
                # Frase buena frente a calco erróneo (YAGO, 2026-10-01: nada de «di una frase como quieras»).
                con = it.get("contrast") or {}
                right = sby.get(con.get("right"))
                if not right:
                    manual.append((iid, need, "falta contrast (frase buena y calco erróneo): se redacta a mano"))
                    continue
                made.append(make(f"x.calque.{short}", theme, type="pattern", targets=[iid],
                                 context=list(it.get("refs", [])), sentence=right["id"],
                                 reveal=[x for x in it.get("examples", []) if x != right["id"]][:EXAMPLES_MAX],
                                 skills=["grammar", "discrimination"],
                                 prompt={"text": f"¿Cuál se dice así en chino? «{right['translation']['es']}»"},
                                 answer={"meaning": (con.get("why") or {}).get("es", "")}))
                continue
            if kind in ("pronunciation", "character", "component") or need == "recognize":
                manual.append((iid, need, "tarjeta de pronunciación o de componentes: se redacta a mano"))
                continue
            numeric = to_numeric(it.get("hanzi"), it.get("pinyin"))
            if need in ("produce", "produce-sentence", "tones") and not numeric:
                manual.append((iid, need, "el pinyin no se alinea con los hanzi: revisar la entrada"))
                continue
            if need == "read":
                made.append(make(f"x.read.{short}", theme, type="read", targets=[iid], skills=["reading", "pinyin"],
                                 prompt={"text": "Léelo en voz alta; luego, pinyin y significado.", "hanzi": it["hanzi"]}, answer=answer(it)))
            elif need == "listen":
                if not numeric:
                    manual.append((iid, need, "el pinyin no se alinea con los hanzi: revisar la entrada"))
                    continue
                made.append(make(f"x.dictation.{short}", theme, type="listen", targets=[iid],
                                 skills=["listening", "pinyin", "tones"],
                                 prompt={"text": "Escucha y escribe el pinyin.", "audio": True},
                                 answer=answer(it, numeric)))
            elif need == "produce":
                made.append(make(f"x.produce.{short}", theme, type="produce", targets=[iid], skills=["production", "pinyin"],
                                 prompt={"text": f"¿Cómo se dice «{(it.get('meaning') or {}).get('es', '')}»? Escribe el pinyin."},
                                 answer=answer(it, numeric)))
            elif need == "produce-sentence":
                if not containing.get(iid):
                    manual.append((iid, need, "no hay ninguna frase que la contenga: pedirla en el review"))
                    continue
                sid = cloze_sentence(iid, containing[iid], sby, eby_all, exercises + [x for _, x in made])
                sent = sby[sid]
                made.append(make(f"x.cloze.{short}", theme, type="cloze", sentence=sid, gap=iid, targets=[iid],
                                 context=[r for r in dict.fromkeys(g.get("ref") for g in sent["segments"]) if r and r != iid],
                                 skills=["production", "pinyin"],
                                 prompt={"text": f"Completa en pinyin: «{sent['translation']['es']}»"},
                                 answer=answer(it, numeric)))
            elif need == "tones":
                syl = syllable_tones(it["hanzi"], it["pinyin"])
                traps = tone_traps(it["hanzi"], it["pinyin"])
                # Con neutro o sandhi se lee y se piensa la regla; si está por su pareja de tonos, se oye.
                prompt = ({"text": TONE_PROMPT, "hanzi": it["hanzi"],
                           "pinyin": " ".join(b for b, t in syl if t != "erhua")} if traps
                          else {"text": TONE_PROMPT_AUDIO, "audio": True})
                made.append(make(f"x.tones.{short}", theme, type="tones", targets=[iid], skills=["tones", "pinyin"],
                                 refs=(["p.neutral-tone"] if "neutro" in traps else [])
                                 + (["p.third-tone-sandhi"] if "3+3" in traps else []),
                                 prompt=prompt,
                                 answer=answer(it, "".join(str(t) for _, t in syl if t != "erhua"))))
            elif need == "contrast":
                grp = next((g for g in groups_of.get(iid, []) if g.get("basis") in ("visual", "homophone", "soundalike")), None)
                meaning = (it.get("meaning") or {}).get("es", "")
                if grp.get("basis") == "soundalike":
                    # Se parecen al oído: se oye una y se elige cuál es; el tono o la sílaba deciden.
                    prompt, skills = {"text": "Escucha: ¿cuál de estas es?", "audio": True}, ["listening", "tones", "discrimination"]
                else:
                    prompt, skills = {"text": f"¿Cuál es {it['pinyin']}, «{meaning}»?"}, ["reading", "discrimination"]
                made.append(make(f"x.contrast.{short}", theme, type="contrast", group=grp["id"], targets=[iid],
                                 skills=skills, prompt=prompt,
                                 answer={"hanzi": it["hanzi"], "pinyin": it["pinyin"], "meaning": meaning}))
    # Hanzi sueltos con su sílaba: salen después de sus palabras (STAGE) y en el tema de la primera.
    have_chars = {(ex.get("prompt") or {}).get("hanzi") for ex in exercises if ex.get("type") == "charsound"}
    for ch, info in sorted(char_sound_picks(entries).items()):
        if ch in have_chars:
            continue
        words = [eby_all[w] for w in info["words"]]
        seen = "Sale en " + ", ".join(f"{w['hanzi']} {w['pinyin']} «{(w.get('meaning') or {}).get('es', '')}»" for w in words[:4]) + "."
        reading = info["readings"][0]                      # una sola: char_sound_picks deja fuera los de dos lecturas
        made.append(make(f"x.charsound.{strip_tones(reading)}", words[0].get("theme"), type="charsound",
                         targets=info["words"], skills=["reading", "pinyin", "tones"],
                         prompt={"text": "¿Cómo suena este hanzi? Escribe la sílaba con su tono.", "hanzi": ch},
                         answer={"typed": to_numeric(ch, reading), "hanzi": ch, "pinyin": reading, "meaning": seen}))
    return made, manual


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def append_exercises(theme, items):
    """Añade ejercicios al final de 3-data/exercises/<tema>.yaml (lo crea si no existe)."""
    path = DATA / "exercises" / f"{theme}.yaml"
    body = yaml.dump(items, Dumper=_Dumper, allow_unicode=True, sort_keys=False, default_flow_style=None, width=120)
    block = "\n".join("  " + line if line else line for line in body.splitlines()) + "\n"
    if path.exists():
        # Una lista vacía (`exercises: []`) se abre para poder añadir debajo.
        text = re.sub(r"^exercises: \[\]\s*$", "exercises:", path.read_text(encoding="utf-8"), flags=re.M)
        path.write_text(text.rstrip("\n") + "\n" + block, encoding="utf-8")
    else:
        title = next((t["title"] for t in load_themes() if t["id"] == theme), theme)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Ejercicios · {title}. Esquema: 3-data/README.md\n\nexercises:\n{block}", encoding="utf-8")


def cmd_scaffold(write):
    entries, sentences, exercises = load()
    dups = duplicate_ids(entries, sentences, exercises)
    if dups:                       # tarjetas sobre un ID repetido acabarían colgando de la entrada equivocada
        print("No escribo nada: hay IDs repetidos. Corrígelos primero:", ", ".join(dups))
        return 1
    made, manual = scaffold_exercises(entries, sentences, exercises, datetime.date.today())
    for theme, ex in made:
        print(f"{'+' if write else '·'} {theme:12} {ex['id']:32} {ex['type']:8} {ex['targets'][0]}")
    for iid, need, why in manual:
        print(f"a mano  {iid:32} {CARD_LABELS.get(need, need)}: {why}")
    if write:
        by_theme = {}
        for theme, ex in made:
            by_theme.setdefault(theme, []).append(ex)
        for theme, items in by_theme.items():
            append_exercises(theme, items)
    print(f"\n{len(made)} tarjeta(s) {'escritas' if write else 'por escribir (repetir con --write)'}; "
          f"{len(manual)} a mano. Después: revisar consignas, `check`, `audio`.")
    return 0


def label(item):
    return item.get("hanzi") or item.get("title") or item.get("pattern") or ("".join(seg["text"] for seg in item.get("segments", [])))


def cmd_plan(doc=None):
    """Lo que falta según la especificación: tarjetas exigidas ausentes y ósmosis."""
    entries, sentences, exercises = load()
    rows = [(it, sorted(req - have)) for it, req, have in coverage(entries, sentences, exercises) if req - have]
    for it, miss in rows:
        role = f", {it['role']}" if it.get("role") else ""
        print(f"{it['id']:28} {label(it):10} ({use_label(it)}{role}): falta {', '.join(CARD_LABELS[m] for m in miss)}")
    osm = osmosis_gaps(entries, sentences)
    for e in osm:
        print(f"{e['id']:28} {e['hanzi']:10} (ósmosis): no aparece en ninguna frase")
    print(f"\n{sum(len(m) for _, m in rows)} tarjeta(s) exigida(s) que faltan; {len(osm)} entrada(s) sin frase.")
    if doc:
        write_review_doc(doc, osm)
    return 0


# ---------------------------------------------------------------- tarjetas sobrantes
#
# Una norma puede dejar sin razón de ser tarjetas que ya existen (`cards-for-formulas-only`: las de decir u oír una
# frase de ejemplo). `surplus` las lista partidas por si tienen repasos en el historial de Anki (solo lee) y por si
# la frase es de clase. Con --retire quita de 3-data/exercises/ solo las que nunca se estudiaron; `push --prune
# --force` borra luego sus notas, y `orphans` vuelve a negarse a borrar cualquiera con repasos. Las estudiadas se
# quedan y se mejoran en su sitio (`retire-studied`).

SURPLUS_TYPES = {"produce", "listen"}    # las que `scaffold` escribe para una frase


def surplus_exercises(entries, sentences, exercises):
    """Ejercicios de decir u oír una frase cuyos objetivos ya no exigen lo que practican."""
    groups_of, picks = groups_by_member(entries), tone_pair_picks(entries)
    eby, sby = {e["id"]: e for e in entries}, {x["id"]: x for x in sentences}
    out = []
    for ex in exercises:
        ts = ex.get("targets", [])
        if ex.get("type") not in SURPLUS_TYPES or not ts or not all(t in sby for t in ts):
            continue
        if not any(satisfied(ex) & required_cards(sby[t], groups_of, picks, eby) for t in ts):
            out.append(ex)
    return out


def studied_exercises(ids):
    """De estos ejercicios, los que tienen alguna tarjeta con repasos de verdad en el historial (como `orphans`)."""
    notes = anki_request("findNotes", query=f'"deck:{DECK_NAME}"')
    info = anki_request("notesInfo", notes=notes) if notes else []
    card_of = {}
    for n in info:
        xid = (n.get("fields", {}).get("ExerciseID") or {}).get("value")
        if xid in ids:
            for c in n.get("cards", []):
                card_of[c] = xid
    revs = anki_request("getReviewsOfCards", cards=list(card_of)) if card_of else {}
    return {card_of[int(c)] for c, rs in (revs or {}).items()
            if any(r.get("type") in (0, 1, 2, 3) and r.get("ease", 0) > 0 for r in rs or [])}


def remove_exercises(ids):
    """Quita de 3-data/exercises/*.yaml los bloques de estos ejercicios, sin tocar el resto del texto."""
    gone = 0
    for path in sorted((DATA / "exercises").glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        parts = re.split(r"(?m)^(?=  - id: )", text)
        keep = [pt for pt in parts if not ((m := re.match(r"  - id: (\S+)", pt)) and m.group(1) in ids)]
        if len(keep) != len(parts):
            gone += len(parts) - len(keep)
            path.write_text("".join(keep), encoding="utf-8")
    return gone


def cmd_surplus(retire=False):
    entries, sentences, exercises = load()
    sby = {x["id"]: x for x in sentences}
    extra = surplus_exercises(entries, sentences, exercises)
    ids = {ex["id"] for ex in extra}
    if not anki_ready():
        print(f"{len(extra)} tarjeta(s) sobrantes; Anki no responde, así que no sé cuáles tienen repasos. "
              "Abrir Anki y repetir." + (" No quito nada." if retire else ""))
        return 1 if retire else 0
    studied = studied_exercises(ids)
    is_class = lambda ex: any((sby[t].get("source") or {}).get("origin") in CLASS_ORIGINS for t in ex["targets"])
    rows = {}
    for ex in extra:
        rows.setdefault((ex["id"] in studied, is_class(ex)), []).append(ex)
    for (st, cl), xs in sorted(rows.items()):
        print(f"\n{'con repasos' if st else 'sin repasos'} · {'de clase' if cl else 'no de clase'}: {len(xs)}")
        for ex in xs[:400 if st else 15]:
            t = ex["targets"][0]
            print(f"  {ex['id']:40} {ex['type']:8} {label(sby[t])}")
        if not st and len(xs) > 15:
            print(f"  … y {len(xs) - 15} más")
    fresh = ids - studied
    print(f"\n{len(extra)} sobrante(s): {len(fresh)} sin repasos (se retiran) y {len(studied)} con repasos (se quedan y "
          f"se mejoran en su sitio, `retire-studied`).")
    if retire and fresh:
        n = remove_exercises(fresh)
        print(f"Quitadas {n} de 3-data/exercises/. Después: `check` y `push --phone-synced --prune --force`.")
    return 0


# ---------------------------------------------------------------- orden ideal (secuencia de curso)
#
# Una secuencia de curso: el orden ideal de estudio del HSK 1-9 por hanzi. Cada paso estrena un carácter
# nuevo (o un par inevitable) y, detrás, todas las palabras que ya se pueden leer con lo conocido, de
# modo que se introduce el mínimo de caracteres nuevos y se aprovecha al máximo lo que ya hay. Vive solo
# en local (private/orden-hsk/, ver su README): en otro equipo sin ese archivo, `orden` lo dice y el
# review no añade su propuesta. Es para PROPONER qué entra después y qué ya se puede leer gratis, nunca
# para volcar la lista: el HSK es la escala, no la meta (docs/goal.md), y lo que entra lo deciden los
# apuntes y el criterio del agente. Lo «conocido» se recalcula contra el mazo de ahora, no contra las
# columnas «Ya las sabes / Tus hanzi» del origen (una foto vieja que ni siquiera se guarda).

ORDEN_CSV = ROOT / "private" / "orden-hsk" / "orden.csv"
ORDEN_NEXT = 20              # cuántas próximas palabras óptimas lista `orden` por defecto
ORDEN_REVIEW_NEXT = 10       # y cuántas en el review
ORDEN_FREE_MAX = 40          # tope de «huecos gratis» que se listan


def load_orden():
    """El orden ideal (private/orden-hsk/orden.csv), fila a fila en orden de estudio, o [] si no está."""
    if not ORDEN_CSV.exists():
        return []
    import csv
    with open(ORDEN_CSV, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def deck_known_hanzi(entries):
    """Los hanzi que el mazo ya entrena a leer: los de toda palabra, expresión, carácter o componente no
    descartado. Es lo que cuenta como «hanzi conocido» para decidir si una palabra nueva ya es legible."""
    out = set()
    for e in entries:
        if e.get("kind") in ("word", "expression", "character", "component") and e.get("use") != "drop":
            out.update(c for c in (e.get("hanzi") or "") if "一" <= c <= "鿿")
    return out


def readable_uncovered(known_hanzi, words, hanzi_of, is_covered):
    """Genérica y con la fuente de palabras ENCHUFABLE. Dado el conjunto de hanzi que el mazo ya domina y
    una lista de palabras cualquiera, devuelve las que YA se pueden leer (todos sus hanzi son conocidos)
    pero aún no están en una carta. `hanzi_of(w)` da los caracteres de una palabra; `is_covered(w)` dice
    si ya está cubierta. Hoy se alimenta con el orden del HSK; mañana, con una lista de frecuencia o
    CC-CEDICT no-HSK (palabras frecuentes hechas solo de caracteres conocidos), sin tocar esta función:
    cambia la fuente de `words`, no la lógica. Lo que salga se PROPONE y se filtra por utilidad, como el
    desván y `use`; nunca se vuelca."""
    out = []
    for w in words:
        hz = [c for c in hanzi_of(w) if "一" <= c <= "鿿"]
        if hz and all(c in known_hanzi for c in hz) and not is_covered(w):
            out.append(w)
    return out


def orden_cross(entries):
    """Cruza el orden ideal con el mazo actual (solo cálculo). Devuelve (rows, covered, frontier, nexts,
    free, known): `covered` es un dict fila-id→bool por posición; `frontier` la primera posición sin
    cubrir; `nexts` las siguientes sin cubrir en orden; `free` los huecos gratis (legibles ya, sin carta y
    sin estar entre `nexts`); `known` el nº de hanzi conocidos. [] en todo si no hay orden local."""
    rows = load_orden()
    if not rows:
        return [], {}, 0, [], [], 0
    known = deck_known_hanzi(entries)
    # Índice del mazo: hanzi -> lecturas (pinyin normalizado con tono) de sus palabras y expresiones.
    idx = {}
    for e in entries:
        if e.get("kind") in ("word", "expression") and e.get("use") != "drop" and e.get("hanzi"):
            idx.setdefault(e["hanzi"], set()).add(compact(e.get("pinyin") or ""))
    # Un hanzi es polífono en el orden si varias filas lo escriben con pinyin distinto: ahí el pinyin decide.
    readings = {}
    for r in rows:
        readings.setdefault(r["palabra"], set()).add(compact(r.get("pinyin") or ""))
    polyphone = {w for w, ps in readings.items() if len(ps) > 1}

    def covered(r):
        w = r["palabra"]
        deck_pys = idx.get(w)
        if deck_pys is None:
            return False
        if compact(r.get("pinyin") or "") in deck_pys:
            return True
        # Mismo hanzi, otra lectura: cubierto solo si el hanzi no es ambiguo en el orden.
        return w not in polyphone

    cov = {i: covered(r) for i, r in enumerate(rows)}
    frontier = next((i for i, r in enumerate(rows) if not cov[i]), len(rows))
    nexts = [r for i, r in enumerate(rows) if i >= frontier and not cov[i]]
    shown = set(id(r) for r in nexts[:ORDEN_NEXT])
    free = [r for r in readable_uncovered(known, rows, lambda r: r["palabra"], covered) if id(r) not in shown]
    return rows, cov, frontier, nexts, free, len(known)


def orden_row_label(r):
    gloss = (r.get("significado") or "").split(";")[0].strip()
    tipo = r.get("tipo") or ""
    nuevo = f" +{r['hanzi_nuevo']}" if r.get("hanzi_nuevo") else ""
    return f"{r['palabra']} {r.get('pinyin', '')} · {r.get('nivel', '')} · {tipo}{nuevo} · {gloss}"


def cmd_orden(n=ORDEN_NEXT):
    """Cruza el orden ideal de estudio con el mazo actual (solo lectura): frontera de cobertura, próximas
    palabras óptimas y huecos gratis. Recalcula lo conocido contra el mazo de ahora."""
    entries, _, _ = load()
    rows, cov, frontier, nexts, free, known = orden_cross(entries)
    if not rows:
        print("No hay orden local (private/orden-hsk/orden.csv). Es solo-local; ver private/orden-hsk/README.md.")
        return 0
    total = len(rows)
    covered_total = sum(1 for v in cov.values() if v)
    print(f"Orden ideal de estudio (HSK 1-9 por hanzi) · private/orden-hsk/orden.csv")
    print(f"Mazo actual: {known} hanzi conocidos.")
    print(f"Cobertura del orden: {covered_total} de {total} palabras ya en el mazo ({100 * covered_total / total:.1f} %).")
    print(f"Frontera: cubiertas sin interrupción las primeras {frontier}; la siguiente sin cubrir es la #{frontier + 1}.\n")
    print(f"Próximas {min(n, len(nexts))} palabras óptimas (las siguientes del orden sin cubrir):")
    for r in nexts[:n]:
        free_mark = "  (gratis: sin hanzi nuevo)" if not r.get("hanzi_nuevo") else ""
        print(f"  #{r['orden']:>6}  {orden_row_label(r)}{free_mark}")
    print(f"\nHuecos gratis ({len(free)}): ya legibles con tus hanzi, sin carta y más abajo del frente:")
    for r in free[:ORDEN_FREE_MAX]:
        print(f"  #{r['orden']:>6}  {orden_row_label(r)}")
    if len(free) > ORDEN_FREE_MAX:
        print(f"  … y {len(free) - ORDEN_FREE_MAX} más.")
    return 0


def orden_section():
    """La parte calculada de «Huecos y propuestas» del review a partir del orden ideal (secuencia de curso),
    si existe en local. Aditiva: propone las próximas palabras del orden y los huecos gratis, y deja una
    línea «>». Sin orden local no añade nada."""
    entries, _, _ = load()
    rows, cov, frontier, nexts, free, known = orden_cross(entries)
    if not rows:
        return []
    total = len(rows)
    covered_total = sum(1 for v in cov.values() if v)
    lines = ["Según el orden ideal de estudio (secuencia de curso HSK 1-9 por hanzi; cálculo de "
             "`anki.py orden`, solo propuesta):", "",
             f"- Cobertura del orden: {covered_total} de {total} ({100 * covered_total / total:.1f} %); "
             f"la siguiente sin cubrir es la #{frontier + 1}.", "",
             "Próximas palabras del orden (menos caracteres nuevos primero):", ""]
    for r in nexts[:ORDEN_REVIEW_NEXT]:
        free_mark = " (gratis)" if not r.get("hanzi_nuevo") else ""
        lines.append(f"- {orden_row_label(r)}{free_mark}")
    if free:
        lines += ["", "Huecos gratis (ya los puedes leer con tus hanzi, aún sin carta):", ""]
        lines += [f"- {orden_row_label(r)}" for r in free[:ORDEN_REVIEW_NEXT]]
    lines += ["", "> ", ""]
    return lines


MAINTENANCE_EVERY = 4       # cada cuántos lotes el review recuerda el mantenimiento de Anki y toca la retrospectiva
SINE_QUA_NON = "## Sine qua non"   # primer apartado del review: lo único que hace falta contestar
SINE_QUA_NON_MAX = 7
FRICTIONS = "## Fricciones del proceso"   # apartado obligatorio del log: qué estorbó al trabajar
STATE = DIGESTS / "state.md"       # estado vivo: se reescribe en cada lote; cada punto con su fuente
STATE_HEADER = ("<!-- ESTADO: la foto de ahora (nivel, clases, método, avisos y decisiones abiertas). Se reescribe "
                "en cada lote; lo que deja de ser cierto se quita. Cada punto enlaza al log, review archivado o "
                "documento de donde sale. El seguimiento de cada lote se escribe desde aquí y el último log. -->")
STATE_SECTIONS = ["## Nivel", "## Las clases", "## Tu método", "## Avisos abiertos", "## Decisiones pendientes"]
MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
STABLE_LINK = re.compile(r"^/(2-digests|1-inbox/history|docs|3-data)/")   # lo que no se mueve al cerrar un lote


def md_slug(heading, seen=None):
    """Ancla de un título de Markdown como la calcula GitHub: minúsculas, sin puntuación ni emojis, espacios a
    guiones; los repetidos llevan -1, -2…"""
    slug = re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
    if seen is not None:
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        slug = f"{slug}-{n}" if n else slug
    return slug


def md_anchors(text):
    seen, out, fence = {}, set(), False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^#{1,6} +(.+?)\s*#*$", line)
        if m:
            out.add(md_slug(m.group(1), seen))
    return out


def link_errors(where, text, stable_only):
    """Enlaces rotos de un documento: el archivo (ruta desde la raíz, empezando por /) y su ancla tienen que existir.
    `stable_only`: solo rutas que no cambian al cerrar lotes (el review del inbox se archiva y su ruta cambia)."""
    errors = []
    own = md_anchors(text)
    for target in MD_LINK.findall(text):
        if target.startswith(("http://", "https://")):
            continue
        path, _, anchor = target.partition("#")
        if not path:
            if anchor not in own:
                errors.append(f"{where}: el ancla #{anchor} no existe en el propio documento")
            continue
        if not path.startswith("/"):
            errors.append(f"{where}: {target}: los enlaces van desde la raíz del repositorio (/2-digests/…), "
                          "para que no se rompan al archivar")
            continue
        if stable_only and not STABLE_LINK.match(path):
            errors.append(f"{where}: {target}: enlaza a algo que se mueve al cerrar lotes; usa el log "
                          "(/2-digests/…) o lo archivado (/1-inbox/history/…)")
            continue
        f = ROOT / path.lstrip("/")
        if not f.is_file():
            errors.append(f"{where}: {target}: el archivo no existe")
        elif anchor and anchor not in md_anchors(f.read_text(encoding="utf-8")):
            errors.append(f"{where}: {target}: el ancla #{anchor} no existe en {path}")
    return errors


def md_section(text, heading):
    """Las líneas de un apartado «## …», hasta el siguiente del mismo nivel o superior; None si no está."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == heading:
            end = next((j for j in range(i + 1, len(lines)) if re.match(r"^#{1,2} ", lines[j])), len(lines))
            return lines[i + 1:end]
    return None


def review_rules(batch, text):
    """El review empieza por «Sine qua non»: entre 1 y SINE_QUA_NON_MAX puntos (o «(nada)»), cada uno con su línea
    «>» y un enlace a donde está el detalle; y ningún enlace del review está roto."""
    where = f"1-inbox/review-{batch}.md"
    first = next((line.strip() for line in text.splitlines() if line.startswith("## ")), None)
    if first != SINE_QUA_NON:
        return [f"{where}: el primer apartado tiene que ser «{SINE_QUA_NON[3:]}» (lo único que hace falta contestar)"]
    errors, body = [], md_section(text, SINE_QUA_NON)
    points = [(i, line) for i, line in enumerate(body) if line.startswith("- ")]
    if not points:
        errors.append(f"{where}: «{SINE_QUA_NON[3:]}» está vacío; si no hace falta nada, «- (nada)»")
    elif not (len(points) == 1 and points[0][1].strip() == "- (nada)"):
        if len(points) > SINE_QUA_NON_MAX:
            errors.append(f"{where}: «{SINE_QUA_NON[3:]}» tiene {len(points)} puntos; como mucho "
                          f"{SINE_QUA_NON_MAX}: lo demás va en su apartado")
        for k, (i, line) in enumerate(points):
            end = points[k + 1][0] if k + 1 < len(points) else len(body)
            block = body[i:end]
            if not MD_LINK.search("\n".join(block)):
                errors.append(f"{where}: «{line[2:42]}…» necesita un enlace a donde está el detalle")
            if not any(b.strip().startswith(">") for b in block[1:]):
                errors.append(f"{where}: «{line[2:42]}…» necesita debajo su línea «>»")
    return errors + link_errors(where, text, stable_only=False)


def state_rules(batch, text):
    """El estado vivo está al día con este lote, tiene sus apartados y cada punto enlaza a su fuente estable."""
    errors = []
    if not text.startswith(STATE_HEADER):
        errors.append("2-digests/state.md debe empezar con STATE_HEADER (anki.py)")
    if f"# Estado tras el lote {batch}" not in text.splitlines():
        errors.append(f"2-digests/state.md no está al día: su título debe ser «# Estado tras el lote {batch}»")
    for s in STATE_SECTIONS:
        body = md_section(text, s)
        if body is None:
            errors.append(f"2-digests/state.md: falta el apartado «{s[3:]}»")
            continue
        for line in body:
            if line.startswith("- ") and line.strip() != "- (nada)" and not MD_LINK.search(line):
                errors.append(f"2-digests/state.md, «{s[3:]}»: «{line[2:42]}…» necesita el enlace a su fuente")
    return errors + link_errors("2-digests/state.md", text, stable_only=True)


def balance_section():
    """El apartado «Carga y equilibrio» del review, calculado de Anki al escribirlo: los números y, por cada aviso, un
    punto con su línea «>». Sin Anki abierto, queda la indicación para que el agente lo complete con `stats`."""
    got = balance_from_anki()
    if got is None:
        return ["<!-- Anki no respondía al escribir el review: lo completa el agente con «Carga y equilibrio» de "
                "`anki.py stats`, y cada aviso con su línea «>» -->"]
    lines, warns = got
    points = [x for w in warns for x in (f"- ⚠ {w}", "  > ")]
    return [f"- {line}" for line in lines] + [""] + (
        points or ["Todo dentro de lo previsto (docs/goal.md, «Cuánto y en qué proporción»)."])


def write_review_doc(batch, osm):
    """Deja en 1-inbox/ el review del lote: lo que falta (calculado) y los apartados que completa el agente.
    Cada punto lleva debajo una línea «>» para que YAGO escriba."""
    INBOX.mkdir(exist_ok=True)
    if (INBOX / f"review-{batch}.md").exists():      # el del lote anterior se archiva al cerrar este
        print(f"AVISO  ya existe review-{batch}.md: no se sobrescribe.")
        return
    lines = [REVIEW_HEADER.format(batch=batch), "", f"# Review del lote {batch}", "",
             SINE_QUA_NON, "", "Lo único que necesito que contestes para el siguiente lote. Todo lo demás, más "
             "abajo, es para cuando quieras ahondar.", "",
             f"<!-- lo completa el agente: como mucho {SINE_QUA_NON_MAX} puntos, solo lo que cambia el mazo según "
             "la respuesta (sentido o lectura dudosos, algo por verificar, una decisión). Cada punto, una pregunta "
             "concreta, un enlace a donde está el detalle (#apartado de este review o /2-digests/…) y su línea «>». "
             "Si no hace falta nada: «- (nada)» -->", "",
             "## Cómo vas", "",
             "<!-- lo completa el agente desde 2-digests/state.md, igual que «Seguimiento» en el log: nivel, las "
             "clases, tu método y avisos -->", "", "> ", "",
             "## Lo que más te cuesta", "",
             "<!-- lo completa el agente con `anki.py stats`: lo que más fallas en Anki y qué propone (una frase, "
             "un contraste, bajar su `use`); cada punto con su línea «>» -->", "",
             "## Carga y equilibrio", "", *balance_section(), "",
             "## Huecos y propuestas", "",
             "<!-- lo completa el agente: huecos temáticos, lo básico del nivel que falta, caracteres con historia, "
             "qué investigar después; cada uno con su línea «>». Debajo, si hay orden local, la propuesta calculada "
             "del orden ideal de estudio -->", "",
             *orden_section(),
             "## Suenan parecido", "", "Palabras del mazo que solo se separan por algo que cuesta oír (zh / z / j, "
             "-n / -ng, u / ü…) y aún no tienen contraste. Marca las que confundes y el lote siguiente les hace su "
             "tarjeta de oír las dos.", "",
             *near_review_lines(),
             "## Falta", "", "Palabras que quieres decir y aún no aparecen en ninguna frase. Trae una frase de clase "
             "o de tu día a día que las use, o escríbela aquí.", ""]
    for e in osm:
        lines += [f"- {e['hanzi']} {e.get('pinyin', '')} · {e.get('meaning', {}).get('es', '')}", "  > ", ""]
    if not osm:
        lines += ["- (nada)", ""]
    lines += ["## ✅ Entró, con matices para ahondar", "",
              "<!-- lo completa el agente: solo los ✅ que traen relación, mnemotecnia, registro o corrección -->", "",
              "## Pendiente: ✅ sin tarjeta todavía", "", "<!-- lo completa el agente -->", "",
              "## Del desván", "", "<!-- lo completa el agente: lo que entró en este lote desde el desván "
              "(`anki.py attic <lote>`) y por qué despertó -->", "",
              "## No entró, y por qué", "", "<!-- lo completa el agente: 🟡 y ❌, cada uno con su motivo; lo que "
              "se guarda va al desván -->",
              "", "## Por verificar", "", "<!-- lo completa el agente: transcripciones dudosas y glosas corregidas -->", ""]
    if int(batch[:3]) % MAINTENANCE_EVERY == 0:     # cada pocos lotes, el mantenimiento de Anki (docs/owner.md)
        lines += ["## Mantenimiento", "", "Toca el repaso periódico de Anki (docs/owner.md, «Mantenimiento»):", "",
                  "- En Anki desktop: Herramientas → Comprobar multimedia → Borrar no utilizados (sincroniza antes "
                  "y después). Quita los audios que ya no usa ninguna tarjeta; no toca tarjetas ni progreso.",
                  "  > ", "",
                  "## Retrospectiva", "",
                  "<!-- lo completa el agente con `anki.py retro`: qué estorbó al trabajar en los últimos "
                  f"{MAINTENANCE_EVERY} lotes y qué cambio de proceso propone; lo que se acepte va a "
                  "docs/decisions.md -->", "", "> ", ""]
    lines += ["## Tus notas", "", "> ", ""]
    path = INBOX / f"review-{batch}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Escrito {path.relative_to(ROOT)}")


def cmd_attic(batch=None):
    """El desván: todo lo que espera y, con un lote, lo que sus entradas nuevas despiertan (entra en ese lote)."""
    entries, _, _ = load()
    attic, levels = load_attic(), hsk_levels()
    awake = batch_attic_awake(batch) if batch else []
    woken = {a["id"] for a, _ in awake}
    for a in sorted(attic, key=lambda a: (a.get("theme") or "", a["id"])):
        lv = levels.get(a.get("hanzi")) or a.get("level")
        flag = "DESPIERTA" if a["id"] in woken else "espera   "
        print(f"{flag} {a['id']:18} {a['hanzi']:6} {a.get('pinyin', ''):14} HSK {lv}  {a.get('theme')}: "
              f"{a['meaning'].get('es', '')}")
    for a, why in awake:
        print(f"\n→ {a['hanzi']} despierta ({why}): entra en el lote con sus notas y sale del desván.")
    print(f"\n{len(attic)} en el desván" + (f"; {len(awake)} despierta(n) con {batch}." if batch else "."))
    return 0


def mark(item, has_cards):
    u, mods = item.get("use"), use_modalities(item)
    m = "❌" if u == "drop" else "✅" if (mods & {"hear", "say"} or u == "context") else "🟡"
    return m + ("🃏" if has_cards else "")


def cmd_notebook():
    """Regenera 4-notebook/: todo lo aprendido, un archivo por tema, desde 3-data/."""
    entries, sentences, exercises = load()
    themes = load_themes()
    targeted = {t for ex in exercises for t in ex.get("targets", [])}
    eby = {e["id"]: e for e in entries}
    NOTEBOOK.mkdir(exist_ok=True)
    for old in NOTEBOOK.glob("*.md"):
        if old.read_text(encoding="utf-8").startswith("<!-- Generado por `anki.py "):
            old.unlink()
    index = [GENERATED, "", "# Cuaderno", "", "Todo lo aprendido, por temas. ✅ aprender · 🟡 reconocer · ❌ descartado · 🃏 en el mazo.", ""]
    for n, th in enumerate(themes, 1):
        name = f"{n:02d}-{th['id']}.md"
        items = [e for e in entries if e.get("theme") == th["id"]]
        sents = [s for s in sentences if s.get("theme") == th["id"]]
        out = [GENERATED, "", f"# {th['title']}", ""]
        words = [e for e in items if e.get("kind") in ("word", "expression", "character", "component")]
        if words:
            out += ["## Vocabulario", ""]
            for e in words:
                meaning = (e.get("meaning") or {}).get("es", "")
                notes = " · ".join(("💡 " if c.get("kind") == "tip" else "") + c["text"]
                                   for c in e.get("comments", []) if c.get("private", True) is False)
                phon = ipa(e.get("hanzi"), e.get("pinyin")) if e.get("kind") in ("word", "expression") else ""
                out.append(f"- {mark(e, e['id'] in targeted)} {e['hanzi']} {e.get('pinyin', '')}"
                           + (f" [{phon}]" if phon else "") + f" · {meaning}"
                           + (f" · _{POS_LABEL[pos_of(e)]}_" if pos_of(e) in POS_LABEL else "")
                           + (f" · {notes}" if notes else ""))
            out.append("")
        for g in (e for e in items if e.get("kind") == "group"):
            out += [f"## {g['title']}", "", g.get("explanation", ""), ""]
            # Un miembro puede ser una estructura (el eje del tiempo: 过, 了…): se nombra por su plantilla.
            out += [f"- {diagram_name(eby[m['ref']])} {eby[m['ref']].get('pinyin', '')} · {m.get('cue', '')}"
                    for m in g.get("members", []) if m["ref"] in eby]
            out.append("")
        structs = [e for e in items if e.get("kind") == "structure"]
        if structs:
            out += ["## Estructuras", ""]
            for st in structs:
                ex = [sentence_text(x) for x in sentences if x["id"] in st.get("examples", [])]
                out.append(f"- {mark(st, st['id'] in targeted)} `{st['pattern']}` · {(st.get('meaning') or {}).get('es', '')}"
                           + (f" · {' / '.join(ex)}" if ex else ""))
            out.append("")
        for pr in (e for e in items if e.get("kind") == "pronunciation"):
            out += [f"## {pr['title']}", "", " ".join(pr.get("explanation", "").split()), ""]
            out += [f"- {c['text']}" for c in pr.get("comments", []) if c.get("private", True) is False]
            out.append("")
        if sents:
            out += ["## Frases", ""]
            out += [f"- {mark(s, s['id'] in targeted)} {sentence_shown(s)} · {sentence_pinyin(s)} · "
                    f"{s['translation'].get('es', '')}" for s in sents]
            out.append("")
        (NOTEBOOK / name).write_text("\n".join(out), encoding="utf-8")
        index.append(f"- [{th['title']}]({name}) · {len(items)} entradas, {len(sents)} frases")
    (NOTEBOOK / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"Cuaderno regenerado: {len(themes)} temas en {NOTEBOOK.relative_to(ROOT)}/")
    return 0


# ---------------------------------------------------------------- validación

PINYIN_AFTER = re.compile(r"^\s*\(?[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]+", re.I)


CJK_PIECE = re.compile(r"[㐀-鿿][㐀-鿿，。？！、…：；]*")


def stack_html(items):
    """Uno debajo de otro, con una línea solo para «/» entre medio: lo que se compara, grande y bien separado."""
    return '<div class="stack">' + '<div class="slash">/</div>'.join(items) + "</div>"


def nuance_pieces(text):
    """(trozos en chino, pregunta) de la consigna de un matiz: «我都喜欢 y 我什么都喜欢: ¿qué cambia?» da los dos trozos
    y «¿Qué cambia?». Si el chino no va delante de los dos puntos, la consigna se queda entera."""
    text = text or ""
    head, sep, rest = text.partition(": ")
    pieces = CJK_PIECE.findall(head if sep else text)
    if sep and pieces and not re.sub(r"[\s,y/o]+", "", CJK_PIECE.sub("", head)):
        k = next((i for i, ch in enumerate(rest) if ch.isalpha()), 0)
        return pieces, rest[:k] + rest[k:k + 1].upper() + rest[k + 1:]
    return pieces, text


def nuance_audio_pieces(ex, eby):
    """Los trozos de la consigna de un matiz que suenan delante: todos menos los calcos erróneos que la tarjeta
    compara (`prompt.no_audio`: 我是高兴 no debe sonar como si fuera chino) y los componentes (亻, 讠), que la voz
    sintética no sabe leer."""
    p = ex.get("prompt") or {}
    comps = {e.get("hanzi") for e in eby.values() if e.get("kind") == "component"}
    return [x for x in nuance_pieces(p.get("text"))[0] if x not in (p.get("no_audio") or []) and x not in comps]


def sentence_by_text(text, sby):
    want = (text or "").rstrip("。？！?!")
    return next((s for s in sby.values() if sentence_text(s).rstrip("。？！?!") == want), None)


def chinese_pinyin(text, eby, sby):
    """El pinyin de un texto en chino: el de la frase o la entrada del mazo si coincide; si no, palabra a palabra con
    las del mazo y pypinyin para lo demás."""
    from pypinyin import Style, lazy_pinyin
    s = sentence_by_text(text, sby)
    if s:
        return sentence_pinyin(s)
    clean = re.sub(r"[，。？！、…：；]", "", text)
    by_hz = {e["hanzi"]: e["pinyin"] for e in eby.values() if e.get("hanzi") and e.get("pinyin") and e.get("use") != "drop"}
    out, i = [], 0
    while i < len(clean):
        for n in range(min(6, len(clean) - i), 0, -1):
            if n > 1 and clean[i:i + n] in by_hz:
                out.append(by_hz[clean[i:i + n]])
                i += n
                break
        else:
            out.append(" ".join(lazy_pinyin(clean[i], style=Style.TONE)))
            i += 1
    return " ".join(out)


def said_translation(prompt, eby, sby, lang="es"):
    """La traducción de lo que te dicen: la de la frase del mazo, la de la entrada o `said_es` escrita a mano."""
    s = sentence_by_text(prompt.get("said"), sby)
    if s:
        return s["translation"].get(lang, "")
    e = next((e for e in eby.values() if e.get("hanzi") == (prompt.get("said") or "").rstrip("。？！?!")), None)
    return prompt.get("said_es") or ((e.get("meaning") or {}).get(lang, "") if e else "")


def answer_lines(text):
    """Una explicación en frases, una por línea: corta tras «.», «!» o «?» seguidos de espacio y mayúscula o de
    apertura (¿, ¡, «). Lo que va entre paréntesis (el pinyin) no se corta (review 017: «así en párrafo no se entiende
    nada»)."""
    if not text:
        return []
    return [p for p in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«])", text.strip()) if p]


def answer_lines_html(text):
    return "<br>".join(esc(p) for p in answer_lines(text))


def nuance_split(ans):
    """La respuesta de un matiz y su porqué (interruptor `short-gradable-answer`): delante, una línea que se puntúa de
    cabeza; el resto, en el panel «Por qué». Con `answer.short`, la respuesta es esa línea y `meaning` entero va al
    panel. Sin ella, una respuesta corta se queda como está, y una larga deja delante su primera frase."""
    full = (ans.get("meaning") or "").strip()
    if ans.get("short"):
        return ans["short"].strip(), full
    if len(full) <= ANSWER_MAX:
        return full, ""
    lines = answer_lines(full)
    return lines[0], " ".join(lines[1:])


_PINYIN_BY_HZ = {}
TONE_MARK = re.compile(r"[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]")
LATIN_AFTER = re.compile(r"^\s*([A-Za-züÜāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ']+)")
PINYIN_WORD = re.compile(r"^(?:(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?(?:iang|iong|uang|ueng|ang|eng|ing|ong|ian|iao|uai|uan|üan|"
                         r"ai|ei|ao|ou|an|en|er|in|un|ün|ia|ie|iu|ua|uo|ui|üe|a|o|e|i|u|ü)r?)+$")


def _deck_pinyin(eby, sby):
    """hanzi → pinyin de las frases y entradas del mazo (una vez por mazo cargado: se pide en cada panel)."""
    key = (id(eby), len(eby), id(sby), len(sby))
    if key not in _PINYIN_BY_HZ:
        by_hz = {sentence_text(s).rstrip("。？！?!"): sentence_pinyin(s) for s in sby.values()}
        by_hz |= {e.get("hanzi"): e.get("pinyin") for e in eby.values() if e.get("hanzi") and e.get("pinyin")}
        _PINYIN_BY_HZ.clear()
        _PINYIN_BY_HZ[key] = by_hz
    return _PINYIN_BY_HZ[key]


def _pinyin_follows(rest, py):
    """Si lo que sigue a un trozo en chino ya es su pinyin: entre paréntesis, sus mismas sílabas (吗 ma), o una
    palabra con tilde que se lee como sílabas de pinyin (得 děi). Una palabra en español detrás («约 es quedar»,
    «约 está») no lo es."""
    if re.match(r"^\s*\(\s*[A-Za-züāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]", rest):
        return True
    m = LATIN_AFTER.match(rest)
    if not m:
        return False
    word = strip_tones(m.group(1)).lower().replace("'", "")
    if word == compact(strip_tones(py)).lower().replace("'", ""):
        return True
    return bool(TONE_MARK.search(m.group(1)) and PINYIN_WORD.match(word))


def run_pinyin(run, by_hz, prefer=None):
    """El pinyin de un trozo en chino: entero si el mazo lo tiene (o `prefer`); si no, palabra a palabra con las
    del mazo de dos o más hanzi (朋友 péngyou, no péng yǒu), y lo demás con pypinyin, que lee cada carácter en su
    contexto (走了 le)."""
    from pypinyin import Style, lazy_pinyin
    prefer = prefer or {}
    if run in prefer or run in by_hz:
        return prefer.get(run) or by_hz[run]
    chars = lazy_pinyin(run, style=Style.TONE)
    if len(chars) != len(run):
        return " ".join(chars)
    out, i = [], 0
    while i < len(run):
        for n in range(min(4, len(run) - i), 0, -1):
            piece = run[i:i + n]
            py = prefer.get(piece) or (by_hz.get(piece) if n > 1 else None)
            if py:
                out.append(py)
                i += n
                break
        else:
            out.append(chars[i])
            i += 1
    return " ".join(out)


def annotate_pinyin(text, eby, sby, prefer=None, known=""):
    """Cada trozo en chino de una explicación lleva su pinyin detrás, «你好 (nǐ hǎo)», salvo si ya lo lleva
    (`pinyin-in-panels`). `prefer` (hanzi → pinyin, las entradas de la tarjeta) fija la lectura de un polífono
    (得 děi o de); luego, las entradas y frases del mazo, y pypinyin. Una vez por trozo en cada texto (lo repetido
    ya se leyó), y nunca lo que está en `known` (lo que el panel ya muestra con su pinyin, como el miembro de su
    fila). Lo que pypinyin no sabe leer (un radical suelto) se queda como está."""
    by_hz = _deck_pinyin(eby, sby)
    out, pos, seen = [], 0, set()
    for m in HAN.finditer(text or ""):
        out.append(text[pos:m.end()])
        pos = m.end()
        run = m.group(0)
        if run in seen or (known and run in known):
            continue
        seen.add(run)
        py = run_pinyin(run, by_hz, prefer)
        # Lo que pypinyin no lee, o lee sin tono y el mazo no tiene (un radical suelto: 氵), se queda sin pinyin.
        if HAN.search(py) or (run not in by_hz and not TONE_MARK.search(py)) or _pinyin_follows(text[pos:], py):
            continue
        out.append(f" ({py})")
    out.append(text[pos:])
    return "".join(out)


def answer_hanzi(ex, sby):
    if ex.get("answer", {}).get("hanzi"):
        return ex["answer"]["hanzi"]
    if ex.get("sentence") in sby:
        return sentence_text(sby[ex["sentence"]])
    return None


def wants_audio(ex, eby):
    """Si la respuesta lleva audio. El contraste visual (大/太/天) se decide mirando la
    forma: no lo necesita. El de homófonos y el de palabras que se parecen al oído sí, porque el
    sonido es lo que se contrasta."""
    if ex.get("type") in ("components", "nuance", "pattern", "comprehension", "compose"):   # comprensión y construir:
        return False                                                                         # el audio va por frase
    if ex.get("type") == "charsound":
        # Un hanzi suelto se lee mal en voz sintética si tiene otra lectura (什 shí, 么 yāo): suenan sus palabras.
        return False
    if ex.get("type") == "contrast":
        return eby.get(ex.get("group"), {}).get("basis") in ("homophone", "soundalike")
    return True


def required_audio(entries, sentences, exercises):
    """Textos chinos que necesitan audio: respuestas, frases y pronunciación."""
    sby = {s["id"]: s for s in sentences}
    eby = {e["id"]: e for e in entries}
    texts = set()
    for ex in exercises:
        if answer_hanzi(ex, sby) and wants_audio(ex, eby):
            texts.add(answer_hanzi(ex, sby))
        for it in ex.get("pair", []):     # pareja para oír: suenan las dos
            texts.add(it["hanzi"])
        if (ex.get("prompt") or {}).get("said"):   # lo que te dicen en una situación, en su bocadillo
            texts.add(ex["prompt"]["said"])
        if ex.get("type") == "nuance":             # lo que compara un matiz suena delante, trozo a trozo
            texts.update(nuance_audio_pieces(ex, eby))
    for s in sentences:                   # toda frase puede salir como ejemplo en cualquier tarjeta
        texts.add(sentence_text(s))
    for e in entries:
        if e.get("audio_text"):
            texts.add(e["audio_text"])
    return texts


NOTE_MARKS = re.compile(r"→|←|>>>|<<<|\bw/|♡|\+ ?intenso")


def comment_style(c):
    """Por qué el texto visible de un comentario no está bien redactado (docs/design.md, «Comentarios»), o None.
    Las pistas de sonido (`sound`) se escriben tal cual y no se comprueban."""
    text = (c.get("text") or "").strip()
    if c.get("kind") == "sound" or not text:
        return None
    first = next((ch for ch in text if ch.isalpha()), "")
    if first and first.islower():
        return "empieza en minúscula"
    if text[-1] not in ".!?»)":
        return "no termina en punto"
    if NOTE_MARKS.search(text):
        return "lleva símbolos de apunte (flechas, w/, ♡, + intenso)"
    return None


HAN = re.compile(r"[\u3400-\u9fff]+")
HAN_CHARS = re.compile(r"[\u3400-\u9fff]")
PRIVATE_GUARD = ROOT / "private" / "forbidden.txt"   # solo en local: nombres de fuentes que no pueden aparecer


def private_terms():
    if not PRIVATE_GUARD.exists():
        return []
    return [t.strip() for t in PRIVATE_GUARD.read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")]


def unmarked_levels(text, own_level, known_hanzi, levels):
    """Palabras de la lista del HSK (de dos caracteres o más) que una nota menciona sin estar en el mazo, de nivel
    superior al de su entrada y sin «[HSK n]» antes del final de la oración. Se corta el texto dando prioridad a las
    palabras del mazo (两个人 es 两 + 个 + 人, no 个人); basta con marcar la primera mención, o una marca al final de
    una lista. Los hanzi sueltos de una nota son piezas de un carácter: su estatus lo cubre otra regla."""
    out, marked = [], set()
    for m in HAN.finditer(text or ""):
        run, i = m.group(), 0
        while i < len(run):
            size = next((k for k in range(min(len(run) - i, 4), 0, -1) if run[i:i + k] in known_hanzi), 0)
            if size:
                i += size
                continue
            size = next((k for k in range(min(len(run) - i, 4), 1, -1) if run[i:i + k] in levels), 0)
            if not size:
                i += 1
                continue
            w, lv = run[i:i + size], levels[run[i:i + size]]
            rest = re.split(r"[。;]|\.\s", text[m.start() + i + size:], maxsplit=1)[0]
            if w not in marked and lv > (own_level or 1):
                if "[HSK" in rest:
                    marked.add(w)
                else:
                    out.append(f"{w} [HSK {lv}]")
                    marked.add(w)
            i += size
    return out


def grammar_rules(entries, sentences, eby, sby, errors, warnings):
    """Categoría gramatical de cada palabra y estructuras bien formadas, con ejemplos que las cumplen."""
    for e in entries:
        if e.get("kind") in ("word", "expression"):
            p = pos_of(e)
            if not p:
                errors.append(f"{e['id']}: sin categoría gramatical: la lista del HSK no la da; pon pos ({', '.join(POS_LABEL)})")
            elif p not in POS_LABEL:
                errors.append(f"{e['id']}: pos «{p}» no es ninguna de {', '.join(POS_LABEL)}")
            off = official_pos(e.get("hanzi")) if e.get("kind") == "word" else None
            if e.get("pos") and off and e["pos"] != off and not e.get("pos_reason"):
                warnings.append(f"{e['id']}: pos «{e['pos']}» distinto del de la lista («{off}»): pon pos_reason")
        if e.get("kind") != "structure":
            continue
        sid = e["id"]
        toks = pattern_tokens(e.get("pattern"))
        if not toks:
            errors.append(f"{sid}: estructura sin pattern")
            continue
        for kind, text in toks:
            if kind == "slot" and text not in SLOTS:
                errors.append(f"{sid}: hueco {{{text}}} desconocido (valen {', '.join(SLOTS)})")
        fixed = [t for k, t in toks if k == "fixed"]
        refs = [r for r in e.get("refs", []) if r in eby]
        if [eby[r].get("hanzi") for r in refs] != fixed:
            errors.append(f"{sid}: refs deben ser, en orden, las entradas de las piezas fijas {fixed}")
            continue                     # sin piezas bien enlazadas no se pueden comprobar los ejemplos
        if not e.get("examples"):
            errors.append(f"{sid}: una estructura necesita al menos una frase de ejemplo (examples)")
        if not (e.get("meaning") or {}).get("es"):
            errors.append(f"{sid}: falta meaning.es (qué expresa la estructura)")
        if use_modalities(e) & {"hear", "say"}:
            con = e.get("contrast") or {}
            if con.get("right") not in sby or not con.get("wrong") or not (con.get("why") or {}).get("es"):
                errors.append(f"{sid}: falta contrast {{right: frase del mazo, wrong: calco erróneo, why: {{es, en}}}}: "
                              f"la tarjeta opone la frase buena al calco")
            elif han_only(con["wrong"]) == han_only(sentence_text(sby[con["right"]])):
                errors.append(f"{sid}: el calco erróneo es igual que la frase buena")
        for xid in e.get("examples", []):
            x = sby.get(xid)
            if not x:
                errors.append(f"{sid}: ejemplo «{xid}» no existe")
                continue
            segs = [g for g in x.get("segments", []) if g.get("ref")]
            ids = [g["ref"] for g in segs]
            # Las piezas fijas, en orden, en la frase; y a su lado, palabras de la categoría del hueco.
            pos_i, at = 0, []
            for r in refs:
                while pos_i < len(ids) and ids[pos_i] != r:
                    pos_i += 1
                if pos_i == len(ids):
                    break
                at.append(pos_i)
                pos_i += 1
            if len(at) != len(refs):
                errors.append(f"{sid}: el ejemplo {xid} no contiene {fixed} en ese orden")
                continue
            ti = [i for i, (k, _) in enumerate(toks) if k == "fixed"]
            for n, i in enumerate(ti):
                for side, j in ((-1, i - 1), (1, i + 1)):
                    if 0 <= j < len(toks) and toks[j][0] == "slot" and toks[j][1] in SLOTS:
                        k = at[n] + side
                        if 0 <= k < len(segs):
                            got = pos_of(eby.get(segs[k]["ref"], {}))
                            if got and SLOTS[toks[j][1]][1] and got not in SLOTS[toks[j][1]][1]:
                                warnings.append(f"{sid}: en {xid}, «{segs[k]['text']}» ({POS_LABEL.get(got, got)}) ocupa el hueco "
                                                f"{{{toks[j][1]}}}; ¿ejemplo o plantilla equivocados?")


def is_erhua(e):
    """Una palabra con 儿 fundido con la sílaba anterior (哪儿 nǎr): forma del norte, no del estándar."""
    hz, py = e.get("hanzi") or "", strip_tones(e.get("pinyin") or "").lower()
    return len(hz) > 1 and hz.endswith("儿") and py.endswith("r") and not py.endswith("er")


# Una cifra por tarjeta (`one-number-per-card`, YAGO 2026-12-04): una frase o una respuesta no encadena varios números
# sueltos (五十三，二十二，七十二…). Un trozo entre comas o pausas es «un número» si solo lleva cifras y sus unidades
# de hora, fecha, edad o precio (九点五十五分, 二零零八年, 十五块); dos o más seguidos son una ristra. Un teléfono o
# una secuencia fija (contar del uno al diez) se oyen como una sola cosa: `accept_number_run` con su motivo.
NUMBER_CHARS = set("零〇一二三四五六七八九十百千万亿两幺0123456789")
NUMBER_UNITS = set("点分秒年月号日岁块毛角半刻钟上下中早晚午")
NUMBER_PAUSES = re.compile(r"[，、；。,;:：！？!?·\s]+")


def number_run(text):
    """Los números sueltos que van seguidos en un texto chino (la ristra más larga), o [] si no hay dos seguidos."""
    best, run = [], []
    for piece in NUMBER_PAUSES.split(text or ""):
        if not piece:
            continue
        if any(c in NUMBER_CHARS for c in piece) and all(c in NUMBER_CHARS or c in NUMBER_UNITS for c in piece):
            run.append(piece)
        else:
            run = []
        if len(run) > len(best):
            best = list(run)
    return best if len(best) >= 2 else []


def number_run_rules(sentences, exercises, errors):
    """`one-number-per-card`: error por cada frase o respuesta en chino con varios números seguidos, salvo una unidad
    natural aceptada con motivo (`accept_number_run`)."""
    for it in list(sentences) + list(exercises):
        text = ("".join(seg.get("text", "") for seg in it.get("segments", [])) if is_sentence(it)
                else (it.get("answer") or {}).get("hanzi") or "")
        run = number_run(text)
        reason = it.get("accept_number_run")
        if reason is not None and not (isinstance(reason, str) and reason.strip()):
            errors.append(f"{it['id']}: accept_number_run necesita su motivo (un teléfono, una secuencia fija)")
        elif run and not reason:
            errors.append(f"{it['id']}: {len(run)} números seguidos ({'，'.join(run)}): una tarjeta de oír o decir "
                          "lleva un solo número o una unidad natural (una hora, una fecha, un teléfono). Partirla en "
                          "una frase por número, o `accept_number_run` con motivo si se oye como una sola cosa")


# El tono que se dice, escrito (docs/design.md, «Datos»: `sandhi`): 不 delante de cuarto tono se escribe bú (不对
# búduì, 不客气 bú kèqi); 一 delante de cuarto tono, yí (一下 yíxià, 一份 yí fèn), y delante de primero, segundo o
# tercero, yì (一起 yìqǐ). Sin cambio cuando cuenta o numera: cifra a cifra (一九八七), detrás de 第 o de otra cifra,
# delante de 月, 号 o 日, y al final. Átonos (对不起, 猜一猜), como están.
SANDHI_KEEP_BEFORE = NUMBER_CHARS | set("月号日楼层")
SANDHI_KEEP_AFTER = NUMBER_CHARS | set("第")


def sandhi_slips(pieces):
    """[(carácter, sílaba escrita, sílaba que se dice)] de los 不 y 一 cuyo pinyin no lleva el tono que se dice.
    `pieces`: [(hanzi, pinyin)] seguidos (los trozos de una frase, o una entrada sola); un trozo cuyo pinyin no alinea
    con sus hanzi corta la cadena: no se compara a través de él."""
    run = []                                       # [(carácter, sílaba, tono)] o None donde se corta
    for hanzi, reading in pieces:
        chars = "".join(c for c in hanzi or "" if "一" <= c <= "鿿")
        syl = syllable_tones(chars, reading) if chars and reading else None
        run += [(c, b, t) for c, (b, t) in zip(chars, syl)] if syl else [None]
    out = []
    for k, cur in enumerate(run):
        if not cur or cur[0] not in "不一" or cur[2] == 5 or k + 1 >= len(run) or not run[k + 1]:
            continue
        c, bare, tone = cur
        nxt_c, nxt = run[k + 1][0], run[k + 1][2]
        if c == "不":
            want = 2 if nxt == 4 else 4 if tone == 2 else tone
        else:
            prev = run[k - 1][0] if k and run[k - 1] else ""
            if (prev and prev in SANDHI_KEEP_AFTER) or nxt_c in SANDHI_KEEP_BEFORE or nxt not in (1, 2, 3, 4):
                continue
            want = 2 if nxt == 4 else 4
        if want != tone:
            out.append((c, numeric_to_marked(f"{bare}{tone}"), numeric_to_marked(f"{bare}{want}")))
    return out


def sandhi_rules(entries, sentences, exercises, errors):
    """不 y 一 con el tono que se dice, en las frases (trozo a trozo, mirando el siguiente), las entradas y las
    respuestas de las tarjetas."""
    for s in sentences:
        pieces = [(seg["text"], seg.get("pinyin")) for seg in s.get("segments", []) if HAN.search(seg.get("text") or "")]
        for c, wrote, said in sandhi_slips(pieces):
            errors.append(f"{s['id']}: {c} se escribe {said}, no {wrote} (el tono que se dice; con `sandhi: true`)")
    items = [(e["id"], e.get("hanzi"), e.get("pinyin")) for e in entries if e.get("kind") in ("word", "expression")]
    items += [(x["id"], (x.get("answer") or {}).get("hanzi"), (x.get("answer") or {}).get("pinyin")) for x in exercises]
    for iid, hz, py in items:
        for c, wrote, said in sandhi_slips([(hz, py)]):
            errors.append(f"{iid}: {c} se escribe {said}, no {wrote} (el tono que se dice, como en el resto del mazo)")


def standard_rules(entries, sentences, eby, errors, warnings):
    """Mandarín estándar y contrastes (docs/goal.md, 2026-10-01): nada de erhua ni regionalismos en el mazo,
    y aviso de palabras que suenan igual y aún no se contrastan."""
    for e in entries:
        if is_erhua(e) and e.get("use") != "drop":
            errors.append(f"{e['id']} ({e['hanzi']}): erhua, forma del norte: se descarta con use: drop y se usa la "
                          f"estándar (哪里, no 哪儿)")
    for s in sentences:
        for seg in s.get("segments", []):
            if eby.get(seg.get("ref"), {}).get("use") == "drop":
                errors.append(f"{s['id']}: usa {seg['text']}, descartada (use: drop)")
    together = set()
    for g in entries:
        if g.get("kind") == "group":
            refs = [m["ref"] for m in g.get("members", [])]
            together |= {(a, b) for a in refs for b in refs}
    # Parejas ya miradas y que no piden contraste (`alike_seen` en una de las dos entradas): el aviso no se repite.
    for e in entries:
        for other in e.get("alike_seen") or []:
            if other not in eby:
                warnings.append(f"{e['id']}: alike_seen nombra {other}, que no existe")
            together |= {(e["id"], other), (other, e["id"])}
    sound = {}
    for e in entries:
        if e.get("kind") in ("word", "expression") and use_modalities(e) & {"hear", "say"} and e.get("pinyin"):
            sound.setdefault(compact(strip_tones(e["pinyin"])), []).append(e)
    for same in sound.values():
        for i, a in enumerate(same):
            for b in same[i + 1:]:
                if a.get("hanzi") != b.get("hanzi") and (a["id"], b["id"]) not in together:
                    warnings.append(f"{a['id']} {a['hanzi']} y {b['id']} {b['hanzi']} suenan igual (sin tonos) y no están "
                                    f"en ningún grupo: ¿contrastarlos (homophone o soundalike)? Si no hace falta, `alike_seen` "
                                    f"en una de las dos")


PINYIN_INITIALS = sorted("b p m f d t n l g k h j q x zh ch sh r z c s y w".split(), key=len, reverse=True)
# Lo que a un hispanohablante le cuesta separar de oído (YAGO, review 011: «detectar las palabras que suenan
# similar, de forma sistemática»): iniciales que se confunden y finales que se confunden.
NEAR_INITIALS = [{"zh", "z", "j"}, {"ch", "c", "q"}, {"sh", "s", "x"}, {"b", "p"}, {"d", "t"}, {"g", "k"}]
NEAR_FINALS = [{"an", "ang"}, {"en", "eng"}, {"in", "ing"}, {"ian", "iang"}, {"uan", "uang"}, {"u", "ü"}, {"iu", "ue"}]
NEAR_MAX = 12   # parejas que propone cada review, como mucho


def near_syllables(a, b):
    """Si dos sílabas sin tono solo se separan por algo que se confunde: la inicial (zh / z / j…) o la final (-n / -ng,
    u / ü, iu / ue). Devuelve qué las separa, o None."""
    def split(syl):
        initial = next((i for i in PINYIN_INITIALS if syl.startswith(i)), "")
        return initial, syl[len(initial):]
    (ia, fa), (ib, fb) = split(a), split(b)
    if fa == fb and ia != ib and any({ia, ib} <= g for g in NEAR_INITIALS):
        return f"{ia} / {ib}"
    if ia == ib and fa != fb and any({fa, fb} <= g for g in NEAR_FINALS):
        return f"{fa} / {fb}"
    return None


def near_soundalikes(entries, exercises):
    """[(a, b, qué las separa)]: palabras del mazo para oír o decir con las mismas sílabas salvo una, que solo se
    separa por algo que se confunde (`near_syllables`). Sin las que ya están en un mismo grupo o en una pareja para
    oír (`x.pair.`), una vez por pareja de hanzi y lo más básico primero. Lo idéntico sin tonos lo vigila `check`."""
    together = set()
    for g in entries:
        if g.get("kind") == "group":
            hz = {(next((e for e in entries if e.get("id") == m["ref"]), {}) or {}).get("hanzi") for m in g["members"]}
            together |= {frozenset((a, b)) for a in hz for b in hz if a and b}
    for ex in exercises:
        hz = [it.get("hanzi") for it in ex.get("pair") or []]
        together |= {frozenset((a, b)) for a in hz for b in hz if a and b}
    levels, eby = hsk_levels(), {e["id"]: e for e in entries}
    words = {}
    for e in entries:
        if e.get("kind") in ("word", "expression") and use_modalities(e) & {"hear", "say"} and e.get("hanzi") not in words:
            syl = syllable_tones(e["hanzi"], e.get("pinyin"))
            if syl and all(t != "erhua" for _, t in syl):
                words[e["hanzi"]] = (e, [s for s, _ in syl])
    out = []
    for (ha, (a, sa)), (hb, (b, sb)) in itertools.combinations(words.items(), 2):
        if len(sa) != len(sb) or frozenset((ha, hb)) in together:
            continue
        diff = [k for k in range(len(sa)) if sa[k] != sb[k]]
        why = len(diff) == 1 and near_syllables(sa[diff[0]], sb[diff[0]])
        if why:
            out.append((a, b, why))
    lv = lambda e: level_of(e["id"], eby, {}, levels) or 9
    return sorted(out, key=lambda t: (max(lv(t[0]), lv(t[1])), t[0]["id"], t[1]["id"]))


def near_review_lines():
    """El apartado «Suenan parecido» del review: hasta `NEAR_MAX` parejas, cada una con su línea «>»."""
    entries, _, exercises = load()
    lines = []
    for a, b, why in near_soundalikes(entries, exercises)[:NEAR_MAX]:
        lines += [f"- {a['hanzi']} {a.get('pinyin', '')} / {b['hanzi']} {b.get('pinyin', '')} ({why})", "  > ", ""]
    return lines or ["- (nada)", ""]


def connection_rules(entries, sentences, eby, sby, errors, warnings):
    """Conexiones entre hanzi (docs/goal.md, «Cómo se explica un carácter»): un recuadro por entrada, solo con
    caracteres que ya están en el mazo y no son de un nivel superior; y aviso cuando un carácter comparte la pieza
    que da el sonido con otro del mazo y ni la conexión ni las notas lo dicen."""
    levels, chars = hsk_levels(), deck_chars(entries)
    for e in entries:
        con = e.get("connection")
        if not con:
            continue
        if con.get("kind") not in CONNECTION_KINDS:
            errors.append(f"{e['id']}: connection.kind debe ser {', '.join(CONNECTION_KINDS)}")
        if not con.get("with") or not con.get("text"):
            errors.append(f"{e['id']}: connection necesita with (los hanzi con que conecta) y text")
            continue
        mine = level_of(e["id"], eby, sby, levels) or 99
        for ch in con["with"]:
            known = [x for x, _ in chars.get(ch, [])]
            if not known:
                errors.append(f"{e['id']}: connection con {ch}, que no está en el mazo: conecta solo con lo que ya se sabe")
            elif min(level_of(x["id"], eby, sby, levels) or 99 for x in known) > mine:
                warnings.append(f"{e['id']}: connection con {ch}, de un nivel superior: ¿esperar a que llegue?")
        t = con.get("text", "")
        if t and (t[0].islower() or not t.rstrip().endswith((".", "!", "?", "」", "»"))):
            warnings.append(f"{e['id']}: el texto de connection debe empezar en mayúscula y acabar en punto")
    if not hanzi_db():
        return
    # Una vez por carácter: en su entrada propia o, si no la tiene, en la palabra más básica que lo lleva. Una serie
    # ya está contada si alguna nota o conexión del mazo nombra los dos caracteres.
    texts = [c.get("text", "") for x in entries for c in x.get("comments", [])]
    texts += [(x.get("connection") or {}).get("text", "") for x in entries]
    told = lambda a, b: any(a in t and b in t for t in texts)
    for ch, uses in chars.items():
        home = char_home(ch, entries)
        owners = [home] if home is not None else sorted((x for x, _ in uses), key=lambda x: level_of(x["id"], eby, sby, levels) or 99)
        e = owners[0]
        said = " ".join(c.get("text", "") for x in owners + [x for x, _ in uses] for c in x.get("comments", []))
        said += " ".join((x.get("connection") or {}).get("text", "") for x in owners + [x for x, _ in uses])
        mine = level_of(e["id"], eby, sby, levels) or 99
        fam = [d for d in sound_family(ch, uses[0][1], chars) if d not in said and not told(ch, d)
               and min(level_of(x["id"], eby, sby, levels) or 99 for x, _ in chars[d]) <= mine]
        if fam:
            warnings.append(f"{e['id']} {e['hanzi']}: {ch} es de la misma serie fonética que {'、'.join(fam)} "
                            f"(`anki.py hanzi {ch}`): ¿conexión de sonido?")


COMPREHENSION_MIN = 12          # hanzi como mínimo en el texto de una tarjeta de comprensión
COMPREHENSION_SCRIPTS = {"hanzi", "both"}   # hanzi solo (el pinyin, al girar) o con pinyin encima; nunca pinyin solo


def comprehension_rules(ex, eby, sby, errors, warnings):
    """Comprensión lectora (docs/goal.md, «Cómo se practican las frases»): un texto de frases del mazo, en orden, y
    una pregunta sobre lo leído. Sin vocabulario de un nivel superior al del texto en la pregunta."""
    xid, passage = ex["id"], [sby[t] for t in ex.get("targets", []) if t in sby]
    if len(passage) != len(ex.get("targets", [])):
        errors.append(f"{xid}: el texto de una comprensión son frases del mazo (targets: s.…)")
    elif sum(len(han_only(sentence_text(s))) for s in passage) < COMPREHENSION_MIN:
        errors.append(f"{xid}: texto demasiado corto para comprensión (mínimo {COMPREHENSION_MIN} hanzi): "
                      "para una frase sola ya están la lectura y la escucha")
    if ex.get("script", "hanzi") not in COMPREHENSION_SCRIPTS:
        errors.append(f"{xid}: script debe ser {' o '.join(sorted(COMPREHENSION_SCRIPTS))} (nunca pinyin solo)")
    q = ex.get("question") or {}
    if not (q.get("es") or q.get("sentence")):
        errors.append(f"{xid}: falta la pregunta (question: {{es: …}} o {{sentence: s.…}} en chino)")
    if q.get("sentence"):
        if q["sentence"] not in sby:
            errors.append(f"{xid}: la pregunta {q['sentence']} no es una frase del mazo")
        else:
            levels = hsk_levels()
            text = max([level_of(s["id"], eby, sby, levels) or 0 for s in passage] or [0])
            if (level_of(q["sentence"], eby, sby, levels) or 0) > text:
                warnings.append(f"{xid}: la pregunta es de un nivel superior al del texto")
    if not (ex.get("answer") or {}).get("meaning"):
        errors.append(f"{xid}: falta la respuesta (answer: {{meaning: …}})")


COMPOSE_WORDS = (3, 6)          # palabras que da una tarjeta de construir: material para mezclar, no una lista
COMPOSE_MODELS_MIN = 2          # frases modelo como mínimo, cada una con otra mezcla


def compose_rules(ex, eby, sby, errors, warnings):
    """Construir (docs/goal.md, «Cómo se practican las frases»): unas palabras que ya sabe y una escena; dice algo que
    encaje, con esas u otras. Detrás, varias frases del mazo que lo resuelven, cada una con otra mezcla de palabras."""
    xid, words = ex["id"], ex.get("words") or []
    lo, hi = COMPOSE_WORDS
    if not lo <= len(words) <= hi:
        errors.append(f"{xid}: una tarjeta de construir da entre {lo} y {hi} palabras (words)")
    for w in words:
        if (eby.get(w) or {}).get("kind") not in ("word", "expression"):
            errors.append(f"{xid}: {w} no es una palabra del mazo")
    models = [sby[t] for t in ex.get("targets", []) if t in sby]
    if len(models) != len(ex.get("targets", [])) or len(models) < COMPOSE_MODELS_MIN:
        errors.append(f"{xid}: las respuestas modelo son frases del mazo (targets: s.…), al menos {COMPOSE_MODELS_MIN}")
    mixes = []
    for s in models:
        used = frozenset(seg.get("ref") for seg in s.get("segments", [])) & set(words)
        if len(used) < 2:
            warnings.append(f"{xid}: {s['id']} usa menos de dos de sus palabras: no enseña a combinarlas")
        if used in mixes:
            warnings.append(f"{xid}: {s['id']} repite la mezcla de palabras de otra respuesta")
        mixes.append(used)
    if not (ex.get("prompt") or {}).get("text"):
        errors.append(f"{xid}: falta la escena (prompt: {{text: …}})")


def choice_rules(ex, errors, warnings):
    """Elegir entre opciones (a, b, c…): de dos a cinco, y la respuesta es una de ellas."""
    xid, opts = ex["id"], (ex.get("prompt") or {}).get("options") or []
    ans = ex.get("answer") or {}
    if not 2 <= len(opts) <= len(CHOICE_LETTERS) or not all(isinstance(o, str) and o.strip() for o in opts):
        errors.append(f"{xid}: las opciones son de 2 a {len(CHOICE_LETTERS)} textos (prompt: {{options: […]}})")
        return
    letter = ans.get("choice")
    if letter not in CHOICE_LETTERS[:len(opts)]:
        errors.append(f"{xid}: answer.choice debe ser la letra de una opción (a–{CHOICE_LETTERS[len(opts) - 1]})")
    elif ans.get("hanzi") and han_only(ans["hanzi"]) != han_only(opts[CHOICE_LETTERS.index(letter)]):
        warnings.append(f"{xid}: la respuesta no es la opción {letter}")
    if len(set(opts)) != len(opts):
        errors.append(f"{xid}: hay opciones repetidas")


CHOICE_LETTERS = "abcde"


def quality_rules(entries, sentences, exercises, eby, sby, errors, warnings):
    """Reglas de calidad que no dependen del criterio de nadie (docs/design.md y docs/goal.md)."""
    grammar_rules(entries, sentences, eby, sby, errors, warnings)
    standard_rules(entries, sentences, eby, errors, warnings)
    number_run_rules(sentences, exercises, errors)
    sandhi_rules(entries, sentences, exercises, errors)
    no_confundir_rules(entries, sentences, exercises, errors)
    # Series pequeñas, para que salgan en los paneles (`series-panels`, YAGO 2026-12-04: «u should do panels with this
    # kind of comparisons»): una serie más larga que un recuadro no sale en ninguna tarjeta.
    for g in oversized_sets(entries):
        warnings.append(f"{g['id']}: serie de {len(g['members'])} miembros (más de {GROUP_ROWS_MAX}): no sale en el "
                        f"reverso de ninguna tarjeta. Pártela en series pequeñas, que sí salen; la lista entera puede "
                        f"quedarse para el cuaderno con accept_long y su motivo")
    turn_rules(sentences, errors)
    connection_rules(entries, sentences, eby, sby, errors, warnings)
    # Una pregunta, una respuesta (review 013): dos tarjetas que se ven igual al preguntar son la misma para el que
    # aprende; un contraste de oído con una opción que suena igual que la respuesta no se puede acertar.
    for ids in duplicate_prompts(exercises, eby, sby):
        warnings.append(f"misma pregunta en {', '.join(ids)}: fusiona, distingue el anverso o pon same_prompt_ok")
    for xid, hz, same in homophone_contrasts(exercises, eby):
        errors.append(f"{xid}: contraste de oído y {'、'.join(same)} suena igual que {hz}: no se puede acertar "
                      "oyéndolo; pregúntalo por el significado, sin audio (como 他 / 她 / 它)")
    for code, ids in code_collisions(exercises).items():
        errors.append(f"código de tarjeta #{code} repetido en {', '.join(ids)}: cambia uno de los IDs nuevos")
    for ex in exercises:
        silent = (ex.get("prompt") or {}).get("no_audio") or []
        pieces = nuance_pieces((ex.get("prompt") or {}).get("text"))[0] if ex.get("type") == "nuance" else []
        for x in silent:
            if x not in pieces:
                errors.append(f"{ex['id']}: no_audio «{x}» no es uno de los trozos en chino de la consigna del matiz")
        acc = (ex.get("answer") or {}).get("accept")
        if acc is not None and not ((ex.get("answer") or {}).get("typed") and isinstance(acc, list) and acc
                                    and all(isinstance(a, str) and a.strip() for a in acc)):
            errors.append(f"{ex['id']}: answer.accept es una lista de otras respuestas tecleadas y necesita typed")
    levels = hsk_levels()
    known_hanzi = {e.get("hanzi") for e in entries if e.get("hanzi")}
    for e in entries:
        if e.get("kind") in ("group", "structure"):
            continue
        official = levels.get(e.get("hanzi")) if e.get("kind") != "pronunciation" else 1
        # Niveles: oficial si está en la lista; si no, estimado con su motivo.
        if not official and not e.get("level"):
            errors.append(f"{e['id']}: sin nivel. No está en la lista del HSK: pon level (1–7) y level_reason (Niveles)")
        if e.get("level") and not e.get("level_reason"):
            errors.append(f"{e['id']}: level sin level_reason")
        if e.get("sense_level") and not (e.get("level") and e.get("level_reason")):
            errors.append(f"{e['id']}: sense_level necesita level y level_reason (el nivel de este sentido)")
        if official and e.get("level") and e.get("level") != official and e.get("kind") != "pronunciation"                 and not e.get("sense_level"):
            warnings.append(f"{e['id']}: level {e['level']} distinto del oficial HSK {official}; manda el oficial "
                            f"(salvo sense_level, si el sentido no es el de la lista)")
        lv = (e.get("level") if e.get("sense_level") else None) or official or e.get("level")
        mods = use_modalities(e)
        if e.get("kind") in ("word", "expression") and not e.get("use_reason"):
            if lv == 1 and mods == {"read"}:
                warnings.append(f"{e['id']}: es HSK 1 y solo de lectura; ¿hear o say? (o use_reason)")
            if lv == 7 and "say" in mods:
                warnings.append(f"{e['id']}: es HSK 7 y para decir; necesita use_reason")
        # Estatus de cada carácter: palabra, ligada o componente.
        if e.get("kind") == "character" and e.get("standalone") is None:
            errors.append(f"{e['id']}: carácter sin standalone (yes = palabra; no o rare = ligada)")
        if e.get("kind") == "component" and mods & {"hear", "say"}:
            errors.append(f"{e['id']}: un componente no se oye ni se dice: use context o read")
        if e.get("kind") == "component" and not e.get("as_word") and (
                levels.get(e.get("hanzi")) or e.get("hanzi") in {x.get("hanzi") for x in entries if x.get("kind") == "word"}):
            errors.append(f"{e['id']}: {e.get('hanzi')} también es palabra suelta: añade as_word {{es: …}} para no decir que no lo es")
        # Un componente no es una palabra: dice cuál es la palabra de verdad para decir eso (目 no es «ojo»: 眼睛).
        rw = e.get("real_word")
        if e.get("kind") == "component" and not rw:
            warnings.append(f"{e['id']}: componente sin real_word: ¿cuál es la palabra de verdad para decir «"
                            f"{(e.get('meaning') or {}).get('es', '')}»?")
        if rw:
            if not (rw.get("es") or "").strip():
                errors.append(f"{e['id']}: real_word sin explicación (es)")
            elif comment_style({"kind": "linguistic", "text": rw["es"]}):
                warnings.append(f"{e['id']}: real_word: " + comment_style({"kind": "linguistic", "text": rw["es"]}))
            if rw.get("hanzi") and not rw.get("pinyin"):
                errors.append(f"{e['id']}: real_word {rw['hanzi']} sin pinyin")
            elif rw.get("hanzi") and pinyin_warning(rw["hanzi"], rw["pinyin"]) and not matches_but_neutral(rw["hanzi"], rw["pinyin"]):
                warnings.append(f"{e['id']}: real_word: {pinyin_warning(rw['hanzi'], rw['pinyin'])}")
        # Notas: las palabras de otros niveles que no están en el mazo llevan su marca.
        for c in e.get("comments", []):
            miss = unmarked_levels(c.get("text"), lv, known_hanzi, levels)
            if miss:
                warnings.append(f"{e['id']}: la nota menciona {', '.join(miss)} sin marcarlo; añade la marca tras la palabra")
    # Frases completas: todo trozo en chino enlaza a una entrada.
    for x in sentences:
        for g in x.get("segments", []):
            if HAN.search(g.get("text", "")) and not g.get("ref"):
                errors.append(f"{x['id']}: «{g['text']}» no enlaza a ninguna entrada (añádela o quítala de la frase)")
    # El pinyin por delante: lo que se oye o se produce de una palabra se escribe.
    for ex in exercises:
        first = eby.get((ex.get("targets") or [None])[0]) or {}
        if first.get("kind") in ("word", "expression") and ex.get("type") in ("listen", "produce") \
                and not (ex.get("answer") or {}).get("typed") and not ex.get("pair"):   # una pareja se elige: 1.ª o 2.ª
            errors.append(f"{ex['id']}: {ex['type']} de una palabra sin respuesta escrita (typed): se escribe lo oído o lo producido")
    # Huecos: una frase por tarjeta de hueco, de nivel no superior al de la palabra.
    seen = {}
    for ex in exercises:
        if ex.get("type") != "cloze" or not ex.get("sentence"):
            continue
        if ex["sentence"] in seen:
            warnings.append(f"{ex['id']}: usa la misma frase que {seen[ex['sentence']]}; elige otra (cloze_sentence)")
        seen.setdefault(ex["sentence"], ex["id"])
        gap = level_of(ex.get("gap"), eby, sby, levels) or 0
        if (level_of(ex["sentence"], eby, sby, levels) or 0) > gap > 0:
            warnings.append(f"{ex['id']}: la frase es de un nivel superior al de {ex.get('gap')}")
    # Teoría: cada término, con título y texto en los dos idiomas.
    seen_t = set()
    for t in load_theory():
        if t.get("id") in seen_t:
            errors.append(f"theory.yaml: {t.get('id')} repetido")
        seen_t.add(t.get("id"))
        for f in ("title", "text"):
            if not all((t.get(f) or {}).get(l) for l in ("es", "en")):
                errors.append(f"theory.yaml: {t.get('id')} sin {f} en es y en")
    # Fuentes privadas: nada versionado las nombra (lista local en private/forbidden.txt).
    terms = private_terms()
    if terms:
        paths = list(DATA.rglob("*.yaml")) + list(HISTORY.rglob("*")) + list(DIGESTS.glob("*.md"))
        for path in paths:
            if path.is_file() and path.suffix in (".yaml", ".md", ".txt"):
                text = path.read_text(encoding="utf-8", errors="ignore")
                for t in terms:
                    if t.lower() in text.lower():
                        errors.append(f"{path.relative_to(ROOT).as_posix()}: nombra una fuente privada («{t}»)")


def duplicate_ids(entries, sentences, exercises):
    """IDs usados dos veces. Con uno repetido, todo lo que cuelga de él (tarjetas, grupos, frases) se mezcla."""
    ids = collections.Counter(x["id"] for x in entries + sentences + exercises if "id" in x)
    return sorted(i for i, n in ids.items() if n > 1)


ANSWER_MAX = 160                 # caracteres de la respuesta de un matiz o una situación: se contesta de cabeza


SENTENCE_KINDS = {"formula", "example"}   # fórmula: se usa tal cual en una situación; ejemplo: enseña una palabra
NULLABLE_KEYS = {"phonetic", "semantic", "type"}   # en hanzi.yaml, «la fuente no da ninguno»: vacías a propósito


def split_values(obj, owner="", out=None):
    """Valores que el YAML partió por una coma sin comillas dentro de llaves (`{meaning: hē, beber.}` deja «beber.»
    como una clave vacía y el significado se pierde; lote 012): toda clave sin valor salvo las de `NULLABLE_KEYS`."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        owner = obj.get("id", owner) if isinstance(obj.get("id"), str) else owner
        for k, v in obj.items():
            if v is None and k not in NULLABLE_KEYS:
                out.append((owner, k))
            split_values(v, owner, out)
    elif isinstance(obj, list):
        for v in obj:
            split_values(v, owner, out)
    return out


def diagram_rules(entries):
    """Errores de los diagramas nuevos de un grupo: la escala (`scale: [{ref, label}]`, al menos dos y sin repetir) y
    el eje de tiempo (`aspect: [{ref, from, to, label}]`, de ASPECT_MIN a ASPECT_MAX y from <= to); toda referencia,
    a una entrada del mazo."""
    ids, errors = {e.get("id") for e in entries}, []
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for g in entries:
        sc = g.get("scale") or []
        if sc and (len(sc) < 2 or len({r.get("ref") for r in sc}) != len(sc)):
            errors.append(f"{g['id']}: scale necesita al menos dos elementos distintos, de menos a más")
        for r in sc:
            if r.get("ref") not in ids:
                errors.append(f"{g['id']}: scale con una referencia rota «{r.get('ref')}»")
        for r in g.get("aspect") or []:
            if r.get("ref") not in ids:
                errors.append(f"{g['id']}: aspect con una referencia rota «{r.get('ref')}»")
            if not (num(r.get("from")) and num(r.get("to")) and ASPECT_MIN <= r["from"] <= r["to"] <= ASPECT_MAX):
                errors.append(f"{g['id']}: aspect de {r.get('ref')}: from y to van de {ASPECT_MIN} a {ASPECT_MAX} "
                              "(0 es «ahora») y from <= to")
    return errors


def prompt_key(ex, eby, sby):
    """Lo que se ve al preguntar, para comparar tarjetas: la consigna sin la cabecera, el anverso y el audio de la
    pregunta (por su texto chino). Dos tarjetas con la misma clave son la misma pregunta para el que aprende."""
    f = card_fields(ex, eby, sby, {}, set(), prompt_only=True)
    front = re.sub(r"<[^>]+>", " ", f["front"])
    spoken = None
    if (ex.get("prompt") or {}).get("audio") or ex.get("pair"):
        spoken = answer_hanzi(ex, sby) if not ex.get("pair") else "/".join(it["hanzi"] for it in ex["pair"])
    if (ex.get("prompt") or {}).get("said"):
        spoken = (spoken or "") + "|" + ex["prompt"]["said"]
    norm = lambda s: re.sub(r"\s+", " ", html.unescape(s or "")).strip()
    return (norm(re.sub(r"<[^>]+>", " ", f["task"])), norm(front), spoken)


def duplicate_prompts(exercises, eby, sby):
    """Grupos de ejercicios que hacen la misma pregunta (review 013: «una pregunta, una respuesta»): misma consigna,
    mismo anverso y mismo audio delante. Una pareja legítima lo dice con `same_prompt_ok` (motivo) en cada ejercicio."""
    by = {}
    for ex in exercises:
        if ex.get("same_prompt_ok"):
            continue
        by.setdefault(prompt_key(ex, eby, sby), []).append(ex["id"])
    return [ids for ids in by.values() if len(ids) > 1]


def homophone_contrasts(exercises, eby):
    """Contrastes que se oyen (con audio delante) en los que otra opción suena exactamente igual que la respuesta
    (属 / 鼠, los dos shǔ): no se pueden acertar de oído. [(id, respuesta, opciones que suenan igual)]."""
    out = []
    for ex in exercises:
        g = eby.get(ex.get("group"))
        # Solo los que suenan delante: los que preguntan por el significado (¿cuál es zài «en»?) se aciertan leyendo.
        if ex.get("type") != "contrast" or not g or not (ex.get("prompt") or {}).get("audio"):
            continue
        ans = ex.get("targets", [None])[0]
        py = compact((eby.get(ans) or {}).get("pinyin") or "")
        same = [eby[m["ref"]]["hanzi"] for m in g.get("members", []) if m["ref"] != ans and m["ref"] in eby
                and compact(eby[m["ref"]].get("pinyin") or "") == py and py]
        if same:
            out.append((ex["id"], (eby.get(ans) or {}).get("hanzi"), same))
    return out


def code_collisions(exercises):
    """Códigos de tarjeta (`card_code`) que comparten dos ejercicios."""
    seen = {}
    for ex in exercises:
        seen.setdefault(card_code(ex["id"]), []).append(ex["id"])
    return {c: ids for c, ids in seen.items() if len(ids) > 1}


def validate(entries, sentences, exercises, require_audio=True):
    errors, warnings = [], []
    for g in entries:
        for t in g.get("timeline") or []:
            if not (isinstance(t.get("from"), (int, float)) and isinstance(t.get("to"), (int, float))
                    and 0 <= t["from"] < t["to"] <= 24):
                errors.append(f"{g['id']}: timeline de {t.get('ref')}: from y to son horas, de 0 a 24, y from < to")
            if t.get("ref") not in {e.get("id") for e in entries}:
                errors.append(f"{g['id']}: timeline con una referencia rota «{t.get('ref')}»")
    errors += diagram_rules(entries)
    for owner, k in split_values(entries + sentences + exercises):
        errors.append(f"{owner}: «{k}» quedó como clave vacía: un texto con coma dentro de {{…}} necesita comillas")
    # Un ID repetido va primero y solo (retrospectiva del lote 004): lo demás que diría check sería ruido derivado.
    dups = duplicate_ids(entries, sentences, exercises)
    if dups:
        return [f"ID repetido: {d}" for d in dups], []
    ids = [x["id"] for x in entries + sentences + exercises if "id" in x]
    for x in entries + sentences + exercises:
        if "id" not in x:
            errors.append(f"elemento sin id: {x}")
    known = set(ids)
    eby = {e["id"]: e for e in entries if "id" in e}
    sby = {s["id"]: s for s in sentences if "id" in s}

    def ref(owner, rid):
        if rid not in known:
            errors.append(f"{owner}: referencia rota «{rid}»")

    for e in entries:
        for rid in e.get("relations", []):
            ref(e["id"], rid)
        if e.get("kind") in ("word", "expression", "character") and not (e.get("hanzi") and e.get("pinyin")):
            errors.append(f"{e['id']}: falta hanzi o pinyin")
        w = pinyin_warning(e.get("hanzi"), e.get("pinyin"))
        if w and not e.get("accept_pinyin_mismatch"):
            warnings.append(f"{e['id']}: {w}")
        if e.get("kind") in ("word", "expression") and e.get("pinyin") and not e.get("meaning"):
            warnings.append(f"{e['id']}: sin significado")
        if e.get("standalone") is not None and standalone(e) not in ("yes", "rare", "no"):
            errors.append(f"{e['id']}: standalone debe ser yes, rare o no")
        if standalone(e) in ("no", "rare") and not free_words_containing(e, entries):
            warnings.append(f"{e['id']}: no se usa solo y no hay ninguna palabra registrada que lo contenga")
        if e.get("kind") == "group":
            members = e.get("members") or []
            if e.get("basis") not in ("visual", "homophone", "soundalike", "pattern", "set", "phonetic", "meaning"):
                errors.append(f"{e['id']}: basis debe ser visual, homophone, soundalike, pattern, set, phonetic o meaning")
            if len(members) < 2:
                errors.append(f"{e['id']}: un grupo necesita al menos 2 miembros")
            if e.get("basis") in NC_BASES and len(members) > NC_ROWS_MAX:
                errors.append(f"{e['id']}: máximo {NC_ROWS_MAX} miembros en un grupo de contraste o de sentido cercano")
            for m in members:
                ref(e["id"], m.get("ref"))
                if not m.get("cue"):
                    warnings.append(f"{e['id']}: {m.get('ref')} sin rasgo distintivo (cue)")
                elif cue_repeats(m["cue"], eby.get(m.get("ref"), {})):
                    warnings.append(f"{e['id']}: la pista de {m.get('ref')} repite su pinyin o su significado, que ya "
                                    f"salen en la fila; debe decir solo lo que lo separa")
            if e.get("piece"):
                ref(e["id"], e["piece"])
    for s in sentences:
        for seg in s.get("segments", []):
            if seg.get("ref"):
                ref(s["id"], seg["ref"])
                target = eby.get(seg["ref"], {})
                if target.get("hanzi") and target["hanzi"] != seg["text"]:
                    warnings.append(f"{s['id']}: «{seg['text']}» enlaza a {seg['ref']} ({target['hanzi']})")
                if target.get("pinyin") and seg.get("pinyin") and not seg.get("sandhi") and \
                        compact(target["pinyin"]) != compact(seg["pinyin"]):
                    warnings.append(f"{s['id']}: pinyin de «{seg['text']}» distinto de {seg['ref']}")
        if "useful" in s and (not isinstance(s["useful"], bool) or (s["useful"] and not s.get("useful_reason"))):
            errors.append(f"{s['id']}: useful (true | false) marca el ejemplo que gana tarjeta propia; con true, "
                          f"useful_reason dice por qué sirve por sí solo")
        if s.get("useful") and s.get("kind") != "example":
            warnings.append(f"{s['id']}: useful solo tiene sentido en un ejemplo (una fórmula ya tiene sus tarjetas)")
        # Lo útil que dirías tú, también de español a chino (`useful-say`, YAGO 2026-12-03: «frases como esta deberían
        # tener cards de traducción es→chino»). Solo de oír, si lo dice otro (el camarero, un precio), con su motivo.
        if useful_hear_only(s):
            warnings.append(f"{s['id']}: ejemplo útil solo de oír: si lo dirías tú, use: say (gana su tarjeta de "
                            f"español a chino); si solo lo dice otro, use_reason con el motivo")
        if "listen" in s and (not isinstance(s["listen"], bool) or not s.get("listen_reason")):
            errors.append(f"{s['id']}: listen (true | false) decide a mano si oírla es un reto y necesita listen_reason")
        if not s.get("translation"):
            errors.append(f"{s['id']}: falta traducción")
        if "kind" in s and s["kind"] not in SENTENCE_KINDS:
            errors.append(f"{s['id']}: kind es formula (se usa tal cual en una situación) o example (enseña una palabra o "
                          f"una estructura)")
        # Lo opcional, entre paréntesis (review 014): un trozo con su palabra, y nunca la frase entera.
        opt = [g for g in s.get("segments", []) if g.get("optional")]
        if any(not g.get("ref") for g in opt):
            errors.append(f"{s['id']}: optional va en un trozo con su palabra (ref), no en la puntuación")
        if opt and all(g.get("optional") or not g.get("ref") for g in s.get("segments", [])):
            errors.append(f"{s['id']}: todo es opcional; algo tiene que quedar")
    # Fórmula o ejemplo (docs/design.md, «Datos»): en cuanto se clasifican, ninguna frase se queda sin decidir.
    if any("kind" in s for s in sentences):
        warnings += [f"{s['id']}: frase sin kind (formula o example)" for s in sentences if "kind" not in s]
    types = {"read", "listen", "tones", "cloze", "produce", "speak", "components", "contrast", "derive", "nuance",
             "pattern", "comprehension", "charsound", "compose"}
    seen = {}
    for ex in exercises:
        xid = ex["id"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(ex.get("added", ""))):
            errors.append(f"{xid}: falta added (AAAA-MM-DD), decide su subdeck mensual")
        # Redundancia: mismo tipo y mismos objetivos. Repetir algo como contexto no cuenta. En pronunciación cada
        # tarjeta es un sonido distinto (是 / 吃 frente a 四 / 次): cuenta también lo que suena.
        sound_key = ((answer_hanzi(ex, sby), (ex.get("prompt") or {}).get("text"))
                     if any(t.startswith("p.") for t in ex.get("targets", [])) or ex.get("type") == "charsound" else None)
        # Varios huecos de una palabra, cada uno en su frase, practican usos distintos (不 / 没 en hábitos, en lo
        # que no pasó, con adjetivos): no son redundancia. Igual las situaciones, cada una con su escena.
        if ex.get("type") == "cloze" or xid.startswith("x.situation."):
            sound_key = (ex.get("sentence"), (ex.get("prompt") or {}).get("text"))
        # Una pareja para oír es lo que suena; un matiz, su pregunta.
        if ex.get("pair"):
            sound_key = tuple(it.get("hanzi") for it in ex["pair"])
        if ex.get("type") == "nuance":
            sound_key = (ex.get("prompt") or {}).get("text")
        # Construir: cada tarjeta es su escena y sus palabras. Elegir: cada una, sus opciones.
        if ex.get("type") == "compose":
            sound_key = ((ex.get("prompt") or {}).get("text"), tuple(ex.get("words", [])))
        if (ex.get("prompt") or {}).get("options"):
            sound_key = ((ex.get("prompt") or {}).get("text"), tuple(ex["prompt"]["options"]))
        # El grupo entra en la clave: dos contrastes de una palabra en grupos distintos (这 frente a 在 por la forma, y
        # frente a 那 por el sentido) practican cosas distintas (lote 020).
        key = (ex.get("type"), tuple(sorted(ex.get("targets", []))), sound_key, ex.get("group"))
        if key in seen:
            warnings.append(f"{xid}: evalúa lo mismo que {seen[key]} ({key[0]}); ¿redundante?")
        seen.setdefault(key, xid)
        if ex.get("type") not in types:
            errors.append(f"{xid}: tipo desconocido «{ex.get('type')}»")
        # La teoría de pronunciación no tiene tarjetas propias (docs/goal.md, «El pinyin por delante»).
        if xid.startswith("x.rule."):
            errors.append(f"{xid}: no hay tarjetas de regla de pronunciación; se practica de oído (parejas, dictados)")
        if not ex.get("targets"):
            errors.append(f"{xid}: sin objetivos (targets)")
        if not ex.get("skills"):
            errors.append(f"{xid}: sin capacidades evaluadas (skills)")
        for rid in ex.get("targets", []) + ex.get("context", []) + ex.get("refs", []) + ex.get("reveal", []) + ex.get("also", []):
            ref(xid, rid)
        if ex.get("sentence"):
            ref(xid, ex["sentence"])
        # «Otras formas de decirlo» tiene que sonar distinto (review 014: «pones la misma forma de decirlo», 他 / 她).
        own = sby.get(ex.get("sentence")) or next((sby[t] for t in ex.get("targets", []) if t in sby), None)
        for sid in ex.get("also", []):
            if own and sid in sby and compact(sentence_pinyin(sby[sid])) == compact(sentence_pinyin(own)):
                warnings.append(f"{xid}: {sid} suena igual que la respuesta; no es otra forma de decirlo")
        ans = ex.get("answer") or {}
        if not (ans.get("typed") or ans.get("pinyin") or ans.get("meaning")):
            errors.append(f"{xid}: falta respuesta")
        if not (ex.get("prompt") or {}).get("text"):
            errors.append(f"{xid}: falta consigna")
        typed = ans.get("typed")
        if typed and re.fullmatch(r"[1-5]+", typed):
            # Solo tonos: un dígito por sílaba (什么 → 25).
            numeric = tones_to_numeric(ans.get("hanzi"), typed)
            if numeric is None:
                errors.append(f"{xid}: typed «{typed}» necesita un tono por sílaba de «{ans.get('hanzi')}»")
            elif ans.get("pinyin") and compact(numeric_to_marked(numeric)) != compact(ans["pinyin"]):
                errors.append(f"{xid}: tonos «{typed}» no equivalen a «{ans['pinyin']}»")
        elif typed and ans.get("pinyin") and compact(numeric_to_marked(typed)) != compact(ans["pinyin"]):
            errors.append(f"{xid}: typed «{typed}» no equivale a «{ans['pinyin']}»")
        if ex.get("type") == "comprehension":
            comprehension_rules(ex, eby, sby, errors, warnings)
        if ex.get("type") == "compose":
            compose_rules(ex, eby, sby, errors, warnings)
        if "options" in (ex.get("prompt") or {}):
            choice_rules(ex, errors, warnings)
        if "pair" in ex:
            pair = ex["pair"] or []
            if len(pair) != 2 or not all(it.get("hanzi") and it.get("pinyin") and it.get("meaning") for it in pair):
                errors.append(f"{xid}: una pareja para oír lleva dos sílabas, cada una con hanzi, pinyin y significado")
            for it in pair:
                warn = None if ex.get("accept_pinyin_mismatch") else pinyin_warning(it.get("hanzi"), it.get("pinyin"))
                if warn:
                    warnings.append(f"{xid}: {warn}")
        # Una tarjeta se contesta de cabeza y se puntúa: su respuesta es corta (review 008: «cards como esta,
        # bórralas»). Un matiz que necesita un párrafo se parte en situaciones o huecos.
        # En un matiz cuenta la línea de delante (`answer.short`, o su primera frase); el porqué va a su panel.
        graded = nuance_split(ans)[0] if ex.get("type") == "nuance" else (ans.get("meaning") or "")
        # Lo que no se puntúa por su `meaning`: dónde sale un hanzi suelto, leer o construir.
        if (ex.get("type") not in ("comprehension", "compose", "charsound") and not ex.get("pair")
                and len(graded) > ANSWER_MAX):
            warnings.append(f"{xid}: respuesta de {len(graded)} caracteres (máximo {ANSWER_MAX}): una "
                            f"respuesta que se puede puntuar es corta; el porqué va a un panel (en un matiz, "
                            f"`answer.short`), o se parte en situaciones o huecos")
        if ex.get("type") in ("contrast", "derive"):
            g = eby.get(ex.get("group"), {})
            refs = [m.get("ref") for m in g.get("members", [])]
            if g.get("kind") != "group":
                errors.append(f"{xid}: {ex['type']} necesita un group válido")
            elif not set(ex.get("targets", [])) <= set(refs):
                errors.append(f"{xid}: los objetivos deben ser miembros de {g['id']}")
            elif ex["type"] == "derive" and g.get("basis") != "pattern":
                errors.append(f"{xid}: derive necesita un grupo de tipo pattern")
        elif ex.get("group"):
            ref(xid, ex["group"])
        if ex.get("type") == "cloze":
            segs = sby.get(ex.get("sentence"), {}).get("segments", [])
            # Un hueco tapa una palabra de la frase (gap) o es un sitio vacío detrás de una (gap_after): la trampa
            # en que no va nada (大家都＿忙, review 012).
            where = ex.get("gap_after") or ex.get("gap")
            if not any(seg.get("ref") == where for seg in segs):
                errors.append(f"{xid}: el hueco «{where}» no está en la frase")
        if (ex.get("prompt") or {}).get("audio") and not answer_hanzi(ex, sby) and not ex.get("pair"):
            errors.append(f"{xid}: escucha sin texto chino que sonorizar")
        said = (ex.get("prompt") or {}).get("said")
        if said is not None:
            # Lo que te dicen en una situación sale en su bocadillo y detrás, traducido (review 012).
            if not HAN.search(str(said)):
                errors.append(f"{xid}: lo que te dicen (said) tiene que estar en chino")
            elif not said_translation(ex["prompt"], {e["id"]: e for e in entries}, sby):
                errors.append(f"{xid}: lo que te dicen (said) no es una frase ni una palabra del mazo: falta said_es")
            if HAN.search((ex.get("prompt") or {}).get("text") or ""):
                warnings.append(f"{xid}: con said, el chino va en el bocadillo, no en la consigna")
        if " / " in str(ans.get("pinyin") or ""):
            # Una tarjeta enseña una lectura: dos a la vez (便 pián / biàn) emborronan las dos (YAGO, 2026-12-11).
            errors.append(f"{xid}: la respuesta da varias lecturas ({ans['pinyin']}): una tarjeta, una lectura "
                          "(`one-meaning-per-card`)")
        w = pinyin_warning(ans.get("hanzi"), ans.get("pinyin"))
        accepted = ex.get("accept_pinyin_mismatch") or any(
            e.get("accept_pinyin_mismatch") and e.get("hanzi") == ans.get("hanzi") for e in entries)
        if w and not accepted:
            warnings.append(f"{xid}: {w}")
    for t in load_themes():
        if not {"id", "title"} <= set(t) <= {"id", "title", "keep"} or not isinstance(t.get("title"), str):
            errors.append(f"themes.yaml: tema mal formado {t} (¿una coma sin comillas en el título?)")
    # Disparadores de reorganización: avisos para que el agente decida con criterio (docs/design.md).
    per_theme = {}
    for e in entries:
        if e.get("kind") != "group":
            per_theme[e["theme"]] = per_theme.get(e["theme"], 0) + 1
    for t in load_themes():
        n = per_theme.get(t["id"], 0)
        if t.get("keep"):          # decisión tomada y anotada: no se vuelve a avisar
            continue
        if n > THEME_MAX:
            warnings.append(f"tema {t['id']}: {n} entradas (más de {THEME_MAX}); ¿dividirlo? (Reorganización)")
        elif n < THEME_MIN:
            warnings.append(f"tema {t['id']}: {n} entrada(s) (menos de {THEME_MIN}); ¿juntarlo con otro? (Reorganización)")
    # Protección ante lotes disruptivos: comparar con el estado del último lote.
    base = baseline_exercises()
    if base:
        tag, old = base
        now = {x["id"]: x for x in exercises}
        gone = sorted(set(old) - set(now))
        if gone:
            warnings.append(f"{len(gone)} ejercicio(s) de {tag} ya no existen (sus tarjetas quedarían huérfanas y "
                            f"perderían el progreso con --prune): {', '.join(gone[:10])}{' …' if len(gone) > 10 else ''}")
        for xid in sorted(set(old) & set(now)):
            a, b = old[xid].get("answer") or {}, now[xid].get("answer") or {}
            if (a.get("hanzi"), a.get("typed")) != (b.get("hanzi"), b.get("typed")) or \
                    old[xid].get("type") != now[xid].get("type"):
                warnings.append(f"{xid}: cambió la respuesta o el tipo respecto a {tag}. Si ya no es la misma "
                                "pregunta, necesita ID nuevo (si no, hereda un progreso que no le corresponde).")
    theme_of = {it["id"]: it["theme"] for it in entries + sentences}
    for ex in exercises:
        first = (ex.get("targets") or [None])[0]
        if first in theme_of and ex.get("theme") and theme_of[first] != ex["theme"]:
            warnings.append(f"{ex['id']}: está en exercises/{ex['theme']}.yaml pero su objetivo {first} es del tema "
                            f"{theme_of[first]}; moverlo para que vaya al subdeck correcto")
    for f in stray_data_files():
        errors.append(f"{f}: el nombre no es ningún tema de 3-data/themes.yaml; su contenido no se carga")
    quality_rules(entries, sentences, exercises, eby, sby, errors, warnings)
    attic_rules(load_attic(), entries, errors, warnings)
    # Tope de tarjetas por palabra: frena lo que entra desde la regla; un exceso justificado lleva `accept_cards`.
    for tid, xs in cards_per_item(exercises, eby).items():
        if len(xs) > CARDS_PER_ITEM_MAX and not eby[tid].get("accept_cards") and \
                any(str(x.get("added", "")) >= CARDS_CAP_SINCE for x in xs):
            warnings.append(f"{tid}: {len(xs)} tarjetas la evalúan (tope {CARDS_PER_ITEM_MAX}). Quitar una extra o "
                            f"justificarla en accept_cards (un fallo visto en stats, algo de clase)")
    # Quién escribió cada comentario (`by`) y a qué apunta una mnemotecnia (`aim`): docs/design.md, «Comentarios».
    prov_errors, prov_warnings = comment_provenance_problems(entries + sentences + exercises)
    errors += prov_errors
    warnings += prov_warnings
    # Lo que se muestra de un comentario va redactado; el apunte literal vive en `original`.
    for it in entries + sentences + exercises:
        for c in it.get("comments", []):
            why = comment_style(c)
            if why:
                warnings.append(f"{it['id']}: comentario {why}: «{c['text'][:50]}». Redactarlo en `text` y guardar "
                                "lo escrito en `original` (Comentarios)")
    # Especificación de cobertura: use, rol, tema y tarjetas exigidas.
    theme_ids = {t["id"] for t in load_themes()}
    for it in entries + sentences:
        iid, kind, u = it["id"], it.get("kind"), it.get("use")
        if kind != "group":
            if isinstance(u, list):
                if not u or not set(u) <= MODALITIES:
                    errors.append(f"{iid}: use en lista solo admite {sorted(MODALITIES)}")
            elif u not in (*USE_LADDER, "context", "drop"):
                errors.append(f"{iid}: falta use (read | hear | say, o excepción con use_reason)")
            if (isinstance(u, list) or u in ("context", "drop")) and not it.get("use_reason"):
                errors.append(f"{iid}: use «{use_label(it)}» es una excepción y necesita use_reason")
        if kind in ("word", "expression") and it.get("role") not in ROLES:
            errors.append(f"{iid}: role debe ser content o function")
        if it.get("theme") not in theme_ids:
            errors.append(f"{iid}: theme «{it.get('theme')}» no está en themes")
    for ex in exercises:
        for tid in ex.get("targets", []):
            if ex.get("type") == "produce" and eby.get(tid, {}).get("role") == "function":
                warnings.append(f"{ex['id']}: producción suelta de {tid}, palabra gramatical: se practica en frase (cloze)")
    dropped = {it["id"] for it in entries + sentences if it.get("use") == "drop"}
    for ex in exercises:
        for tid in set(ex.get("targets", [])) & dropped:
            errors.append(f"{ex['id']}: evalúa {tid}, que está descartada (use: drop)")
    for it, req, have in coverage(entries, sentences, exercises):
        for m in sorted(req - have):
            errors.append(f"{it['id']} ({label(it)}): falta tarjeta de {CARD_LABELS[m]} (ver `plan`)")
    have_chars = {(ex.get("prompt") or {}).get("hanzi") for ex in exercises if ex.get("type") == "charsound"}
    for ch in sorted(set(char_sound_picks(entries)) - have_chars):
        errors.append(f"{ch}: sale en varias palabras y le falta su tarjeta de sonido del hanzi (ver `scaffold`)")
    for e in osmosis_gaps(entries, sentences):
        warnings.append(f"{e['id']} ({e['hanzi']}): use {use_label(e)} sin ninguna frase que la contenga (ósmosis)")
    # Una expresión hecha se entiende por sus palabras (YAGO, 2026-10-07): cada una lleva su «Palabra a palabra».
    for e in entries:
        if (e.get("kind") == "expression" and len(e.get("hanzi") or "") > 1 and e.get("use") not in ("drop", "context")
                and not any((c.get("text") or "").startswith("Palabra a palabra:") for c in e.get("comments", []))):
            warnings.append(f"{e['id']} ({e['hanzi']}): expresión sin «Palabra a palabra: …» (qué aporta cada palabra)")
    # El porqué de cada carácter (3-data/hanzi.yaml): todo hanzi del mazo lo tiene, y no sobra ninguno.
    notes, _ = load_hanzi_notes()
    if notes:
        chars = deck_chars(entries)
        for ch in sorted(set(chars) - set(notes)):
            warnings.append(f"hanzi.yaml: {ch} está en el mazo y no tiene su porqué (glosa y origen)")
        for ch in sorted(set(notes) - set(chars)):
            warnings.append(f"hanzi.yaml: {ch} ya no está en el mazo; quitarlo o llevarlo al desván")
        for ch, n in notes.items():
            if not ((n.get("origin") or {}).get("es") and (n.get("gloss") or {}).get("es")):
                errors.append(f"hanzi.yaml: {ch} sin glosa u origen en español")
            if n.get("memory") and (n.get("memory_by") not in COMMENT_BY or n.get("memory_aim") not in MNEMONIC_AIM):
                errors.append(f"hanzi.yaml: {ch} lleva `memory` sin `memory_by` (yago o agent) o `memory_aim` (shape o meaning)")
            if n.get("memory") and not (n["memory"] or {}).get("es"):
                errors.append(f"hanzi.yaml: {ch} lleva `memory` sin texto en español")
            if needs_memory(n) and not n.get("memory"):
                warnings.append(f"hanzi.yaml: {ch} es difícil de recordar (origen discutido o usado por su sonido) y no "
                                "tiene imagen para recordarlo (`memory`)")
            if "—" in json.dumps(n, ensure_ascii=False):
                errors.append(f"hanzi.yaml: {ch} lleva una raya (—); usar coma, dos puntos o paréntesis")
            readings = n.get("readings")
            if readings is not None and (not isinstance(readings, dict) or not all(
                    isinstance(r, str) and HAN_CHARS.search(r) is None and isinstance(g, dict) and g.get("es")
                    for r, g in readings.items())):
                errors.append(f"hanzi.yaml: {ch}: `readings` es {{pinyin: {{es, en}}}}, una glosa por cada otra lectura")
    # Una lectura fijada en pinyin SAPI («dei 3»: sílaba sin tilde y tono 1-5, una por hanzi); otra forma (děi, dei3)
    # haría que Azure rechace el audio a medio generar.
    for e in entries:
        if e.get("tts") is None:
            continue
        if not re.fullmatch(r"[a-zü]+ [1-5]( [a-zü]+ [1-5])*", str(e["tts"])):
            errors.append(f"{e['id']}: tts «{e['tts']}» no es pinyin SAPI (sílaba y tono separados: «dei 3»)")
        elif len(str(e["tts"]).split(" ")) // 2 != len(HAN_CHARS.findall(e.get("hanzi") or "")):
            errors.append(f"{e['id']}: tts «{e['tts']}» no tiene una sílaba por hanzi de {e.get('hanzi')}")
    if require_audio:
        manifest = load_manifest()
        for t in sorted(required_audio(entries, sentences, exercises)):
            if t not in manifest:
                errors.append(f"audio requerido sin generar: {t}")
            elif not (MEDIA / manifest[t]["file"]).exists():
                errors.append(f"audio registrado pero ausente: {manifest[t]['file']}")
            elif manifest[t].get("phonemes", "") != tts_signature(tts_readings(t, entries, sentences)):
                errors.append(f"audio con la lectura fijada (tts) sin regenerar: {t}")
    errors += validate_conversations(load_conversations(), require_audio)
    sit_errors, sit_warnings = validate_situations(load_situations(), entries, require_audio)
    errors += sit_errors
    warnings += sit_warnings
    lesson_errors, lesson_warnings = validate_lessons(load_lessons(), entries, sentences, exercises)
    settings_errors, settings_warnings = validate_settings()
    return errors + lesson_errors + settings_errors, warnings + lesson_warnings + settings_warnings


def report(errors, warnings):
    _RUN["errors"], _RUN["warnings"] = list(errors), list(warnings)
    for w in warnings:
        print(f"AVISO  {w}")
    for e in errors:
        print(f"ERROR  {e}")
    print(f"\n{len(errors)} error(es), {len(warnings)} aviso(s).")


def cmd_check(require_audio):
    entries, sentences, exercises = load()
    errors, warnings = validate(entries, sentences, exercises, require_audio=require_audio)
    warnings += everyday_order_check(entries, sentences, exercises)
    report(errors, warnings)
    return 1 if errors else 0


def everyday_order_check(entries, sentences, exercises):
    """Los avisos de «lo cotidiano primero» (`everyday_order_warnings`) sobre el orden que pondría `push`: con la
    última foto del progreso (`private/progress/`, solo en local), las que siguen nuevas y lo ya visto; sin ella, todo
    el mazo como nuevo. Fuera de `validate`, porque calcular el orden entero lleva unos segundos."""
    snaps = sorted(PROGRESS_DIR.glob("*-*.json")) if PROGRESS_DIR.is_dir() else []
    snap = json.loads(snaps[-1].read_text(encoding="utf-8")) if snaps else None
    pending = {c["ex"] for c in snap["cards"].values() if c.get("type") == 0 and c.get("ex")} if snap else None
    met = met_items(entries, sentences, exercises, studied_in(snap)) if snap and MET_FIRST_ORDER else None
    order = new_card_order(entries, sentences, exercises, pending, met=met)
    return everyday_order_warnings(entries, sentences, exercises, order)


# ---------------------------------------------------------------- audio

def audio_rate(text):
    """Palabra suelta (hasta 3 hanzi, sin puntuación): más lenta. Frases: velocidad general."""
    hanzi = [c for c in text if "一" <= c <= "鿿"]
    return AZURE_RATE_WORD if len(hanzi) == len(text) and len(hanzi) <= 3 else AZURE_RATE


def audio_key(text, voice):
    raw = json.dumps([text, voice, audio_rate(text), AZURE_LEAD_MS, AZURE_FORMAT, AZURE_TIER], ensure_ascii=False, sort_keys=True)
    return AUDIO_PREFIX + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16] + ".mp3"


def tts_readings(text, entries, sentences):
    """Los trozos de un texto con su lectura fijada para la voz (`tts` de su entrada, pinyin SAPI: «dei 3»): un
    polífono que Azure leería con otra (得 děi, no de; 哦 ò suelto). [(trozo, lectura)], en orden; [] si no hay."""
    fixed = {e["id"]: e["tts"] for e in entries if e.get("tts")}
    if not fixed:
        return []
    for s in sentences:
        if sentence_text(s) == text:
            return [(g["text"], fixed.get(g.get("ref"))) for g in s["segments"]]
    # Un hanzi suelto es un solo audio para todas sus entradas: la lectura fijada solo vale si todas la comparten
    # (得 es děi en w.dei y de en w.de.complement; con děi, las tarjetas de de sonaban mal).
    same = {e.get("tts") for e in entries if e.get("hanzi") == text}
    return [(text, same.pop())] if len(same) == 1 and None not in same else []


def tts_signature(pieces):
    """Lo que el manifiesto guarda de las lecturas fijadas: si cambia, el audio se vuelve a generar."""
    return ";".join(f"{t}={ph}" for t, ph in pieces if ph)


def azure_tts(text, voice, key, region, pieces=()):
    body = "".join(f"<phoneme alphabet='sapi' ph='{html.escape(ph)}'>{html.escape(t)}</phoneme>" if ph else html.escape(t)
                   for t, ph in pieces) if tts_signature(pieces) else html.escape(text)
    ssml = (f"<speak version='1.0' xml:lang='zh-CN'><voice name='{voice}'><break time='{AZURE_LEAD_MS}ms'/>"
            f"<prosody rate='{audio_rate(text)}'>{body}</prosody></voice></speak>")
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml.encode("utf-8"),
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                 "X-Microsoft-OutputFormat": AZURE_FORMAT, "User-Agent": "apkg-chinese-structs"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def cmd_audio(dry_run, max_eur=AUDIO_MAX_EUR):
    entries, sentences, exercises = load()
    manifest = load_manifest()
    # Falta, o tiene una lectura fijada (`tts`) distinta de la que se usó al generarlo: se genera otra vez.
    sig = {t: tts_signature(tts_readings(t, entries, sentences)) for t in required_audio(entries, sentences, exercises)}
    pending = sorted(t for t in sig if t not in manifest or manifest[t].get("phonemes", "") != sig[t])
    convs = load_conversations()
    conv_manifest = load_conv_manifest()
    conv_pending = sorted(vt for vt in conversation_audio(convs) if conv_key(*vt) not in conv_manifest)
    print(f"Audio pendiente: {len(pending)}")
    for t in pending:
        print("  " + t)
    print(f"Audio de conversaciones pendiente: {len(conv_pending)}")
    for voice, t in conv_pending:
        print(f"  {voice} · {t}")
    sits = load_situations()
    sit_manifest, es_manifest = load_sit_manifest(), load_es_manifest()
    sit_pending = sorted(vt for vt in situation_audio_zh(sits) if conv_key(*vt) not in sit_manifest)
    es_pending = sorted(t for t in deck_audio_es(entries, sentences) | situation_audio_es(sits)
                        if t not in es_manifest or es_manifest[t].get("file") != es_key(t))
    print(f"Audio de situaciones pendiente: {len(sit_pending)} en chino, {len(es_pending)} en español")
    chars = (sum(billable_zh(t) for t in pending) + sum(billable_zh(t) for _, t in conv_pending + sit_pending)
             + sum(len(t) for t in es_pending))
    eur = chars * TTS_EUR_PER_MILLION / 1e6
    print(f"Estimación: {chars:,} caracteres facturables, unos {eur:.2f} €")
    if dry_run or not (pending or conv_pending or sit_pending or es_pending):
        return 0
    if eur > max_eur:
        print(f"\nCostaría más de {max_eur:.2f} €: no se genera nada (--max-eur para subir el tope).")
        return 1
    key = os.environ.get("AZURE_SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION")
    if not key or not region:
        print("\nFaltan AZURE_SPEECH_KEY y/o AZURE_SPEECH_REGION (ver .env.example).")
        return 1
    MEDIA.mkdir(exist_ok=True)
    for t in pending:
        pieces = tts_readings(t, entries, sentences)
        name = audio_key(t + (f"|{sig[t]}" if sig[t] else ""), AZURE_VOICE)   # otra lectura, otro archivo
        path = MEDIA / name
        if not path.exists():
            path.write_bytes(azure_tts(t, AZURE_VOICE, key, region, pieces))
        manifest[t] = {"file": name, "provider": "Azure Speech", "voice": AZURE_VOICE, "rate": audio_rate(t),
                       "lead_ms": AZURE_LEAD_MS, "tier": AZURE_TIER,
                       "date": datetime.date.today().isoformat()} | ({"phonemes": sig[t]} if sig[t] else {})
        save_manifest(manifest)
        print(f"  ✓ {t} → {name}")
    # Conversaciones: cada frase con la voz de quien la dice. El mismo nombre de archivo que daría el mazo con esa
    # voz y ese texto, así que una frase mía que ya suena en una tarjeta (Yunyang) no se genera dos veces.
    for voice, t in conv_pending:
        pieces = tts_readings(t, entries, sentences)
        name = audio_key(t + (f"|{tts_signature(pieces)}" if tts_signature(pieces) else ""), voice)
        path = MEDIA / name
        if not path.exists():
            path.write_bytes(azure_tts(t, voice, key, region, pieces))
        conv_manifest[conv_key(voice, t)] = {"file": name, "provider": "Azure Speech", "voice": voice,
                                             "rate": audio_rate(t), "lead_ms": AZURE_LEAD_MS, "tier": AZURE_TIER,
                                             "date": datetime.date.today().isoformat()}
        save_conv_manifest(conv_manifest)
        print(f"  ✓ {voice} · {t} → {name}")
    # Situaciones en chino: lo que me dicen con la voz de quien habla, mis respuestas con la voz del mazo. Mismo nombre
    # de archivo que daría el mazo con esa voz y ese texto: lo que ya suena no se genera dos veces.
    for voice, t in sit_pending:
        pieces = tts_readings(t, entries, sentences)
        name = audio_key(t + (f"|{tts_signature(pieces)}" if tts_signature(pieces) else ""), voice)
        path = MEDIA / name
        if not path.exists():
            path.write_bytes(azure_tts(t, voice, key, region, pieces))
        sit_manifest[conv_key(voice, t)] = {"file": name, "provider": "Azure Speech", "voice": voice,
                                            "rate": audio_rate(t), "lead_ms": AZURE_LEAD_MS, "tier": AZURE_TIER,
                                            "date": datetime.date.today().isoformat()}
        save_manifest_as(SIT_AUDIO_MANIFEST, sit_manifest, "Audio en chino de las situaciones (3-data/situations/), por «voz|texto».")
        print(f"  ✓ {voice} · {t} → {name}")
    # Español: significados y frases del mazo (Traducir) y contexto, intención y respuestas de las situaciones.
    for n, t in enumerate(es_pending, 1):
        name = es_key(t)
        path = MEDIA / name
        if not path.exists():
            path.write_bytes(azure_tts_es(t, key, region))
        es_manifest[t] = {"file": name, "provider": "Azure Speech", "voice": ES_VOICE, "gain_db": ES_GAIN_DB,
                          "lead_ms": AZURE_LEAD_MS, "tier": AZURE_TIER, "date": datetime.date.today().isoformat()}
        if n % 50 == 0 or n == len(es_pending):
            save_manifest_as(ES_AUDIO_MANIFEST, es_manifest, "Audio en español de la escucha de fondo, por el texto que se dice.")
            print(f"  ✓ español {n}/{len(es_pending)}")
    return 0


# ---------------------------------------------------------------- compilación

CSS = """
/* Tarjeta: papel claro o noche cálida (como el cuaderno web), una cabecera con tipo y nivel, la respuesta en su
   bloque y las notas en secciones. CSS sencillo, sin color-mix ni trucos: AnkiDroid, AnkiMobile y escritorio. */
.card { font-family: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif; font-size: 20px; line-height: 1.4;
        text-align: center; color: #1f1a16; background: #faf7ef; padding: 10px 8px 28px;
        --muted: rgba(31,26,22,.55); --line: rgba(31,26,22,.13); --panel: rgba(31,26,22,.045); --lv: #b3301d; }
.nightMode.card, .night_mode .card, .card.nightMode { color: #ececec; background: #1b1b1b;
        --muted: rgba(236,236,236,.55); --line: rgba(236,236,236,.13); --panel: rgba(255,255,255,.045); }
.meta { display: flex; justify-content: space-between; align-items: center; max-width: 30em; margin: 0 auto 14px;
        padding-top: 7px; border-top: 3px solid var(--lv); font: 700 11px/1 Menlo, Consolas, monospace;
        letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
.lv-1 { --lv: #b3301d; } .lv-2 { --lv: #d0632f; } .lv-3 { --lv: #df9340; } .lv-4 { --lv: #cdb35c; }
.lv-5 { --lv: #8fa972; } .lv-6 { --lv: #5f9590; } .lv-7 { --lv: #557aa3; }
.task { font-size: 17px; line-height: 1.45; max-width: 26em; margin: 0 auto 14px; color: var(--muted); text-align: left; }
.task .meta { font-size: 11px; }
.meta .code { letter-spacing: .06em; text-transform: none; opacity: .8; }
/* Nivel como pastilla: «HSK n» (borde entero) si la palabra está en la lista oficial; «Nivel n» (borde a trazos)
   si es estimado, sin «HSK». El color sigue siendo el del nivel, así que la dificultad se lee igual. */
.meta .lv-badge { text-transform: none; letter-spacing: .03em; padding: 2px 9px 3px; border-radius: 999px;
        border: 1.5px solid var(--lv); color: var(--lv); white-space: nowrap; }
.meta .lv-badge.est { border-style: dashed; }
.front { margin: 6px 0; }
.hanzi { font-size: 54px; line-height: 1.2; }
.said { display: flex; align-items: center; justify-content: center; gap: 10px; margin: 8px 0; }
.said .who { font-size: 30px; }
.said .bubble { border: 2px solid var(--line); border-radius: 16px; padding: 6px 14px; }
.said .bubble .hanzi { font-size: 40px; }
.said .bubble .pinyin { font-size: 20px; }
.said.you .dots { font-size: 34px; letter-spacing: 4px; color: var(--muted); }
.said-tr { margin-top: 8px; color: var(--muted); }
.stack .slash { font-size: 30px; line-height: 1; color: var(--muted); margin: 2px 0; }
.stack .hanzi.small { font-size: 40px; }
.pinyin { font-size: 24px; margin-top: 4px; }
.meaning { font-size: 20px; margin-top: 10px; }
.ipa { font-size: 15px; color: var(--muted); margin-top: 2px; }
.legend { font-size: 13px; color: var(--muted); margin-top: 10px; }
.pos { font-style: italic; }
hr#answer { border: 0; border-top: 1px solid var(--line); max-width: 30em; margin: 20px auto 16px; }
.answer { max-width: 30em; margin: 0 auto; padding: 14px 12px 16px; border-radius: 16px; background: var(--panel);
          border: 1px solid var(--line); }
.box { max-width: 30em; margin: 14px auto 0; text-align: left; font-size: 15px; line-height: 1.55; }
.note { margin-top: 10px; padding: 10px 12px 11px; border-radius: 12px; border: 1px solid var(--line); background: var(--panel); }
.note h4 { margin: 0 0 6px; font-size: 11px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; color: var(--muted); }
.note h4 a { color: inherit; text-decoration: none; }
.note-more { margin: 6px 0 0; font-size: 12px; text-align: right; }
.note-more a, a.note-more { color: var(--muted); }
/* La lección (2026-12-01, como en el cuaderno web): un rojo suave con su filo a la izquierda. */
.note--lesson { background: rgba(179,48,29,.065); border: 1px solid rgba(179,48,29,.22); border-left: 3px solid #b3301d; }
.nightMode .note--lesson, .night_mode .note--lesson { background: rgba(226,96,74,.09); border-color: rgba(226,96,74,.22);
        border-left-color: #e2604a; }
.note--lesson h4::before { content: "📖 "; }
.by { float: right; margin-left: 8px; font-size: 10px; font-weight: 400; font-style: italic; letter-spacing: 0;
      text-transform: none; color: var(--muted); opacity: .8; }
.ch-memory .by { float: none; }
.note--group .note-body > div { padding: 5px 8px; margin: 0 -8px; border-radius: 8px; }
.note--group .note-body > div + div { border-top: 1px solid var(--line); }
.note--group .is-target { background: rgba(179,48,29,.13); }
.vs-row { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; }
.vs-hz { font-size: 24px; font-weight: 400; min-width: 1.6em; }
.vs-py { font-size: 15px; }
.vs-gl { font-size: 15px; }
.vs-cue { flex-basis: 100%; font-size: 13px; font-style: italic; color: var(--muted); }
.vs-ex { flex-basis: 100%; margin-top: 4px; }
.is-target .vs-hz { font-weight: 700; }
.note--chars .ch-row { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; padding: 4px 0; }
.note--chars .ch-row + .ch-row { border-top: 1px solid var(--line); }
.ch-hz { font-size: 26px; font-weight: 400; min-width: 1.3em; }
.ch-py { font-size: 15px; color: var(--muted); }
.pair-n { font-weight: 600; margin: 0 4px 0 10px; color: var(--muted); }
.pair-row { display: flex; align-items: baseline; gap: 10px; justify-content: center; padding: 4px 0; }
.ch-gl { font-size: 15px; }
.ch-kind { font-size: 12px; padding: 1px 7px; border-radius: 999px; border: 1px solid var(--line); color: var(--muted); }
.ch-formula { font-size: 14px; color: #1f5f8a; }
.nightMode .ch-formula, .night_mode .ch-formula { color: #8cc0e6; }
.ch-why { flex-basis: 100%; font-size: 14px; color: var(--muted); }
.ch-memory { flex-basis: 100%; font-size: 14px; font-style: italic; color: var(--muted); }
.ch-also { flex-basis: 100%; font-size: 13px; color: var(--muted); }
.note--example { text-align: center; }
/* La ficha de una palabra (`back-by-card-kind`): un resumen, abierto, con el filo del color de sus caracteres. */
.note--ficha { border-left: 3px solid #7a6a2f; }
.fc-row { padding: 3px 0; }
.fc-row + .fc-row { border-top: 1px solid var(--line); }
.fc-k { font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--muted);
        margin-right: 6px; text-decoration: none; }
.fc-ch + .fc-ch { margin-left: 2px; }
.fc-mnem { font-style: italic; }
.fc-mnem .fc-k { color: #2f8a4e; font-style: normal; }
.fc-mnem--mine .by { color: #2f8a4e; opacity: 1; }
/* Mnemotecnias en verde; las suyas (`by: yago`), en un panel de un verde más hondo, de la misma familia, con «tuya»
   (2026-12-02, como en la web: `--mine-wash` y `--mine-line` del cuaderno). */
.note--mnemonic { border: 1px dashed rgba(47,138,78,.45); background: rgba(47,138,78,.075); }
.note--mnemonic h4 { color: #2f8a4e; }
.nightMode .note--mnemonic, .night_mode .note--mnemonic { border-color: rgba(92,194,122,.4); background: rgba(92,194,122,.075); }
.nightMode .note--mnemonic h4, .night_mode .note--mnemonic h4 { color: #5cc27a; }
.note--mnemonic.note--mine { border: 0; border-radius: 6px; padding: .45rem .6rem; background: rgba(47,138,78,.13);
        box-shadow: inset 0 0 0 1px rgba(47,138,78,.4); }
.note--mine h4, .note--mine .by, .ch-memory--mine .by { color: #2f8a4e; opacity: 1; }
.nightMode .note--mnemonic.note--mine, .night_mode .note--mnemonic.note--mine { background: rgba(92,194,122,.1);
        box-shadow: inset 0 0 0 1px rgba(92,194,122,.34); }
.nightMode .note--mine h4, .night_mode .note--mine h4, .nightMode .note--mine .by, .night_mode .note--mine .by,
.nightMode .ch-memory--mine .by, .night_mode .ch-memory--mine .by { color: #5cc27a; }
.timeline { margin: 8px 0 2px; }
.tl-row { position: relative; height: 42px; }
.tl-bar { position: absolute; top: 2px; height: 18px; line-height: 18px; border-radius: 9px; font-size: 13px; text-align: center; background: rgba(127,127,127,.18); white-space: nowrap; overflow: hidden; }
.tl-bar.is-target { background: rgba(179,48,29,.25); font-weight: bold; }
.tl-label { position: absolute; top: 21px; white-space: nowrap; font-size: 13px; }
.tl-row.is-target .tl-label { font-weight: 700; }
/* Diagramas (review 013): nombre de cada elemento debajo de su marca, hanzi y pinyin con el color de su tono. */
.dg-hz { font-size: 16px; } .dg-py { font-size: 13px; } .dg-note { font-size: 12px; color: var(--muted); }
.scale { position: relative; height: 92px; margin: 10px 26px 4px; }
.sc-axis { position: absolute; left: 0; right: 0; top: 10px; border-top: 2px solid var(--line); }
.sc-axis::after { content: "▶"; position: absolute; right: -14px; top: -10px; font-size: 13px; color: var(--muted); }
.sc-pt { position: absolute; top: 4px; transform: translateX(-50%); display: flex; flex-direction: column; align-items: center;
         text-align: center; width: 5.2em; line-height: 1.25; }
.sc-dot { width: 12px; height: 12px; border-radius: 50%; background: rgba(127,127,127,.45); margin-bottom: 4px; }
.sc-pt.is-target .sc-dot { background: #b3301d; } .sc-pt.is-target .dg-hz { font-weight: 700; }
.aspect { margin: 10px 0 2px; }
.as-row { position: relative; height: 16px; }
.as-now { position: absolute; left: 50%; top: -2px; bottom: -2px; border-left: 2px dashed rgba(179,48,29,.55); }
.as-bar { position: absolute; top: 4px; height: 8px; border-radius: 4px; background: rgba(127,127,127,.35); }
.as-dot { position: absolute; top: 2px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50%; background: rgba(127,127,127,.5); }
.as-bar.is-target, .as-dot.is-target { background: #b3301d; }
.as-label { font-size: 13px; margin: 0 0 6px; } .as-label.is-target .dg-hz { font-weight: 700; }
.as-ticks { position: relative; height: 16px; font-size: 11px; color: var(--muted); border-top: 1px solid var(--line); margin-top: 2px; }
.as-ticks span { position: absolute; transform: translateX(-50%); } .as-ticks span:first-child { transform: none; }
.as-ticks span:last-child { transform: translateX(-100%); }
.tl-ticks { position: relative; height: 14px; font-size: 10px; opacity: .7; }
.tl-ticks span { position: absolute; transform: translateX(-50%); }
.nuance-words { margin-top: 10px; text-align: left; }
.nuance-words .vs-row { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; padding: 4px 0; }
.nuance-words .vs-row + .vs-row { border-top: 1px solid var(--line); }
.note-body p { margin: 0; }
.note-body p + p { margin-top: 6px; }
.note--mnemonic h4::before { content: "🧠 "; }
.note--usage { border-left: 4px solid #6a5acd; background: rgba(106,90,205,.08); }
.note--usage h4::before { content: "🗣️ "; }
.note--connection { border-left: 4px solid #2a9d8f; background: rgba(42,157,143,.09); }
.note--teacher { border-left: 3px solid var(--lv); }
/* Uso y significado, con aspecto de nota: papel claro, borde de color e icono (review 013). El apunte, más discreto. */
.note--linguistic { border-left: 4px solid #b8892b; background: rgba(250,236,190,.40); }
.nightMode .note--linguistic, .night_mode .note--linguistic { background: rgba(184,137,43,.13); }
.note--linguistic h4::before { content: "📝 "; }
.note--note { border-style: dotted; }
/* Para entender (review 014): la minilección, con su propio fondo; una línea la separa de la respuesta de arriba. */
.note--tip { border-left: 4px solid #d4a017; background: rgba(255,214,102,.16); }
.nightMode .note--tip, .night_mode .note--tip { background: rgba(212,160,23,.14); }
.note--tip h4::before { content: "💡 "; }
hr.split { border: 0; border-top: 2px solid var(--line); margin: 16px 0 6px; }
.note--note h4::before { content: "✎ "; }
/* Otras formas de decirlo y las familias (series, patrones, diagramas): otro aspecto, más abajo; lo que solo se
   parece a la vista o al oído, lo último y más apagado (review 013). */
.note--alts { border-left: 4px solid #2f7d6d; background: rgba(47,125,109,.08); }
.note--alts h4::before { content: "🔁 "; }
.note--alts .example { text-align: center; }
.note--family { border-left: 4px solid #4e79a7; background: rgba(78,121,167,.07); }
.note--family h4::before { content: "🧭 "; }
.note--family .vs-row, .note--confusable .vs-row { padding: 5px 8px; margin: 0 -8px; border-radius: 8px; }
.note--family .vs-row + .vs-row, .note--confusable .vs-row + .vs-row { border-top: 1px solid var(--line); }
.note--family .is-target.vs-row, .note--confusable .is-target.vs-row { background: rgba(179,48,29,.13); }
.note--confusable { opacity: .92; border-style: dashed; }
.note--confusable h4::before { content: "⚠️ "; }
.nc-tag { font-size: 12px; color: var(--muted); white-space: nowrap; }
.nc-code { font-size: 12px; color: var(--muted); margin-left: auto; }
.example + .example { margin-top: 14px; }
.option { margin: 10px 0; }
.option .hanzi.small, .hanzi.small { font-size: 32px; }
.wrong { margin: 12px 0; color: var(--muted); }
.wrong .hz { text-decoration: line-through; font-size: 22px; }
.sent { display: inline-flex; gap: 4px; align-items: flex-end; flex-wrap: wrap; justify-content: center; }
.seg { display: inline-flex; flex-direction: column; align-items: center; padding: 0 2px;
       border-bottom: 3px solid var(--c, transparent); }
.seg .py { font-size: 15px; }
.seg .hz { font-size: 30px; }
.box .seg .hz { font-size: 24px; }
.gap { min-width: 1.6em; border-bottom: 3px dashed #999; }
/* Lo opcional, entre paréntesis y algo más apagado (review 014); suena igual en el audio. */
.seg.opt { opacity: .62; }
/* Un diálogo, turno a turno, cada persona con su audio (review 014). */
.seg.opt .py::before, .seg.opt .hz::before { content: "("; } .seg.opt .py::after, .seg.opt .hz::after { content: ")"; }
.seg.opt .py.none::before, .seg.opt .py.none::after { content: none; }
/* Los clasificadores, con un recuadro dentro de la línea, como un atajo de teclado (review 014). */
.seg.cl .hz { border: 1px solid var(--line); border-radius: 6px; padding: 0 3px; background: var(--panel);
              box-shadow: inset 0 -2px 0 var(--line); }
/* Alinear hanzi y pinyin: un subrayado gris, alterno entre palabras; el color es del tono. */
.c0, .c2, .c4 { --c: rgba(31,26,22,.32); } .c1, .c3 { --c: rgba(31,26,22,.12); }
.nightMode .c0, .nightMode .c2, .nightMode .c4, .night_mode .c0, .night_mode .c2, .night_mode .c4 { --c: rgba(236,236,236,.36); }
.nightMode .c1, .nightMode .c3, .night_mode .c1, .night_mode .c3 { --c: rgba(236,236,236,.14); }
/* Colores por tono (TONE_CLASS): 1 rojo, 2 verde, 3 azul, 4 morado; el neutro, del color del texto (blanco de
   noche, negro de día: YAGO, 2026-10-16). */
.t1 { color: #d1342b; } .t2 { color: #23893a; } .t3 { color: #2563c9; } .t4 { color: #8a3fb0; } .t5 { color: inherit; }
.nightMode .t1, .night_mode .t1 { color: #ff7e72; } .nightMode .t2, .night_mode .t2 { color: #6fd07f; }
.nightMode .t3, .night_mode .t3 { color: #82acff; } .nightMode .t4, .night_mode .t4 { color: #cf95f2; }
.acs-in { font-size: 20px; padding: 10px 14px; width: 12em; max-width: 90%; margin-top: 14px; text-align: center;
          border: 1px solid var(--line); border-radius: 12px; background: var(--panel); color: inherit; outline: none; }
#acs-result { font-size: 20px; font-weight: 700; margin-bottom: 10px; }
.acs-ok { color: #2e7d32; } .acs-bad { color: #c62828; }
.nightMode .acs-ok, .night_mode .acs-ok { color: #7cc36f; } .nightMode .acs-bad, .night_mode .acs-bad { color: #e8845a; }
.pattern { align-items: flex-end; gap: 6px; }
.pattern .plus { align-self: center; color: var(--muted); font-size: 18px; }
.slot { display: inline-flex; flex-direction: column; align-items: center; padding: 2px 8px 4px; border-radius: 8px;
        border: 2px dashed var(--s); }
.slot .hz { font-size: 16px; font-style: italic; color: var(--s); }
.slot-S { --s: #4e79a7; } .slot-N { --s: #59a14f; } .slot-V { --s: #e15759; } .slot-Adj { --s: #f28e2b; }
.slot-Num { --s: #b07aa1; } .slot-Nombre { --s: #76b7b2; } .slot-Lugar { --s: #9c755f; }
.slot-Tiempo { --s: #edc948; } .slot-Frase { --s: #8c8c8c; }
.passage { max-width: 26em; margin: 0 auto; text-align: left; }
.choices { max-width: 26em; margin: 12px auto 0; padding: 0; list-style: none; text-align: left; }
.choices li { font-size: 24px; padding: 4px 0; }
.choices .opt, .choice-ok { font: 700 15px/1 Menlo, Consolas, monospace; color: var(--muted); margin-right: 6px; }
.choice-ok { font-size: 20px; color: inherit; margin: 0 0 10px; }
.words { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; max-width: 26em; margin: 8px auto 0; }
.word { display: inline-flex; flex-direction: column; align-items: center; padding: 6px 10px; border-radius: 10px;
        border: 1px solid var(--line); background: var(--panel); }
.word .hz { font-size: 28px; } .word .py { font-size: 14px; color: var(--muted); }
.passage .hz-line { font-size: 28px; line-height: 1.6; }
.passage .sent { justify-content: flex-start; margin: 0 6px 6px 0; }
details.question { max-width: 26em; margin: 18px auto 0; padding: 10px 12px; border-radius: 12px;
                   border: 1px solid var(--line); background: var(--panel); }
details.question summary { font: 700 12px/1.4 Menlo, Consolas, monospace; letter-spacing: .1em;
                           text-transform: uppercase; color: var(--muted); cursor: pointer; }
details.question .hz-line { font-size: 24px; margin-top: 8px; }
/* Enlaces al cuaderno (`card-links-notebook`): se leen como el texto; solo al pasar o al pulsar se nota el enlace. */
a.nb { color: inherit; text-decoration: none; -webkit-tap-highlight-color: rgba(127,127,127,.2); }
a.nb:hover { text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; }
a.nb:active { text-decoration: underline; background: rgba(127,127,127,.14); border-radius: 3px; }
/* Traducir con huecos (`translate-slots`): una casilla por palabra; tocarla enseña esa palabra. */
.slots { display: flex; flex-wrap: wrap; justify-content: center; align-items: flex-end; gap: 6px; margin: 14px auto 0; max-width: 30em; }
.slot-box { position: absolute; opacity: 0; pointer-events: none; width: 0; height: 0; }
.slot { display: inline-flex; flex-direction: column; align-items: center; justify-content: flex-end; min-width: calc(var(--w) * 1.25em + 10px);
        height: 2.9em; padding: 2px 5px; border-bottom: 2px solid var(--muted); border-radius: 6px 6px 0 0; background: rgba(127,127,127,.08);
        cursor: pointer; user-select: none; -webkit-user-select: none; -webkit-tap-highlight-color: transparent; }
.slot span { visibility: hidden; line-height: 1.2; }
.slot-py { font-size: 12px; color: var(--muted); } .slot-hz { font-size: 20px; }
.slot-box:checked + .slot { background: transparent; }
.slot-box:checked + .slot span { visibility: visible; }
.slot-punct { font-size: 20px; color: var(--muted); padding-bottom: 2px; }
/* Las píldoras (`card-pills`): la ayuda plegada en una tira; cada una con su glifo y su color, y se abre aquí mismo. */
.hz-run { display: inline-block; padding: 0 .2em; margin: 0 .04em; border-radius: 3px; white-space: nowrap;
  background: repeating-linear-gradient(100deg, rgba(120,80,30,.05) 0 2px, transparent 2px 7px), linear-gradient(#efdcb8, #dcc095);
  border: 1px solid #c29e69; box-shadow: inset 0 1px 0 rgba(255,255,255,.55), 0 1px 0 rgba(110,75,30,.35); }
.nightMode .hz-run, .night_mode .hz-run { background: linear-gradient(#5a4630, #4a3926); border-color: #7a5f3e;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.12), 0 1px 0 rgba(0,0,0,.5); }
.gloss { padding: 0 .32em; border-radius: 3px; background: rgba(60,45,20,.06); box-shadow: inset 0 1px 2px rgba(60,45,20,.28); }
.nightMode .gloss, .night_mode .gloss { background: rgba(0,0,0,.25); box-shadow: inset 0 1px 2px rgba(0,0,0,.7); }
.pills { margin: 14px 0 0; padding-top: 10px; border-top: 1px solid var(--line); }
.pill-box { position: absolute; opacity: 0; pointer-events: none; width: 0; height: 0; }
.pill-row { display: flex; flex-wrap: wrap; gap: 6px; }
.pill { display: inline-flex; align-items: center; gap: 6px; max-width: 100%; padding: 3px 11px 3px 3px; border-radius: 999px;
        border: 1px solid var(--line); background: var(--panel); color: var(--muted); font-size: 13px; line-height: 1.25;
        text-decoration: none; cursor: pointer; user-select: none; -webkit-user-select: none; -webkit-tap-highlight-color: transparent; }
.pill i { flex: none; display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--pc);
          color: #fff; font-style: normal; font-size: 12px; }
.pill b { color: var(--pc); font-weight: 600; white-space: nowrap; }
.pill-hint { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
a.pill--lesson { border-style: dashed; }
.pill-panel { display: none; margin-top: 8px; padding-left: 8px; border-left: 3px solid var(--pc); }
.pill-panel .note { margin-top: 6px; }
.pill-box[data-pill="understand"]:checked ~ .pill-panel[data-pill="understand"],
.pill-box[data-pill="remember"]:checked ~ .pill-panel[data-pill="remember"],
.pill-box[data-pill="chars"]:checked ~ .pill-panel[data-pill="chars"],
.pill-box[data-pill="sound"]:checked ~ .pill-panel[data-pill="sound"],
.pill-box[data-pill="confuse"]:checked ~ .pill-panel[data-pill="confuse"],
.pill-box[data-pill="family"]:checked ~ .pill-panel[data-pill="family"] { display: block; }
.pill-box[data-pill="understand"]:checked ~ .pill-row .pill[data-pill="understand"],
.pill-box[data-pill="remember"]:checked ~ .pill-row .pill[data-pill="remember"],
.pill-box[data-pill="chars"]:checked ~ .pill-row .pill[data-pill="chars"],
.pill-box[data-pill="sound"]:checked ~ .pill-row .pill[data-pill="sound"],
.pill-box[data-pill="confuse"]:checked ~ .pill-row .pill[data-pill="confuse"],
.pill-box[data-pill="family"]:checked ~ .pill-row .pill[data-pill="family"] { border-color: var(--pc); box-shadow: inset 0 0 0 1px var(--pc); }
"""

# La marca de las mnemotecnias (docs/assets/mnemonic-mark.svg, el dibujo del dueño pasado a vector): de
# marca de agua en cada panel de mnemotecnia, grande, en la esquina de abajo a la derecha y cortada por el borde del
# panel (el dueño, 2026-12-02: primero «más grande, aunque quede overflowing»; luego, visto en el móvil, que se salía
# y que el borde la cortara), girada y casi transparente, en verde. Va dentro del CSS como data URI: funciona sin
# conexión y sin archivo de medios en todos los Anki. Una sola copia del dibujo, de máscara (`mask-image`, con su
# `-webkit-` para AnkiMobile y AnkiDroid) sobre un `::after` del panel, y el color y la opacidad por tema: cada tarjeta
# lleva el CSS de su nota, así que cada copia pesaba en cada una (y la variable evita una segunda para `-webkit-`). El
# panel la corta (`overflow: hidden`, que sigue también su esquina redonda) y aísla sus capas (`isolation`): la marca
# queda encima del fondo del panel y debajo de todo su texto.
MNEMONIC_MARK = ROOT / "docs" / "assets" / "mnemonic-mark.svg"
MNEMONIC_MARK_WIDTH = 140                     # px (antes 88); el borde del panel la corta
MNEMONIC_MARK_OFFSET = (-6, -44)              # (right, bottom) en px: lo que queda fuera, cortado
MNEMONIC_MARK_LOOK = {   # selector del panel → (color, opacidad); la suya y las demás, el mismo verde
    ".note.note--mnemonic.note--mnemonic": ("#2f8a4e", .08),
    ".nightMode .note.note--mnemonic.note--mnemonic, .night_mode .note.note--mnemonic.note--mnemonic": ("#5cc27a", .1),
}


def mnemonic_mark_css():
    """Las reglas de la marca de agua de las mnemotecnias; nada si falta el dibujo."""
    if not MNEMONIC_MARK.exists():
        return ""
    svg = " ".join(MNEMONIC_MARK.read_text(encoding="utf-8").split())
    x, y, w, h = (float(v) for v in re.search(r'viewBox="([^"]*)"', svg).group(1).split())
    pad = .1 * max(w, h)                         # sitio para el giro: que no se corten las esquinas del dibujo
    vw, vh = w + 2 * pad, h + 2 * pad
    svg = re.sub(r'viewBox="[^"]*"', f'viewBox="{x - pad:g} {y - pad:g} {vw:g} {vh:g}"', svg, count=1)
    svg = re.sub(r"(<svg[^>]*>)", rf'\1<g transform="rotate(-12 {x + w / 2:g} {y + h / 2:g})">', svg,
                 count=1).replace("</svg>", "</g></svg>").replace("currentColor", "#000")
    uri = "url('data:image/svg+xml," + urllib.parse.quote(svg, safe=" =:/\"-.,") + "')"
    width, (right, bottom) = MNEMONIC_MARK_WIDTH, MNEMONIC_MARK_OFFSET
    first = next(iter(MNEMONIC_MARK_LOOK))
    pseudo = lambda sel: ", ".join(f"{one.strip()}::after" for one in sel.split(","))
    out = (f"{first} {{ position: relative; isolation: isolate; overflow: hidden; }}\n"
           f'{pseudo(first)} {{ content: ""; position: absolute; z-index: -1; pointer-events: none; '
           f"right: {right}px; bottom: {bottom}px; width: {width}px; height: {width * vh / vw:.1f}px; "
           f"--mnemonic-mark: {uri}; -webkit-mask-image: var(--mnemonic-mark); mask-image: var(--mnemonic-mark); "
           "-webkit-mask-repeat: no-repeat; mask-repeat: no-repeat; -webkit-mask-size: 100% 100%; mask-size: 100% 100%; }\n")
    return out + "".join(f"{pseudo(sel)} {{ background-color: {c}; opacity: {a}; }}\n"
                         for sel, (c, a) in MNEMONIC_MARK_LOOK.items())


CSS += mnemonic_mark_css()
# Color de texto = tono de la sílaba (`tone_color`); el subrayado gris solo alinea segmentos hanzi↔pinyin.

FIELDS = ["ExerciseID", "Task", "Front", "PromptAudio", "Answer", "Back", "AnswerAudio", "Notes"]

# Respuesta escrita sin la comparación literal de Anki: la tarjeta guarda lo escrito (sessionStorage)
# y el reverso lo compara normalizado. Vale pinyin (tildes o dígitos, v = ü, sin importar espacios,
# mayúsculas ni puntuación) o hanzi (teclado chino). Lo esperado viaja en el campo Back como
# #acs-exp-py y #acs-exp-hz. En las tarjetas de autoevaluación la caja solo aparece si el anverso
# lleva .acs-typable (frases para decir en voz alta: escribir es opcional). Si el cliente no
# conserva sessionStorage entre anverso y reverso, la tarjeta queda como autoevaluación.
INPUT_JS_FRONT = """<script>
setTimeout(function () {
  var i = document.getElementById('acs-in'); if (!i) return;
  var allowed = i.getAttribute('data-always') === '1' || document.querySelector('.acs-typable');
  if (!allowed || document.getElementById('answer')) { i.style.display = 'none'; return; }
  var save = function () { try { sessionStorage.setItem('acs-typed', i.value); } catch (e) {} };
  try { sessionStorage.removeItem('acs-typed'); } catch (e) {}
  i.addEventListener('input', save);
  i.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { save(); try { pycmd('ans'); } catch (x) {} }
  });
  if (i.getAttribute('data-always') === '1') i.focus();
}, 0);
</script>"""

INPUT_JS_BACK = """<script>
setTimeout(function () {
  var M = {a:'āáǎà', e:'ēéěè', i:'īíǐì', o:'ōóǒò', u:'ūúǔù', 'ü':'ǖǘǚǜ'};
  var PUNCT = /[\\s'’·,.\\-，。？！、：；“”‘’「」?!:;]/g;
  function mark(s) {
    return s.replace(/([a-zü]+)([1-5]?)/g, function (_, b, t) {
      if (!t || t === '5') return b;
      var i = b.indexOf('a') >= 0 ? b.indexOf('a') : b.indexOf('e') >= 0 ? b.indexOf('e')
            : b.indexOf('ou') >= 0 ? b.indexOf('o') : -1;
      if (i < 0) for (var k = b.length - 1; k >= 0; k--) if ('iouü'.indexOf(b[k]) >= 0) { i = k; break; }
      return i < 0 ? b : b.slice(0, i) + M[b[i]][t - 1] + b.slice(i + 1);
    });
  }
  function norm(s) {
    s = (s || '').normalize('NFC').toLowerCase().replace(/u:/g, 'ü').replace(/v/g, 'ü').replace(PUNCT, '');
    return /^[1-5]+$/.test(s) ? s : mark(s);
  }
  function text(id) { var el = document.getElementById(id); return el ? el.textContent : ''; }
  var out = document.getElementById('acs-result'); if (!out) return;
  var typed = null; try { typed = sessionStorage.getItem('acs-typed'); } catch (e) {}
  if (typed === null || typed.trim() === '') return;
  var alts = text('acs-exp-alt') ? text('acs-exp-alt').split('|') : [];
  var ok = /[\\u3400-\\u9fff]/.test(typed)
    ? [text('acs-exp-hz')].concat(alts).some(function (a) { return a !== '' && typed.replace(PUNCT, '') === a.replace(PUNCT, ''); })
    : [text('acs-exp-py') || text('acs-expected')].concat(alts).some(function (a) { return norm(typed) === norm(a); });
  out.className = ok ? 'acs-ok' : 'acs-bad';
  out.textContent = (ok ? '✓ ' : '✗ ') + typed;
}, 0);
</script>"""

INPUT = ('<br><input id="acs-in" class="acs-in" data-always="{always}" autocomplete="off" autocapitalize="off" '
         'autocorrect="off" spellcheck="false" placeholder="{hint}">')
FRONT_TYPED = ('<div class="task">{{Task}}</div><div class="front">{{Front}}{{PromptAudio}}</div>'
               + INPUT.format(always="1", hint="pinyin o hanzi") + INPUT_JS_FRONT)
FRONT_SELF = ('<div class="task">{{Task}}</div><div class="front">{{Front}}{{PromptAudio}}</div>'
              + INPUT.format(always="0", hint="escríbelo si quieres (pinyin o hanzi)") + INPUT_JS_FRONT)
BACK = ('{{FrontSide}}<hr id="answer"><div id="acs-result"></div>'
        '<div id="acs-expected" style="display:none">{{Answer}}</div>'
        '<div class="answer">{{Back}}{{AnswerAudio}}</div>{{Notes}}' + INPUT_JS_BACK)
BACK_SELF = ('{{FrontSide}}<hr id="answer"><div id="acs-result"></div><div class="answer">{{Back}}{{AnswerAudio}}</div>'
             '{{Notes}}' + INPUT_JS_BACK)


def esc(s):
    return html.escape(str(s)) if s is not None else ""


CLASSIFIERS = set()   # ids de las entradas que son clasificadores; lo llena load() (render_sentence no recibe el mazo)


def render_sentence(s, gap=None, show_pinyin=True, gap_after=None, segments=None):
    parts, color = [], 0
    blank = '<span class="seg gap"><span class="py">&nbsp;</span><span class="hz">&nbsp;</span></span>'
    for seg in segments if segments is not None else s["segments"]:
        if gap and seg.get("ref") == gap:
            parts.append(blank)
            continue
        cls = f"seg c{color % 5}" if seg.get("pinyin") else "seg"
        color += bool(seg.get("pinyin"))
        # Lo que se puede quitar sin cambiar el sentido, entre paréntesis (review 014: «lo opcional, entre
        # paréntesis»; el audio lo dice igual). Los clasificadores, con su recuadro, para verlos de un vistazo.
        cls += " opt" * bool(seg.get("optional")) + " cl" * (seg.get("ref") in CLASSIFIERS)
        py = esc(seg.get("pinyin", "")) if show_pinyin else "&nbsp;"
        parts.append(f'<span class="{cls}"><span class="py{"" if show_pinyin else " none"}">{py}</span><span class="hz">{esc(seg["text"])}</span></span>')
        if gap_after and seg.get("ref") == gap_after:     # un sitio vacío: a veces lo que va ahí es nada
            parts.append(blank)
            gap_after = None
    return '<div class="sent">' + "".join(parts) + "</div>"


def sound(text, manifest, media_files):
    item = manifest.get(text)
    if not item or not (MEDIA / item["file"]).exists():
        return ""
    media_files.add(str(MEDIA / item["file"]))
    return f"[sound:{item['file']}]"


def examples_for(ex, sby, eby=None):
    """Frases de ejemplo para el reverso de una tarjeta de palabra: primero las de `reveal` (elegidas a mano) y,
    hasta EXAMPLES_MAX, las frases que contienen el objetivo (por ID de entrada, así que respetan el sentido).
    Frases modelo (say) primero; entre varias, cada tarjeta toma otras distintas según su ID, para que las
    tarjetas de una misma palabra no repitan siempre la misma. Una frase nueva enriquece sola las tarjetas
    antiguas de sus palabras."""
    chosen = [sid for sid in ex.get("reveal", []) if sid in sby]
    targets = [t for t in ex.get("targets", []) if t not in sby]      # las tarjetas de frase ya son la frase
    if not targets or ex.get("type") in ("cloze", "nuance"):
        return chosen[:EXAMPLES_MAX]
    own = ex.get("sentence")
    pool = [s["id"] for s in sby.values()
            if s["id"] != own and s["id"] not in chosen
            and any(seg.get("ref") in targets for seg in s.get("segments", []))]
    # Nivel: una frase de ejemplo nunca trae vocabulario de un nivel superior al de la tarjeta.
    if eby is not None:
        levels = hsk_levels()
        card = max([lv for lv in (level_of(t, eby, sby, levels) for t in targets) if lv] or [0])
        if card:
            pool = [sid for sid in pool if (level_of(sid, eby, sby, levels) or 0) <= card]
    say = [sid for sid in pool if sby[sid].get("use") == "say"]
    pool = say if len(say) >= EXAMPLES_MAX - len(chosen) else say + [sid for sid in pool if sid not in say]
    if pool:
        k = int(hashlib.sha1(ex["id"].encode("utf-8")).hexdigest()[:8], 16) % len(pool)
        pool = pool[k:] + pool[:k]
    return (chosen + pool)[:EXAMPLES_MAX]


def cue_repeats(cue, entry):
    """Si la pista de un miembro de grupo repite lo que su fila ya enseña: el pinyin (cāi) o el primer sentido del
    significado («adivinar»). La pista existe para lo que separa a los miembros (el tono, la pieza, el uso)."""
    low = cue.lower()
    has = lambda part: re.search(rf"(?<!\w){re.escape(part)}(?!\w)", low) is not None
    py = (entry.get("pinyin") or "").lower()
    first = re.split(r"[;,(]", ((entry.get("meaning") or {}).get("es") or "").lower())[0].strip()
    return bool(py) and has(py) or len(first) > 2 and has(first)       # «no» es demasiado corto para contar


CONFUSABLE_BASES = ("visual", "homophone", "soundalike")   # grupos de lo que solo se parece: su recuadro, el último
DIAGRAM_KINDS = ("timeline", "scale", "aspect")             # diagramas de un grupo: franja del día, escala, eje de tiempo
ASPECT_MIN, ASPECT_MAX = -3, 3                              # eje de tiempo: 0 es el momento en que se habla


def diagram_name(e):
    """Cómo se nombra una entrada en un diagrama: su hanzi, o la plantilla si es una estructura (要…了)."""
    return e.get("hanzi") or e.get("pattern") or e.get("title") or e.get("id")


def diagram_label(e, extra=None):
    """El nombre de cada elemento debajo de su marca (review 013: «debajo de cada barra, su nombre»): hanzi y pinyin,
    y la etiqueta propia del diagrama si la hay (50 g, «a punto de pasar»)."""
    py = e.get("pinyin") or ""
    return (f'<span class="dg-hz">{esc(diagram_name(e))}</span>' + (f' <span class="dg-py">{esc(py)}</span>' if py else "")
            + (f' <span class="dg-note">{esc(extra)}</span>' if extra else ""))


def diagram_refs(g):
    """Las entradas que dibuja alguno de los diagramas de un grupo."""
    return {r.get("ref") for k in DIAGRAM_KINDS for r in g.get(k) or []}


def diagrams_html(g, eby, targets=()):
    """Todos los diagramas de un grupo, en orden: franja del día, escala y eje de tiempo."""
    return timeline_html(g, eby, targets) + scale_html(g, eby, targets) + aspect_html(g, eby, targets)


def timeline_html(g, eby, targets=()):
    """La franja horaria de un grupo (`timeline: [{ref, from, to}]`, en horas): una barra por palabra, colocada entre
    las 5 y las 24, con la que se pregunta resaltada y su nombre debajo. Se ve de un vistazo dónde empieza y acaba
    cada parte del día."""
    rows = g.get("timeline") or []
    if not rows:
        return ""
    start, end = 5, 24
    pct = lambda h: round(100 * (max(start, min(end, h)) - start) / (end - start), 1)
    bars = "".join(
        f'<div class="tl-row{" is-target" if t["ref"] in targets else ""}"><span class="tl-bar{" is-target" if t["ref"] in targets else ""}" '
        f'style="left:{pct(t["from"])}%;width:{pct(t["to"]) - pct(t["from"])}%">'
        f'{esc(eby[t["ref"]]["hanzi"])}</span>'
        f'<span class="tl-label" style="left:{min(pct(t["from"]), 62)}%">{diagram_label(eby[t["ref"]])}</span></div>'
        for t in rows if t["ref"] in eby)
    ticks = "".join(f'<span style="left:{pct(h)}%">{h}</span>' for h in (6, 9, 12, 14, 18, 24))
    return f'<div class="timeline">{bars}<div class="tl-ticks">{ticks}</div></div>'


def scale_html(g, eby, targets=()):
    """Una escala de menos a más (`scale: [{ref, label}]`, en orden): pesos (克 → 两 → 斤 → 公斤), intensidad
    (有点 → 很 → 非常 → 太), frecuencia… Un punto por elemento sobre una flecha, a la misma distancia, con la que se
    pregunta resaltada y debajo su nombre y su etiqueta (50 g)."""
    rows = [r for r in g.get("scale") or [] if r.get("ref") in eby]
    if len(rows) < 2:
        return ""
    n = len(rows)
    pts = "".join(
        f'<div class="sc-pt{" is-target" if r["ref"] in targets else ""}" style="left:{round(100 * i / (n - 1), 1)}%">'
        f'<span class="sc-dot"></span>{diagram_label(eby[r["ref"]], r.get("label"))}</div>'
        for i, r in enumerate(rows))
    return f'<div class="scale"><div class="sc-axis"></div>{pts}</div>'


def aspect_html(g, eby, targets=()):
    """El eje del tiempo (`aspect: [{ref, from, to, label}]`, de -3 a 3; 0 es el momento en que se habla): dónde cae
    la acción respecto a «ahora». Una fila por elemento: una barra (o un punto, si from == to) y debajo su nombre y
    qué dice (要…了 «a punto de pasar»; 过 «alguna vez, antes»). La que se pregunta, resaltada."""
    rows = [r for r in g.get("aspect") or [] if r.get("ref") in eby]
    if not rows:
        return ""
    span = ASPECT_MAX - ASPECT_MIN
    pct = lambda v: round(100 * (max(ASPECT_MIN, min(ASPECT_MAX, v)) - ASPECT_MIN) / span, 1)
    out = ""
    for r in rows:
        a, b = pct(r["from"]), pct(r["to"])
        tgt = " is-target" if r["ref"] in targets else ""
        mark = (f'<span class="as-dot{tgt}" style="left:{a}%"></span>' if a == b
                else f'<span class="as-bar{tgt}" style="left:{a}%;width:{round(b - a, 1)}%"></span>')
        out += (f'<div class="as-row{tgt}"><span class="as-now"></span>{mark}</div>'
                f'<div class="as-label{tgt}">{diagram_label(eby[r["ref"]], r.get("label"))}</div>')
    ticks = ('<div class="as-ticks"><span style="left:0%">antes</span><span style="left:50%">ahora</span>'
             '<span style="left:100%">después</span></div>')
    return f'<div class="aspect">{out}{ticks}</div>'


def covered_groups_dropped(groups):
    """Los recuadros de una tarjeta, sin los que no añaden a nadie: un grupo cuyos miembros están todos en otro
    recuadro mayor o anterior (十 / 是 dentro de 是 / 试 / 十) contrastaría dos veces lo mismo."""
    refs = [{m["ref"] for m in g.get("members", [])} for g in groups]
    keep = []
    for i, g in enumerate(groups):
        if not any(j != i and refs[i] <= refs[j] and (len(refs[j]) > len(refs[i]) or j < i) for j in range(len(groups))):
            keep.append(g)
    return keep


def partner_example(ex, sby, eby):
    """Lo que va en serie aparece junto, pero dicho: si el objetivo tiene pareja en una serie (要 / 喜欢), una frase de
    la pareja en su fila del recuadro. Antes iba mezclada con los ejemplos y parecía un ejemplo equivocado. Lo que solo
    se confunde (十 / 是) va en «No confundir», sin frase: una pista por fila (2026-12-04). (entrada de la pareja, id
    de la frase) o None."""
    if ex.get("reveal") or ex.get("type") in ("cloze", "nuance", "pattern", "comprehension", "charsound", "compose"):
        return None
    targets = [t for t in ex.get("targets", []) if t not in sby]
    if not targets:
        return None
    partners = sorted({m["ref"] for g in eby.values() if g.get("kind") == "group"
                       and g.get("basis") == "set"
                       and any(m["ref"] in targets for m in g.get("members", []))
                       for m in g["members"]} - set(targets))
    if not partners:
        return None
    levels = hsk_levels()
    card = max([lv for lv in (level_of(t, eby, sby, levels) for t in targets) if lv] or [0])
    k = int(hashlib.sha1(ex["id"].encode("utf-8")).hexdigest()[:8], 16)
    for i in range(len(partners)):             # la pareja que toca por el ID; si no tiene frase, la siguiente
        pid = partners[(k + i) % len(partners)]
        pool = sorted(sid for sid in sby if sid != ex.get("sentence")
                      and any(seg.get("ref") == pid for seg in sby[sid].get("segments", []))
                      and not any(seg.get("ref") in targets for seg in sby[sid].get("segments", []))
                      and (not card or (level_of(sid, eby, sby, levels) or 0) <= card))
        if pool and pid in eby:
            return eby[pid], pool[k % len(pool)]
    return None


def entries_containing(e, eby):
    """Palabras y expresiones del mazo (no descartadas) que llevan dentro el hanzi de `e` (今 → 今天, 今年)."""
    hz = e.get("hanzi") or ""
    if not hz:
        return []
    return [w for w in eby.values() if w.get("kind") in ("word", "expression") and w is not e
            and hz in (w.get("hanzi") or "") and w.get("use") not in ("drop", "context")]


def member_examples(ex, sby, eby):
    """En una tarjeta de contraste, cada miembro del grupo con su frase en su fila (review 015, #912EZ: «ejemplos
    acordes», no solo de una de las opciones). La del objetivo ya sale en «Ejemplos». Un carácter ligado o una pieza
    sin frases propias (今, 近) toma una frase de una palabra del mazo que lo lleva (今天, 最近). Nunca de un nivel
    superior al de la tarjeta, ni con el objetivo dentro (delataría la respuesta). {ref del miembro: id de frase}."""
    group = eby.get(ex.get("group"))
    if ex.get("type") != "contrast" or not group:
        return {}
    targets = set(ex.get("targets", []))
    levels = hsk_levels()
    card = max([lv for lv in (level_of(t, eby, sby, levels) for t in targets) if lv] or [0])
    k = int(hashlib.sha1(ex["id"].encode("utf-8")).hexdigest()[:8], 16)
    out = {}
    for m in group.get("members", []):
        ref = m.get("ref")
        if ref in targets or ref not in eby:
            continue
        refs = {ref} | {w["id"] for w in entries_containing(eby[ref], eby)}
        for want in (({ref}, refs) if refs != {ref} else ({ref},)):
            pool = sorted(sid for sid in sby
                          if any(seg.get("ref") in want for seg in sby[sid].get("segments", []))
                          and not any(seg.get("ref") in targets for seg in sby[sid].get("segments", []))
                          and sid not in out.values()
                          and (not card or (level_of(sid, eby, sby, levels) or 0) <= card))
            if pool:
                out[ref] = pool[k % len(pool)]
                break
    return out


# «No confundir» (`no-confundir-panel`, YAGO 2026-12-04: «ESTA SABIDURIA DEBERIA QUEDAR PLASMADA EN TODA CARD QUE
# LLEVE JIANMIAN O YUE O JIAN… paneles que guien entre estas»; 2026-11-23: «No dejar que se confunda todo esto»). Un
# solo recuadro al final del reverso con lo que se confunde con el objetivo, venga de donde venga: sus grupos de
# contraste y de significado cercano, los grupos de sus caracteres (午 / 牛 en 上午) y las parejas de sus matices. Una
# fila por pareja: marca, hanzi, pinyin, la pista que los separa y el código de la tarjeta que lo practica.
NC_TAGS = {"visual": ("👀", "se parece"), "homophone": ("🔊", "suena igual"), "soundalike": ("🔊", "suena parecido"),
           "meaning": ("💭", "significa algo cercano"), "phonetic": ("🧩", "misma familia"),
           "nuance": ("💭", "significa algo cercano")}
NC_BASES = ("visual", "homophone", "soundalike", "meaning", "phonetic")   # grupos que van al recuadro, no a los suyos
NC_CHAR_BASES = ("visual", "phonetic", "homophone", "soundalike")   # de un carácter de la palabra: no el sentido
NC_ROWS_MAX = 4
LAPSES_FILE = OUTPUT / "lapses.json"        # fallos por entrada y por tarjeta, de Anki (`stats`, `confusions`); local
_LAPSES = {}


def load_lapses():
    """{"entries": {id: fallos}, "exercises": {id: fallos}} de la última lectura de Anki (LAPSES_FILE), o vacío. Ordena
    las filas de «No confundir»: primero lo que más falla."""
    try:
        key = LAPSES_FILE.stat().st_mtime
    except OSError:
        return {"entries": {}, "exercises": {}}
    if _LAPSES.get("key") != key:
        try:
            data = json.loads(LAPSES_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        _LAPSES.update(key=key, data={"entries": data.get("entries") or {}, "exercises": data.get("exercises") or {}})
    return _LAPSES["data"]


def save_lapses(infos, exercises):
    """Guarda en LAPSES_FILE los fallos (lapses) de cada tarjeta del mazo y de cada entrada que evalúan. `infos`: lo
    que devuelve cardsInfo. Solo lee de Anki; escribe en 5-output/, que no va a git."""
    xby = {x["id"]: x for x in exercises}
    by_x, by_e = {}, {}
    for c in infos:
        xid = c.get("fields", {}).get("ExerciseID", {}).get("value")
        if xid in xby and c.get("lapses"):
            by_x[xid] = by_x.get(xid, 0) + c["lapses"]
            for tid in xby[xid].get("targets") or []:
                by_e[tid] = by_e.get(tid, 0) + c["lapses"]
    OUTPUT.mkdir(exist_ok=True)
    LAPSES_FILE.write_text(json.dumps({"entries": by_e, "exercises": by_x}, ensure_ascii=False, sort_keys=True),
                           encoding="utf-8")
    _LAPSES.clear()


def nuance_cue(ex, partner, target=None):
    """La pista de un matiz para una de sus palabras: el trozo de su respuesta corta que habla de ella (高兴: por algo
    concreto. 快乐: feliz en general → «快乐: feliz en general»): el que empieza por ella, o el que la nombra sin
    nombrar la palabra de la tarjeta (`target`). Si no hay trozo propio, lo que significa (en un 💭 la diferencia es
    el sentido)."""
    short, _ = nuance_split(ex.get("answer") or {})
    hz = partner.get("hanzi") or ""
    pieces = [p.strip() for p in re.split(r"(?<=[.;。；])\s+", short or "") if p.strip()]
    mine = (target or {}).get("hanzi")
    own = [p for p in pieces if hz and p.lstrip("«“\"'").startswith(hz)]
    own = own or [p for p in pieces if hz and hz in p and not (mine and mine in p)]
    if own:
        return own[0].rstrip(".;。；")
    return (partner.get("meaning") or {}).get("es") or ""


def no_confundir_rows(ex, eby, sby, exercises, skip=(), card_lv=None, lapses=None):
    """Las filas de «No confundir» de una tarjeta: [{ref, basis, cue, code, why}], como mucho NC_ROWS_MAX, sin nada de
    un nivel superior al de la tarjeta (`card_lv`), sin lo que ya sale en otro recuadro (`skip`), sin el propio grupo
    de una tarjeta de contraste, y cada una con su pista. Primero lo que más falla en Anki (`lapses`), luego lo más
    cercano: el grupo de la palabra, el de sus caracteres, sus matices. Una tarjeta de matiz o de contraste ya es la
    comparación: no lleva recuadro."""
    if ex.get("type") in ("nuance", "contrast", "charsound", "compose", "comprehension"):
        return []
    targets = [t for t in ex.get("targets", []) if eby.get(t, {}).get("kind") in ("word", "expression", "character")]
    if not targets:
        return []
    lapses = lapses if lapses is not None else load_lapses()
    levels = hsk_levels()
    groups = [g for g in eby.values() if g.get("kind") == "group" and g.get("basis") in NC_BASES]
    contrast = {}                                            # (grupo, entrada) → su tarjeta de contraste
    nuances = []
    for x in exercises:
        if x.get("type") == "contrast" and x.get("group"):
            for tid in x.get("targets") or []:
                contrast.setdefault((x["group"], tid), x["id"])
        elif x.get("type") == "nuance":
            nuances.append(x)
    own_hz = "".join(eby[t].get("hanzi") or "" for t in targets)
    found = {}

    def offer(ref, basis, cue, code, why, prio):
        e = eby.get(ref)
        if not e or ref in targets or ref in skip or not cue or not e.get("hanzi") or e.get("use") == "drop":
            return
        if e["hanzi"] in own_hz or (card_lv and (level_of(ref, eby, sby, levels) or 0) > card_lv):
            return
        if ref not in found or prio < found[ref]["prio"]:
            found[ref] = {"ref": ref, "basis": basis, "cue": cue, "code": code, "why": why, "prio": prio}

    for t in targets:
        for g in groups:
            refs = [m.get("ref") for m in g.get("members", [])]
            if t not in refs or g["id"] == ex.get("group"):
                continue
            for m in g["members"]:
                code = contrast.get((g["id"], t)) or contrast.get((g["id"], m["ref"]))
                offer(m["ref"], g["basis"], m.get("cue"), code, g["id"], 0)
        hz = eby[t].get("hanzi") or ""
        if len(hz) > 1:                                      # 上午: los grupos de 午
            for ch in dict.fromkeys(hz):
                for c in eby.values():
                    if c.get("hanzi") != ch or c.get("kind") not in ("word", "character") or c["id"] in targets:
                        continue
                    for g in groups:
                        if g.get("basis") not in NC_CHAR_BASES:
                            continue
                        mine = next((m for m in g["members"] if m.get("ref") == c["id"]), None)
                        if not mine:
                            continue
                        for m in g["members"]:
                            other = eby.get(m.get("ref"), {})
                            if m is mine or not m.get("cue") or not mine.get("cue"):
                                continue
                            said = lambda hz, c: c if hz and c[:1] in hz else f"{hz}: {c}"   # «国: …» ya lo nombra
                            cue = f"{said(ch, mine['cue'])} · {said(other.get('hanzi'), m['cue'])}"
                            offer(m["ref"], g["basis"], cue, contrast.get((g["id"], m["ref"])), g["id"], 1)
        for x in nuances:
            if t in (x.get("targets") or []):
                for p in x["targets"]:
                    if p != t and eby.get(p, {}).get("kind") in ("word", "expression"):
                        offer(p, "nuance", nuance_cue(x, eby[p], eby[t]), x["id"], x["id"], 2)
    score = lambda r: (lapses.get("entries", {}).get(r["ref"], 0) + lapses.get("exercises", {}).get(r["code"] or "", 0))
    rows = sorted(found.values(), key=lambda r: (-score(r), r["prio"], eby[r["ref"]].get("hanzi")))
    return rows[:NC_ROWS_MAX]


def no_confundir_rules(entries, sentences, exercises, errors):
    """`no-confundir-panel`: todo miembro de un grupo que va a «No confundir» lleva su pista (sin ella la fila no dice
    qué los separa), y ningún recuadro pasa de NC_ROWS_MAX filas, deja una fila sin pista ni sube de nivel."""
    eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
    for g in entries:
        if g.get("kind") == "group" and g.get("basis") == "meaning":
            for m in g.get("members") or []:
                if not m.get("cue"):
                    errors.append(f"{g['id']}: {m.get('ref')} sin pista (cue): en «No confundir» cada fila dice qué "
                                  "la separa")
    levels = hsk_levels()
    for x in exercises:
        lv = max([v for v in (level_of(t, eby, sby, levels) for t in x.get("targets", [])) if v] or [0]) or None
        rows = no_confundir_rows(x, eby, sby, exercises, card_lv=lv, lapses={})
        high = [r["ref"] for r in rows if lv and (level_of(r["ref"], eby, sby, levels) or 0) > lv]
        if len(rows) > NC_ROWS_MAX or any(not r["cue"] for r in rows) or high:
            errors.append(f"{x['id']}: «No confundir» con {len(rows)} filas, sin pista o por encima de su nivel "
                          f"({', '.join(high)})")


def no_confundir_html(rows, eby, lang, px):
    """El recuadro «No confundir»: una fila por pareja, con su marca, el hanzi y su pinyin (colores de tono), la pista
    y el código de la tarjeta que lo practica."""
    out = ""
    for r in rows:
        e = eby[r["ref"]]
        icon, label = NC_TAGS[r["basis"]]
        code = f'<span class="nc-code">#{card_code(r["code"])}</span>' if r.get("code") else ""
        out += (f'<div class="vs-row nc-row"><span class="nc-tag" title="{esc(label)}">{icon} {esc(label)}</span>'
                f'<b class="vs-hz">{esc(e.get("hanzi"))}</b><span class="vs-py">{esc(e.get("pinyin"))}</span>{code}'
                f'<span class="vs-cue">{px(r["cue"], e.get("hanzi") or "")}</span></div>')
    return f"<h4>No confundir</h4>{out}" if out else ""


def card_fields(ex, eby, sby, manifest, media_files, exercises=None, *, prompt_only=False):
    """Lo que muestra una tarjeta, campo a campo, en HTML: lo usan Anki (build_note) y la exportación pública.
    `exercises`: las tarjetas del mazo (para los códigos de «No confundir»); por omisión, las que cargó `load`."""
    prompt, ans, lang = ex.get("prompt") or {}, ex.get("answer") or {}, ex.get("lang", "es")
    sent = sby.get(ex.get("sentence"))
    spoken = answer_hanzi(ex, sby) if wants_audio(ex, eby) else None
    if ex["type"] == "cloze" and sent:           # el hueco se resuelve oyendo la frase entera, no la palabra suelta
        spoken = sentence_text(sent)

    group = eby.get(ex.get("group"))
    front = ""
    if ex["type"] == "contrast" and group:
        # Orden barajado pero estable por ejercicio: la posición no delata la respuesta.
        members = sorted(group["members"], key=lambda m: hashlib.sha1((ex["id"] + m["ref"]).encode()).hexdigest())
        # Uno debajo de otro, grandes, con una línea solo para «/» entre medio (review 012: «en línea se ve pequeño»).
        front = stack_html([f'<div class="hanzi">{esc(eby[m["ref"]]["hanzi"])}</div>' for m in members])
    elif ex["type"] == "cloze" and sent:
        front = render_sentence(sent, gap=ex.get("gap"), gap_after=ex.get("gap_after"))
    elif ex["type"] == "pattern":
        st = eby.get((ex.get("targets") or [None])[0], {})
        front = "".join(f'<div class="option"><div class="hanzi small">{esc(hz)}</div><div class="pinyin">{esc(py)}</div></div>'
                        for hz, py in calque_options(ex, st, sby))
    elif ex["type"] == "comprehension":
        # Leer primero; la pregunta, plegada debajo, se abre al terminar. Pinyin encima solo con script: both.
        both = ex.get("script") == "both"
        text = [sby[t] for t in ex.get("targets", []) if t in sby]
        para = lambda ss: ("".join(render_sentence(s) for s in ss) if both
                           else f'<div class="hz-line">{esc("".join(sentence_text(s) for s in ss))}</div>')
        line = lambda s: para([s])
        q = ex.get("question") or {}
        qs = sby.get(q.get("sentence"))
        front = ('<div class="passage">' + para(text) + "</div>"
                 + '<details class="question"><summary>Pregunta</summary>'
                 + (line(qs) if qs else f'<div class="meaning">{esc(q.get(lang, ""))}</div>') + "</details>")
    elif ex["type"] == "compose":
        # Construir: las palabras, como material; la escena ya va en la consigna. Con su pinyin: son palabras que ya
        # sabe, y lo que se practica es juntarlas.
        front = '<div class="words">' + "".join(
            f'<span class="word"><span class="hz">{esc(eby[w]["hanzi"])}</span><span class="py">{esc(eby[w].get("pinyin"))}</span></span>'
            for w in ex.get("words", []) if w in eby) + "</div>"
    elif prompt.get("hanzi"):
        front = f'<div class="hanzi">{esc(prompt["hanzi"])}</div>'
    if prompt.get("pinyin"):
        front += f'<div class="pinyin">{esc(prompt["pinyin"])}</div>'
    task = prompt.get("text")
    if ex["type"] == "nuance" and not front:
        # El chino de la consigna, grande y separado (review 012: «debería salir con el texto más grande»); en la
        # consigna queda la pregunta.
        pieces, task = nuance_pieces(task)
        if pieces:
            # Cada trozo con su audio delante, no solo detrás (review 013: «el audio de cada frase en el enunciado»).
            voiced = nuance_audio_pieces(ex, eby)
            front = stack_html([f'<div class="hanzi small">{esc(p)}</div><div class="pinyin">{esc(chinese_pinyin(p, eby, sby))}</div>'
                                + (sound(p, manifest, media_files) if p in voiced else "") for p in pieces])
    said = prompt.get("said")
    if said:
        # Lo que te dicen, en un bocadillo, grande y con su pinyin; debajo, tu turno (review 012).
        s_said = sentence_by_text(said, sby)
        body = (render_sentence(s_said) if s_said else
                f'<div class="hanzi">{esc(said)}</div><div class="pinyin">{esc(chinese_pinyin(said, eby, sby))}</div>')
        front = (f'<div class="said"><span class="who">💬</span><div class="bubble">{body}</div></div>'
                 '<div class="said you"><span class="who">💬</span><span class="dots">…</span></div>') + front
    if prompt.get("options"):
        # Elegir: las opciones con su letra, alineadas a la izquierda (review 009).
        front += '<ol class="choices">' + "".join(
            f'<li><span class="opt">{CHOICE_LETTERS[i]})</span> {esc(o)}</li>' for i, o in enumerate(prompt["options"])) + "</ol>"
    if ex["type"] == "tones":
        front += ('<div class="legend"><span class="t1">1 ā alto y plano</span> · <span class="t2">2 á sube</span> · '
                  '<span class="t3">3 ǎ baja (y sube)</span> · <span class="t4">4 à baja fuerte</span> · '
                  '<span class="t5">5 a neutro, corto</span></div>')
    if not ans.get("typed") and ex["type"] == "produce" and sent:
        front += '<span class="acs-typable" style="display:none"></span>'
        if TRANSLATE_SLOTS:
            front += slots_html(sent, ex["id"])
    if prompt_only:
        return {"task": esc(task), "front": tone_color(front)}
    prompt_audio = sound(spoken, manifest, media_files) if prompt.get("audio") else ""
    if said and not prompt_audio:                # lo que te dicen se oye; tu respuesta, no hasta girar
        prompt_audio = sound(said, manifest, media_files)
    if ex.get("pair"):
        # Pareja para oír (review 008: «si no puedo contrastar de oído en una misma tarjeta, no me sirve»): suenan
        # las dos, una tras otra, y se pregunta cuál es cuál; detrás, las dos con su audio para volver a compararlas.
        prompt_audio = " ".join(f'<span class="pair-n">{i}</span>{sound(it["hanzi"], manifest, media_files)}'
                                for i, it in enumerate(ex["pair"], 1))
    if prompt.get("audio") and not prompt_audio:
        # Solo ocurre con --allow-missing-audio: que la tarjeta no parezca rota.
        prompt_audio = '<div class="task">(audio pendiente)</div>'

    why = ""                                     # el porqué de un matiz, aparte de su respuesta (short-gradable-answer)
    if ex["type"] == "pattern":
        st = eby.get((ex.get("targets") or [None])[0], {})
        con = st.get("contrast") or {}
        right = sby.get(con.get("right"))
        back = ""
        if right:
            back += (f'<div class="example">✓ {render_sentence(right)}{sentence_tr(right, lang)}'
                     f'{sound(sentence_text(right), manifest, media_files)}</div>')
        if con.get("wrong"):
            back += (f'<div class="wrong">✗ <span class="hz">{esc(con["wrong"])}</span> '
                     f'{esc((con.get("why") or {}).get(lang, ""))}</div>')
        back += render_pattern(st, eby) + f'<div class="legend">{esc((st.get("meaning") or {}).get(lang, ""))}</div>'
        back += "".join(f'<div class="example">{render_sentence(sby[sid])}{sentence_tr(sby[sid], lang)}'
                        f'{sound(sentence_text(sby[sid]), manifest, media_files)}</div>'
                        for sid in ex.get("reveal", []) if sid in sby)
        meaning = None
    elif ex["type"] == "comprehension":
        # La respuesta y, debajo, la pregunta (si era en chino) y el texto con pinyin, traducción y audio, frase a frase.
        q = sby.get((ex.get("question") or {}).get("sentence"))
        back = f'<div class="meaning">{esc(ans.get("meaning", ""))}</div>' + "".join(
            f'<div class="example">{render_sentence(s)}{sentence_tr(s, lang)}'
            f'{sound(sentence_text(s), manifest, media_files)}</div>'
            for s in ([q] if q else []) + [sby[t] for t in ex.get("targets", []) if t in sby])
        meaning = None
    elif ex["type"] == "compose":
        # Varias formas de resolver la escena, cada una con su audio: lo que se compara con lo que uno dijo.
        back = "".join(f'<div class="example">{render_sentence(sby[t])}{sentence_tr(sby[t], lang)}'
                       f'{sound(sentence_text(sby[t]), manifest, media_files)}</div>' for t in ex.get("targets", []) if t in sby)
        meaning = ans.get("meaning")
    elif ex.get("pair"):
        back = "".join(f'<div class="pair-row"><span class="pair-n">{i}</span><b class="vs-hz">{esc(it["hanzi"])}</b>'
                       f'<span class="vs-py">{esc(it["pinyin"])}</span><span class="vs-gl">{esc(it.get("meaning", ""))}</span>'
                       f'{sound(it["hanzi"], manifest, media_files)}</div>' for i, it in enumerate(ex["pair"], 1))
        meaning = ans.get("meaning")
    elif sent:
        back = render_sentence(sent)
        meaning = sent.get("translation", {}).get(lang) if ex["type"] == "cloze" else ans.get("meaning")
    else:
        back = f'<div class="hanzi">{esc(ans.get("hanzi", ""))}</div><div class="pinyin">{esc(ans.get("pinyin", ""))}</div>'
        # El sonido de un hanzi suelto: la respuesta es la sílaba; dónde sale va en su recuadro, no mezclado con ella
        # (review 014: «en esta card se mezcla explicación con respuesta en el panel»).
        meaning = None if ex["type"] == "charsound" else ans.get("meaning")
        if ex["type"] == "nuance":                # una explicación con chino: cada trozo con su pinyin
            short, why = nuance_split(ans)
            meaning = annotate_pinyin(short, eby, sby)
            # Y cada palabra que compara, en su fila con su audio, todas igual (review 011: «faltan sonidos y las
            # explicaciones de abajo no están equilibradas»).
            rows = "".join(
                f'<div class="vs-row"><b class="vs-hz">{esc(e["hanzi"])}</b><span class="vs-py">{esc(e.get("pinyin"))}</span>'
                f'<span class="vs-gl">{esc((e.get("meaning") or {}).get(lang, ""))}</span>{sound(e["hanzi"], manifest, media_files)}</div>'
                for t in ex.get("targets", []) if (e := eby.get(t)) and e.get("kind") in ("word", "expression", "character"))
            if rows:
                meaning = None
                back = (f'<div class="meaning">{answer_lines_html(annotate_pinyin(short, eby, sby))}</div>'
                        f'<div class="nuance-words">{rows}</div>')
            elif meaning:
                back += f'<div class="meaning">{answer_lines_html(meaning)}</div>'
                meaning = None
    if meaning:
        # La respuesta de una tarjeta de frase lleva a la frase en el cuaderno (`card-links-notebook`).
        back += sentence_tr(sent, lang, meaning, "meaning") if sent else f'<div class="meaning">{esc(meaning)}</div>'
    if said:                                     # qué te habían dicho (review 012: «¿no debería traducírmelo?»)
        back += f'<div class="said-tr">💬 {esc(said)} «{esc(said_translation(prompt, eby, sby, lang))}»</div>'
    if prompt.get("options") and ans.get("choice") in CHOICE_LETTERS:
        n = CHOICE_LETTERS.index(ans["choice"])
        if n < len(prompt["options"]):
            back = f'<div class="choice-ok">{ans["choice"]}) {esc(prompt["options"][n])}</div>' + back
    # Otras formas igual de buenas de decirlo (我们是朋友 / 我和他是朋友) se dan por buenas al puntuarse; van en su
    # propio recuadro, más abajo y con otro aspecto que los ejemplos (review 013).
    alts = [sid for sid in ex.get("also", []) if sid in sby]
    # En lectura/producción el audio va tras revelar; en escucha ya sonó en el anverso.
    answer_audio = sound(spoken, manifest, media_files) if spoken and not prompt.get("audio") else ""

    notes, tags = [], {}

    def add(rank, html_note, kind=None, tag=None):
        # `tag`: de dónde sale el panel, para elegir los de cada clase de tarjeta (`back-by-card-kind`, `BACK_KEEP`).
        tags[len(notes)] = tag or ("answer" if rank < HELP_RANK else "other")
        notes.append((rank, len(notes), html_note, kind))
    # Todo hanzi de un panel, con su pinyin detrás (`pinyin-in-panels`): con la lectura de las entradas de la tarjeta
    # para sus polífonos, y sin repetir la de lo que el panel ya muestra con su pinyin (`known`).
    reading = {eby[t]["hanzi"]: eby[t]["pinyin"] for t in ex.get("targets", [])
               if eby.get(t, {}).get("hanzi") and eby[t].get("pinyin")}
    px = lambda text, known="": esc(annotate_pinyin(text, eby, sby, reading, known))
    if alts:
        add(8.5, "<h4>Otras formas de decirlo</h4>" + "".join(
            f'<div class="example">{render_sentence(sby[sid])}{sentence_tr(sby[sid], lang)}'
            f'{sound(sentence_text(sby[sid]), manifest, media_files)}</div>' for sid in alts), "alts", "alts")
    if ex.get("explanation"):
        add(0, f"<h4>Explicación</h4>{px(ex['explanation'])}")
    if why:                                      # el porqué del matiz, una frase por línea, justo bajo la respuesta
        add(0, f"<h4>Por qué</h4>{answer_lines_html(annotate_pinyin(why, eby, sby))}")
    # Grupos: el del ejercicio y los de sus objetivos (se recuerda mejor por contraste). Si un objetivo
    # está en un conjunto (set) y en un patrón, basta el conjunto.
    shown_groups = [group] if group else []
    # Un hanzi suelto evalúa su sonido, no sus palabras: el reverso no trae los grupos ni las notas de cada una.
    note_targets = [] if ex["type"] == "charsound" else ex.get("targets", [])
    # Una tarjeta de matiz ya es la comparación: su respuesta no se repite en recuadros. Una de contraste trae
    # solo el suyo. Un grupo cuyos miembros ya están todos en otro recuadro de la tarjeta no se repite.
    group_targets = [] if ex["type"] in ("nuance", "contrast") else note_targets
    if ex["type"] == "nuance":
        shown_groups = []
    for tid in group_targets:
        member_of = [g for g in eby.values() if g.get("kind") == "group"
                     and any(m.get("ref") == tid for m in g.get("members", []))]
        if any(g.get("basis") == "set" for g in member_of):
            member_of = [g for g in member_of if g.get("basis") != "pattern"]
        # Fuera de su propia tarjeta, un grupo largo es una lista, no un contraste (谁 con las nueve palabras de
        # pregunta): no se muestra; su sitio son sus tarjetas de contraste, de matiz y de hueco.
        shown_groups += [g for g in member_of if g not in shown_groups and len(g.get("members", [])) <= GROUP_ROWS_MAX]
    # Lo que solo se confunde (a la vista, al oído, por el sentido, por la pieza de sonido) no va en su propio
    # recuadro: va en «No confundir», al final (`no-confundir-panel`). Salvo el grupo de la propia tarjeta de
    # contraste, que es la pregunta.
    shown_groups = covered_groups_dropped([g for g in shown_groups if g is group or g.get("basis") not in NC_BASES])
    card_lv = max([lv for lv in (level_of(t, eby, sby, hsk_levels()) for t in ex.get("targets", [])) if lv] or [0]) or None
    targets = set(ex.get("targets", []))
    # La pareja con la que se confunde lleva su frase dentro de su fila, no en un apartado aparte que la repita.
    partner = partner_example(ex, sby, eby)
    partner_html = ""
    if partner:
        p, sid = partner
        partner_html = (f"<div class=\"example vs-ex\">{render_sentence(sby[sid])}{sentence_tr(sby[sid], lang)}"
                        f"{sound(sentence_text(sby[sid]), manifest, media_files)}</div>")
    partner_ref = partner[0].get("id") if partner else None
    # En su propia tarjeta de contraste, cada opción con su frase (no una sola pareja).
    per_member = member_examples(ex, sby, eby)
    if per_member:
        partner_ref = None

    def example_html(sid):
        return (f"<div class=\"example vs-ex\">{render_sentence(sby[sid])}{sentence_tr(sby[sid], lang)}"
                f"{sound(sentence_text(sby[sid]), manifest, media_files)}</div>")

    def status_tag(e):
        st = char_status(e)
        return f" <i>({st})</i>" if st in ("ligada", "componente") else ""
    boxed = set()                                # lo que ya sale en un recuadro: «No confundir» no lo repite
    for g in shown_groups:
        # Cada miembro en su fila, por columnas: hanzi, pinyin, significado y la pista que los separa; el que se
        # pregunta, resaltado (CSS .vs-row). La pareja lleva su frase en su fila, en el primer recuadro en que sale.
        rows = ""
        in_rows = "".join(eby[m["ref"]].get("hanzi") or "" for m in g["members"] if m["ref"] in eby)
        # Nada de un nivel superior al de la tarjeta, tampoco en los recuadros (review 008); salvo el grupo de la
        # propia tarjeta de contraste, que es la pregunta y ya sale entero delante.
        members = [m for m in g["members"] if g is group or m["ref"] in targets or not card_lv
                   or (level_of(m["ref"], eby, sby, hsk_levels()) or 0) <= card_lv]
        if len(members) < 2:
            continue
        for m in members:
            e = eby[m["ref"]]
            rows += (f"<div class=\"vs-row{' is-target' if m['ref'] in targets else ''}\"><b class=\"vs-hz\">{esc(e.get('hanzi'))}</b>"
                     f"<span class=\"vs-py\">{esc(e.get('pinyin'))}{status_tag(e)}</span>"
                     f"<span class=\"vs-gl\">{esc(e.get('meaning', {}).get(lang))}</span>"
                     + (f"<span class=\"vs-cue\">{px(m.get('cue'), in_rows)}</span>" if m.get("cue") else ""))
            if m["ref"] == partner_ref:
                rows += partner_html
                partner_ref = None
            elif g is group and m["ref"] in per_member:
                rows += example_html(per_member[m["ref"]])
            rows += "</div>"
        # Orden y aspecto por lo que es el grupo (review 013): el de la propia tarjeta de contraste es la pregunta y
        # va arriba; las familias (series de significado, patrones, la misma pieza de sonido), abajo; lo que solo se
        # parece a la vista o al oído, lo último (su tarjeta de contraste ya lo separa). Sin diagramas de línea
        # (`no-line-diagrams`): la franja, la escala y el eje se quedan en los datos; el tramo o el valor, en la pista.
        rank, kind = ((1.5, "group") if g is group else (9, "confusable") if g.get("basis") in CONFUSABLE_BASES
                      else (8.6, "family"))
        add(rank, f"<h4>{esc(g.get('title'))}</h4>{px(g.get('explanation'), in_rows)}{rows}", kind,
            "answer" if g is group else "group")
        boxed |= {m["ref"] for m in members}
    nc_rows = no_confundir_rows(ex, eby, sby, loaded_exercises(eby) if exercises is None else exercises,
                                skip=boxed, card_lv=card_lv)
    if nc_rows:
        add(9, no_confundir_html(nc_rows, eby, lang, px), "confusable", "nc")
    for tid in note_targets:
        t = eby.get(tid, {})
        st = char_status(t)
        if st == "componente":
            add(8, f"<h4>Qué es</h4>{esc(status_text(t))}", tag="status")
        elif standalone(t) in ("no", "rare"):
            words = "、".join(w["hanzi"] for w in free_words_containing(t, list(eby.values())))
            label = "Casi no se usa solo" if standalone(t) == "rare" else "No se usa solo"
            add(8, f"<h4>{label}</h4>Ligada: aparece en {esc(words)}.", tag="status")
        elif st == "palabra" and t.get("kind") == "character":
            add(8, f"<h4>Qué es</h4>{STATUS_TEXT[st]}", tag="status")
        # Un componente no es una palabra: aquí, cuál es la palabra de verdad para decir eso.
        if t.get("real_word"):
            add(8, f"<h4>Para decirlo</h4>{real_word_html(t['real_word'])}", tag="status")
        # Los otros sentidos del mismo hanzi no salen: la tarjeta de un sentido enseña solo ese (`one-meaning-per-card`,
        # YAGO 2026-12-11); cada sentido tiene su entrada y sus tarjetas, y el cuaderno los junta.
    # La teoría de pronunciación (reglas de las entradas p., trampas del pinyin) no sale en las tarjetas: el que
    # aprende la estudia aparte (lote 010). Las tarjetas de pronunciación son de oído: parejas, dictados y tonos.
    # La categoría de la palabra que se responde, en pequeño bajo el significado.
    first = eby.get((ex.get("targets") or [None])[0], {})
    if not sent and ex["type"] not in ("pattern", "contrast", "comprehension") and pos_of(first) \
            and first.get("hanzi") == ans.get("hanzi"):
        back += f'<div class="legend pos">{esc(POS_LABEL[pos_of(first)])}</div>'
    if ex["type"] == "charsound":
        # Cada palabra con una frase suya (review 014: «le falta un ejemplo para ilustrar el 洗澡, o lo del baño»).
        def one_example(w):
            sid = next(iter(examples_for({"id": ex["id"] + w, "targets": [w]}, sby, eby)), None)
            return (f'<div class="vs-ex">{render_sentence(sby[sid])}{sentence_tr(sby[sid], lang)}'
                    f'{sound(sentence_text(sby[sid]), manifest, media_files)}</div>') if sid else ""
        add(1, "<h4>Dónde sale</h4>" + "".join(
            f"<div class=\"example\"><span class=\"hz\">{esc(eby[w]['hanzi'])}</span> {esc(eby[w].get('pinyin'))} · "
            f"{esc((eby[w].get('meaning') or {}).get(lang, ''))}{sound(eby[w]['hanzi'], manifest, media_files)}{one_example(w)}</div>"
            for w in ex.get("targets", []) if w in eby))
    examples = [] if ex["type"] in ("pattern", "charsound", "compose") else examples_for(ex, sby, eby)
    if examples:
        add(2, f"<h4>{'Ejemplo' if len(examples) == 1 else 'Ejemplos'}</h4>" + "".join(
            f"<div class=\"example\">{render_sentence(sby[sid])}{sentence_tr(sby[sid], lang)}"
            f"{sound(sentence_text(sby[sid]), manifest, media_files)}</div>" for sid in examples))
    # «Lección» (interruptor `lesson-panel`): la lección del libro a la que pertenece la tarjeta, una sola, con el
    # enlace a la lección entera en la web. Arriba de la ayuda: antes que «Para entender», que tiene el mismo rango y
    # se añade después.
    lesson_html = lesson_panel(ex, eby, sby, lang)
    if lesson_html:
        add(HELP_RANK, lesson_html, "lesson", "lesson")
    # Sus caracteres: de qué está hecho cada hanzi de la palabra que se responde (tipo, qué pieza da el significado y
    # cuál el sonido), de 3-data/hanzi.yaml y sources/hanzi. Solo en tarjetas de palabras, nunca en las de frases.
    shown_hz = (prompt.get("hanzi") if ex["type"] == "charsound"            # el hanzi suelto, no su primera palabra
                else "" if ex["type"] == "nuance"                            # un matiz compara: no solo la primera
                else first.get("hanzi") if not sent and first.get("kind") in ("word", "character", "expression") else "")
    # Lo que una entrada de la tarjeta ya explica de un carácter (需要 y 要 juntos: la imagen propia de 要) no se repite.
    own = lambda kind: {ch for t in note_targets for ch in memory_chars(eby.get(t, {}).get("hanzi"),
                                                                         eby.get(t, {}).get("comments", []), kind)}
    spread = spread_mnemonics(ex, eby, sby, note_targets)
    chars_html = character_lines(shown_hz, lang, list(eby.values()), card_lv,
                                 own_memory=own("mnemonic") | {hz for hz, _, _, _ in spread if len(hz) == 1},
                                 own_origin=own("character"),
                                 reading=ans.get("pinyin") if ex["type"] == "charsound" else first.get("pinyin"))
    if chars_html:
        add(6, f"<h4>{'Por qué se escribe así' if len(shown_hz or '') == 1 else 'Sus caracteres'}</h4>{chars_html}", "chars",
            "chars")
    # Conexión con otros hanzi del mazo: un recuadro como mucho, el del primer objetivo (docs/goal.md).
    con = connection_for(first, list(eby.values())) if not sent else None
    if con and con.get("text"):
        add(7, f"<h4>Conexión · {CONNECTION_KINDS.get(con.get('kind'), '')}</h4>{px(con['text'])}", tag="connection")
    # Comentarios: solo los marcados private: false (del ejercicio y de sus objetivos).
    comments = list(ex.get("comments", []))
    for tid in note_targets:
        # Un matiz ya es la comparación: de sus palabras, solo lo de clase y las imágenes para recordar, no las notas
        # de una sola de ellas, que desequilibran (早上 traía dos y 明天 ninguna).
        comments += [c for c in eby.get(tid, {}).get("comments", [])
                     if ex["type"] != "nuance" or c.get("kind") in ("teacher", "mnemonic")]
    labels = {"mnemonic": "Mnemotecnia", "teacher": "En clase", "linguistic": "Uso y significado", "note": "Apunte", "usage": "Uso real",
              "character": "El carácter", "sound": "Cómo suena", "tip": "Para entender"}
    # Cada bloque en su sitio, siempre el mismo (review 011: «los bloques se apilan sin orden ni concierto»): lo de
    # clase, luego la imagen para recordar, cómo suena y las notas; el análisis del carácter, junto a sus caracteres.
    # «Uso real» (review 012): cómo se dice de verdad en la calle (机票 más que 飞机票; 吃饭了吗 es un saludo).
    # «Para entender» (review 014: «recuadros informativos teóricos, como las mnemotecnias»): la minilección que antes
    # solo estaba en el review, la primera de la ayuda, justo debajo de la línea que la separa de la respuesta.
    rank = {"tip": HELP_RANK, "teacher": 3.0, "mnemonic": 3.1, "sound": 3.2, "usage": 3.25, "linguistic": 3.3, "note": 3.4,
            "character": 5.9}
    # La teoría de pronunciación no sale en las tarjetas (docs/goal.md): de una entrada p., solo sus pistas de sonido.
    ptheory = {id(c) for t in note_targets if t.startswith("p.") for c in eby.get(t, {}).get("comments", [])
               if c.get("kind") != "sound"}
    word_of = {id(c): eby[t].get("hanzi") for t in note_targets if t in eby for c in eby[t].get("comments", [])}
    # Las notas de una misma entrada, en un solo bloque (review 011: «no dos NOTA, debería ser una única»), con
    # «Palabra a palabra» delante: primero qué dice por dentro, luego cómo se usa.
    merged = {}
    for c in comments:
        if c.get("private", True) is False and c.get("kind") == "linguistic" and id(c) not in ptheory:
            merged.setdefault(word_of.get(id(c), ""), []).append((c.get("text", ""), c.get("by")))
    for hz, texts in merged.items():
        texts.sort(key=lambda t: not t[0].startswith("Palabra a palabra"))
        # Con aspecto de nota y un título que dice de qué va (review 013: «no pongas solo NOTA»).
        title = f"Uso y significado · {hz}" if hz else "Uso y significado"
        bys = {by for _, by in texts}
        add(rank["linguistic"], f"<h4>{esc(title)}{by_mark(bys.pop()) if len(bys) == 1 else ''}</h4>"
            + "".join(f"<p>{px(t)}</p>" for t, _ in texts), "linguistic", "word-notes" if hz else "own")
    # «Por qué se escribe así» es otra forma de recordarlo: si la entrada ya tiene su mnemotecnia, manda la
    # mnemotecnia y el análisis del carácter no sale en la tarjeta (review 013); en el cuaderno se queda.
    with_mnemonic = {word_of.get(id(c)) for c in comments if c.get("kind") == "mnemonic" and c.get("private", True) is False}
    for c in comments:
        if c.get("kind") == "linguistic":
            continue
        if c.get("kind") == "character" and word_of.get(id(c)) in with_mnemonic:
            continue
        if c.get("private", True) is False and id(c) not in ptheory:
            head = labels.get(c.get("kind"), "Comentario")
            # Lo que es de la tarjeta misma (`comments` del ejercicio) frente a lo de sus palabras: una frase lleva lo
            # suyo y no lo de sus palabras (`back-by-card-kind`).
            tag = "own" if id(c) not in word_of else c.get("kind") if c.get("kind") in ("mnemonic", "character") \
                else "word-notes"
            if c.get("kind") == "mnemonic":
                hz = word_of.get(id(c)) or ans.get("hanzi") or ""
                head = mnemonic_title(c, hz)
                if hz:   # al museo de mnemotecnias de la web (`mnemonic-museum-link`)
                    add(rank["mnemonic"], museum_note(head, px(c.get("text")), hz, c.get("by")), mnemonic_kind(c), tag)
                    continue
                add(rank["mnemonic"], f"<h4>{esc(head)}{by_mark(c.get('by'))}</h4>{px(c.get('text'))}", mnemonic_kind(c),
                    tag)
                continue
            add(rank.get(c.get("kind"), 3.5), f"<h4>{esc(head)}{by_mark(c.get('by'))}</h4>{px(c.get('text'))}", tag=tag)
    # Las mnemotecnias de las palabras que salen en la tarjeta sin ser su objetivo (review 011: «tus mnemotecnias,
    # en todas partes»): en una frase, las de sus palabras; en una palabra, las de sus caracteres.
    for hz, py, text, c in spread:
        add(3.15, museum_note(mnemonic_title(c, hz, py), px(text), hz, c.get("by")), mnemonic_kind(c), "spread")
    # El reverso según la clase de tarjeta (`back-by-card-kind`, YAGO 2026-12-11: «no custom panels»): la de una
    # palabra, su ficha resumida en lugar de sus mnemotecnias, sus caracteres y la conexión; la de una lección o una
    # frase, sin nada prestado de sus palabras. Solo cambia el contenido del reverso: mismo GUID, mismo progreso.
    kind_of_back = back_kind(ex, eby, sby) if back_by_kind() else None
    if kind_of_back == "word":
        ficha = word_ficha(first, eby, sby, card_lv, lang, px)
        if ficha:
            add(FICHA_RANK, ficha, "ficha", "ficha")
    if kind_of_back:
        keep = BACK_KEEP[kind_of_back]
        notes = [n for n in notes if tags[n[1]] in keep]

    typed = ans.get("typed", "")
    # Lo esperado para comparar lo escrito: tecleadas y frases para decir (en estas, escribir es opcional).
    if typed:
        exp_py, exp_hz = typed, ans.get("hanzi", "")
    elif ex["type"] == "produce" and sent:
        exp_py, exp_hz = sentence_pinyin(sent), sentence_text(sent)
    else:
        exp_py = exp_hz = ""
    if exp_py or exp_hz:
        # Otras respuestas igual de buenas (`answer.accept`, review 013: 忘 y 忘记 para «olvidar»): cualquiera vale.
        # Una frase con algo opcional vale también sin ello (review 014), en hanzi y en pinyin.
        core = optional_variants(sent) if sent and ex["type"] == "produce" else []
        alt = "|".join([str(a) for a in ans.get("accept") or []] + core)
        # Lo oculto que compara lo escrito, fuera del color por tono: se lee como texto, no se ve.
        hidden = (f'<span id="acs-exp-py" style="display:none">{esc(exp_py)}</span>'
                  f'<span id="acs-exp-hz" style="display:none">{esc(exp_hz)}</span>'
                  + (f'<span id="acs-exp-alt" style="display:none">{esc(alt)}</span>' if alt else ""))
    else:
        hidden = ""
    # Todo el reverso lleva al cuaderno (`card-links-notebook`): cada palabra, carácter o pieza del mazo, con el
    # sentido de esta tarjeta. El anverso no: adelantaría la respuesta.
    hints = notebook_hints(ex, eby, sby, examples + alts + list(per_member.values()) + ([partner[1]] if partner else []))
    return {"typed": typed, "task": esc(task), "front": tone_color(front), "prompt_audio": prompt_audio,
            "back": hidden + notebook_links(tone_color(back), eby, hints), "answer_audio": answer_audio,
            "notes": hz_runs(pill_row_in(notebook_links(tone_color(f'<div class="box">{notes_html(notes, ex)}</div>'), eby, hints)))
                     if notes else ""}


HELP_RANK = 2.9   # desde aquí, la ayuda (Para entender, En clase, mnemotecnias, notas…); antes, la respuesta y su contraste
FICHA_RANK = 2.95  # la ficha de una palabra: la primera de la ayuda que se ve abierta, justo bajo los ejemplos

# El reverso según la clase de tarjeta (interruptor `back-by-card-kind`, YAGO 2026-12-11: «no custom panels»). Lo que
# responde (la respuesta, su explicación, el contraste de la propia tarjeta, los ejemplos) y «Otras formas de decirlo»
# van siempre; bajo la línea, cada clase lleva lo suyo, de dónde sale cada panel (`tag` de `card_fields`):
# - una tarjeta de lección (calco, matiz, construir, comprensión): solo el enlace a su lección;
# - una de frase (también un hueco): su propia explicación (`comments` del ejercicio) y, como mucho, su lección; nada
#   de sus palabras (ni mnemotecnias, ni notas, ni caracteres, ni grupos);
# - una de palabra: su ficha (`word_ficha`) y sus propias notas (En clase, Uso real, Para entender, Uso y
#   significado, Cómo suena), su estatus y sus otros sentidos, su familia y «No confundir»; sin la lección, sin
#   mnemotecnias sueltas (la suya va en la ficha), sin las de sus caracteres, sin «Sus caracteres» ni «Conexión».
# Las demás (sonido de un hanzi suelto, pronunciación) siguen como siempre.
BACK_KEEP = {
    "lesson": {"answer", "alts", "lesson"},
    "sentence": {"answer", "alts", "own", "lesson"},
    "word": {"answer", "alts", "own", "word-notes", "status", "group", "nc", "ficha"},
}
FICHA_KINDS = ("word", "expression", "character", "component")


def back_by_kind():
    """El interruptor `back-by-card-kind`, de settings/pipeline.json."""
    return bool(setting("back-by-card-kind", True))


def back_kind(ex, eby, sby):
    """La clase de una tarjeta para su reverso: «lesson» (LESSON_CARD_TYPES), «sentence» (practica una frase: la
    suya, `sentence`, o una frase como objetivo), «word» (una palabra, expresión, carácter o componente) o None (el
    sonido de un hanzi suelto, una pareja para oír, la pronunciación)."""
    t = ex.get("type")
    if t in LESSON_CARD_TYPES:
        return "lesson"
    if t == "charsound" or ex.get("pair"):
        return None
    first = (ex.get("targets") or [None])[0]
    if ex.get("sentence") in sby or first in sby:
        return "sentence"
    return "word" if (eby.get(first) or {}).get("kind") in FICHA_KINDS else None


def ficha_partner(e, eby, sby, max_level):
    """Otra palabra corriente del mazo que comparte un carácter con `e` (视力 → 电视): de las que llevan alguno de sus
    hanzi, sin ser ella ni uno de sus caracteres sueltos, de nivel no superior al de la tarjeta, la más frecuente
    (`word_zipf`). None si no hay."""
    hz, levels = e.get("hanzi") or "", hsk_levels()
    chars = set(HAN_CHARS.findall(hz))
    best = None
    for w in eby.values():
        whz = w.get("hanzi") or ""
        if (w.get("kind") not in ("word", "expression") or w.get("use") == "drop" or whz == hz or len(whz) < 2
                or not chars & set(whz)):
            continue
        lv = level_of(w["id"], eby, sby, levels)
        if max_level and (lv or 99) > max_level:
            continue
        rank = (word_zipf(whz, lv), -(lv or 9), whz)
        if best is None or rank > best[0]:
            best = (rank, w)
    return best[1] if best else None


def char_gloss(note, reading=None, lang="es"):
    """La glosa de un carácter en la lectura con que sale: la de `readings` si esa lectura tiene la suya (便 pián
    «barato», en 便宜), si no la de `gloss`, que es la de su lectura principal. Así la tarjeta de 便宜 no enseña 便
    biàn, ni la de 方便 enseña 便 pián (`one-meaning-per-card`)."""
    note = note or {}
    other = (note.get("readings") or {}).get(reading or "") if reading else None
    return ((other or note.get("gloss") or {}).get(lang)) or ""


def merged_gloss(note):
    """Para el cuaderno web, que enseña el carácter entero: la glosa principal y, detrás, la de cada otra lectura del
    mazo («cómodo, práctico; pián: barato (en 便宜)»)."""
    gloss, readings = dict(note.get("gloss") or {}), note.get("readings") or {}
    for r, g in readings.items():
        for lang, text in (g or {}).items():
            gloss[lang] = f"{gloss.get(lang, '')}; {r}: {text}".lstrip("; ")
    return gloss or None


def word_ficha(e, eby, sby, max_level, lang="es", px=None):
    """La ficha resumida de una palabra para su tarjeta (`back-by-card-kind`): qué significa, qué significa cada uno
    de sus caracteres, su mnemotecnia (la suya, o la imagen de su único carácter) y otra palabra corriente que comparte
    un carácter, con el enlace a su ficha entera en el cuaderno web. «» si no es una palabra."""
    if not e or e.get("kind") not in FICHA_KINDS or not e.get("hanzi"):
        return ""
    px = px or esc
    hz, py = e["hanzi"], e.get("pinyin") or ""
    rows = []
    meaning = (e.get("meaning") or {}).get(lang) or (e.get("meaning") or {}).get("es") or ""
    if meaning:
        rows.append(f'<div class="fc-row"><span class="fc-k">Significa</span> {esc(meaning)}</div>')
    notes, _ = load_hanzi_notes()
    han = HAN_CHARS.findall(hz)
    syl = syllable_tones(hz, py) if py else None
    chars = []
    # Un solo hanzi: «Significa» ya dice su sentido, y la glosa del carácter traería los demás (`one-meaning-per-card`).
    for ch in (dict.fromkeys(han) if len(han) > 1 else ()):
        cpy = ""
        if syl and len(syl) == len(han):
            bare, tone = syl[han.index(ch)]
            cpy = numeric_to_marked(f"{bare}{tone}") if tone in (1, 2, 3, 4) else bare
        gloss = char_gloss(notes.get(ch), cpy, lang)
        if gloss or len(han) > 1:
            chars.append(f'<span class="fc-ch"><b>{esc(ch)}</b>' + "".join(f" {esc(x)}" for x in (cpy, gloss) if x)
                         + "</span>")
    if chars:
        rows.append('<div class="fc-row"><span class="fc-k">' + ("Su carácter" if len(han) == 1 else "Sus caracteres")
                    + "</span> " + " · ".join(chars) + "</div>")
    mine = [c for c in e.get("comments", []) if c.get("kind") == "mnemonic" and c.get("private", True) is False]
    mine.sort(key=lambda c: c.get("by") != "yago")
    url = esc(museum_link(hz))
    if mine:
        c = mine[0]
        head = MNEMONIC_AIM.get(c.get("aim"), "Para recordarlo")
        rows.append(f'<div class="fc-row fc-mnem{" fc-mnem--mine" if c.get("by") == "yago" else ""}">'
                    f'<a class="fc-k" href="{url}">{esc(head)}</a> {px(c.get("text") or "")}{by_mark(c.get("by"))}</div>')
    elif len(han) == 1 and ((notes.get(han[0]) or {}).get("memory") or {}).get(lang):
        n = notes[han[0]]
        rows.append(f'<div class="fc-row fc-mnem{" fc-mnem--mine" if n.get("memory_by") == "yago" else ""}">'
                    f'<a class="fc-k" href="{url}">Para recordarlo</a> {px(n["memory"][lang])}{by_mark(n.get("memory_by"))}</div>')
    other = ficha_partner(e, eby, sby, max_level)
    if other:
        gl = (other.get("meaning") or {}).get(lang) or ""
        rows.append(f'<div class="fc-row"><span class="fc-k">También</span> <b>{esc(other["hanzi"])}</b>'
                    + "".join(f" {esc(x)}" for x in (other.get("pinyin"), gl) if x) + "</div>")
    if not rows:
        return ""
    return (f"<h4>Ficha · {esc(hz)} {esc(py)}</h4>" + "".join(rows)
            + f'<p class="note-more"><a href="{esc(notebook_link(e["id"]))}">Ver la ficha</a></p>')


# El reverso con píldoras (`card-pills`, YAGO 2026-12-05: «panelecitos delgados, con el link»; «me gusta lo de pills…
# las pills tendrían identidad visual»; «en parte me gustaba tener todo allí... apretadito»; «uso real importantísimo»).
# A la vista, lo que responde (la respuesta, su contraste, los ejemplos), «Uso real» y «En clase»; el resto, en
# píldoras que se abren dentro de la propia tarjeta, sin script (una casilla y su etiqueta: funciona igual en Anki, en
# el móvil y en la web). Solo «Lección» sale fuera, a la web.
CARD_PILLS = True
# Cada píldora: (clave, glifo, título, color) en el orden en que salen en la tira.
PILLS = (("lesson", "课", "Lección", "#b3301d"), ("understand", "解", "Para entender", "#2f6fb3"),
         ("remember", "记", "Para recordar", "#3c8a5a"), ("chars", "字", "Caracteres", "#7a6a2f"),
         ("sound", "音", "Cómo suena", "#a0522d"), ("confuse", "别", "No confundir", "#8a4fb3"),
         ("family", "家", "Su familia", "#c2551f"))
PILL_OF = {"lesson": "lesson", "tip": "understand", "linguistic": "understand", "note": "understand",
           "text": "understand", "connection": "understand", "mnemonic": "remember", "mnemonic mine": "remember",
           "chars": "chars", "character": "chars", "status": "chars", "sound": "sound", "confusable": "confuse",
           "family": "family"}
OPEN_TITLES = ("para decirlo",)      # de «status», lo que corrige: un componente no se dice así


def pill_kind(rank, html_note, kind):
    """La píldora de una nota del reverso, o None si va a la vista: lo que responde (antes de `HELP_RANK`), «Uso
    real», «En clase», «Otras formas de decirlo» y «Para decirlo»."""
    if rank < HELP_RANK:
        return None
    m = re.match(r"<h4>(.*?)</h4>", html_note, re.S)
    title = re.sub(r"<[^>]+>", "", m.group(1)).strip().lower() if m else ""
    if not kind:
        kind = next((k for prefix, k in NOTE_KIND if title.startswith(prefix)), None) or "text"
    if title.startswith(OPEN_TITLES):
        return None
    if title.startswith("otros sentidos"):
        return "understand"
    return PILL_OF.get(kind)


def pill_hint(key, items):
    """Lo que dice la píldora junto a su título: la lección, los hanzi que no hay que confundir, la familia."""
    plain = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip()
    if key == "lesson":
        m = re.search(r"<h4>(.*?)</h4>", items[0][0], re.S)
        return plain(m.group(1)).split("·", 1)[-1].strip() if m else ""
    if key == "confuse":
        hz = [plain(h) for html_note, _ in items for h in re.findall(r'class="vs-hz">(.*?)</', html_note, re.S)]
        return " · ".join(dict.fromkeys(h.replace(" ", "") for h in hz if h))
    if key == "family":
        return " · ".join(plain(re.search(r"<h4>(.*?)</h4>", n, re.S).group(1)).split(":")[0] for n, _ in items
                          if re.search(r"<h4>", n))
    return ""


def pills_html(pilled, uid):
    """La tira: una casilla, una etiqueta y un panel por píldora. «Lección» es un enlace a la web, sin panel."""
    boxes, labels, panels = [], [], []
    for key, glyph, title, color in PILLS:
        items = pilled.get(key)
        if not items:
            continue
        hint = pill_hint(key, items)
        hint_html = f' <span class="pill-hint">{esc(hint)}</span>' if hint else ""
        if key == "lesson":
            m = re.search(r'href="([^"]+)"', items[0][0])
            if m:
                labels.append(f'<a class="pill pill--lesson" style="--pc:{color}" href="{m.group(1)}"><i>{glyph}</i>'
                              f'<b>{title}</b>{hint_html}</a>')
            continue
        pid = f"pill-{uid}-{key}"
        boxes.append(f'<input type="checkbox" class="pill-box" id="{pid}" data-pill="{key}">')
        labels.append(f'<label class="pill" for="{pid}" data-pill="{key}" style="--pc:{color}"{TAP_TOGGLE}><i>{glyph}</i>'
                      f'<b>{title}</b>{hint_html}</label>')
        panels.append(f'<div class="pill-panel" data-pill="{key}" style="--pc:{color}">'
                      + "".join(note_section(n, k) for n, k in items) + "</div>")
    if not labels:
        return ""
    # La fila de etiquetas va aparte y se pone después de colorear y enlazar el reverso (`pill_row_in`): un enlace al
    # cuaderno dentro de una etiqueta se llevaría el toque que la abre.
    row = f'<div class="pill-row">{"".join(labels)}</div>'
    slot = f'<span class="pill-slot" data-row="{len(_PILL_ROWS)}"></span>'
    _PILL_ROWS.append(row)
    return f'<div class="pills">{"".join(boxes)}{slot}{"".join(panels)}</div>'


_PILL_ROWS = []

# AnkiMobile se queda los toques sobre lo que no es enlace, botón ni tiene manejador propio (los toma por sus gestos),
# así que una etiqueta `for=` no llegaba a marcar su casilla en el móvil (YAGO, 2026-12-05: «las pills no son
# clicables»). Cada etiqueta lleva su `onclick`, que marca la casilla y anula el toque por defecto (en el ordenador,
# sin él, la casilla cambiaría dos veces).
TAP_TOGGLE = ' onclick="var b=document.getElementById(this.htmlFor);if(b){b.checked=!b.checked}return false"'


def pill_row_in(html_notes):
    """Pone en su sitio las filas de píldoras que `pills_html` dejó aparte, sin colorear ni enlazar."""
    return re.sub(r'<span class="pill-slot" data-row="(\d+)"></span>', lambda m: _PILL_ROWS[int(m.group(1))], html_notes)


# Traducir con huecos (`translate-slots`, YAGO 2026-12-05: «las de traducción las veo más necesarias, con los gaps y
# todo, un poco como los tests de la web»): en una frase para decir, debajo de la consigna, una casilla por palabra
# en su orden, como «Traducir» del cuaderno. Cada una se toca para ver esa palabra (pinyin y hanzi): una pista, no la
# respuesta entera. Sin script, como las píldoras.
TRANSLATE_SLOTS = True


def slots_html(sent, ex_id):
    """Los huecos de una frase para traducir: uno por palabra (los signos, tal cual, sin hueco)."""
    uid = hashlib.sha1(ex_id.encode()).hexdigest()[:8]
    out = []
    for i, seg in enumerate(sent.get("segments") or []):
        text = seg.get("text") or ""
        if not seg.get("pinyin") and not re.search(r"[㐀-鿿]", text):
            out.append(f'<span class="slot-punct">{esc(text)}</span>')
            continue
        sid = f"slot-{uid}-{i}"
        width = max(1, len(text))
        out.append(f'<input type="checkbox" class="slot-box" id="{sid}"><label class="slot" for="{sid}"{TAP_TOGGLE} '
                   f'style="--w:{width}"><span class="slot-py">{esc(seg.get("pinyin", ""))}</span>'
                   f'<span class="slot-hz">{esc(text)}</span></label>')
    return f'<div class="slots" aria-label="Pistas: una por palabra">{"".join(out)}</div>' if out else ""


def notes_html(notes, ex=None):
    """Las notas del reverso en su orden; entre lo que responde (el contraste de la propia tarjeta, los ejemplos) y lo
    que ayuda a entender y recordar, una línea (review 014: «una línea que separe el contraste de arriba del resto»).
    Con `CARD_PILLS` y una tarjeta (`ex`), la ayuda va en píldoras (`pills_html`) y a la vista solo lo que responde,
    «Uso real» y «En clase»."""
    if CARD_PILLS and ex is not None:
        shown, pilled = [], {}
        for rank, seq, html_note, kind in sorted(notes, key=lambda x: x[:2]):
            key = pill_kind(rank, html_note, kind)
            if key:
                pilled.setdefault(key, []).append((html_note, kind))
            else:
                shown.append(note_section(html_note, kind))
        uid = hashlib.sha1(ex["id"].encode()).hexdigest()[:8]
        return "".join(shown) + pills_html(pilled, uid)
    out, split = [], False
    ordered = sorted(notes, key=lambda x: x[:2])
    for rank, _, html_note, kind in ordered:
        if rank >= HELP_RANK and not split:
            split = True
            if out:
                out.append('<hr class="split">')
        out.append(note_section(html_note, kind))
    return "".join(out)


SPREAD_MAX = 3   # mnemotecnias de otras palabras en una tarjeta, como mucho


def spread_mnemonics(ex, eby, sby, shown):
    """[(hanzi, pinyin, texto, comentario)]: las mnemotecnias (comentarios `mnemonic` públicos) de lo que aparece
    en la tarjeta sin ser su objetivo: en una frase, sus palabras; en una palabra de varios hanzi, sus caracteres
    (como palabra suelta o como carácter). Sin las de los objetivos (`shown`, ya salen) y sin repetir hanzi."""
    if ex.get("type") in ("charsound", "nuance", "contrast", "pattern"):
        return []
    sids = [ex["sentence"]] if ex.get("sentence") in sby else []
    sids += [t for t in ex.get("targets", []) if t in sby and t not in sids]
    refs = [seg["ref"] for sid in sids for seg in sby[sid].get("segments", []) if seg.get("ref")]
    by_hz = {}
    for e in eby.values():
        if len(e.get("hanzi") or "") == 1 and e.get("kind") in ("word", "character"):
            by_hz.setdefault(e["hanzi"], []).append(e)
    for t in ex.get("targets", []):
        hz = (eby.get(t) or {}).get("hanzi") or ""
        if len(hz) > 1:
            refs += [e["id"] for ch in hz for e in by_hz.get(ch, [])]
    shown_hz = {(eby.get(t) or {}).get("hanzi") for t in shown}
    out, seen = [], set()
    for r in refs:
        e = eby.get(r) or {}
        if r in shown or e.get("hanzi") in seen or e.get("hanzi") in shown_hz:
            continue
        for c in e.get("comments", []):
            if c.get("kind") == "mnemonic" and c.get("private", True) is False:
                out.append((e["hanzi"], e.get("pinyin", ""), c.get("text", ""), c))
                seen.add(e["hanzi"])
                break
    return out[:SPREAD_MAX]


NOTE_KIND = (("ejemplo", "example"), ("mnemotecnia", "mnemonic"), ("en clase", "teacher"), ("cómo suena", "sound"),
             ("conexión", "connection"), ("sus caracteres", "chars"), ("por qué se escribe así", "chars"),
             ("pronunciación", "sound"), ("qué es", "status"), ("no se usa solo", "status"),
             ("para no confundirlo", "confusable"), ("el carácter", "character"),
             ("casi no se usa solo", "status"), ("uso real", "usage"), ("uso y significado", "linguistic"),
             ("apunte", "note"), ("otros sentidos", "status"), ("para decirlo", "status"),
             ("otras formas de decirlo", "alts"), ("para entender", "tip"), ("ficha", "ficha"))


CHAR_TYPE_ES = {"pictographic": "pictograma", "ideographic": "ideograma", "pictophonetic": "fonético-semántico"}


def real_word_html(rw):
    """La palabra de verdad de un componente o de un sentido que no se dice con ese hanzi: «目 no es "ojo" al hablar:
    se dice 眼睛». Con su nivel del HSK si está en la lista."""
    lv = hsk_levels().get(rw.get("hanzi")) if rw.get("hanzi") else None
    head = (f'<div class="rw"><b>{esc(rw["hanzi"])}</b> {esc(rw.get("pinyin", ""))}'
            + (f" [HSK {lv}]" if lv else "") + "</div>") if rw.get("hanzi") else ""
    return head + f"<div>{esc((rw.get('es') or ''))}</div>"


HARD_ORIGIN = re.compile(r"prestad|préstamo|por (?:el|su) sonido|solo sustituye|no hay historia|Sin historia")


def needs_memory(note):
    """Un hanzi cuyo porqué no ayuda a recordarlo (YAGO, 2026-10-05: «importantísimo») lleva su imagen para recordarlo:
    si el origen es discutido (no se cuenta) o si se usa solo por su sonido (el dibujo no dice lo que significa)."""
    return origin_disputed(note) or bool(HARD_ORIGIN.search((note.get("origin") or {}).get("es", "")))


def origin_disputed(note):
    """Un origen discutido (confidence: medium, sin corrección comprobada) no se cuenta: ni su historia ni su tipo.
    Queda la glosa y, si la hay, la imagen para recordarlo, rotulada como tal (YAGO: «si es discutido, no lo digas»)."""
    return note.get("confidence") == "medium" and not note.get("override")


def also_in(ch, own, entries, max_level=None):
    """Otras palabras del mazo que llevan el carácter, para ver dónde más sale (como mucho 3, nunca de un nivel
    superior al de la tarjeta)."""
    if not entries or not max_level:          # sin nivel de la tarjeta no hay filtro seguro: mejor nada
        return []
    eby, levels = {e["id"]: e for e in entries}, hsk_levels()
    out = []
    for e in entries:
        hz = e.get("hanzi") or ""
        if (e.get("kind") in ("word", "expression") and ch in hz and hz != own and len(hz) > 1
                and e.get("use") != "drop" and hz not in out
                and (level_of(e["id"], eby, {}, levels) or 99) <= max_level):
            out.append(hz)
    return out[:3]


def memory_chars(hanzi, comments, kind="mnemonic"):
    """Los caracteres de `hanzi` que un comentario público de la entrada ya explica (`kind`: `mnemonic`, su imagen;
    `character`, su origen): todos, si la palabra es un solo hanzi (八 «la entrada de una cueva»); si son varios, los
    que el comentario rotula («美: …»). Una imagen del sonido de la palabra entera (可爱 «kawaii») no ocupa el sitio
    de la de ningún carácter."""
    out = set()
    for c in comments:
        if c.get("kind") != kind or c.get("private", True) is not False:
            continue
        text = c.get("text") or ""
        if len(hanzi or "") == 1:
            out.add(hanzi)
        else:
            out |= {ch for ch in hanzi if f"{ch}:" in text or f"{ch}：" in text}
    return out


def character_lines(hanzi, lang="es", entries=None, max_level=None, own_memory=(), own_origin=(), reading=None):
    """El reverso de una palabra explica sus caracteres, uno por línea: el hanzi, su glosa, su tipo y su fórmula
    (王 significado + 求 qiú sonido), y debajo una frase: su imagen para recordarlo o, si no la tiene, su porqué. Con
    `entries`, también dónde más sale en el mazo. Si el origen es discutido, no se cuenta. Vacío si no hay datos.
    `own_memory`: caracteres para los que la entrada ya trae su propia imagen (un comentario `mnemonic`); de esos no
    se muestra la de hanzi.yaml, para que cada hanzi tenga una sola imagen en la tarjeta. `own_origin`: los que la
    entrada ya explica en un comentario `character`; de esos no se repite el porqué."""
    if not hanzi:
        return ""
    notes, parts = load_hanzi_notes()
    db = hanzi_db()
    seen, lines = set(), []
    han = [c for c in hanzi if "一" <= c <= "鿿"]
    # Cada carácter con su sílaba (review 008: «los pinyin de sílabas no aparecen»): la de la palabra, con su tono
    # en ella; si no alinea, la primera lectura del diccionario de caracteres.
    syl = syllable_tones(hanzi, reading) if reading else None
    py_of = {}
    if syl and len(syl) == len(han):
        for ch, (bare, tone) in zip(han, syl):
            py_of.setdefault(ch, numeric_to_marked(f"{bare}{tone}") if tone in (1, 2, 3, 4) else bare)
    for ch in han:
        if ch in seen or ch not in notes:
            continue
        seen.add(ch)
        n = notes[ch]
        disputed = origin_disputed(n)
        et = dict((db.get(ch) or {}).get("etymology") or {})
        if n.get("override"):
            for k in ("type", "semantic"):
                if k in n:
                    et[k] = n[k]
            if "phonetic" in n:
                et["phonetic"], et["phonetic_pinyin"] = (n["phonetic"] or {}).get("char"), (n["phonetic"] or {}).get("pinyin")
        # Con mnemotecnia propia del carácter, manda ella: no se cuenta por qué se escribe así (review 013).
        mine = ch in own_memory
        kind = "" if disputed or mine else CHAR_TYPE_ES.get(et.get("type"), "")
        formula = []
        if et.get("semantic") and not disputed and not mine:
            gl = (parts.get(et["semantic"]) or {}).get("es", "")
            formula.append(f"significado: {esc(et['semantic'])} {esc(gl.split(';')[-1].split('(')[0].strip())}".strip())
        if et.get("phonetic") and not disputed and not mine:
            py = et.get("phonetic_pinyin") or ((db.get(et["phonetic"]) or {}).get("pinyin") or [""])[0]
            formula.append(f"sonido: {esc(et['phonetic'])} {esc(py)}".strip())
        # Una frase por carácter: la imagen para recordarlo si la hay; si no, su porqué (solo si no es discutido).
        memory = "" if ch in own_memory else (n.get("memory") or {}).get(lang) or ""
        why = ""
        if not memory and not disputed and not mine and ch not in own_origin:
            why = re.sub(r"^[^:]{3,40}:\s*", "", (n.get("origin") or {}).get(lang) or "")
            why = why[:1].upper() + why[1:]
        more = also_in(ch, hanzi, entries, max_level)
        chpy = py_of.get(ch) or ((db.get(ch) or {}).get("pinyin") or [""])[0]
        lines.append(f'<div class="ch-row"><b class="ch-hz">{esc(ch)}</b><span class="ch-py">{esc(chpy)}</span><span class="ch-gl">{esc(char_gloss(n, py_of.get(ch), lang))}</span>'
                     + (f'<span class="ch-kind">{kind}</span>' if kind else "")
                     + (f'<span class="ch-formula">{" · ".join(formula)}</span>' if formula else "")
                     + (f'<span class="ch-why">{esc(why)}</span>' if why else "")
                     + (f'<span class="ch-memory{" ch-memory--mine" if n.get("memory_by") == "yago" else ""}">'
                        f'Para recordarlo (no es su origen): {esc(memory)} '
                        f'<a class="note-more" href="{esc(museum_link(ch))}">Ver en el museo</a>'
                        f'{by_mark(n.get("memory_by"))}</span>' if memory else "")
                     + (f'<span class="ch-also">También en {"、".join(esc(w) for w in more)}</span>' if more else "")
                     + "</div>")
    return "".join(lines)


# Lo que se cita, hundido en la página (YAGO, 2026-12-05: «las traducciones, en vez de comillas, en un cuadradito
# como si se hundiera un poco en la página»; «si algo es "…: […]", quitaría los dos puntos y pondría ([…])»).
# Los hanzi enlazados del cuerpo de un panel van en una ficha de madera (CSS, `.note-body a.nb`).
GLOSS_MARKS = True
GLOSS_RE = re.compile(r"«([^«»<>]{1,160})»")
GLOSS_AFTER_COLON_RE = re.compile(r":\s*«([^«»<>]{1,160})»")


def gloss_marks(html_body):
    """Cambia «…» por un recuadro hundido (`span.gloss`); «X: «…»» queda «X («…»)», sin los dos puntos."""
    if not GLOSS_MARKS:
        return html_body
    html_body = GLOSS_AFTER_COLON_RE.sub(lambda m: f' (<span class="gloss">{m.group(1)}</span>)', html_body)
    return GLOSS_RE.sub(lambda m: f'<span class="gloss">{m.group(1)}</span>', html_body)


# Los paneles que explican (no los ejemplos, ni los caracteres, ni «No confundir», que ya tienen su aspecto).
HZ_RUN_KINDS = {"tip", "linguistic", "usage", "teacher", "mnemonic", "connection", "note", "text", "status", "alts"}
HZ_RUN_RE = re.compile(r'(?:<a class="nb" href="[^"]*">(?:(?!</a>).)*?</a>[，。！？、；：]?)+', re.S)
SECTION_RE = re.compile(r'(<section class="note ([^"]*)">)(.*?)(</section>)', re.S)


def hz_runs(html_notes):
    """Cada tramo seguido de hanzi enlazados de un panel que explica, en una ficha de madera (`span.hz-run`)."""
    if not GLOSS_MARKS:
        return html_notes
    def section(m):
        kinds = {c.removeprefix("note--") for c in m.group(2).split()}
        if not kinds & HZ_RUN_KINDS:
            return m.group(0)
        head, sep, body = m.group(3).partition('<div class="note-body">')
        if not sep:
            return m.group(0)
        return m.group(1) + head + sep + HZ_RUN_RE.sub(lambda r: f'<span class="hz-run">{r.group(0)}</span>', body) + m.group(4)
    return SECTION_RE.sub(section, html_notes)


def note_section(html_note, kind=None):
    """Una nota del reverso («<h4>título</h4>cuerpo») como sección con su clase: grupo de palabras, ejemplo,
    mnemotecnia, profesora, sonido, estatus o texto; `kind` la fija cuando el título no basta (familia, parecidos,
    otras formas de decirlo). La misma estructura sirve a Anki y a la web."""
    m = re.match(r"<h4>(.*?)</h4>(.*)", html_note, re.S)
    if not m:
        return f'<section class="note note--text"><div class="note-body">{html_note}</div></section>'
    title, body = m.groups()
    body = gloss_marks(body)
    t = title.lower()
    kind = kind or next((k for prefix, k in NOTE_KIND if t.startswith(prefix)), None)
    if not kind:
        kind = "group" if "<div" in body else "text"
    classes = " ".join(f"note--{k}" for k in kind.split())
    return f'<section class="note {classes}"><h4>{title}</h4><div class="note-body">{body}</div></section>'


TYPE_ES = {"read": "Leer", "listen": "Escuchar", "produce": "Decir", "speak": "En voz alta", "tones": "Tonos",
           "cloze": "Hueco", "contrast": "Contraste", "components": "Componentes", "derive": "Deducir",
           "nuance": "Matiz", "pattern": "Estructura", "comprehension": "Comprensión",
           "charsound": "Sonido del hanzi", "compose": "Construir"}


CODE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"   # base 32 de Crockford: sin I, L, O ni U, que se confunden
CODE_LEN = 5


def card_code(ex_id):
    """Código corto y estable de una tarjeta (review 013: «un número identificativo para poder referenciarlas»): sale
    del ID del ejercicio, así que no cambia nunca. `lookup` lo encuentra; `check` da error si dos coinciden."""
    n = int(hashlib.sha1(ex_id.encode("utf-8")).hexdigest(), 16)
    out = ""
    for _ in range(CODE_LEN):
        n, r = divmod(n, 32)
        out += CODE_ALPHABET[r]
    return out


def card_level_estimated(ex, eby):
    """La tarjeta muestra un nivel estimado, no oficial: alguno de sus objetivos es una entrada que no está en la
    lista del HSK y lleva su `level` propio (una palabra fuera de la lista). Es la misma señal que la etiqueta
    `nivel::estimado`; en la cabecera, «HSK n» dentro de la lista y «Nivel n» fuera, para no dar por oficial lo
    que no lo es."""
    levels = hsk_levels()
    return bool(any(not levels.get((eby.get(t) or {}).get("hanzi")) and (eby.get(t) or {}).get("level")
                    for t in ex.get("targets", [])))


def card_meta(ex, eby, sby):
    """Cabecera de la tarjeta en Anki: el tipo, su código (en medio) y el nivel, con el color del nivel. El nivel va
    como «HSK n» si la palabra está en la lista oficial y «Nivel n» (sin «HSK») si es estimado. La web pinta la suya."""
    lv = exercise_level(ex, eby, sby)
    est = card_level_estimated(ex, eby)
    kind = "Dictado" if ex["type"] == "listen" and (ex.get("answer") or {}).get("typed") else TYPE_ES.get(ex["type"], ex["type"])
    band = "7-9" if lv == 7 else str(lv)
    label = f"Nivel {band}" if est else f"HSK {band}"
    return (f'<div class="meta lv-{lv}"><span class="kind">{esc(kind)}</span>'
            f'<span class="code">#{card_code(ex["id"])}</span>'
            f'<span class="lv-badge{" est" if est else ""}">{esc(label)}</span></div>')


def build_note(ex, eby, sby, manifest, media_files, models):
    import genanki
    f = card_fields(ex, eby, sby, manifest, media_files)
    model = models["typed"] if f["typed"] else models["self"]
    fields = [ex["id"], card_meta(ex, eby, sby) + f["task"], f["front"], f["prompt_audio"], esc(f["typed"]), f["back"], f["answer_audio"],
              f["notes"]]
    return genanki.Note(model=model, fields=fields,
                        guid=genanki.guid_for(GUID_NAMESPACE, ex["id"]),
                        tags=[f"tema::{ex.get('theme')}", f"mes::{str(ex.get('added'))[:7]}",
                              f"nivel::{exercise_level(ex, eby, sby)}"]
                        + (["nivel::estimado"] if card_level_estimated(ex, eby) else [])
                        + [f"use::{use_label(eby[t]) if t in eby else use_label(sby[t])}".replace("/", "+")
                           for t in ex.get("targets", [])[:1] if t in eby or t in sby]
                        + [f"type::{ex['type']}"] + [f"skill::{s}" for s in ex.get("skills", [])]
                        + [f"pos::{pos_of(eby[t])}" for t in ex.get("targets", [])[:1] if t in eby and pos_of(eby[t])])


LEVELS = range(1, 8)


def level_label(level):
    return "HSK 7-9" if level == 7 else f"HSK {level}"


def deck_name(level, theme_id, themes=None):
    """Subdeck de una tarjeta: el nivel primero y el tema dentro (🐉 Chino práctico::HSK 1::02 Saludos y despedidas)."""
    themes = themes or load_themes()
    n, t = next((n, t) for n, t in enumerate(themes, 1) if t["id"] == theme_id)
    return f"{DECK_NAME}::{level_label(level)}::{n:02d} {t['title']}"


def deck_id(level, theme_id):
    return DECK_ID_BASE + int(hashlib.sha1(f"{level}:{theme_id}".encode("utf-8")).hexdigest()[:8], 16) % 1_000_000_000


def exercise_level(ex, eby, sby, levels=None):
    """Nivel de una tarjeta: el de su objetivo más difícil (1 si ninguno lo tiene)."""
    levels = levels or hsk_levels()
    found = [lv for lv in (level_of(t, eby, sby, levels) for t in ex.get("targets", [])) if lv]
    return max(found) if found else 1


def cmd_build(allow_missing_audio):
    import genanki
    entries, sentences, exercises = load()
    errors, warnings = validate(entries, sentences, exercises, require_audio=not allow_missing_audio)
    report(errors, warnings)
    if errors:
        print("Compilación detenida por errores.")
        return 1
    fields = [{"name": f} for f in FIELDS]
    models = {
        "typed": genanki.Model(MODEL_TYPED_ID, MODEL_TYPED_NAME, fields=fields, css=CSS,
                               templates=[{"name": "Tarjeta", "qfmt": FRONT_TYPED, "afmt": BACK}]),
        "self": genanki.Model(MODEL_SELF_ID, MODEL_SELF_NAME, fields=fields, css=CSS,
                              templates=[{"name": "Tarjeta", "qfmt": FRONT_SELF, "afmt": BACK_SELF}]),
    }
    # Un subdeck por tema. Anki no mueve al reimportar: `push` recoloca las tarjetas que ya existían.
    decks = {}
    manifest, media_files = load_manifest(), set()
    eby = {e["id"]: e for e in entries}
    sby = {s["id"]: s for s in sentences}
    themes, levels = load_themes(), hsk_levels()
    for ex in exercises:
        key = (exercise_level(ex, eby, sby, levels), ex["theme"])
        if key not in decks:
            decks[key] = genanki.Deck(deck_id(*key), deck_name(*key, themes))
        decks[key].add_note(build_note(ex, eby, sby, manifest, media_files, models))
    OUTPUT.mkdir(exist_ok=True)
    pkg = genanki.Package(list(decks.values()))
    pkg.media_files = sorted(media_files)
    pkg.write_to_file(APKG)
    print(f"\n{len(exercises)} tarjetas, {len(media_files)} audios → {APKG}")
    if allow_missing_audio:
        print("Compilado sin exigir audio: solo para probar importación y visualización.")
    return 0


# ---------------------------------------------------------------- exportación pública
#
# Contrato con quien publique el diccionario (InfraPhysics): un JSON versionado con una lista explícita de
# campos publicables. Nunca comentarios privados, IDs de ejercicio ni detalles internos. El audio se
# referencia por ruta dentro del repositorio: con el repositorio fijado a una versión (etiqueta o commit),
# jsDelivr lo sirve en https://cdn.jsdelivr.net/gh/yago-mendoza/apkg-chinese-structs@<versión>/<ruta>.

EXPORT_PATH = OUTPUT / "dictionary.json"
EXPORT_SCHEMA = 2
HSK_LIST = ROOT / "sources" / "hsk" / "hsk3.tsv"


_HSK_CACHE = {}
_HSK_POS = {}


HANZI_DATA = ROOT / "sources" / "hanzi" / "dictionary.txt"   # piezas de cada carácter (Make Me a Hanzi, LGPL)
BOOK_INDEX = ROOT / "private" / "book-index.json"             # solo local: carácter → páginas de un libro de consulta
CONNECTION_KINDS = {"sound": "🔊 da el sonido", "meaning": "🧩 da el significado", "looks": "👀 se parece, pero no tiene que ver"}
_HANZI_CACHE = {}


def hanzi_db():
    """carácter → {decomposition, radical, etymology}, desde sources/hanzi/. Se lee una vez; vacío si no está."""
    if not _HANZI_CACHE and HANZI_DATA.exists():
        for line in HANZI_DATA.read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                _HANZI_CACHE[d["character"]] = d
    return _HANZI_CACHE


def phonetic_of(ch):
    """La pieza que da el sonido a un carácter fonético-semántico, o None."""
    return ((hanzi_db().get(ch) or {}).get("etymology") or {}).get("phonetic")


def deck_chars(entries):
    """carácter → [(entrada, pinyin de ese carácter)] para todo lo que no está descartado."""
    from pypinyin import Style, lazy_pinyin
    out = {}
    for e in entries:
        hz = e.get("hanzi") or ""
        if e.get("kind") in ("group", "structure", "pronunciation") or e.get("use") == "drop" or not hz:
            continue
        han = [c for c in hz if "\u4e00" <= c <= "\u9fff"]
        sy = lazy_pinyin("".join(han), style=Style.NORMAL, v_to_u=True)
        for c, py in zip(han, sy):
            if not any(x is e for x, _ in out.get(c, [])):
                out.setdefault(c, []).append((e, py))
    return out


def sound_family(ch, py, chars):
    """Caracteres del mazo de la misma serie fonética que `ch` (comparten la pieza que da el sonido, o uno es la
    pieza del otro) y que suenan parecido (misma sílaba sin tono, o misma final)."""
    final = lambda x: re.sub(r"^(zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])", "", x)
    p = phonetic_of(ch)
    out = []
    for d, uses in chars.items():
        if d == ch:
            continue
        pd = phonetic_of(d)
        related = (p and (pd == p or d == p)) or pd == ch
        if not related:
            continue
        dpy = uses[0][1]
        if dpy == py or final(dpy) == final(py):
            out.append(d)
    return out


def char_home(ch, entries):
    """La entrada propia de un carácter (palabra, ligada o componente de un solo hanzi), si la hay: ahí vive su
    conexión, y la heredan las tarjetas de las palabras que lo llevan."""
    return next((e for e in entries if e.get("hanzi") == ch and e.get("use") != "drop"
                 and e.get("kind") in ("word", "character", "component")), None)


def connection_for(entry, entries):
    """La conexión que muestra la tarjeta de una entrada: la suya o, si no tiene, la del primero de sus caracteres
    que la tenga. Una como mucho."""
    if entry.get("connection"):
        return entry["connection"]
    for ch in entry.get("hanzi") or "":
        home = char_home(ch, entries)
        if home is not None and home is not entry and home.get("connection"):
            return home["connection"]
    return None


def book_pages(ch):
    if not BOOK_INDEX.exists():
        return []
    return json.loads(BOOK_INDEX.read_text(encoding="utf-8")).get(ch, [])


def cmd_hanzi(text):
    """Herramienta del agente: qué es cada carácter, de qué piezas se forma y con qué se conecta en el mazo."""
    entries, sentences, _ = load()
    eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
    levels, chars = hsk_levels(), deck_chars(entries)
    for ch in [c for c in text if "\u4e00" <= c <= "\u9fff" or c in "亻讠扌氵忄纟钅饣犭礻衤艹宀疒辶"]:
        d = hanzi_db().get(ch, {})
        et = d.get("etymology") or {}
        print(f"\n{ch}  piezas {d.get('decomposition', '?')} · radical {d.get('radical', '?')} · {et.get('type', '?')}")
        if et.get("type") == "pictophonetic":
            print(f"   sonido: {et.get('phonetic')} · significado: {et.get('semantic')} ({et.get('hint', '')})")
        elif et.get("hint"):
            print(f"   pista: {et['hint']}")
        if ch in levels:
            print(f"   suelto, en la lista: HSK {levels[ch]}")
        for e, py in chars.get(ch, []):
            print(f"   en el mazo: {e['id']} {e['hanzi']} {e.get('pinyin', '')} · {char_status(e) or e.get('kind')} · "
                  f"HSK {level_of(e['id'], eby, sby, levels) or '?'}")
        py = (chars.get(ch) or [(None, None)])[0][1]
        if py:
            fam = sound_family(ch, py, chars)
            if fam:
                print("   misma serie fonética en el mazo: " + ", ".join(f"{c} ({chars[c][0][1]})" for c in fam))
        sem = et.get("semantic") or d.get("radical")
        if sem:
            same = [c for c in chars if c != ch and ((hanzi_db().get(c) or {}).get("etymology") or {}).get("semantic") == sem]
            if same:
                print(f"   también llevan {sem} como significado: " + " ".join(same[:12]))
        pages = book_pages(ch)
        if pages:
            print(f"   libro local: págs. {', '.join(map(str, pages))}")
    return 0


_HANZI_NOTES_CACHE = {}


def load_hanzi_notes():
    """3-data/hanzi.yaml: `characters` (glosa, origen redactado, forma tradicional y confianza de cada carácter del mazo)
    y `parts` (qué significa cada pieza). Lo que se calcula (tipo, piezas, cuál da el sonido) sale de sources/hanzi."""
    if not HANZI_NOTES.exists():
        return {}, {}
    # Se lee una vez por versión del archivo: el reverso de cada tarjeta lo consulta, y releerlo era lo más lento.
    stamp = (HANZI_NOTES, HANZI_NOTES.stat().st_mtime_ns)
    if _HANZI_NOTES_CACHE.get("stamp") != stamp:
        d = load_yaml(HANZI_NOTES) or {}
        _HANZI_NOTES_CACHE.update(stamp=stamp, data=(d.get("characters") or {}, d.get("parts") or {}))
    return _HANZI_NOTES_CACHE["data"]


IDS_OPERATORS = set(chr(c) for c in range(0x2FF0, 0x3000))


def pieces_of(decomposition):
    """Las piezas de una descripción ⿰亻门, en orden, sin operadores ni huecos desconocidos."""
    return [c for c in (decomposition or "") if c not in IDS_OPERATORS and c != "？"]


def sound_match(reading, phonetic_reading):
    """Cómo suena la pieza fonética frente al carácter, con tono: same (igual), tone (cambia el tono), initial (cambia
    la consonante del principio), final (cambia la terminación) o far (ya no se parece)."""
    if not reading or not phonetic_reading:
        return None
    a, b = reading, phonetic_reading
    plain = lambda x: strip_tones(x).lower()
    if a == b:
        return "same"
    if plain(a) == plain(b):
        return "tone"
    initial = lambda x: (re.match(r"^(zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])", plain(x)) or [""])[0]
    if plain(a)[len(initial(a)):] == plain(b)[len(initial(b)):]:
        return "initial"
    if initial(a) and initial(a) == initial(b):
        return "final"
    return "far"


def export_characters(entries, levels):
    """Cada carácter que aparece en el mazo, para el cuaderno web: qué es, de qué piezas se forma, cuál da el sonido y
    cuál el significado (calculado de sources/hanzi), su porqué redactado (3-data/hanzi.yaml), su entrada propia si la
    tiene y las entradas donde aparece. No genera tarjetas."""
    from pypinyin import Style, lazy_pinyin
    notes, parts = load_hanzi_notes()
    db, out = hanzi_db(), {}
    for ch, uses in deck_chars(entries).items():
        d = db.get(ch) or {}
        et = dict(d.get("etymology") or {})
        note = notes.get(ch) or {}
        # hanzi.yaml puede corregir la fuente (tipo, pieza del sonido o del significado) cuando choca con lo comprobado;
        # lo hace con `override` (el porqué), y la ficha muestra lo corregido.
        if note.get("override"):
            for k in ("type", "semantic"):
                if k in note:
                    et[k] = note[k]
            if "phonetic" in note:
                et["phonetic"] = (note["phonetic"] or {}).get("char")
                et["phonetic_pinyin"] = (note["phonetic"] or {}).get("pinyin")
        home = char_home(ch, entries)
        first = uses[0][0]
        han = [c for c in first.get("hanzi") or "" if "一" <= c <= "鿿"]
        reading = (lazy_pinyin("".join(han), style=Style.TONE) or [None])[han.index(ch)] if ch in han else None
        if home and len(home.get("hanzi") or "") == 1 and home.get("pinyin"):
            reading = home["pinyin"]
        phon = et.get("phonetic")
        phon_reading = et.get("phonetic_pinyin") or (((db.get(phon) or {}).get("pinyin") or [None])[0] if phon else None)
        out[ch] = {
            "pinyin": reading,
            "gloss": merged_gloss(note) or (home or {}).get("meaning"),
            "type": et.get("type"),
            "decomposition": d.get("decomposition"),
            # Las piezas de la forma de hoy; la del sonido o la del significado que no se ven tal cual en ella (el 門 de 关,
            # el 丂 de 可) se añaden marcadas como ocultas.
            "parts": [{"char": p, "role": "sound" if p == phon else "meaning" if p == et.get("semantic") else "form",
                       "gloss": parts.get(p)} for p in pieces_of(d.get("decomposition"))]
                     + [{"char": x, "role": role, "gloss": parts.get(x), "hidden": True}
                        for x, role in ((et.get("semantic"), "meaning"), (phon, "sound"))
                        if x and x not in pieces_of(d.get("decomposition"))],
            "phonetic": {"char": phon, "pinyin": phon_reading, "match": sound_match(reading, phon_reading)} if phon else None,
            # Un origen discutido no se publica (origin_disputed): queda la glosa y la imagen para recordarlo.
            "origin": None if origin_disputed(note) else note.get("origin"),
            "originDisputed": origin_disputed(note),
            "traditional": note.get("traditional"),
            # Una imagen para recordarlo desde su forma de hoy: se rotula como tal, nunca como su origen.
            "memory": note.get("memory"),
            "memoryBy": note.get("memory_by") if note.get("memory") else None,
            "memoryAim": note.get("memory_aim") if note.get("memory") else None,
            "confidence": note.get("confidence"),
            "override": note.get("override"),
            "entry": home["id"] if home else None,
            "status": char_status(home) if home else None,
            "level": levels.get(ch),
            "in": [e["id"] for e, _ in uses if e is not home],
        }
    return out


def hsk_levels():
    """hanzi → nivel oficial del HSK 3.0 (1–7; el 7 agrupa 7–9), desde sources/hsk/. Se lee una vez."""
    if _HSK_CACHE:
        return _HSK_CACHE
    out = _HSK_CACHE
    for line in HSK_LIST.read_text(encoding="utf-8").splitlines()[1:]:
        parts = line.split("\t")
        level, hanzi = parts[0], parts[2]
        out.setdefault(hanzi, int(level))
        if len(parts) > 4:
            _HSK_POS.setdefault(hanzi, [t for t in parts[4].split(",") if t])
    return out


def hsk_pos():
    """hanzi → etiquetas de categoría gramatical de la lista (notación de corpus: v, n, a, d, q, r…), la principal primero."""
    hsk_levels()
    return _HSK_POS


# ---------------------------------------------------------------- categoría gramatical (pos)
# Cada palabra tiene una: la primera etiqueta de la lista del HSK que tenga equivalente, salvo los interrogativos
# (la lista los da como pronombres o números) y lo que la entrada fije con `pos` (otro sentido; con `pos_reason`).
# Las expresiones son `expresion`. Solo las palabras y expresiones: un carácter ligado o un componente no son palabras.
POS_LABEL = {
    "pronombre": "pronombre", "sustantivo": "sustantivo", "nombre-propio": "nombre propio", "verbo": "verbo",
    "adjetivo": "adjetivo", "adverbio": "adverbio", "clasificador": "clasificador", "numero": "número",
    "particula": "partícula", "conjuncion": "conjunción", "preposicion": "preposición",
    "interrogativo": "interrogativo", "interjeccion": "interjección", "expresion": "expresión",
}
POS_TAGS = {
    **dict.fromkeys(["v", "vd", "vi", "vn", "vf", "vx"], "verbo"),
    **dict.fromkeys(["n", "ng", "t", "tg", "s", "f"], "sustantivo"),
    **dict.fromkeys(["nr", "ns", "nt", "nz"], "nombre-propio"),
    **dict.fromkeys(["a", "ad", "an", "ag", "b", "z"], "adjetivo"),
    **dict.fromkeys(["d", "dg"], "adverbio"),
    **dict.fromkeys(["m", "mq", "Mg"], "numero"),
    **dict.fromkeys(["q", "qv", "qt"], "clasificador"),
    **dict.fromkeys(["r", "rr", "rz", "Rg"], "pronombre"),
    "p": "preposicion", "c": "conjuncion", "cc": "conjuncion", "u": "particula", "y": "particula",
    "e": "interjeccion", "o": "interjeccion", "l": "expresion", "i": "expresion",
}
INTERROGATIVES = {"什么", "谁", "哪", "哪儿", "哪里", "几", "多少", "怎么", "怎么样", "为什么", "什么时候"}


def official_pos(hanzi):
    """La categoría que dice la lista (con la regla de los interrogativos), o None."""
    if hanzi in INTERROGATIVES:
        return "interrogativo"
    return next((POS_TAGS[t] for t in hsk_pos().get(hanzi, []) if t in POS_TAGS), None)


def pos_of(e):
    """Categoría gramatical de una palabra o expresión (None para lo demás, o si falta)."""
    if e.get("kind") not in ("word", "expression"):
        return None
    if e.get("pos"):
        return e["pos"]
    if e.get("kind") == "expression":
        return "expresion"
    return official_pos(e.get("hanzi"))


def level_of(item_id, eby, sby, levels):
    """Nivel de una entrada o frase: el oficial si está en la lista del HSK; si no, el estimado (`level`). Las reglas de
    pronunciación son de nivel 1; una frase toma el nivel más alto de sus palabras. Un carácter ligado (solo dentro de
    palabras) se aprende con la palabra más básica del mazo que lo contiene: 入 es HSK 6 como verbo suelto, pero se
    aprende en 入口 (HSK 2)."""
    if item_id in sby:
        known = [level_of(g["ref"], eby, sby, levels) for g in sby[item_id].get("segments", []) if g.get("ref")]
        known = [k for k in known if k]
        return max(known) if known else None
    e = eby.get(item_id) or {}
    if e.get("kind") == "pronunciation":
        return 1
    if e.get("kind") == "structure":
        known = [level_of(r, eby, sby, levels) for r in e.get("refs", [])]
        known = [k for k in known if k]
        return max(known) if known else e.get("level")
    # `sense_level` (con su motivo): el sentido de la entrada no es el de la lista (王 apellido frente a 王 «rey», HSK 4),
    # así que manda su `level`.
    own = (e.get("level") if e.get("sense_level") else None) or levels.get(e.get("hanzi")) or e.get("level")
    h = e.get("hanzi") or ""
    if len(h) == 1 and standalone(e) in ("no", "rare"):
        inside = [levels.get(w.get("hanzi")) or w.get("level") for w in eby.values()
                  if w.get("kind") in ("word", "expression") and h in (w.get("hanzi") or "")]
        inside = [lv for lv in inside if lv]
        if inside:
            return min([own or 99] + inside)
    return own


def level_estimated(e, levels):
    """True si el nivel de la entrada no sale de la lista oficial (lo estimó el agente, con `level_reason`)."""
    return e.get("kind") != "pronunciation" and (bool(e.get("sense_level")) or not levels.get(e.get("hanzi")))


def deck_history(exercises, card_level, cache=None):
    """Día a día, desde git: tarjetas añadidas (por nivel), editadas y retiradas. Devuelve (días, caché). La caché
    ({upTo, days}) resume lo ya calculado hasta un commit, y viaja en la propia exportación: la siguiente solo lee los
    commits nuevos. El estado actual, si difiere del último commit, cuenta como hoy y nunca entra en la caché (así
    `close-batch` exporta el lote que está cerrando)."""
    import copy
    import subprocess

    def git(*args):
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        return r.stdout if r.returncode == 0 else ""

    def snapshot(commit):
        found = {}
        for path in git("ls-tree", "-r", "--name-only", commit).split("\n"):
            if re.search(r"(^|/)exercises(\.yaml|/[^/]+\.yaml)$", path):
                for x in (yaml.safe_load(git("show", f"{commit}:{path}")) or {}).get("exercises", []):
                    found[x["id"]] = x
        return found

    def key(x):
        return json.dumps({k: v for k, v in x.items() if k not in ("theme", "added")}, sort_keys=True, default=str)

    def apply(days, date, prev, cur):
        d = days.setdefault(date, {"date": date, "added": {}, "edited": 0, "removed": 0})
        for i in cur.keys() - prev.keys():
            lvl = str(card_level(cur[i]) or "unlisted")
            d["added"][lvl] = d["added"].get(lvl, 0) + 1
        d["removed"] += len(prev.keys() - cur.keys())
        d["edited"] += sum(1 for i in cur.keys() & prev.keys() if key(cur[i]) != key(prev[i]))

    commits = [line.split() for line in git("log", "--reverse", "--date=short", "--format=%H %ad", "--",
                                             "*exercises*").split("\n") if line.strip()]
    hashes = [c for c, _ in commits]
    if cache and cache.get("upTo") in hashes:
        start = hashes.index(cache["upTo"]) + 1
        days = {d["date"]: copy.deepcopy(d) for d in cache.get("days", [])}
        prev = snapshot(cache["upTo"])
    else:
        start, days, prev = 0, {}, {}
    for commit, date in commits[start:]:
        cur = snapshot(commit)
        apply(days, date, prev, cur)
        prev = cur
    new_cache = {"upTo": hashes[-1] if hashes else None, "days": copy.deepcopy(sorted(days.values(), key=lambda d: d["date"]))}
    now = {x["id"]: x for x in exercises}
    if {i: key(x) for i, x in prev.items()} != {i: key(x) for i, x in now.items()}:
        apply(days, datetime.date.today().isoformat(), prev, now)
    return sorted(days.values(), key=lambda d: d["date"]), new_cache


def batch_history(exercises, card_level, batch=None, previous=None):
    """Cómo creció el mazo, lote a lote (YAGO, 2026-11-11: la gráfica de la web va por lotes; por días, un día de
    ajustes sueltos parecía un lote vacío). Cada lote es la diferencia entre su etiqueta `lote-NNN` y la anterior,
    así que se lleva también los ajustes hechos desde el lote anterior; su día es el de su etiqueta. Lo que va después
    de la última etiqueta es el lote que se está cerrando (`batch`, desde `close-batch`) o, si no se cierra ninguno,
    lo que está en curso (`batch: None`), y solo sale si algo cambió. Un lote ya etiquetado no cambia: se reutiliza
    de la exportación anterior (`previous`) sin volver a leer git."""
    import subprocess

    def git(*args):
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        return r.stdout if r.returncode == 0 else ""

    def snapshot(ref):
        found = {}
        for path in git("ls-tree", "-r", "--name-only", ref).split(chr(10)):
            if re.search(r"(^|/)exercises(\.yaml|/[^/]+\.yaml)$", path):
                for x in (yaml.safe_load(git("show", f"{ref}:{path}")) or {}).get("exercises", []):
                    found[x["id"]] = x
        return found

    def key(x):
        return json.dumps({k: v for k, v in x.items() if k not in ("theme", "added")}, sort_keys=True, default=str)

    def diff(prev, cur):
        added = {}
        for i in cur.keys() - prev.keys():
            lvl = str(card_level(cur[i]) or "unlisted")
            added[lvl] = added.get(lvl, 0) + 1
        return {"added": added, "removed": len(prev.keys() - cur.keys()),
                "edited": sum(1 for i in cur.keys() & prev.keys() if key(cur[i]) != key(prev[i]))}

    names = {m.group(1): m.group(0)[len("summary-"):-3] for m in
             (re.match(r"summary-(\d{3})-.*\.md$", p.name) for p in DIGESTS.glob("summary-*.md")) if m}
    tags = sorted((int(t.split("-", 1)[1]), t) for t in git("tag", "--list", "lote-*").split()
                  if t.split("-", 1)[1].isdigit())
    known = {b["number"]: b for b in (previous or []) if b.get("number") is not None}
    out, prev, prev_tag = [], {}, None
    for num, tag in tags:
        name = names.get(f"{num:03d}", tag)
        if num in known and known[num].get("batch") == name:
            out.append(known[num])
            prev, prev_tag = None, tag
            continue
        if prev is None:
            prev = snapshot(prev_tag) if prev_tag else {}
        cur = snapshot(tag)
        date = git("log", "-1", "--date=short", "--format=%ad", tag).strip()
        out.append({"batch": name, "number": num, "date": date, **diff(prev, cur)})
        prev, prev_tag = cur, tag
    if prev is None:
        prev = snapshot(prev_tag) if prev_tag else {}
    now = diff(prev, {x["id"]: x for x in exercises})
    if batch or now["added"] or now["removed"] or now["edited"]:
        out.append({"batch": batch, "number": int(batch[:3]) if batch else None,
                    "date": datetime.date.today().isoformat(), **now})
    return out


def entry_type(e):
    """Tipo de una entrada para quien la presenta: structure, pronunciation, expression, component, bound (carácter
    que no se usa solo), charword (un solo hanzi que es palabra) o word (palabra de varios caracteres)."""
    kind = e.get("kind")
    if kind in ("structure", "pronunciation", "expression"):
        return kind
    if kind == "component":
        return "component"
    if char_status(e) == "ligada" or standalone(e) in ("no", "rare"):
        return "bound"
    return "charword" if len(e.get("hanzi") or "") == 1 else "word"


def export_dictionary(entries, sentences, exercises, history_cache=None, batch=None, previous_batches=None):
    manifest = load_manifest()

    def audio(text):
        item = manifest.get(text) if text else None
        return (MEDIA / item["file"]).relative_to(ROOT).as_posix() if item else None

    es_manifest = load_es_manifest()

    def audio_es(text):
        # La voz española de la escucha de fondo (Traducir): el texto tal como se dice (`spoken_es`).
        item = es_manifest.get(spoken_es(text)) if text else None
        return (MEDIA / item["file"]).relative_to(ROOT).as_posix() if item else None

    def public_notes(item):
        # Quién lo escribió (`by`: yago o agent) y, en una mnemotecnia, a qué apunta (`aim`: shape o meaning).
        # Lo que escribió él puede traer su versión en inglés (`text_en`), para la web en inglés: `textEn`.
        return [{"kind": c.get("kind"), "text": c.get("text"), "by": c.get("by")}
                | ({"aim": c.get("aim")} if c.get("kind") == "mnemonic" else {})
                | ({"textEn": c["text_en"]} if c.get("text_en") else {}) for c in item.get("comments", [])
                if c.get("private", True) is False]

    groups_of = groups_by_member(entries)
    eby, sby, levels = {e["id"]: e for e in entries}, {x["id"]: x for x in sentences}, hsk_levels()
    out_entries, out_groups = [], []
    for e in entries:
        if e.get("use") == "drop":
            continue
        if e.get("kind") == "group":
            out_groups.append({"id": e["id"], "basis": e.get("basis"), "title": e.get("title"),
                               "explanation": e.get("explanation"), "theme": e.get("theme"),
                               "members": [{"ref": m["ref"], "cue": m.get("cue")} for m in e.get("members", [])]}
                              # Los números de sus diagramas (franja, escala, eje): las tarjetas ya no los dibujan
                              # (`no-line-diagrams`); el cuaderno de la web sí, con su propio dibujo.
                              | {k: e[k] for k in DIAGRAM_KINDS if e.get(k)})
            continue
        computed = e.get("kind") in ("structure", "pronunciation")   # nivel calculado de sus piezas o por regla
        row = {"id": e["id"], "kind": e.get("kind"), "entryType": entry_type(e), "theme": e.get("theme"),
               "use": use_label(e), "level": level_of(e["id"], eby, sby, levels),
               "levelEstimated": False if computed else level_estimated(e, levels),
               "onHskList": None if computed else e.get("hanzi") in levels,
               "status": char_status(e), "pos": pos_of(e), "notes": public_notes(e)}
        if e.get("real_word"):
            rw = e["real_word"]
            row["realWord"] = {"hanzi": rw.get("hanzi"), "pinyin": rw.get("pinyin"), "es": rw.get("es"),
                               "level": levels.get(rw.get("hanzi")) if rw.get("hanzi") else None}
        if e.get("connection"):
            con = e["connection"]
            row["connection"] = {"kind": con.get("kind"), "label": CONNECTION_KINDS.get(con.get("kind")),
                                 "with": con.get("with", []), "text": con.get("text")}
        if e.get("as_word"):
            row["asWord"] = {"es": e["as_word"].get("es"), "pinyin": e["as_word"].get("pinyin") or e.get("pinyin")}
        if e.get("kind") == "structure":
            row |= {"pattern": e.get("pattern"), "tokens": [{"kind": k, "text": t} for k, t in pattern_tokens(e.get("pattern"))],
                    "meaning": e.get("meaning") or {}, "refs": e.get("refs", []), "examples": e.get("examples", []),
                    "contrast": e.get("contrast")}
        elif e.get("kind") == "pronunciation":
            row |= {"title": e.get("title"), "explanation": " ".join((e.get("explanation") or "").split()),
                    "example": e.get("audio_text"), "audio": audio(e.get("audio_text"))}
        else:
            row |= {"hanzi": e.get("hanzi"), "pinyin": e.get("pinyin"),
                    "ipa": ipa(e.get("hanzi"), e.get("pinyin")) if e.get("kind") in ("word", "expression") else None,
                    "meaning": e.get("meaning") or {}, "role": e.get("role"), "standalone": standalone(e),
                    "audio": audio(e.get("hanzi")), "audioEs": audio_es((e.get("meaning") or {}).get("es")),
                    "groups": [g["id"] for g in groups_of.get(e["id"], [])],
                    "relations": e.get("relations", [])}
        out_entries.append(row)
    out_sentences = [{"id": x["id"], "theme": x.get("theme"), "use": use_label(x), "text": sentence_text(x),
                      "pinyin": sentence_pinyin(x),
                      "segments": [{"text": g["text"], "ref": g.get("ref"), "pinyin": g.get("pinyin")}
                                   | ({"optional": True} if g.get("optional") else {}) for g in x.get("segments", [])],
                      "translation": x.get("translation") or {}, "audio": audio(sentence_text(x)),
                      "audioEs": audio_es((x.get("translation") or {}).get("es")),
                      "kind": x.get("kind")}
                     for x in sentences if x.get("use") != "drop"]
    def card_level(x):
        return level_of((x.get("targets") or [None])[0], eby, sby, levels)

    def web_html(html):
        # [sound:archivo] de Anki pasa a un botón que la web conecta con el audio; lo oculto para el corrector, fuera.
        html = re.sub(r'<span id="acs-exp-(py|hz|alt)" style="display:none">.*?</span>', "", html)
        html = html.replace('<span class="acs-typable" style="display:none"></span>', "")
        # Los enlaces al cuaderno (`card-links-notebook`) se quedan en Anki: la web enseña la tarjeta dentro del
        # cuaderno, y en cada tarjeta pesaban un tercio de la exportación. Queda su texto, con sus colores de tono.
        html = strip_notebook_links(html)
        return re.sub(r"\[sound:([^\]]+)\]", lambda m: f'<button class="zh-sound" type="button" '
                      f'data-audio="{(MEDIA / m.group(1)).relative_to(ROOT).as_posix()}" aria-label="Play"></button>',
                      html)

    # Las lecciones (3-data/lessons.yaml), con su nivel, su orden de libro y sus tarjetas especiales calculados, y el
    # índice de cada entrada, frase y tarjeta especial a sus lecciones (la web enlaza en las dos direcciones).
    lessons, lesson_index = export_lessons(entries, sentences, exercises)
    history, new_cache = deck_history(exercises, card_level, history_cache)
    manifest_cards = load_manifest()
    cards = []
    for x in exercises:
        f = card_fields(x, eby, sby, manifest_cards, set())
        # Lo esperado al escribir (pinyin y hanzi), como lo compara Anki: `typed` obliga a escribir; `typable`,
        # frases para decir, lo deja opcional.
        exp = {k: html.unescape(m.group(1)) for k in ("py", "hz", "alt")
               if (m := re.search(rf'<span id="acs-exp-{k}" style="display:none">(.*?)</span>', f["back"]))}
        cards.append({"id": x["id"], "type": x["type"], "theme": x.get("theme"), "level": card_level(x),
                      "targets": x.get("targets", []), "context": x.get("context", []),
                      # Frases que enseña el reverso, tal como las elige card_fields (las fijadas y las automáticas).
                      "examples": [] if x["type"] in ("pattern", "comprehension") else examples_for(x, sby, eby),
                      "typed": bool(f["typed"]), "typable": "acs-typable" in f["front"],
                      "expected": ({"pinyin": exp.get("py", ""), "hanzi": exp.get("hz", "")}
                                   | ({"accept": exp["alt"].split("|")} if exp.get("alt") else {})) if exp else None,
                      "code": card_code(x["id"]),
                      "task": f["task"],
                      "front": web_html(f["front"] + f["prompt_audio"]),
                      "back": web_html(f["back"] + f["answer_audio"]), "notes": web_html(f["notes"])})
    return {
        "schemaVersion": EXPORT_SCHEMA,
        "exportedAt": datetime.date.today().isoformat(),
        "source": "https://github.com/yago-mendoza/apkg-chinese-structs",
        "license": "CC BY 4.0",
        "attribution": "Yago Mendoza, «apkg-chinese-structs», https://github.com/yago-mendoza/apkg-chinese-structs, CC BY 4.0",
        "audio": {"provider": "Azure AI Speech", "voice": AZURE_VOICE, "synthetic": True},
        "counts": {"entries": len(out_entries), "sentences": len(out_sentences), "cards": len(exercises),
                   "lessons": len(lessons["lessons"])},
        "themes": [{"id": t["id"], "title": t["title"], "order": n} for n, t in enumerate(load_themes(), 1)],
        "entries": out_entries, "groups": out_groups, "sentences": out_sentences,
        # Conversaciones enteras, frase a frase con la voz de quien habla: la web las oye seguidas (no son tarjetas).
        "conversations": export_conversations(load_conversations()),
        # Situaciones del modo Responder: lo que me dicen, mi intención y tres respuestas, con su audio (no son tarjetas).
        "situations": export_situations(load_situations(), entries),
        "lessons": lessons, "lessonIndex": lesson_index,
        "cards": cards, "history": history, "historyBatches": batch_history(exercises, card_level, batch, previous_batches), "historyCache": new_cache,
        "coverage": [{"level": lv, "total": total, "trained": have, "inDeck": in_deck}
                     for (lv, have, total), in_deck in zip(level_coverage(entries), deck_coverage(entries))],
        "theory": load_theory(),
        # Cada hanzi del mazo con su porqué (cuaderno web: la ficha flotante y la sección de caracteres).
        "characters": export_characters(entries, levels),
        "posLabels": POS_LABEL,
        "slots": {k: v[0] for k, v in SLOTS.items()},
        # El mismo CSS que lleva el modelo de Anki: la web lo aplica a las tarjetas y no copia estilos a mano.
        "cardCss": CSS.strip(),
        "deck": {"file": APKG.relative_to(ROOT).as_posix(), "url": DECK_URL, "cards": len(exercises)},
    }


def cmd_export(batch=None):
    if cmd_build(allow_missing_audio=False):
        return 1
    entries, sentences, exercises = load()
    errors, _ = validate(entries, sentences, exercises)
    if errors:
        print(f"`check` tiene {len(errors)} error(es): no se exporta.")
        return 1
    OUTPUT.mkdir(exist_ok=True)
    previous = {}
    if EXPORT_PATH.exists():
        try:
            previous = json.loads(EXPORT_PATH.read_text(encoding="utf-8"))
        except ValueError:
            previous = {}
    cache = previous.get("historyCache") if previous.get("schemaVersion") == EXPORT_SCHEMA else None
    batches = previous.get("historyBatches") if previous.get("schemaVersion") == EXPORT_SCHEMA else None
    data = export_dictionary(entries, sentences, exercises, cache, batch, batches)
    EXPORT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    c = data["counts"]
    print(f"Exportado {EXPORT_PATH.relative_to(ROOT).as_posix()}: {c['entries']} entradas, {c['sentences']} frases, "
          f"{len(data['groups'])} grupos (esquema {EXPORT_SCHEMA}).")
    return 0


# ---------------------------------------------------------------- arreglo fuera de lote

def cmd_ship(phone_synced=False, sync=True, dry_run=False):
    """Arreglo fuera de lote (docs/design.md, «Arreglo fuera de lote»): `check`, el cuaderno, la exportación y `push`
    con su red de seguridad del progreso; después, los pasos de git, que se dan a mano. No abre ni cierra lote: no
    numera, no etiqueta, no toca 1-inbox/ ni publica release."""
    if not phone_synced and not dry_run:
        print("Antes de subir, YAGO tiene que sincronizar el móvil y confirmarlo. Con su «ya», repetir con "
              "--phone-synced (o --dry-run para ver qué haría la importación).")
        return 1
    if cmd_check(require_audio=True):
        print("\n`check` tiene errores: no se exporta ni se sube.")
        return 1
    if cmd_notebook() or cmd_export():
        return 1
    rc = cmd_push(False, sync, phone_synced=phone_synced, dry_run=dry_run)
    if rc:
        print("\n`push` se paró: ni commit ni subida hasta resolverlo.")
        return rc
    lines = _git("status", "--porcelain").splitlines()
    changed = [ln[3:] for ln in lines if not ln.startswith("??")]
    new = [ln[3:] for ln in lines if ln.startswith("??") and not ln[3:].startswith("1-inbox/")]
    print("\nSimulación hecha: Anki no se ha tocado; con --phone-synced se sube de verdad." if dry_run else
          "\nArreglo listo en Anki. Falta git (sin número de lote ni etiqueta; 1-inbox/ no se toca):")
    for f in changed:
        print(f"  git add {f}")
    for f in new:
        print(f"  git add {f}      # nuevo: comprobar que es del arreglo")
    print('  git commit -m "<qué se arregló, en una frase>"\n  git push origin main\n'
          "La web lee main sola minutos después; la copia de respaldo del mazo en el sitio se refresca aparte.")
    return 0


# ---------------------------------------------------------------- cierre de lote

BATCH_RE =re.compile(r"^(\d{3})-\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")
NOTE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}|mixto|sin-fecha)_")


def _git(*args, check=True):
    import subprocess
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def _gh(*args):
    """The GitHub CLI (releases); RuntimeError if it is missing or fails."""
    import shutil
    import subprocess
    # Never against GitHub while git is simulated (a test of close-batch once made a real release, lote-999).
    if globals()["_git"] is not _GIT_REAL:
        raise RuntimeError("gh no se ejecuta con git simulado")
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("no encuentro gh (GitHub CLI)")
    r = subprocess.run([gh, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"gh {args[0]} {args[1] if len(args) > 1 else ''}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout


_GIT_REAL = _git


def close_batch_plan(batch):
    """(acciones, errores) para cerrar un lote. Acción: (descripción, origen, destino)."""
    errors, actions = [], []
    m = BATCH_RE.match(batch)
    if not m:
        return [], [f"nombre de lote «{batch}»: debe ser NNN-AAAA-MM-DD-tema (tema en minúsculas y guiones)"]
    tags = _git("tag", "--list", "lote-*", check=False).split()
    expected = max((int(t[5:]) for t in tags if t[5:].isdigit()), default=0) + 1
    if f"lote-{m.group(1)}" in tags:
        errors.append(f"la etiqueta lote-{m.group(1)} ya existe: ese lote ya está cerrado")
    elif int(m.group(1)) != expected:
        errors.append(f"el siguiente lote debería ser el {expected:03d}, no el {m.group(1)}")
    err, _ = validate(*load())
    if err:
        errors.append(f"`check` tiene {len(err)} error(es): resolverlos antes de cerrar")
    for a, why in batch_attic_awake(batch):
        errors.append(f"desván: {a['hanzi']} despierta en este lote ({why}): pásalo al mazo o ponle "
                      f"snooze: {batch} con snooze_reason")
    log = DIGESTS / f"summary-{batch}.md"
    if not log.exists():
        errors.append(f"falta 2-digests/summary-{batch}.md: el log del lote (lo escribe el agente)")
    else:
        text = log.read_text(encoding="utf-8")
        if not text.startswith(LOG_HEADER):
            errors.append(f"2-digests/summary-{batch}.md debe empezar con LOG_HEADER (anki.py): así se sabe qué es")
        if md_section(text, FRICTIONS) is None:
            errors.append(f"2-digests/summary-{batch}.md: falta «{FRICTIONS[3:]}» (qué estorbó al trabajar; "
                          "«- (nada)» si nada)")
    review = INBOX / f"review-{batch}.md"
    if not review.exists():
        errors.append(f"falta 1-inbox/review-{batch}.md (se empieza con `plan --doc {batch}` y lo completa el agente)")
    else:
        errors += review_rules(batch, review.read_text(encoding="utf-8"))
    if not STATE.exists():
        errors.append("falta 2-digests/state.md: el estado vivo (lo escribe el agente en cada lote)")
    else:
        errors += state_rules(batch, STATE.read_text(encoding="utf-8"))
    raw = HISTORY / batch
    for f in sorted(INBOX.iterdir()) if INBOX.exists() else []:
        if not f.is_file() or f.name == "README.md" or f.name == f"review-{batch}.md":
            continue
        if f.suffix.lower() in RECORDING_EXTS:
            # la grabación no se versiona (voz de la profesora; repositorio público): va con su transcripción
            if not (CLASS_AUDIO / f.stem / "transcript.md").exists():
                errors.append(f"1-inbox/{f.name}: grabación sin transcribir (tools/class_audio.py transcribe)")
            else:
                actions.append(("grabación → private/ (local)", f, CLASS_AUDIO / f.stem / f.name))
        elif f.name.startswith("review-"):
            actions.append(("review leído → 1-inbox/history/", f, raw / f.name))
        elif NOTE_PREFIX_RE.match(f.name):
            actions.append(("apunte → 1-inbox/history/", f, raw / f.name))
        else:
            errors.append(f"1-inbox/{f.name}: ponle delante su fecha (AAAA-MM-DD_), mixto_ o sin-fecha_ antes de cerrar")
    # Lo que se archiva pasa a versionarse: si nombra una fuente privada, se retira antes (y la copia íntegra va a
    # private/notes-full/). Comprobarlo después de mover dejaba el nombre ya en el commit (lote 005).
    terms = private_terms()
    for _, src, _ in actions:
        if src.suffix.lower() in RECORDING_EXTS or not src.is_file():
            continue
        text = src.read_text(encoding="utf-8", errors="ignore").lower()
        for term in terms:
            if term.lower() in text:
                errors.append(f"{src.relative_to(ROOT).as_posix()}: nombra una fuente privada; retirarla antes de "
                              "archivar (copia íntegra en private/notes-full/)")
    return actions, errors


def class_materials():
    """(carpeta, {ruta relativa: lote}) de los materiales de clase, o (None, {}) si no hay registro local."""
    if not MATERIALS.exists():
        return None, {}
    data = json.loads(MATERIALS.read_text(encoding="utf-8"))
    return Path(data["root"]), data.get("processed", {})


def cmd_materials():
    """Materiales de clase (diapositivas, deberes, audios, libros) que aún no ha procesado ningún lote."""
    root, done = class_materials()
    if root is None:
        print("Sin registro de materiales de clase en este equipo (private/class-materials.json).")
        return 0
    if not root.exists():
        print("La carpeta de materiales de clase no está disponible en este equipo.")
        return 0
    files = sorted(f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file())
    pending = [f for f in files if f not in done]
    for f in pending:
        print(f"pendiente  {f}")
    print(f"\n{len(files) - len(pending)} procesados, {len(pending)} pendientes.")
    return 0


def write_history(batch=None):
    """records/history.json: what each lote did to every entry, sentence and exercise (tools/history.py, from git)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("history", ROOT / "tools" / "history.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.write_records(local_label=batch)


# Folders whose new files a batch commit may add (close-batch); everything else must already be tracked.
BATCH_COMMIT_PATHS = ("1-inbox/history", "2-digests", "3-data", "4-notebook", "5-output", "records", "docs")


GIT_FILE_MAX = 95 * 2**20   # GitHub rejects files over 100 MB


def cmd_close_batch(batch, dry_run):
    """Cierra un lote: archiva el review leído y los apuntes, regenera el cuaderno, commit y etiqueta lote-NNN, y los sube.
    El log del lote ya está en 2-digests/ (lo escribe el agente al procesar)."""
    import shutil
    actions, errors = close_batch_plan(batch)
    _RUN["errors"] = list(errors)
    for desc, src, dst in actions:
        print(f"{'·' if dry_run else '→'} {desc:32} {src.relative_to(ROOT).as_posix()} → {dst.relative_to(ROOT).as_posix()}")
    for e in errors:
        print(f"ERROR  {e}")
    if errors:
        print("Lote sin cerrar: nada se ha movido.")
        return 1
    if dry_run:
        print("Simulación: repetir sin --dry-run para cerrar el lote.")
        return 0
    for _, src, dst in actions:
        dst.parent.mkdir(parents=True, exist_ok=True)
        tracked = bool(_git("ls-files", src.relative_to(ROOT).as_posix(), check=False).strip())
        if tracked:
            _git("mv", src.relative_to(ROOT).as_posix(), dst.relative_to(ROOT).as_posix())
        else:
            shutil.move(str(src), str(dst))
    cmd_notebook()
    cmd_export(batch)
    write_history(batch)
    # Never `git add -A` (AGENTS.md): tracked changes anywhere, new files only inside the pipeline folders,
    # so a stray file at the root never rides along in the batch commit.
    _git("add", "-u")
    _git("add", "-A", "--", *[p for p in BATCH_COMMIT_PATHS if (ROOT / p).exists()])
    # GitHub rejects a file over 100 MB, and once such a commit exists every later push fails with it: stop before.
    big = [p for p in _git("diff", "--cached", "--name-only").splitlines()
           if (ROOT / p).is_file() and (ROOT / p).stat().st_size > GIT_FILE_MAX]
    if big:
        print("Lote sin commit: " + ", ".join(f"{p} ({(ROOT / p).stat().st_size / 2**20:.0f} MB)" for p in big)
              + f" pasa de {GIT_FILE_MAX // 2**20} MB y GitHub lo rechazaría. Sacarlo del commit (Git LFS, una release)"
              + " y repetir.")
        return 1
    _git("commit", "-q", "-m", f"lote {batch}")
    tag = f"lote-{batch[:3]}"
    _git("tag", "-a", tag, "-m", f"Lote {batch}: estado tras procesarlo")
    # Every batch goes up at once (YAGO, 2026-10-31): infraphysics.net reads the deck from GitHub at main's commit.
    try:
        _git("push", "-q", "origin", "HEAD")
        _git("push", "-q", "origin", tag)
    except RuntimeError as e:
        print(f"Lote cerrado en local (commit y etiqueta {tag}), pero no se ha subido: {e}")
        print(f"Repetir: git push origin HEAD && git push origin {tag}")
        return 1
    # The compiled deck, as the batch's release: the site's «Descargar el mazo» takes the latest.
    try:
        _gh("release", "create", tag, str(APKG), "--title", f"Lote {batch}", "--latest",
            "--notes", f"El mazo tras el lote {batch}: {APKG.name}, para importar en Anki.")
    except RuntimeError as e:
        print(f"Lote cerrado y subido a GitHub, pero el mazo no se ha publicado como release: {e}")
        print(f"Repetir: gh release create {tag} {APKG.relative_to(ROOT).as_posix()} --latest")
        return 1
    print(f"Lote cerrado y subido a GitHub: commit, etiqueta {tag} y el mazo como release. La web lo verá en unos minutos.")
    return 0


# ---------------------------------------------------------------- Anki desktop

ANKI_BUSY = "Collection lifecycle operation is active"   # Anki aún sincroniza (o abre la colección)
ANKI_BUSY_WAIT, ANKI_BUSY_TRIES = 5, 60                    # segundos entre intentos; cinco minutos como mucho


def anki_request(action, timeout=120, **params):
    """Una llamada a AnkiConnect. La sincronización vuelve antes de terminar y, mientras sigue, Anki rechaza lo demás
    con ANKI_BUSY (lote 014: `push` fallaba al importar justo después de sincronizar): se espera y se reintenta."""
    body = json.dumps({"action": action, "version": 6, "params": params}).encode("utf-8")
    for attempt in range(ANKI_BUSY_TRIES):
        with urllib.request.urlopen(urllib.request.Request(ANKI_CONNECT, data=body), timeout=timeout) as r:
            out = json.load(r)
        if out.get("error") and ANKI_BUSY in str(out["error"]) and attempt < ANKI_BUSY_TRIES - 1:
            time.sleep(ANKI_BUSY_WAIT)
            continue
        break
    if out.get("error"):
        raise RuntimeError(out["error"])
    return out["result"]


def anki_ready():
    try:
        anki_request("version", timeout=3)
        return True
    except OSError:
        return False


def anki_running():
    if os.name != "nt":
        return False
    import subprocess
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq anki.exe", "/NH"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return "anki.exe" in out.lower()


def find_anki():
    candidates = [os.environ.get("ANKI_EXE"),
                  os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Anki", "anki.exe"),
                  os.path.join(os.environ.get("ProgramFiles", ""), "Anki", "anki.exe")]
    return next((c for c in candidates if c and os.path.exists(c)), None)


STAGE = {"read": 0, "contrast": 1, "components": 1, "nuance": 1, "listen": 2, "tones": 3,
         "produce": 4, "derive": 4, "cloze": 4, "speak": 5, "pattern": 5, "comprehension": 5, "charsound": 3,
         "compose": 5}
STAGE_GAP = 40     # posiciones (las nuevas de un día, STUDY_PACE) entre un paso de una entrada y el siguiente


WORK_TERMS = frozenset("""
公司 同事 老板 客户 开会 项目 安排 确认 方便 联系 讨论 合作 解决 负责 需要 工作
经理 加班 上班 下班 请假 休假 软件 处理 工人 收到 决定 介绍 准备 机会
""".split())


def register_order(order, exercises, entries, sentences, share):
    """Aim for transferable work Chinese without bunching variants or requiring industry jargon."""
    if not share or not order:
        return order
    words = {k for k, item in entries.items() if item.get("hanzi") in WORK_TERMS}
    work = words | {k for k, item in sentences.items()
                    if any(seg.get("ref") in words for seg in item.get("segments", []))}
    targets = {ex["id"]: tuple(ex.get("targets") or []) for ex in exercises}
    professional = {k for k in order if work.intersection(targets[k])}
    if not professional:
        return order
    lanes = {flag: [k for k in order if (k in professional) == flag] for flag in (True, False)}
    result, last, count = [], {}, 0

    def available(lane):
        # Keep the relative order of variants within each target family.
        seen = set()
        for i, key in enumerate(lane):
            family = targets[key]
            if not any(t in seen or len(result) - last.get(t, -STAGE_GAP) < STAGE_GAP for t in family):
                return i
            seen.update(family)
        return None

    for _ in order:
        want = count < round((len(result) + 1) * share)
        index = available(lanes[want])
        if index is None and lanes[not want]:
            want = not want
            index = available(lanes[want])
        key = lanes[want].pop(index or 0)
        count += int(want)
        for target in targets[key]:
            last[target] = len(result)
        result.append(key)
    return result


def new_card_order(entries, sentences, exercises, pending=None, met=None):
    """Posición de cada ejercicio entre las nuevas (interruptor `everyday-first`, «lo cotidiano primero»). Cada
    tarjeta lleva una puntuación (`order_scores`): lo que sirve en la charla de todos los días, lo frecuente al hablar,
    lo básico del HSK, lo que ya se lee con hanzi conocidos y, un poco, su fuente. Con ella se ordenan tres colas que se
    reparten las posiciones: lo de clase, `order-class-share` (`class_share`), con lo muy raro de clase al final de lo
    suyo; lo ya visto (`met`, de `met_items`: con `MET_FIRST_ORDER`, `MET_SHARE` de lo demás); y el resto, con lo
    básico delante. Cada cola va en tramos de `order_band()` tarjetas mezclados por tipo (YAGO, 2026-10-10: «el mazo
    siempre debe estar mezclado»; `interleave_streams`), y los pasos de una entrada (leer, oír, tonos, decir) salen
    separados `STAGE_GAP` posiciones. Lo que una tarjeta enseña escrito sale antes que ella (`context_first`). Con
    `pending` (los ids que siguen nuevos en Anki), se ordenan solo esas, y los hanzi de las demás cuentan como ya
    conocidos."""
    known = set()
    if pending is not None:
        known = known_hanzi(entries, sentences, [x for x in exercises if x["id"] not in pending])
        exercises = [x for x in exercises if x["id"] in pending]
    theme_idx = {t["id"]: i for i, t in enumerate(load_themes())}
    items = {it["id"]: (theme_idx.get(it.get("theme"), 99), n) for n, it in enumerate(entries + sentences)}
    eby, sby = {e["id"]: e for e in entries}, {x["id"]: x for x in sentences}
    score = order_scores(entries, sentences, exercises, known)
    first = lambda ex: (ex.get("targets") or [None])[0]

    def key(ex):
        th, n = items.get(first(ex), (99, 0))
        # A igual puntuación (lo básico empata a menudo), por el orden de los temas: saludar, presentarse, comer…
        return (-round(score[ex["id"]], 3), th, first(ex) or "", STAGE.get(ex.get("type"), 1), n, ex["id"])

    # El contexto que se ve, antes que la tarjeta (lote 013): dentro de cada tramo, al mezclar; entre tramos, al final.
    pw = prompt_words_finder(entries)
    needs = {ex["id"]: shown_context(ex, pw) for ex in exercises}
    # Lo ya visto (YAGO, 2026-12-04): una tarjeta cuyos objetivos ya salieron en tarjetas que estudió (de objetivo, de
    # contexto o de ejemplo, o como palabra de una frase que vio) va en su propia cola, `MET_SHARE` de cada 10; lo de
    # clase no, porque ya lleva su peso.
    met_ids = {ex["id"] for ex in exercises if MET_FIRST_ORDER and met and not class_date(ex, eby, sby)
               and ex.get("targets") and all(t in met for t in ex["targets"])}
    # Tres colas, cada una por puntuación: lo de clase, `order-class-share` de las posiciones (YAGO: lo de clase, con
    # más peso; lo raro de clase, al final de la suya); lo ya visto, `MET_SHARE` del resto; y lo demás, donde lo básico
    # de cada día sale delante.
    class_ids = {ex["id"] for ex in exercises if ex["id"] not in met_ids and class_date(ex, eby, sby)}
    order = order_bands([ex for ex in exercises if ex["id"] not in met_ids | class_ids], key, needs)
    merged = False
    if met_ids:
        order = class_queues([order], [order_bands([ex for ex in exercises if ex["id"] in met_ids], key, needs)],
                             share=1 - MET_SHARE)
        merged = True
    if class_ids:
        order = class_queues([order_bands([ex for ex in exercises if ex["id"] in class_ids], key, needs)], [order],
                             share=class_share())
        merged = True
    if merged:
        # Al juntar las colas pueden juntarse tarjetas de un mismo tipo: otra mezcla, tramo a tramo, respetando
        # dentro de cada tipo el orden de las colas.
        at, xby = {x: n for n, x in enumerate(order)}, {ex["id"]: ex for ex in exercises}
        band = order_band()
        order = [x for i in range(0, len(order), band)
                 for x in interleave_streams([xby[y] for y in order[i:i + band]], lambda ex: at[ex["id"]], needs=needs)]
    order = register_order(order, exercises, eby, sby, float(setting("order-work-share", 0.15)))
    order = context_first(order, {ex["id"]: ex for ex in exercises}, needs)
    return {ex_id: pos for pos, ex_id in enumerate(order)}


def class_share():
    """La parte de las posiciones de las nuevas que va a lo de clase (`order-class-share`), mientras quede."""
    return float(setting("order-class-share", 0.45))


def order_band():
    """Tarjetas por tramo del orden: cinco días de estudio (`STUDY_PACE`), lo bastante para que los pasos de una
    entrada quepan separados `STAGE_GAP` dentro del suyo."""
    return 5 * STUDY_PACE


def order_bands(cards, key, needs):
    """Ids de `cards` por `key` (puntuación primero), en tramos de `order_band()` tarjetas; las de un mismo objetivo,
    siempre en el mismo tramo; cada tramo mezclado por tipo (`interleave_streams`)."""
    ranked = sorted(cards, key=key)
    out, band, size = [], [], order_band()
    for i, ex in enumerate(ranked):
        band.append(ex)
        nxt = ranked[i + 1] if i + 1 < len(ranked) else None
        if nxt is None or (len(band) >= size and (nxt.get("targets") or [None])[0] != (ex.get("targets") or [None])[0]):
            out += interleave_streams(band, key, needs=needs)
            band = []
    return out


# ---------------------------------------------------------------- lo cotidiano primero
#
# Las señales del orden de las nuevas (`everyday-first`), cada una de 0 a 1, y sus pesos en settings/pipeline.json
# (`order-weight-*`, `order-odd-*`, `order-class-recency`): el código no fija ningún peso.

EVERYDAY = ROOT / "settings" / "everyday.json"
FREQ_FILE = ROOT / "sources" / "wordfreq" / "zh-zipf.tsv"
FREQ_RARE, FREQ_COMMON = 2.5, 5.5     # Zipf: por debajo, rara (0); por encima, de todos los días (1)
# Lo que no está en FREQ_FILE (entró después de generarlo): la mediana de su nivel del HSK en la lista (None, fuera).
FREQ_BY_LEVEL = {1: 5.0, 2: 4.8, 3: 4.8, 4: 4.4, 5: 4.4, 6: 4.2, 7: 3.8, None: 3.5}
EVERYDAY_MAX = 2.0      # lo cotidiano puede pasar de 1: el núcleo del día (comer, dormir, moverse…) y las fórmulas
CLASS_AGE_DAYS = 60   # en tantos días tras la clase más reciente, lo de una clase pierde toda su `order-class-recency`
_ORDER_DATA = {}


def setting(sid, default=None):
    """El valor vigente de un ajuste de settings/pipeline.json, o `default` si no está. Se lee una vez."""
    if "settings" not in _ORDER_DATA:
        _ORDER_DATA["settings"] = {s["id"]: s.get("value") for s in load_settings().get("settings") or []}
    v = _ORDER_DATA["settings"].get(sid)
    return default if v is None else v


def order_weights():
    """Los pesos del orden de las nuevas, de settings/pipeline.json."""
    return {"everyday": float(setting("order-weight-everyday", 2.0)),
            "frequency": float(setting("order-weight-frequency", 1.0)),
            "hsk": float(setting("order-weight-hsk", 2.0)),
            "hanzi": float(setting("order-weight-hanzi", 0.5)),
            "source": float(setting("order-weight-source", 0.05)),
            "odd_keep": float(setting("order-odd-class-keep", 0.25)),
            "odd_below": float(setting("order-odd-below", 0.5)),
            "common_above": float(setting("order-common-above", 0.65)),
            "recency": float(setting("order-class-recency", 0.2)),
            "on": bool(setting("everyday-first", True))}


def everyday_table():
    """settings/everyday.json: cuánto sirve cada tema y cada función en la charla de todos los días."""
    if "everyday" not in _ORDER_DATA:
        _ORDER_DATA["everyday"] = json.loads(EVERYDAY.read_text(encoding="utf-8")) if EVERYDAY.exists() else {}
    return _ORDER_DATA["everyday"]


def zipf_table():
    """hanzi → frecuencia Zipf de sources/wordfreq/zh-zipf.tsv (vacío si no está)."""
    if "zipf" not in _ORDER_DATA:
        out = {}
        if FREQ_FILE.exists():
            for line in FREQ_FILE.read_text(encoding="utf-8").splitlines():
                parts = line.split("\t")
                if len(parts) == 2 and not line.startswith("#") and parts[1] != "zipf":
                    out[parts[0]] = float(parts[1])
        _ORDER_DATA["zipf"] = out
    return _ORDER_DATA["zipf"]


def word_zipf(hanzi, level=None):
    """La frecuencia Zipf de una palabra: la de FREQ_FILE o, si no está, la típica de su nivel (FREQ_BY_LEVEL)."""
    got = zipf_table().get(hanzi or "")
    return got if got is not None else FREQ_BY_LEVEL.get(level, FREQ_BY_LEVEL[None])


def known_hanzi(entries, sentences, studied):
    """Los hanzi de lo que ya tiene estudiado: los de los objetivos de las tarjetas `studied` (entradas y frases)."""
    eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
    out = set()
    for ex in studied:
        for t in ex.get("targets", []):
            text = (eby.get(t) or {}).get("hanzi") or (sentence_text(sby[t]) if t in sby else "")
            out.update(HAN_CHARS.findall(text or ""))
    return out


HAN_CHARS = re.compile(r"[\u3400-\u9fff]")


def item_signals(item_id, eby, sby, levels, known=frozenset()):
    """Las señales de una entrada o frase para el orden, cada una de 0 a 1: `everyday` (su tema y su función al
    hablar, por su `use`), `frequency` (la de la palabra; en una frase, la de su palabra más rara), `hsk` (lo básico,
    1) y `hanzi` (la parte de sus hanzi que ya conoce; sin nada estudiado, 0 para todo); además, su Zipf y su nivel.
    La fuente va aparte (`item_source`)."""
    table = everyday_table()
    it = eby.get(item_id) or sby.get(item_id) or {}
    is_sentence = item_id in sby
    level = level_of(item_id, eby, sby, levels) if it else None
    daily = (table.get("themes") or {}).get(it.get("theme"), table.get("default", 0.5))
    fn = table.get("functions") or {}
    if is_sentence and it.get("kind") == "formula":
        daily = max(daily, fn.get("formula", daily))
    elif not is_sentence:
        daily = max(daily, fn.get(it.get("kind"), 0), fn.get(pos_of(it) or "", 0))
    mods = use_modalities(it)
    daily *= (table.get("uses") or {}).get("say" if "say" in mods else "hear" if "hear" in mods else "read", 1.0)
    # Lo que entró como «lo básico de cada día» (el HSK 1 de la vida diaria que propuso el agente en el lote 022, las
    # funciones de conversación y los verbos del 023, lo básico por temas del 024) lleva al menos su valor (`basics`:
    # cada regla dice el número del lote y, si hace falta, el origen o la clase: `formula`, las funciones).
    src, basic_item = it.get("source") or {}, False
    for rule in table.get("basics") or []:
        if (str(src.get("batch") or "")[:3] == rule.get("batch") and rule.get("origin") in (None, src.get("origin"))
                and rule.get("kind") in (None, it.get("kind"))):
            daily, basic_item = max(daily, float(rule.get("value", 0.0))), True
    # Y las palabras de la rutina que viven en otro tema (洗澡 en «Cosas y actividades»): `core_words`.
    if (it.get("hanzi") or "") in (table.get("core_words") or {}):
        daily, basic_item = max(daily, float(table["core_words"][it["hanzi"]])), True
    floor = table.get("spoken_floor") or {}

    def spoken(z, lv):
        # wordfreq cuenta sobre todo texto escrito: lo de los niveles básicos nunca baja de su suelo (`spoken_floor`).
        return max(max(0.0, min(1.0, (z - FREQ_RARE) / (FREQ_COMMON - FREQ_RARE))), floor.get(str(lv), 0.0))

    if is_sentence:
        # Una frase, por la media de sus palabras: un nombre propio raro (马德里) no hunde una fórmula de cada día.
        words = [eby[g["ref"]] for g in it.get("segments", []) if g.get("ref") in eby
                 and eby[g["ref"]].get("kind") in ("word", "expression")]
        pairs = [(word_zipf(w.get("hanzi"), lv), lv) for w in words for lv in [level_of(w["id"], eby, sby, levels)]]
        z = min(p[0] for p in pairs) if pairs else word_zipf(sentence_text(it), level)
        freq = sum(spoken(*p) for p in pairs) / len(pairs) if pairs else spoken(z, level)
        text = sentence_text(it)
    elif it.get("kind") in ("word", "expression", "character", "component"):
        z, text = word_zipf(it.get("hanzi"), level), it.get("hanzi") or ""
        freq = spoken(z, level)
    else:                                        # estructuras, grupos, pronunciación: por su nivel
        z, text = FREQ_BY_LEVEL.get(level, FREQ_BY_LEVEL[None]), ""
        freq = spoken(z, level)
        pairs = []
    curve = table.get("hsk") or {}
    basic = lambda lv: float(curve.get(str(lv) if lv else "none", (7 - lv) / 6 if lv else 0.5))
    # Una frase, por la media de sus palabras también aquí: 别客气 no es de HSK 5 porque 客气 lo sea.
    hsk = sum(basic(p[1]) for p in pairs) / len(pairs) if is_sentence and pairs else basic(level)
    if basic_item:
        # Lo elegido como básico no se hunde porque wordfreq o la lista del HSK lo pongan alto (头疼, de HSK 6, en
        # 我头疼): su frecuencia y su nivel cuentan al menos `basics_floor`.
        floor_b = float(table.get("basics_floor", 0.0))
        freq, hsk = max(freq, floor_b), max(hsk, floor_b)
    chars = set(HAN_CHARS.findall(text))
    return {"everyday": max(0.0, min(EVERYDAY_MAX, daily)),
            "frequency": freq,
            "hsk": hsk,
            "hanzi": len(chars & known) / len(chars) if chars and known else 0.0,
            "zipf": z, "level": level}


def item_source(item_id, eby, sby, newest_class=None, w=None):
    """La fuente de una entrada o frase como señal de 0 a 1, por `source-order` (la primera, 1; la última, 0); lo de
    clase pierde hasta `order-class-recency` según los días desde la clase más reciente (`newest_class`)."""
    w = w or order_weights()
    it = eby.get(item_id) or sby.get(item_id) or {}
    src = it.get("source") or {}
    order = list(setting("source-order", SOURCE_ORDER))
    kind = source_kind(it)
    rank = order.index(kind) if kind in order else len(order) - 1
    value = 1 - rank / max(1, len(order) - 1)
    if kind == "class" and newest_class:
        day = str(src.get("with_class") or src.get("date") or "")[:10]
        try:
            age = (datetime.date.fromisoformat(newest_class) - datetime.date.fromisoformat(day)).days
        except ValueError:
            age = 0
        value -= w["recency"] * max(0.0, min(1.0, age / CLASS_AGE_DAYS))
    return value


def commonness(sig, w):
    """Lo común que es algo, de 0 a 1: su uso diario, su frecuencia y su nivel, con sus pesos (sin la fuente ni los
    hanzi conocidos)."""
    total = w["everyday"] + w["frequency"] + w["hsk"]
    return (w["everyday"] * sig["everyday"] + w["frequency"] * sig["frequency"] + w["hsk"] * sig["hsk"]) / (total or 1)


def item_score(sig, source, w):
    """La puntuación de una entrada o frase: su utilidad (las cuatro señales con sus pesos) más el peso de su fuente.
    Lo raro (`commonness` por debajo de `order-odd-below`) conserva solo `order-odd-class-keep` de ese peso; lo común
    (por encima de `order-common-above`), entero; en medio, en proporción."""
    total = w["everyday"] + w["frequency"] + w["hsk"] + w["hanzi"]
    useful = (w["everyday"] * sig["everyday"] + w["frequency"] * sig["frequency"] + w["hsk"] * sig["hsk"]
              + w["hanzi"] * sig["hanzi"]) / (total or 1)
    k, lo, hi = commonness(sig, w), w["odd_below"], w["common_above"]
    ramp = 1.0 if k >= hi else 0.0 if k <= lo or hi <= lo else (k - lo) / (hi - lo)
    keep = w["odd_keep"] + (1 - w["odd_keep"]) * ramp
    return useful + w["source"] * source * keep


def order_scores(entries, sentences, exercises, known=frozenset()):
    """{ejercicio: puntuación} para el orden de las nuevas: la de su objetivo menos útil (una tarjeta no sale antes que
    lo que pregunta). Con `everyday-first` apagado, solo la fuente y el nivel, como antes de la norma."""
    eby, sby, levels, w = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}, hsk_levels(), order_weights()
    dates = [str((it.get("source") or {}).get("date") or "")[:10] for it in entries + sentences
             if (it.get("source") or {}).get("origin") in CLASS_ORIGINS]
    newest = max((d for d in dates if re.match(r"\d{4}-\d\d-\d\d$", d)), default=None)
    cache, out = {}, {}
    for ex in exercises:
        vals = []
        for t in ex.get("targets") or []:
            if t not in cache:
                sig = item_signals(t, eby, sby, levels, known)
                src = item_source(t, eby, sby, newest, w)
                cache[t] = item_score(sig, src, w) if w["on"] else src + sig["hsk"]
            vals.append(cache[t])
        out[ex["id"]] = min(vals) if vals else 0.0
    return out


def everyday_order_warnings(entries, sentences, exercises, order, limit=None, most=5):
    """Avisos de «lo cotidiano primero»: en las próximas `limit` nuevas (`UPCOMING_NEW`), una palabra rara (poco
    frecuente y poco cotidiana: `commonness` por debajo de `order-odd-below`) que sale mientras palabras cotidianas
    (`order-common-above` o más) de un nivel inferior siguen esperando detrás (堂姐 antes que 早饭). Como mucho `most`."""
    limit = UPCOMING_NEW if limit is None else limit
    eby, sby, levels, w = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}, hsk_levels(), order_weights()
    first = {}
    for ex in exercises:
        if ex["id"] in order:
            for t in ex.get("targets") or []:
                if (eby.get(t) or {}).get("kind") in ("word", "expression"):
                    first[t] = min(first.get(t, 10 ** 9), order[ex["id"]])
    sig = {t: item_signals(t, eby, sby, levels) for t in first}
    rare = sorted((p, t) for t, p in first.items() if p < limit and commonness(sig[t], w) < w["odd_below"])
    basics = [(p, t) for t, p in first.items() if commonness(sig[t], w) >= w["common_above"]]
    out = []
    for p, t in rare:
        lv = sig[t]["level"] or 7
        late = sorted((q, b) for q, b in basics if q > p and (sig[b]["level"] or 7) < lv)
        if late:
            names = "、".join(f"{eby[b]['hanzi']} ({q + 1})" for q, b in late[:4])
            out.append(f"lo cotidiano primero: {eby[t]['hanzi']} {eby[t].get('pinyin', '')}, rara, sale la {p + 1}.ª "
                       f"de las nuevas, antes que {len(late)} palabra(s) cotidiana(s) de nivel inferior que aún "
                       f"esperan: {names}")
        if len(out) >= most:
            break
    return out


def prompt_words_finder(entries):
    """Función que da las palabras del mazo escritas en la consigna de una tarjeta (texto y opciones): también son
    contexto que se ve, aunque no estén en `context` (我都喜欢 y 我什么都喜欢 en un matiz de 都). Se toma siempre la
    palabra más larga que encaje; un hanzi con varias entradas (得 de / děi) no cuenta, para no adelantar la que no es."""
    by_hz = {}
    for e in entries:
        if e.get("kind") in ("word", "expression") and e.get("use") != "drop" and e.get("hanzi"):
            by_hz.setdefault(e["hanzi"], []).append(e["id"])
    longest = max((len(h) for h in by_hz), default=1)

    def words(ex):
        p = ex.get("prompt") or {}
        found = []
        for text in [p.get("text") or ""] + list(p.get("options") or []):
            for m in HAN.finditer(text):
                run, i = m.group(0), 0
                while i < len(run):
                    for n in range(min(longest, len(run) - i), 0, -1):
                        ids = by_hz.get(run[i:i + n])
                        if ids:
                            if len(ids) == 1:
                                found.append(ids[0])
                            i += n
                            break
                    else:
                        i += 1
        return found
    return words


# Tarjetas que enseñan escrito su contexto en el anverso (la frase del hueco, lo que compara un matiz…). En las de oír
# y en las de decir una frase, el contexto son las palabras que suenan o que hay que decir, no algo que se lee: ver una
# frase antes que sus palabras es lo normal (las frases, desde el principio; docs/goal.md).
CONTEXT_SHOWN = {"cloze", "nuance", "pattern", "contrast", "read", "comprehension", "charsound", "components"}


def shown_context(ex, prompt_words=None):
    """Las palabras que una tarjeta enseña escritas en el anverso: su `context` si es de las que lo muestran
    (`CONTEXT_SHOWN`), el material de construir (`words`) y las palabras del mazo escritas en la consigna."""
    shown = list(ex.get("context", [])) if ex.get("type") in CONTEXT_SHOWN else []
    return [c for c in shown + list(ex.get("words", [])) + (prompt_words(ex) if prompt_words else [])
            if c not in ex.get("targets", [])]


def context_first(order, xby, needs=None):
    """El contexto antes que la tarjeta (YAGO, lote 013: le salió 我都喜欢 / 我什么都喜欢 sin haber visto nunca 喜欢):
    si una tarjeta enseña en su pregunta una palabra (`context`) de la que aún no ha salido ninguna tarjeta, la primera
    de esa palabra (la de su paso más temprano: leer antes que oír, oír antes que decir) se adelanta justo delante. Solo
    se adelanta, nunca se retrasa nada, así que lo de clase sigue delante y los pasos de una palabra, en su orden. Una
    palabra sin tarjetas nuevas (ya vista, o sin tarjetas) no hace esperar a nadie."""
    pos = {x: i for i, x in enumerate(order)}
    first = {}                                   # entrada → su tarjeta nueva de paso más temprano
    for x in order:
        ex = xby[x]
        rank = (STAGE.get(ex.get("type"), 1), pos[x])
        for t in ex.get("targets", []):
            if t not in first or rank < (STAGE.get(xby[first[t]].get("type"), 1), pos[first[t]]):
                first[t] = x
    out, done, busy, seen = [], set(), set(), set()

    def place(x):
        if x in done or x in busy:
            return
        busy.add(x)
        for c in (needs or {}).get(x, []):
            fc = first.get(c)
            if fc and c not in seen and fc != x:
                place(fc)                        # y antes, el contexto de esa palabra, si lo tiene
        busy.discard(x)
        done.add(x)
        out.append(x)
        seen.update(xby[x].get("targets", []))

    for x in order:
        place(x)
    return out


# Las fuentes de lo que entra (`source-order`), una señal del orden de las nuevas (`item_source`): «class» es lo de
# clase, «own-notes» lo que entró por sus notas o sus reviews, «agent» lo que el agente añadió por su cuenta.
SOURCE_ORDER = ["class", "own-notes", "agent"]
SOURCE_OF_ORIGIN = {"class": "class", "class-audio": "class", "inbox": "own-notes", "review": "own-notes",
                    "gaps": "agent", "attic": "agent"}


def source_kind(item):
    """La fuente de una entrada o frase (SOURCE_ORDER): de clase si su origen es de clase o va ligada a una clase
    (`with_class`); sin origen conocido, con sus notas."""
    src = item.get("source") or {}
    if src.get("origin") in CLASS_ORIGINS or src.get("with_class"):
        return "class"
    return SOURCE_OF_ORIGIN.get(src.get("origin"), "own-notes")


def class_queues(recent, backlog, share):
    """Junta dos colas (listas de bloques de ids ya mezclados) en una: en cada posición sale la que va por debajo de
    su parte (`share` para la primera, el resto para la segunda), saltando lo que la otra ya sacó. Lo usa lo ya visto
    (`met-first-order`), que sale junto a lo demás en su parte."""
    a = [x for blk in recent for x in blk]
    b = [x for blk in backlog for x in blk]
    out, seen, i, j, na, nb = [], set(), 0, 0, 0, 0
    while True:
        while i < len(a) and a[i] in seen:
            i += 1
        while j < len(b) and b[j] in seen:
            j += 1
        if i >= len(a) and j >= len(b):
            return out
        take_recent = j >= len(b) or (i < len(a) and na * (1 - share) <= nb * share)
        x = a[i] if take_recent else b[j]
        out.append(x)
        seen.add(x)
        if take_recent:
            na += 1
        else:
            nb += 1


CLASS_ORIGINS = {"class", "class-audio"}   # source.origin de lo que viene de clase: diapositivas, deberes, apuntes


def class_date(ex, eby, sby):
    """Fecha de la clase de la que sale una tarjeta (la más antigua de sus objetivos de clase), o None si ninguno
    viene de clase."""
    found = [str((it.get("source") or {}).get("date") or (it.get("source") or {}).get("batch", "")[4:14])
             for t in ex.get("targets", []) if (it := eby.get(t) or sby.get(t))
             and (it.get("source") or {}).get("origin") in CLASS_ORIGINS]
    # Lo que no es de clase pero va muy ligado a algo de una clase (lo pidió YAGO en el review), sale con esa clase.
    found += [str(it["source"]["with_class"]) for t in ex.get("targets", []) if (it := eby.get(t) or sby.get(t))
              and (it.get("source") or {}).get("with_class")]
    return min(found) if found else None


# Lo ya visto, antes (interruptor `met-first-order`; YAGO, 2026-12-04, al ver que iba muy por delante del mazo): una
# palabra o frase que ya le salió en tarjetas que estudió, sin haber estudiado aún una suya, sale delante: `MET_SHARE` de lo que no es de clase.
MET_FIRST_ORDER = True
MET_SHARE = 0.3           # de cada 10 nuevas de la parte delantera, 3 de lo ya visto y 7 de lo de clase


def studied_in(snap):
    """Ejercicios estudiados según una foto de `progress_snapshot`: alguna tarjeta con respuestas de verdad en el
    historial que hoy no es nueva (una nueva con repasos viejos perdió su programación: no cuenta como estudiada)."""
    return {s["ex"] for s in (snap or {}).get("cards", {}).values()
            if s.get("ex") and s.get("type") not in (None, 0) and ((s.get("hist") or {}).get("answers") or 0) > 0}


def met_items(entries, sentences, exercises, studied):
    """Entradas y frases que ya vio en tarjetas estudiadas (`studied`, ids de ejercicio) y que aún no tienen una
    estudiada propia: los objetivos y el `context` de esas tarjetas, las frases que enseñan (la suya, `sentence`, y
    los ejemplos del reverso, `examples_for`) y las palabras (`ref` de sus segmentos) de cada frase de esas. Menos todo
    lo que es objetivo de alguna tarjeta estudiada."""
    eby, sby = {e["id"]: e for e in entries}, {x["id"]: x for x in sentences}
    xby = {x["id"]: x for x in exercises}
    seen, own = set(), set()
    for xid in studied:
        ex = xby.get(xid)
        if not ex:
            continue
        own.update(ex.get("targets", []))
        shown = list(ex.get("targets", [])) + list(ex.get("context", [])) + examples_for(ex, sby, eby)
        if ex.get("sentence"):
            shown.append(ex["sentence"])
        for it in shown:
            seen.add(it)
            seen.update(g["ref"] for g in (sby.get(it) or {}).get("segments", []) if g.get("ref"))
    return {i for i in seen - own if i in eby or i in sby}


CHAIN = {"read", "listen", "tones", "produce", "derive", "cloze", "speak"}   # los pasos de una entrada, en orden STAGE
STREAM_RUN = 2          # tarjetas seguidas de una misma cola, como mucho, si otra tiene algo listo
STREAM_LOOKAHEAD = 40   # si la siguiente de una cola espera a un paso anterior, puede salir otra de las 40 siguientes


PRON_SHARE = 0.1        # la cola de pronunciación sale como si fuera, al menos, una décima parte del nivel
# Oír, menos a menudo (YAGO, review 010: «no puede haber tantas»): su cola sale como si fuera más pequeña, así que en
# cada tramo hay menos de oír y lo que sobra queda al final del bloque, sin borrar nada.
STREAM_WEIGHT = {"oír": 0.6}


def stream_of(ex):
    """La cola de una tarjeta al mezclar: las de pronunciación (objetivo `p.`) aparte; las demás, por `skill_of`."""
    return "pron" if any(t.startswith("p.") for t in ex.get("targets", [])) else skill_of(ex)


def interleave_streams(cards, key, gap=STAGE_GAP, needs=None):
    """Ids de `cards` en orden mezclado: una cola por `skill_of`, cada una ordenada por `key`; en cada paso sale la
    cola que menos ha avanzado en proporción. De ella, la primera tarjeta (entre las `STREAM_LOOKAHEAD` siguientes) que
    no espera a un paso anterior de su entrada (`CHAIN`: leer, oír, tonos, decir) sin colocar o colocado hace menos de
    `gap` posiciones; si en esa cola no hay ninguna, prueba la siguiente cola; si en ninguna, la más retrasada. Los
    contrastes, matices y demás no esperan a los pasos de una entrada; pero dos contrastes de un mismo grupo (妈 / 吗 /
    马, uno por miembro) tampoco salen a menos de `gap` posiciones el uno del otro (review 013: se ven iguales y
    parece que la misma tarjeta vuelve cada día)."""
    streams = {}
    for ex in sorted(cards, key=key):
        streams.setdefault(stream_of(ex), []).append(ex)
    stages = {}                                  # objetivo → [(paso, id)] de los pasos de la cadena
    for ex in cards:
        if ex.get("type") in CHAIN:
            for t in ex.get("targets", []):
                stages.setdefault(t, []).append((STAGE[ex["type"]], ex["id"]))
    placed, out, total = {}, [], len(cards)
    # El contexto que se ve (`needs`, id → palabras): una tarjeta espera a que haya salido alguna de cada palabra
    # que enseña escrita, si esa palabra tiene tarjetas en este mismo tramo; mientras, sale otra.
    in_pool = {t for ex in cards for t in ex.get("targets", [])}
    seen = set()
    sibling = lambda ex: ex.get("group") if ex.get("type") == "contrast" else None
    group_at = {}                                # grupo de contraste → posición de su última tarjeta colocada

    def too_close(ex):
        g = sibling(ex)
        return bool(g) and g in group_at and len(out) - group_at[g] < gap

    def missing(ex):
        return [c for c in (needs or {}).get(ex["id"], []) if c in in_pool and c not in seen]

    def ready(ex):
        if missing(ex) or too_close(ex):
            return False
        if ex.get("type") not in CHAIN:
            return True
        st = STAGE[ex["type"]]
        return all(not (s2 < st and (other not in placed or len(out) - placed[other] < gap))
                   for t in ex.get("targets", []) for s2, other in stages.get(t, []))
    def wait(ex):
        st = STAGE.get(ex.get("type"), 1)
        chain = max([0] + [(gap - (len(out) - placed[o])) if o in placed else 10 ** 6
                           for t in ex.get("targets", []) for s2, o in stages.get(t, []) if s2 < st]) \
            if ex.get("type") in CHAIN else 0
        near = (gap - (len(out) - group_at[sibling(ex)])) if too_close(ex) else 0
        return 10 ** 5 * len(missing(ex)) + chain + near
    size = {k: len(v) for k, v in streams.items()}
    # Peso de cada cola: su tamaño; la de pronunciación, al menos PRON_SHARE del total, para que lo básico de cómo
    # suena salga repartido al principio del nivel y no al final, ni todo junto.
    weight = {k: max(n, PRON_SHARE * total) if k == "pron" else n * STREAM_WEIGHT.get(k, 1) for k, n in size.items()}
    last, run = None, 0
    while len(out) < total:
        live = sorted((k for k in streams if streams[k]),
                      key=lambda k: ((size[k] - len(streams[k]) + 0.5) / weight[k], k))
        # Una cola que esperaba no recupera de golpe: como mucho STREAM_RUN seguidas si otra tiene algo listo.
        if run >= STREAM_RUN:
            live = [k for k in live if k != last] + [k for k in live if k == last]
        pick = None
        for k in live:
            i = next((i for i, ex in enumerate(streams[k][:STREAM_LOOKAHEAD]) if ready(ex)), None)
            if i is not None:
                pick = (k, i)
                break
        if pick is None:
            # Nada listo: la tarjeta a la que menos le falta para estarlo (antes que romper el orden de sus pasos).
            pick = min(((k, i) for k in live for i in range(min(len(streams[k]), STREAM_LOOKAHEAD))),
                       key=lambda ki: wait(streams[ki[0]][ki[1]]))
        k, i = pick
        run = run + 1 if k == last else 1
        last = k
        ex = streams[k].pop(i)
        placed[ex["id"]] = len(out)
        if sibling(ex):
            group_at[sibling(ex)] = len(out)
        out.append(ex["id"])
        seen.update(ex.get("targets", []))
    return out


def our_decks():
    return [d for d in anki_request("deckNames") if d == DECK_NAME or d.startswith(DECK_NAME + "::")]


def sync_templates():
    """El importador no siempre actualiza plantillas de un tipo de nota existente: se fuerzan."""
    for name, front, back in ((MODEL_TYPED_NAME, FRONT_TYPED, BACK), (MODEL_SELF_NAME, FRONT_SELF, BACK_SELF)):
        anki_request("updateModelTemplates", model={"name": name, "templates": {"Tarjeta": {"Front": front, "Back": back}}})
        anki_request("updateModelStyling", model={"name": name, "css": CSS})


def ensure_limits():
    """Preset propio con los límites diarios; nunca se modifica el preset que usan otros mazos."""
    decks = our_decks()
    confs = {d: anki_request("getDeckConfig", deck=d) for d in decks}
    ours = next((c["id"] for c in confs.values() if c.get("name") == DECK_PRESET), None)
    if ours is None:
        ours = anki_request("cloneDeckConfigId", name=DECK_PRESET, cloneFrom=confs[DECK_NAME]["id"])
    anki_request("setDeckConfigId", decks=decks, configId=ours)
    conf = anki_request("getDeckConfig", deck=DECK_NAME)
    want = {("new", "perDay"): NEW_PER_DAY, ("rev", "perDay"): REVIEWS_PER_DAY,
            ("new", "delays"): LEARN_STEPS, ("lapse", "delays"): RELEARN_STEPS,
            ("new", "ints"): [GRADUATING_DAYS, EASY_DAYS, 0], ("lapse", "minInt"): LAPSE_MIN_DAYS}
    # Las nuevas salen en el orden que fija reorder_new (nivel, tema, hermanas separadas): recoger por la posición
    # más baja (gather 1) y no reordenar después (sort 1, NO_SORT). Al azar (3 y 4), Anki mezclaría niveles e ignoraría ese orden.
    top = {"newGatherPriority": NEW_GATHER_LOWEST_POSITION, "newSortOrder": NEW_SORT_NONE,
           "newMix": REVIEWS_BEFORE_NEW, "reviewOrder": REVIEW_ORDER_AT_RISK_FIRST,
           "desiredRetention": DESIRED_RETENTION}
    if any(conf.get(a, {}).get(b) != v for (a, b), v in want.items()) or any(conf.get(k) != v for k, v in top.items()):
        for (a, b), v in want.items():
            conf.setdefault(a, {})[b] = v
        conf.update(top)
        anki_request("saveDeckConfig", config=conf)
    steps = lambda s: " ".join(f"{m:g} min" for m in s)
    return (f"{NEW_PER_DAY} nuevas y {REVIEWS_PER_DAY} repasos al día; pasos {steps(LEARN_STEPS)}, al fallar "
            f"{steps(RELEARN_STEPS)}; gradúa a {GRADUATING_DAYS} d (fácil {EASY_DAYS} d); repasos primero "
            f"(preset «{DECK_PRESET}»)")


NEW_DUE_GAP = 100          # hueco entre posiciones de nuevas al renumerar: lo nuevo cabe sin desplazar lo que ya está
NEW_DUE_MAX = 900_000      # Anki corrige las posiciones de nuevas por encima de 1 000 000 (Comprobar base de datos)


def new_due_plan(dues):
    """Qué nuevas mover y a qué posición. `dues`: la posición actual de cada nueva, en el orden deseado. Devuelve
    {índice: posición nueva} tocando lo mínimo: se quedan quietas las que ya están en buen orden entre sí (la
    subsecuencia creciente más larga) y las demás se colocan en los huecos entre sus vecinas. Solo si algún hueco
    no tiene sitio se renumera todo, con `NEW_DUE_GAP` entre posiciones, para que los lotes siguientes quepan.
    Mover una nueva la marca como modificada, y al sincronizar gana la versión modificada más tarde: si el móvil la
    estaba aprendiendo sin haber sincronizado, perdería ese progreso (lote 008). Por eso se toca lo menos posible."""
    import bisect
    n = len(dues)
    if not n:
        return {}
    # Subsecuencia estrictamente creciente más larga; a igualdad, la que conserva las primeras de la cola (las que
    # se están estudiando). starts[i]: la más larga que empieza en i, calculada de atrás adelante (O(n log n)).
    tails, starts = [], [0] * n
    for i in range(n - 1, -1, -1):
        k = bisect.bisect_left(tails, -dues[i])
        if k == len(tails):
            tails.append(-dues[i])
        else:
            tails[k] = -dues[i]
        starts[i] = k + 1
    keep, need, last = set(), len(tails), None
    for i in range(n):
        if need and starts[i] == need and (last is None or dues[i] > last):
            keep.add(i)
            need, last = need - 1, dues[i]
    plan, run = {}, []
    lo = 0
    for i in range(n + 1):
        if i < n and i not in keep:
            run.append(i)
            continue
        if run:
            hi = dues[i] if i < n else None
            if hi is None:                       # al final: detrás de la última, con hueco
                vals = [lo + NEW_DUE_GAP * (j + 1) for j in range(len(run))]
                ok = vals[-1] <= NEW_DUE_MAX
            else:
                ok = hi - lo - 1 >= len(run)
                vals = [lo + (j + 1) * (hi - lo) // (len(run) + 1) for j in range(len(run))] if ok else []
            if not ok:
                gap = max(1, min(NEW_DUE_GAP, NEW_DUE_MAX // (n + 1)))
                return {k: (k + 1) * gap for k in range(n) if dues[k] != (k + 1) * gap}
            plan.update(zip(run, vals))
            run = []
        if i < n:
            lo = dues[i]
    return plan


def reorder_new(order_for):
    """Coloca las nuevas en el orden de `new_card_order`, moviendo solo las que están fuera de su sitio.
    `order_for(pending)` da ese orden calculado solo sobre las que siguen nuevas en Anki: la mezcla es de lo que
    queda por estudiar, no de lo ya visto."""
    cards = anki_request("findCards", query=f'"deck:{DECK_NAME}" is:new')
    if not cards:
        return 0
    info = anki_request("cardsInfo", cards=cards)
    order = order_for({c["fields"].get("ExerciseID", {}).get("value") for c in info})
    placed = sorted((pos, c["cardId"], c["due"]) for c in info
                    if (pos := order.get(c["fields"].get("ExerciseID", {}).get("value"))) is not None)
    plan = new_due_plan([due for _, _, due in placed])
    moves = [(placed[k][1], due) for k, due in sorted(plan.items())]
    return reposition_new_cards(moves) if moves else 0


# AnkiConnect (its October 2026 rewrite) refuses to change a card's position, «Use native scheduling commands for
# protected state», and has no reposition action: from then on `push` said it had placed the new cards and nothing
# moved (found 2026-11-01; 351 new cards sat at position 0, ahead of all). The positions go to an add-on of this
# repository instead (tools/anki-order), which sets them with Anki's own code, only for new cards of this deck.
ORDER_ADDON = Path(os.environ.get("APPDATA", "")) / "Anki2" / "addons21" / "chino_practico_order"
ORDER_WAIT = 60   # seconds for the add-on's answer


def reposition_new_cards(moves):
    """Hands [(card id, position)] to the add-on and waits for its answer: how many it placed. RuntimeError if the
    add-on is missing, does not answer, or refuses a card (only new cards of this deck are ever touched)."""
    import uuid
    folder = ORDER_ADDON / "user_files"
    if not (ORDER_ADDON / "__init__.py").is_file():
        raise RuntimeError(f"falta el complemento de orden de nuevas: copiar tools/anki-order a {ORDER_ADDON} "
                           "y reiniciar Anki")
    folder.mkdir(exist_ok=True)
    request, answer, token = folder / "request.json", folder / "answer.json", uuid.uuid4().hex
    answer.unlink(missing_ok=True)
    tmp = folder / "request.json.tmp"
    tmp.write_text(json.dumps({"token": token, "deck": DECK_NAME, "moves": [[int(c), int(p)] for c, p in moves]}),
                   encoding="utf-8")
    tmp.replace(request)
    deadline = time.time() + ORDER_WAIT
    while time.time() < deadline:
        if answer.is_file():
            try:
                got = json.loads(answer.read_text(encoding="utf-8"))
            except ValueError:
                time.sleep(0.3)
                continue
            if got.get("token") == token:
                answer.unlink(missing_ok=True)
                if got.get("refused"):
                    raise RuntimeError(f"el complemento rechazó {len(got['refused'])} tarjeta(s): {got['refused'][:3]}")
                return got.get("changed", got.get("moved", 0))
        time.sleep(0.5)
    request.unlink(missing_ok=True)
    raise RuntimeError(f"el complemento de orden de nuevas no respondió en {ORDER_WAIT} s (¿Anki se reinició tras "
                       "instalarlo?)")


def anki_multi(actions):
    """Several AnkiConnect actions at once, 200 by 200; RuntimeError if any of them failed (a «multi» answers each
    action apart and never fails as a whole: a refused one went unnoticed)."""
    for i in range(0, len(actions), 200):
        out = anki_request("multi", actions=actions[i:i + 200]) or []
        bad = [r for r in out if (isinstance(r, dict) and r.get("error")) or r is False or r == [False]]
        if bad:
            raise RuntimeError(f"AnkiConnect rechazó {len(bad)} de {len(out)}: {bad[0]}")


def reset_progress():
    """Fase de pruebas: todas las tarjetas del mazo vuelven a nuevas, con repasos y fallos a 0.
    Solo este mazo. El registro de repasos de Anki (estadísticas) no se borra."""
    cards = anki_request("findCards", query=f'"deck:{DECK_NAME}"')
    if not cards:
        return 0
    anki_request("forgetCards", cards=cards)
    anki_multi([{"action": "setSpecificValueOfCard",
                 "params": {"card": c, "keys": ["reps", "lapses"], "newValues": [0, 0], "warning_check": True}}
                for c in cards])
    return len(cards)


def place_by_theme(exercises):
    """Mueve cada tarjeta al subdeck de su tema (conserva el progreso), también las de este mazo que hayan acabado
    fuera de él, y borra los subdecks propios que queden vacíos y no sean de ningún tema. Nunca toca otras notas."""
    entries, sentences, _ = load()
    eby, sby, themes, levels = {e["id"]: e for e in entries}, {x["id"]: x for x in sentences}, load_themes(), hsk_levels()
    want = {ex["id"]: deck_name(exercise_level(ex, eby, sby, levels), ex["theme"], themes) for ex in exercises}
    names = {v: v for v in want.values()}
    cards = anki_request("findCards", query=f'"deck:{DECK_NAME}"')
    # Our cards that ended up outside the deck (e.g. in the default deck) come back too; filtered decks are left alone.
    cards += anki_request("findCards", query=f'(note:"{MODEL_TYPED_NAME}" OR note:"{MODEL_SELF_NAME}") '
                                             f'-"deck:{DECK_NAME}" -deck:filtered')
    info = anki_request("cardsInfo", cards=cards) if cards else []
    moves = {}
    for c in info:
        target = want.get(c["fields"].get("ExerciseID", {}).get("value"))
        if target and c["deckName"] != target:
            moves.setdefault(target, []).append(c["cardId"])
    for deck, ids in moves.items():
        anki_request("changeDeck", cards=ids, deck=deck)
    removed = []
    for d in our_decks():
        if d == DECK_NAME or d in names.values():
            continue
        if any(x.startswith(d + "::") for x in our_decks()):
            continue
        if not anki_request("findCards", query=f'"deck:{d}"'):      # vacío: comprobado justo antes
            anki_request("deleteDecks", decks=[d], cardsToo=True)
            removed.append(d)
    return sum(len(v) for v in moves.values()), removed


def orphans(exercises, prune, force=False):
    notes = anki_request("findNotes", query=f'"deck:{DECK_NAME}"')
    info = anki_request("notesInfo", notes=notes) if notes else []
    ids = {ex["id"] for ex in exercises}
    lost = [n for n in info if n["modelName"] in (MODEL_TYPED_NAME, MODEL_SELF_NAME)
            and n["fields"]["ExerciseID"]["value"] not in ids]
    for n in lost:
        print(f"  huérfana: {n['fields']['ExerciseID']['value']}")
    # Una huérfana con repasos de verdad en el historial no se borra nunca sola, aunque hoy parezca nueva: pudo perder su
    # progreso al sincronizar (lote 012: 请问你叫什么名字 parecía sin estudiar y tenía dos repasos). Se avisa y se queda.
    if lost and prune:
        cards = {c: n["noteId"] for n in lost for c in n.get("cards", [n["noteId"]])}
        revs = anki_request("getReviewsOfCards", cards=list(cards)) or {}
        studied = {cards[int(c)] for c, rs in revs.items() if any(r.get("type") in (0, 1, 2, 3) and r.get("ease", 0) > 0
                                                                  for r in rs or [])}
        for n in lost:
            if n["noteId"] in studied:
                print(f"  con repasos en el historial, no se borra: {n['fields']['ExerciseID']['value']}")
        lost = [n for n in lost if n["noteId"] not in studied]
    if lost and prune and len(lost) > PRUNE_MAX and not force:
        print(f"{len(lost)} huérfanas son muchas (más de {PRUNE_MAX}): no borro nada. Si es intencionado, repetir con "
              "--prune --force. Si no, algo ha cambiado IDs: revisar `check` antes.")
    elif lost and prune:
        anki_request("deleteNotes", notes=[n["noteId"] for n in lost])
        print(f"Borradas {len(lost)} nota(s) huérfana(s).")
    elif lost:
        print(f"{len(lost)} nota(s) del mazo ya no existen en 3-data/. Revisar y repetir con --prune para borrarlas.")


# ---------------------------------------------------------------- el progreso no se pierde
#
# `push` fotografía la programación de cada tarjeta del mazo antes de importar y otra vez antes de sincronizar con
# AnkiWeb. Si una tarjeta estudiada volvió a nueva, perdió su intervalo o desapareció, la devuelve a como estaba y, si
# no puede, se para SIN sincronizar: lo dañado se queda en el ordenador y AnkiWeb y el móvil siguen intactos. Antes
# de tocar nada guarda una copia: la colección entera si Anki estaba cerrado, o el mazo con su progreso si estaba
# abierto. Todo va a `private/progress/` (solo local).

PROGRESS_DIR = ROOT / "private" / "progress"
ANKI_PROFILE_DIR = Path(os.environ.get("APPDATA", "")) / "Anki2" / os.environ.get("ANKI_PROFILE", "User 1")
CARD_NEW, CARD_LEARN, CARD_REVIEW, CARD_RELEARN = 0, 1, 2, 3
REVLOG_MANUAL = 4             # tipo del registro de repasos para un cambio sin respuesta (olvidar, fecha a mano)
SCHED_KEYS = ("type", "due", "interval", "factor", "reps", "lapses")
SNAPSHOT_FIELDS = ["cardId", "note", "ord", "type", "queue", "due", "interval", "factor", "reps", "lapses", "left",
                   "mod", "deckName", "modelName", "fields"]   # sin question/answer: cardsInfo no renderiza nada
SM2_EASE_MIN = 1300           # AnkiConnect rechaza una facilidad por debajo (con FSRS la facilidad queda a 0)


def card_state(info):
    """La programación de una tarjeta según cardsInfo, sin su texto."""
    return {"card": int(info["cardId"]), "note": info.get("note"), "model": info.get("modelName"),
            "ex": ((info.get("fields") or {}).get("ExerciseID") or {}).get("value"), "ord": info.get("ord", 0),
            "deck": info.get("deckName"),
            **{k: info.get(k) for k in ("type", "queue", "due", "interval", "factor", "reps", "lapses", "left", "mod")}}


def history_facts(reviews):
    """Lo que el registro de repasos dice de una tarjeta: cuántas respuestas reales tiene, la última, y si después
    hubo un reinicio registrado (olvidar: tipo 4 con intervalo 0)."""
    reviews = reviews or []
    answers = [r for r in reviews if r.get("type", 0) < REVLOG_MANUAL and r.get("ease", 0) > 0]
    last = max(answers, key=lambda r: r["id"]) if answers else None
    forgotten = bool(last) and any(r.get("type") == REVLOG_MANUAL and r.get("ivl") == 0 and r["id"] > last["id"]
                                   for r in reviews)
    return {"answers": len(answers), "forgotten": forgotten,
            "last": {k: last.get(k) for k in ("id", "ivl", "factor", "type", "ease")} if last else None}


def anki_today():
    """El número de hoy en el planificador de Anki: el `due` de un repaso que vence hoy. AnkiConnect no lo da y hace
    falta para devolver una fecha; se deduce de una tarjeta que vence cerca (solo lectura). None si no hay ninguna."""
    for d in sorted(range(-30, 31), key=abs):          # casi siempre basta la primera: algo vence hoy
        found = anki_request("findCards", query=f"is:review -is:learn -is:suspended prop:due={d}")
        if found:
            info = anki_request("cardsInfo", cards=found[:1], fields=["due"])
            if info and info[0].get("due") is not None:
                return int(info[0]["due"]) - d
    return None


def progress_snapshot():
    """Foto de la programación de cada tarjeta de este mazo (y de nuestras notas que hayan quedado fuera) con su
    registro de repasos. Solo lectura."""
    cards = anki_request("findCards", query=f'"deck:{DECK_NAME}"') or []
    cards += anki_request("findCards", query=f'(note:"{MODEL_TYPED_NAME}" OR note:"{MODEL_SELF_NAME}") '
                                             f'-"deck:{DECK_NAME}"') or []
    cards = sorted(set(cards))
    info = [i for i in anki_request("cardsInfo", cards=cards, fields=SNAPSHOT_FIELDS) if i] if cards else []
    revs = (anki_request("getReviewsOfCards", cards=cards) or {}) if cards else {}
    states = {}
    for i in info:
        s = card_state(i)
        s["hist"] = history_facts(revs.get(str(s["card"])) or revs.get(s["card"]))
        states[str(s["card"])] = s
    return {"taken": datetime.datetime.now().isoformat(timespec="seconds"), "today": anki_today(), "cards": states}


def save_snapshot(snap, stamp, name):
    PROGRESS_DIR.mkdir(parents=True, exist_ok=True)
    path = PROGRESS_DIR / f"{stamp}-{name}.json"
    path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    return path


def has_progress(s):
    """Una tarjeta con algo que perder: no es nueva. (Una nueva con repasos ya perdió su programación antes; su
    historial está en el registro, que solo crece.)"""
    return s.get("type") not in (None, CARD_NEW)


def progress_regressions(before, after):
    """Tarjetas que tenían progreso en `before` y en `after` lo han perdido: borradas, vueltas a nuevas o con otra
    programación sin haberse repasado entre medias. Lista de {card, ex, what, before, after}."""
    out = []
    for cid, b in before["cards"].items():
        if not has_progress(b):
            continue
        a = after["cards"].get(cid)
        if a is None:
            what = "missing"
        elif (a.get("reps") or 0) > (b.get("reps") or 0):
            continue                                    # repasada entre medias: su estado nuevo es legítimo
        elif a.get("type") == CARD_NEW:
            what = "reset"
        elif any(a.get(k) != b.get(k) for k in SCHED_KEYS):
            what = "changed"
        else:
            continue
        out.append({"card": int(cid), "ex": b.get("ex"), "what": what, "before": b, "after": a})
    return out


def restore_actions(b, card, today):
    """Llamadas de AnkiConnect que dejan la tarjeta `card` con la programación `b` (la de antes, o la de la tarjeta
    vieja al trasladar). Devuelve (acciones, None) o (None, por qué no se puede). Con esta versión de AnkiConnect el
    tipo, la cola y la fecha no se escriben a mano («Use native scheduling commands for protected state»): la fecha se
    pone con setDueDate (que la convierte en repaso y deja una línea en el registro) y el intervalo, la facilidad, los
    repasos y los fallos con setSpecificValueOfCard."""
    if b.get("type") == CARD_LEARN:
        return None, "estaba en sus pasos de minutos: Anki no deja ponerla a mitad de paso"
    if b.get("type") not in (CARD_REVIEW, CARD_RELEARN):
        return None, "no tenía programación que devolver"
    if today is None:
        return None, "no sé qué día es en Anki (ningún repaso vence cerca)"
    days = max(0, int(b["due"]) - today) if b["type"] == CARD_REVIEW else 0   # reaprendiendo: vuelve hoy
    keys, values = ["ivl", "reps", "lapses"], [max(1, int(b.get("interval") or 1)), int(b.get("reps") or 0),
                                               int(b.get("lapses") or 0)]
    if (b.get("factor") or 0) >= SM2_EASE_MIN:
        keys.append("factor")
        values.append(int(b["factor"]))
    return [{"action": "setDueDate", "params": {"cards": [card], "days": str(days)}},
            {"action": "setSpecificValueOfCard",
             "params": {"card": card, "keys": keys, "newValues": values, "warning_check": True}}], None


def restore_progress(regressions, today):
    """Devuelve a su programación las tarjetas que la perdieron. (restauradas, [(reg, por qué no)])."""
    done, impossible = [], []
    for reg in regressions:
        if reg["after"] is None:
            impossible.append((reg, "borrada: solo vuelve desde la copia de seguridad"))
            continue
        actions, why = restore_actions(reg["before"], reg["card"], today)
        if not actions:
            impossible.append((reg, why))
            continue
        try:
            for a in actions:
                out = anki_request(a["action"], **a["params"])
                if a["action"] == "setSpecificValueOfCard" and out not in ([True], True):
                    raise RuntimeError(f"setSpecificValueOfCard respondió {out}")
            done.append(reg)
        except RuntimeError as e:
            impossible.append((reg, f"AnkiConnect: {e}"))
    return done, impossible


def apkg_contents(path):
    """Tipos de nota y notas de un .apkg (genanki lo escribe como una colección SQLite dentro del zip). Devuelve
    ({nombre: {"id", "fields", "templates"}}, {ExerciseID: {"guid", "model"}})."""
    import sqlite3
    import tempfile
    import zipfile
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(path) as z:
            z.extract("collection.anki2", tmp)
        db = sqlite3.connect(os.path.join(tmp, "collection.anki2"))
        try:
            raw = json.loads(db.execute("select models from col").fetchone()[0])
            rows = db.execute("select guid, mid, flds from notes").fetchall()
        finally:
            db.close()
    models = {m["name"]: {"id": int(mid), "fields": [f["name"] for f in sorted(m["flds"], key=lambda f: f["ord"])],
                          "templates": [t["name"] for t in sorted(m["tmpls"], key=lambda t: t["ord"])]}
              for mid, m in raw.items()}
    by_id = {v["id"]: k for k, v in models.items()}
    return models, {flds.split("\x1f")[0]: {"guid": guid, "model": by_id.get(int(mid))} for guid, mid, flds in rows}


def import_preflight(models, notes, existing_models, before):
    """Qué haría la importación con lo que ya hay. (paros, avisos). Para: un GUID que no sale del ID del ejercicio (la
    nota se crearía de nuevo, sin progreso) o un tipo de nota con otros campos o plantillas (Anki lo fusiona: cambio de
    esquema, sincronización completa obligatoria, y una plantilla movida renumera las tarjetas)."""
    import genanki
    stops, warns = [], []
    bad = [ex for ex, n in notes.items() if n["guid"] != genanki.guid_for(GUID_NAMESPACE, ex)]
    if bad:
        stops.append(f"{len(bad)} nota(s) con un GUID que no sale de su ID (p. ej. {bad[0]}): Anki las crearía nuevas")
    for name, m in models.items():
        have = existing_models.get(name)
        if have and (have["fields"] != m["fields"] or have["templates"] != m["templates"]):
            stops.append(f"el tipo de nota «{name}» cambia de campos o plantillas ({have['fields']} {have['templates']} "
                         f"→ {m['fields']} {m['templates']}): cambio de esquema; decidirlo con YAGO antes")
    switched = [s for s in before["cards"].values() if s.get("ex") in notes and s.get("model")
                and notes[s["ex"]]["model"] and s["model"] != notes[s["ex"]]["model"]]
    if switched:
        warns.append(f"{len(switched)} nota(s) cambian de tipo (con o sin respuesta escrita), p. ej. {switched[0]['ex']}: "
                     "Anki no las actualiza (mismo GUID, otro tipo); la tarjeta y su progreso se quedan como estaban")
    gone = [s for s in before["cards"].values() if s.get("ex") and s["ex"] not in notes
            and (has_progress(s) or s["hist"]["answers"])]
    if gone:
        warns.append(f"{len(gone)} tarjeta(s) estudiadas ya no salen en el mazo nuevo (¿ID cambiado?), p. ej. "
                     f"{gone[0]['ex']}: su progreso se queda en la vieja; para pasarlo a la nueva, `progress --transfer`")
    return stops, warns


def existing_note_types(names):
    """Campos y plantillas, en orden, de los tipos de nota que ya hay en Anki (solo lectura)."""
    have = set(anki_request("modelNames") or [])
    return {n: {"fields": anki_request("modelFieldNames", modelName=n),
                "templates": list((anki_request("modelTemplates", modelName=n) or {}).keys())}
            for n in names if n in have}


def unlogged_resets(snap):
    """Tarjetas nuevas que tienen respuestas en el registro sin un reinicio registrado detrás: perdieron su
    programación sin que Anki lo apuntara (al sincronizar, la versión del ordenador pisó la del móvil)."""
    return [s for s in snap["cards"].values()
            if s.get("type") == CARD_NEW and s["hist"]["answers"] and not s["hist"]["forgotten"]]


def backup_collection(stamp, anki_closed):
    """Copia antes de tocar nada. Con Anki cerrado, la colección entera (collection.anki2 y su -wal: copiarla abierta
    podría dar una copia a medias). Con Anki abierto, el mazo con su progreso y su registro, exportado por AnkiConnect
    (solo lee la colección). Devuelve la ruta; RuntimeError si no se pudo."""
    folder = PROGRESS_DIR / stamp
    folder.mkdir(parents=True, exist_ok=True)
    if anki_closed:
        import shutil
        src = ANKI_PROFILE_DIR / "collection.anki2"
        if not src.is_file():
            raise RuntimeError(f"no encuentro la colección en {src} (ANKI_PROFILE)")
        for ext in ("", "-wal"):
            if Path(str(src) + ext).is_file():
                shutil.copy2(str(src) + ext, folder / ("collection.anki2" + ext))
        return folder
    path = folder / "chino-practico-con-progreso.apkg"
    if not anki_request("exportPackage", deck=DECK_NAME, path=str(path.resolve()), includeSched=True) \
            or not path.is_file():
        raise RuntimeError("AnkiConnect no exportó el mazo con su progreso")
    return path


def latest_anki_backup():
    """La copia automática más reciente de Anki (Anki la hace al cerrar y cada cierto tiempo), o None."""
    found = sorted((ANKI_PROFILE_DIR / "backups").glob("backup-*.colpkg"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def report_regressions(regs, impossible=()):
    names = {"missing": "desaparecida", "reset": "vuelta a nueva", "changed": "con otra programación"}
    for reg in regs[:20]:
        b = reg["before"]
        print(f"  {reg['ex'] or reg['card']}: {names[reg['what']]} (antes: tipo {b.get('type')}, intervalo "
              f"{b.get('interval')} d, {b.get('reps')} repasos)")
    if len(regs) > 20:
        print(f"  … y {len(regs) - 20} más.")
    for reg, why in list(impossible)[:20]:
        print(f"  sin restaurar {reg['ex'] or reg['card']}: {why}")


def push_dry_run():
    """`push --dry-run`: compila y dice lo que haría la importación, sin importar, mover ni sincronizar nada. Con Anki
    cerrado no lo abre (abrirlo puede sincronizar) y solo revisa el .apkg."""
    models, notes = apkg_contents(APKG)
    if not anki_ready():
        stops, _ = import_preflight(models, notes, {}, {"cards": {}})
        print("Anki no está abierto: solo reviso el .apkg (simulación; no lo abro).")
    else:
        before = progress_snapshot()
        path = save_snapshot(before, time.strftime("%Y%m%d-%H%M%S"), "simulacion")
        stops, warns = import_preflight(models, notes, existing_note_types(models), before)
        have = {s["ex"] for s in before["cards"].values()}
        studied = sum(1 for s in before["cards"].values() if has_progress(s))
        print(f"En Anki: {len(before['cards'])} tarjetas, {studied} con progreso (foto en {path}).")
        print(f"La importación añadiría {sum(1 for ex in notes if ex not in have)} nota(s) y actualizaría el texto de "
              f"las demás; no cambia la programación de ninguna tarjeta que ya exista.")
        if MET_FIRST_ORDER:
            met = met_items(*load(), studied_in(before))
            print(f"Orden de nuevas: {len(met)} palabra(s) y frase(s) ya vistas en tarjetas estudiadas saldrían delante "
                  "(3 de cada 10 de lo que no es de clase).")
        lost = unlogged_resets(before)
        if lost:
            print(f"Aviso: {len(lost)} tarjeta(s) nuevas con repasos en el registro (perdieron su programación antes; "
                  "`progress` las lista).")
        for w in warns:
            print("Aviso: " + w)
    for s in stops:
        print("PARA: " + s)
    print("Simulación: no se ha importado, movido ni sincronizado nada.")
    return 1 if stops else 0


def cmd_progress(transfer=None, apply=False):
    """Solo lectura salvo `--transfer OLD NEW --apply`: tarjetas que perdieron su programación sin registro, tarjetas
    estudiadas fuera del mazo nuevo, y el traslado de la programación de una tarjeta vieja a la nueva de un ejercicio
    que cambió de ID (el registro de repasos se queda con la vieja)."""
    if not anki_ready():
        print("AnkiConnect no responde: abrir Anki con un perfil.")
        return 1
    snap = progress_snapshot()
    lost = unlogged_resets(snap)
    print(f"{len(snap['cards'])} tarjetas; {sum(1 for s in snap['cards'].values() if has_progress(s))} con progreso.")
    print(f"{len(lost)} nuevas con repasos en el registro y sin reinicio registrado:")
    for s in lost[:30]:
        last = s["hist"]["last"]
        when = datetime.date.fromtimestamp(last["id"] / 1000).isoformat()
        print(f"  {s['ex']}: {s['hist']['answers']} respuesta(s), la última el {when} "
              f"({'repaso, intervalo ' + str(last['ivl']) + ' d' if last['ivl'] > 0 else 'en pasos de minutos'})")
    if not transfer:
        return 0
    old_ex, new_ex = transfer
    by_ex = {}
    for s in snap["cards"].values():
        by_ex.setdefault(s["ex"], []).append(s)
    if len(by_ex.get(old_ex, [])) != 1 or len(by_ex.get(new_ex, [])) != 1:
        print(f"Traslado: hace falta exactamente una tarjeta de {old_ex} y una de {new_ex}.")
        return 1
    old, new = by_ex[old_ex][0], by_ex[new_ex][0]
    if has_progress(new):
        print(f"Traslado: {new_ex} ya tiene progreso propio; no se pisa.")
        return 1
    actions, why = restore_actions(old, new["card"], snap["today"])
    if not actions:
        print(f"Traslado: no se puede ({why}).")
        return 1
    print(f"Traslado {old_ex} → {new_ex}: " + "; ".join(f"{a['action']} {a['params']}" for a in actions))
    if not apply:
        print("Simulación: repetir con --apply (con el «sí» de YAGO) para aplicarlo.")
        return 0
    for a in actions:
        anki_request(a["action"], **a["params"])
    after = progress_snapshot()["cards"].get(str(new["card"]), {})
    ok = after.get("type") == CARD_REVIEW and after.get("interval") == max(1, int(old.get("interval") or 1))
    print("Trasladado y comprobado." if ok else f"Trasladado, pero la tarjeta nueva quedó así: {after}")
    return 0 if ok else 1


def progress_kept(before, stamp):
    """Después de importar y recolocar, antes de sincronizar: compara con la foto de antes. Lo que perdió su
    programación vuelve a como estaba; si algo no puede volver, False: `push` se para sin sincronizar, así que
    AnkiWeb y el móvil no reciben el daño."""
    after = progress_snapshot()
    save_snapshot(after, stamp, "despues")
    regs = progress_regressions(before, after)
    if not regs:
        print(f"Progreso conservado: {sum(1 for s in before['cards'].values() if has_progress(s))} tarjetas con "
              "progreso, todas como estaban.")
        return True
    print(f"ALERTA: {len(regs)} tarjeta(s) con progreso lo han perdido al importar o recolocar:")
    report_regressions(regs)
    done, impossible = restore_progress(regs, before["today"])
    left = progress_regressions(before, progress_snapshot())
    if not left:
        print(f"Restauradas las {len(done)}: vuelven a tener su intervalo, su fecha y sus repasos (el registro de "
              "repasos nunca se tocó; setDueDate añade una línea).")
        return True
    report_regressions(left, impossible)
    print(f"NO se sincroniza: {len(left)} tarjeta(s) siguen sin su progreso. AnkiWeb y el móvil siguen intactos. "
          f"Fotos y copia en {PROGRESS_DIR}. No cerrar Anki si sincroniza al cerrar; decidir con YAGO.")
    return False


def cmd_push(allow_missing_audio, sync, prune=False, reset=False, force=False, phone_synced=False, dry_run=False):
    import subprocess
    import time
    if not phone_synced and not dry_run:
        # Lo estudiado en el móvil sin sincronizar se pierde si se sube antes (docs/owner.md, «Sincronizar sin perder
        # nada»): 95 tarjetas del 1 al 8 de octubre y 47 del 11 al 15. Sincronizar aquí no baja lo que el móvil no
        # subió, así que hace falta que YAGO lo confirme.
        print("Antes de subir, YAGO tiene que sincronizar el móvil y confirmarlo. Con su «ya», repetir con "
              "--phone-synced.")
        return 1
    if reset and not TESTING_PHASE and not force:
        print("La fase de pruebas está cerrada (docs/owner.md): el progreso ya no se reinicia. Si de verdad hay "
              "que hacerlo, que lo pida YAGO y repetir con --force.")
        return 1
    if cmd_build(allow_missing_audio):
        return 1
    if dry_run:
        return push_dry_run()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    anki_closed = not anki_ready() and not anki_running()
    if anki_closed:
        # Con Anki cerrado, la copia es la colección entera, antes de abrirlo.
        try:
            print(f"Copia de la colección antes de abrir Anki: {backup_collection(stamp, True)}")
        except (OSError, RuntimeError) as e:
            print(f"No se pudo copiar la colección ({e}): no importo nada sin copia.")
            return 1
    if not anki_ready():
        if not anki_running():
            exe = find_anki()
            if not exe:
                print("No encuentro Anki desktop. Instalarlo o indicar su ruta en ANKI_EXE.")
                return 1
            print("Abriendo Anki…")
            subprocess.Popen([exe], close_fds=True)
        print("Esperando a AnkiConnect…")
        deadline = time.time() + 90
        while not anki_ready():
            if time.time() > deadline:
                print("AnkiConnect no responde. Comprobar que el complemento 2055492159 está instalado, "
                      "que Anki se reinició después de instalarlo y que hay un perfil abierto.")
                return 1
            time.sleep(1)
    if sync:
        # Primero bajar lo estudiado en el móvil: reordenar o recolocar una tarjeta aquí antes de sincronizar la haría
        # más reciente que su repaso del móvil, y la sincronización se quedaría con la de aquí (se perdería el repaso).
        try:
            anki_request("sync")
            print("Sincronizado con AnkiWeb antes de tocar nada.")
        except RuntimeError as e:
            print(f"No se pudo sincronizar antes de importar ({e}). Sin eso se podría pisar lo estudiado en otro "
                  "dispositivo: sincroniza a mano en Anki y repite, o usa --no-sync si este es el único dispositivo.")
            return 1
    # Foto de la programación (después de bajar lo del móvil) y copia, antes de cambiar nada.
    before = progress_snapshot()
    print(f"Foto del progreso: {len(before['cards'])} tarjetas → {save_snapshot(before, stamp, 'antes')}")
    if not anki_closed:
        try:
            print(f"Copia del mazo con su progreso: {backup_collection(stamp, False)}")
        except (OSError, RuntimeError) as e:
            print(f"No se pudo hacer la copia ({e}): no importo nada sin copia.")
            return 1
    auto = latest_anki_backup()
    if auto:
        print(f"Última copia automática de Anki: {auto.name}")
    models, notes = apkg_contents(APKG)
    stops, warns = import_preflight(models, notes, existing_note_types(models), before)
    for w in warns:
        print("Aviso: " + w)
    if stops:
        for s in stops:
            print("PARA: " + s)
        print("No se ha importado nada.")
        return 1
    anki_request("importPackage", path=str(APKG.resolve()))
    print(f"Importado en Anki: {APKG.name}")
    entries, sentences, exercises = load()
    sync_templates()
    if reset:
        print(f"Progreso reiniciado: {reset_progress()} tarjeta(s) vuelven a nuevas.")
    # Lo ya visto en tarjetas estudiadas (`met-first-order`), según la foto de antes de importar: importar no cambia
    # qué está estudiado, y un reinicio lo deja todo nuevo.
    met = met_items(entries, sentences, exercises, set() if reset else studied_in(before)) if MET_FIRST_ORDER else set()
    try:
        moved = reorder_new(lambda pending: new_card_order(entries, sentences, exercises, pending, met=met))
        print(f"Orden de nuevas: {moved} tarjeta(s) recolocada(s)"
              + (f"; {len(met)} palabra(s) y frase(s) ya vistas en tarjetas estudiadas salen delante (3 de cada 10 de lo que no es de clase)."
                 if met else "."))
    except RuntimeError as e:
        print(f"Orden de nuevas: sin aplicar ({e}).")
    orphans(exercises, prune, force)
    moved_decks, removed = place_by_theme(exercises)
    print(f"Subdecks por tema: {moved_decks} tarjeta(s) recolocada(s)"
          + (f"; borrados por vacíos: {', '.join(removed)}" if removed else "") + ".")
    print("Límites: " + ensure_limits())
    if not reset and not progress_kept(before, stamp):
        return 1
    anki_request("guiDeckBrowser")
    if not sync:
        return 0
    try:
        anki_request("sync")
        print("Sincronizado con AnkiWeb.")
        line = send_study_log()
        if line:
            print(line)
    except RuntimeError as e:
        if "auth" in str(e):
            print("Sin sincronizar: inicia sesión en AnkiWeb una vez desde Anki (botón Sincronizar).")
        else:
            print(f"Sin sincronizar: {e}")
        return 1
    return 0


# ---------------------------------------------------------------- lo que se queda: stats

STATS_DAYS = 30        # periodo por defecto de `stats`
STATS_TOP = 15         # entradas que más cuestan, como mucho
LEECH_LAPSES = 4       # una tarjeta que se ha olvidado tantas veces ya no se arregla repasando: pide otra cosa
REVLOG_STUDY = {0, 1, 2, 3}   # tipos del registro de Anki que son estudio (aprender, repasar, reaprender, filtrado);
                              # 4 y 5 son cambios manuales (reiniciar, reprogramar)


def item_label(item):
    """Una entrada o una frase en una línea de informe: hanzi, pinyin y significado."""
    if item.get("segments"):
        return f"{sentence_text(item)} {sentence_pinyin(item)} · {item.get('translation', {}).get('es', '')}"
    return (f"{item.get('hanzi') or item.get('title', '')} {item.get('pinyin', '')} · "
            f"{item.get('meaning', {}).get('es', '')}")


def stats_report(infos, revs, exercises, eby, days, now_ms):
    """Líneas del informe de `stats` a partir de lo leído de Anki. `infos`: cardsInfo; `revs`: getReviewsOfCards
    (clave: ID de tarjeta como texto). Agrupa por entrada evaluada (`targets`), no por tarjeta."""
    xby = {x["id"]: x for x in exercises}
    since = now_ms - days * 86_400_000
    total = again = studied = rev_total = rev_again = 0
    days_seen, by_type, by_entry, leeches = set(), {}, {}, []
    for c in infos:
        x = xby.get(c.get("fields", {}).get("ExerciseID", {}).get("value"))
        if x is None:
            continue
        log = [r for r in revs.get(str(c["cardId"]), []) if r.get("type") in REVLOG_STUDY and r["id"] >= since]
        if c.get("lapses", 0) >= LEECH_LAPSES:
            leeches.append((c["lapses"], x))
        if not log:
            continue
        fails = sum(1 for r in log if r.get("ease") == 1)
        total, again, studied = total + len(log), again + fails, studied + 1
        rev = [r for r in log if r.get("type") == 1]          # repaso de una tarjeta ya aprendida
        rev_total, rev_again = rev_total + len(rev), rev_again + sum(1 for r in rev if r.get("ease") == 1)
        days_seen |= {datetime.date.fromtimestamp(r["id"] / 1000) for r in log}
        kind = TYPE_ES.get(x.get("type"), x.get("type"))
        n, f = by_type.get(kind, (0, 0))
        by_type[kind] = (n + len(log), f + fails)
        for tid in x.get("targets", []):
            n, f, kinds = by_entry.get(tid, (0, 0, set()))
            by_entry[tid] = (n + len(log), f + fails, kinds | ({kind} if fails else set()))
    lines = [f"Anki, últimos {days} días (solo {DECK_NAME}): {total} repasos de {studied} tarjeta(s) de "
             f"{len(infos)}, en {len(days_seen)} día(s)" + (f"; {round(100 * again / total)} % «Otra vez»" if total else "")
             + "."]
    if not total:
        return lines + ["Aún no hay repasos en este periodo: nada que analizar."]
    # Fallar al aprender es normal; la retención se mide en los repasos de lo ya aprendido.
    lines.append(f"Retención (solo repasos de tarjetas ya aprendidas): " + (
        f"{100 - round(100 * rev_again / rev_total)} % acertadas ({rev_total - rev_again}/{rev_total})." if rev_total
        else "aún no hay repasos de tarjetas aprendidas; todo es primer aprendizaje."))
    lines += ["", "Por tipo de tarjeta («Otra vez» / repasos):"]
    for kind, (n, f) in sorted(by_type.items(), key=lambda kv: -kv[1][1] / kv[1][0]):
        lines.append(f"  {kind:12} {round(100 * f / n):3d} %  ({f}/{n})")
    hard = sorted(((f, n, tid, kinds) for tid, (n, f, kinds) in by_entry.items() if f),
                  key=lambda r: (-r[0], -r[0] / r[1], r[2]))[:STATS_TOP]
    lines += ["", "Lo que más cuesta (por entrada: fallos / repasos, y en qué tarjetas):"]
    for f, n, tid, kinds in hard:
        lines.append(f"  {tid} {item_label(eby.get(tid, {}))} — {f}/{n} · {', '.join(sorted(kinds))}")
    if not hard:
        lines.append("  (ningún fallo)")
    if leeches:
        lines += ["", f"Olvidadas {LEECH_LAPSES} veces o más (repasar no basta: otra frase, un contraste, otra pista):"]
        lines += [f"  {x['id']} · {lapses} lapsos" for lapses, x in sorted(leeches, key=lambda r: -r[0])]
    return lines


# Equilibrio (docs/goal.md, «Cuánto y en qué proporción»): el presupuesto es su tiempo; de él salen las nuevas al
# día, y de ahí cuántas tarjetas por palabra y en qué mezcla. Valores aquí; el porqué, en goal.md.
CARDS_PER_ITEM_MAX = 6          # tarjetas que evalúan una palabra (sin contar las de sonido de un hanzi suelto)
CARDS_CAP_SINCE = "2026-10-09"  # la regla frena lo que entra desde entonces; lo anterior lleva progreso y se queda
# Oír, menos y más difícil (YAGO, review 010): ahora toca aprender palabras y sus hanzi; las de oír, retos.
SKILL_TARGETS = {"oír": (1 / 4, None), "decir": (1 / 4, None), "leer": (None, 1 / 3), "otros": (None, 1 / 4)}
UPCOMING_NEW = 400              # nuevas próximas sobre las que se mide la mezcla: lo que va a estudiar, no el mazo
STUDY_PACE = 40                 # nuevas que abre al día de verdad (docs/owner.md); el límite de Anki es NEW_PER_DAY
QUEUE_DAYS_MAX = 21             # días de nuevas de su nivel en cola: por encima, aviso
BALANCE_DAYS = 14               # periodo de la carga diaria


def skill_of(ex):
    """Qué entrena una tarjeta, en las cuatro casillas del equilibrio: oír, decir, leer u otros (contraste, matiz,
    estructura, tonos leídos, sonido de un hanzi)."""
    t, audio = ex.get("type"), (ex.get("prompt") or {}).get("audio")
    if t == "listen" or (t == "tones" and audio):
        return "oír"
    if t in ("produce", "speak", "derive", "cloze", "compose"):
        return "decir"
    if t in ("read", "comprehension", "components"):
        return "leer"
    return "otros"


def cards_per_item(exercises, eby):
    """{entrada: [ejercicios que la evalúan]} para palabras y expresiones. Las tarjetas de sonido de un hanzi suelto
    no cuentan: sus objetivos son las palabras donde sale, como ejemplo, no lo que se pregunta."""
    out = {}
    for ex in exercises:
        if ex.get("type") == "charsound":
            continue
        for t in ex.get("targets", []):
            if (eby.get(t) or {}).get("kind") in ("word", "expression"):
                out.setdefault(t, []).append(ex)
    return out


def current_level(entries):
    """El nivel que está estudiando: el primero cuya lista no ha cubierto aún en un LEVEL_PASS."""
    for lv, have, total in level_coverage(entries):
        if total and have / total < LEVEL_PASS:
            return lv
    return None


def balance_report(infos, revs, exercises, eby, sby, now_ms, days=BALANCE_DAYS):
    """Carga y equilibrio, de lo leído de Anki: (líneas, avisos). Minutos al día de estudio, nuevas y palabras nuevas
    al día, días de cola del nivel actual y la mezcla de las próximas nuevas frente a SKILL_TARGETS."""
    from collections import Counter
    xby = {x["id"]: x for x in exercises}
    since = now_ms - days * 86_400_000
    levels = hsk_levels()
    lv_now = current_level(list(eby.values()))
    ms, study_days, fresh, fresh_items, seen_before = 0, set(), 0, set(), set()
    queue, upcoming, from_class = 0, [], 0
    for c in infos:
        x = xby.get(c.get("fields", {}).get("ExerciseID", {}).get("value"))
        if x is None:
            continue
        log = [r for r in revs.get(str(c["cardId"]), []) if r.get("type") in REVLOG_STUDY]
        recent = [r for r in log if r["id"] >= since]
        ms += sum(r.get("time", 0) for r in recent)
        study_days |= {datetime.date.fromtimestamp(r["id"] / 1000) for r in recent}
        items = [t for t in x.get("targets", []) if (eby.get(t) or {}).get("kind") in ("word", "expression")]
        if log and min(r["id"] for r in log) >= since:
            fresh += 1
            fresh_items |= set(items)
        elif log:
            seen_before |= set(items)
        if c.get("type") == 0:
            upcoming.append((c.get("due", 0), x))
            from_class += class_date(x, eby, sby) is not None
            if lv_now and exercise_level(x, eby, sby, levels) <= lv_now:
                queue += 1
    nd = max(len(study_days), 1)
    words = len(fresh_items - seen_before)
    lines = [f"Carga, últimos {days} días: {len(study_days)} día(s) de estudio, {round(ms / 60000 / nd)} min por día "
             f"de estudio; {round(fresh / nd)} nuevas y {round(words / nd, 1)} palabras nuevas por día de estudio."]
    warnings = []
    qdays = round(queue / STUDY_PACE)
    lines.append(f"Cola de nuevas de tu nivel (HSK {lv_now}): {queue}, unos {qdays} días a {STUDY_PACE} al día; "
                 f"{len(upcoming)} nuevas en total.")
    if from_class:
        lines.append(f"Lo de clase sale primero: {from_class} nuevas, unos {round(from_class / STUDY_PACE)} días a "
                     f"{STUDY_PACE} al día.")
    if qdays > QUEUE_DAYS_MAX:
        warnings.append(f"La cola de tu nivel son {qdays} días de nuevas (más de {QUEUE_DAYS_MAX}): lo que entra en "
                        f"el mazo va más rápido de lo que se estudia.")
    upcoming = [x for _, x in sorted(upcoming, key=lambda r: r[0])[:UPCOMING_NEW]]
    if upcoming:
        mix = Counter(skill_of(x) for x in upcoming)
        parts = []
        for sk, (lo, hi) in SKILL_TARGETS.items():
            share = mix[sk] / len(upcoming)
            aim = (f"≥ {round(100 * lo)} %" if lo is not None else "") + (f"≤ {round(100 * hi)} %" if hi is not None else "")
            parts.append(f"{sk} {round(100 * share)} % ({aim})")
            if (lo is not None and share < lo) or (hi is not None and share > hi):
                warnings.append(f"En las próximas {len(upcoming)} nuevas, {sk} es el {round(100 * share)} %; el "
                                f"objetivo es {aim}.")
        lines.append(f"Mezcla de las próximas {len(upcoming)} nuevas: " + ", ".join(parts) + ".")
    return lines, warnings


def balance_from_anki():
    """balance_report leyendo Anki (solo lectura, sin sincronizar). None si AnkiConnect no responde."""
    import time
    if not anki_ready():
        return None
    cards = anki_request("findCards", query=f'"deck:{DECK_NAME}"')
    infos, revs = [], {}
    for i in range(0, len(cards), 500):
        chunk = cards[i:i + 500]
        infos += anki_request("cardsInfo", cards=chunk)
        revs.update(anki_request("getReviewsOfCards", cards=chunk))
    entries, sentences, exercises = load()
    return balance_report(infos, revs, exercises, {e["id"]: e for e in entries}, {s["id"]: s for s in sentences},
                          int(time.time() * 1000))


# The study log the site draws (infraphysics.net/side-quests/chinese): YAGO studies only on the phone and never opens
# Anki on the computer, so the site's Anki add-on, which sends it after a sync made from Anki's own window, never runs.
# Every time anki.py syncs with AnkiWeb (stats at the start of a batch, push at its end), it sends the log itself, with
# the site's own script (read only on the collection). Next to this repository, or where it lives on YAGO's machine
# (dev/InfraPhysics/infraphysics, while this repository is in dev/SCADA.GGUF); ANKI_SITE_REPO points elsewhere,
# ANKI_NO_SITE turns it off. Never while anki_request is replaced (the tests' simulated AnkiConnect).
def _site_repo():
    if os.environ.get("ANKI_SITE_REPO"):
        return Path(os.environ["ANKI_SITE_REPO"])
    near = [ROOT.parent / "infraphysics", ROOT.parent.parent / "infraphysics",
            ROOT.parent.parent / "InfraPhysics" / "infraphysics"]
    return next((p for p in near if (p / "scripts" / "anki-reviews.js").is_file()), near[0])


SITE_REPO = _site_repo()
SITE_LOG_SCRIPT = Path("scripts") / "anki-reviews.js"
SITE_LOG_TRIES, SITE_LOG_WAIT = 4, 8      # attempts, and seconds between them
_ANKI_REQUEST = anki_request


def send_study_log():
    """Sends the deck's study log to the site after a sync. Returns a line for the terminal, or None if skipped."""
    import shutil
    import subprocess
    if os.environ.get("ANKI_NO_SITE") or globals()["anki_request"] is not _ANKI_REQUEST:
        return None
    script, node = SITE_REPO / SITE_LOG_SCRIPT, shutil.which("node")
    if not script.is_file() or not node:
        return f"Web: sin enviar el registro de estudio (no encuentro {script if not script.is_file() else 'node'})."
    # Right after a sync Anki is still finishing it and refuses AnkiConnect for a few seconds (ANKI_BUSY): try again.
    why = "sin salida"
    for attempt in range(SITE_LOG_TRIES):
        if attempt:
            time.sleep(SITE_LOG_WAIT)
        try:
            r = subprocess.run([node, str(SITE_LOG_SCRIPT), "--push"], cwd=SITE_REPO, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=180)
        except (OSError, subprocess.TimeoutExpired) as e:
            why = str(e)
            continue
        if r.returncode == 0:
            return "Web: registro de estudio enviado a infraphysics.net."
        lines = (r.stderr or r.stdout).strip().splitlines()
        why = next((ln.strip() for ln in lines if "Error" in ln or "error" in ln), lines[0] if lines else "sin salida")
    return f"Web: falló el envío del registro de estudio ({why[:200]})."


CONFUSIONS_TOP = 30
MEANING_STOP = {"a", "de", "el", "la", "los", "las", "un", "una", "en", "y", "o", "que", "se", "con", "por", "para",
                "algo", "alguien", "lo", "al", "del", "su", "sus", "no", "muy", "más"}


def meaning_senses(e):
    """Los sentidos en español de una entrada, sin lo que va entre paréntesis: «niño, niña; hijo, hija» → {niño, niña,
    hijo, hija}. Dos entradas que comparten uno significan algo cercano."""
    text = re.sub(r"\([^)]*\)", "", ((e.get("meaning") or {}).get("es") or "").lower())
    return {s.strip(" .¡!¿?«»'\"") for s in re.split(r"[,;/]", text)} - MEANING_STOP - {""}


def non_radical_parts(ch):
    """Las piezas de primer nivel de un carácter sin su radical (忙 ⿰忄亡 → {亡}; 忘 ⿱亡心 → {亡}), de sources/hanzi."""
    d = hanzi_db().get(ch) or {}
    parts = {c for c in d.get("decomposition") or "" if "一" <= c <= "鿿" or "⺀" <= c <= "⿕"}
    return parts - {d.get("radical"), ch}


def confusion_candidates(entries, lapses=None, top=CONFUSIONS_TOP):
    """Parejas que podrían confundirse y aún no están en ningún grupo, matiz ni `alike_seen` (las ya miradas callan):
    misma sílaba sin tonos, la misma pieza que no es el radical (忙 / 忘: 亡) o un sentido en español en común (都 / 大家:
    todos).
    Puntúa por los fallos de las dos en Anki y por cuántas señales coinciden. [(puntos, a, b, [señales])]. Solo
    propone: nunca escribe en 3-data/."""
    lapses = lapses if lapses is not None else load_lapses()
    fails = lapses.get("entries", {})
    pool = [e for e in entries if e.get("kind") in ("word", "expression", "character") and e.get("hanzi")
            and use_modalities(e) & {"hear", "say", "read"}]
    eby = {e["id"]: e for e in entries}
    quiet = set()
    for g in entries:
        if g.get("kind") == "group":
            refs = [m.get("ref") for m in g.get("members", [])]
            quiet |= {(a, b) for a in refs for b in refs}
    for e in entries:
        for other in e.get("alike_seen") or []:
            quiet |= {(e["id"], other), (other, e["id"])}
    for x in LOADED.get("exercises", []):
        if x.get("type") == "nuance":
            refs = x.get("targets") or []
            quiet |= {(a, b) for a in refs for b in refs}
    found = {}

    def note(a, b, why):
        if a["hanzi"] in b["hanzi"] or b["hanzi"] in a["hanzi"] or (a["id"], b["id"]) in quiet:
            return                                         # 真 y 真的: una lleva a la otra, no se confunden
        key = tuple(sorted((a["id"], b["id"])))
        found.setdefault(key, set()).add(why)
    by_sound, by_piece, by_sense = {}, {}, {}
    for e in pool:
        by_sound.setdefault(compact(strip_tones(e.get("pinyin") or "")), []).append(e)
        if len(e["hanzi"]) == 1:
            for part in non_radical_parts(e["hanzi"]):
                by_piece.setdefault(part, []).append(e)
        for s in meaning_senses(e):
            by_sense.setdefault(s, []).append(e)
    for label, buckets in (("suena igual sin tonos", by_sound), ("misma pieza", by_piece),
                           ("sentido en común", by_sense)):
        for key, same in buckets.items():
            if key and 1 < len(same) <= 6:                 # un sentido que comparten muchas no separa nada
                for i, a in enumerate(same):
                    for b in same[i + 1:]:
                        note(a, b, f"{label}: {key}")
    out = [(fails.get(a, 0) + fails.get(b, 0) + len(why) - 1, eby[a], eby[b], sorted(why))
           for (a, b), why in found.items()]
    out.sort(key=lambda r: (-r[0], r[1]["id"], r[2]["id"]))
    return out[:top]


def cmd_confusions(top=CONFUSIONS_TOP):
    """Qué más podría confundirse (`no-confundir-panel`): lee de Anki los fallos (solo lectura, sin sincronizar), los
    guarda en LAPSES_FILE para ordenar los recuadros, y lista parejas candidatas que aún no están en ningún grupo.
    No escribe nada en 3-data/: un grupo nuevo se crea a mano, o la pareja va a `alike_seen` para que calle."""
    entries, _, exercises = load()
    if anki_ready():
        cards = anki_request("findCards", query=f'"deck:{DECK_NAME}"')
        infos = []
        for i in range(0, len(cards), 500):
            infos += anki_request("cardsInfo", cards=cards[i:i + 500])
        save_lapses(infos, exercises)
        print(f"Fallos leídos de Anki: {len(infos)} tarjetas → {LAPSES_FILE.relative_to(ROOT)}")
    else:
        print("AnkiConnect no responde: se ordena con los últimos fallos guardados.")
    rows = confusion_candidates(entries, top=top)
    print(f"\n{len(rows)} pareja(s) candidatas (sin grupo, matiz ni alike_seen):")
    for score, a, b, why in rows:
        print(f"  {score:3}  {a['hanzi']} {a.get('pinyin', '')} ({a['id']})  ·  {b['hanzi']} {b.get('pinyin', '')} "
              f"({b['id']})  —  {'; '.join(why)}")
    return 0


def cmd_stats(days=STATS_DAYS, sync=True):
    """Qué se queda y qué no: lee de Anki el registro de repasos de este mazo. Solo lectura (salvo sincronizar, para
    que lleguen los repasos del móvil); nunca abre Anki ni toca otros mazos."""
    import time
    if not anki_ready():
        print("AnkiConnect no responde: abre Anki desktop y repite (stats no lo abre).")
        return 1
    if sync:
        try:
            anki_request("sync")
            line = send_study_log()
            if line:
                print(line)
        except RuntimeError as e:
            print(f"Sin sincronizar ({e}): pueden faltar los repasos del móvil.")
    cards = anki_request("findCards", query=f'"deck:{DECK_NAME}"')
    infos, revs = [], {}
    for i in range(0, len(cards), 500):
        chunk = cards[i:i + 500]
        infos += anki_request("cardsInfo", cards=chunk)
        revs.update(anki_request("getReviewsOfCards", cards=chunk))
    entries, sentences, exercises = load()
    save_lapses(infos, exercises)                # los fallos ordenan «No confundir» (`no-confundir-panel`)
    now = int(time.time() * 1000)
    print("\n".join(stats_report(infos, revs, exercises, {i["id"]: i for i in entries + sentences}, days, now)))
    lines, warns = balance_report(infos, revs, exercises, {e["id"]: e for e in entries},
                                  {s["id"]: s for s in sentences}, now)
    print("\n".join(["", "Carga y equilibrio:"] + [f"  {line}" for line in lines] + [f"  AVISO  {w}" for w in warns]))
    return 0


# ---------------------------------------------------------------- caja negra y retrospectiva

BLACKBOX = ROOT / "private" / "blackbox.jsonl"   # una línea por orden de anki.py; solo local (private/ no va a git)
BLACKBOX_KEEP = 100                                # errores y avisos guardados por orden, como mucho
_RUN = {}                                          # lo que la orden en curso deja para la caja negra


def blackbox(argv, rc, seconds, exc=None):
    """Apunta la orden en private/blackbox.jsonl: cuándo, qué, cuánto tardó, cómo acabó, sus errores y avisos.
    Solo si existe private/ (en local; nunca en git ni en la CI) y sin ANKI_NO_BLACKBOX. Si falla, no rompe nada."""
    if not BLACKBOX.parent.is_dir() or os.environ.get("ANKI_NO_BLACKBOX"):
        return
    rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "argv": argv, "rc": rc,
           "s": round(seconds, 2), "errors": [e[:200] for e in _RUN.get("errors", [])[:BLACKBOX_KEEP]],
           "warnings": [w[:200] for w in _RUN.get("warnings", [])[:BLACKBOX_KEEP]]}
    if exc:
        rec["exc"] = exc
    try:
        with BLACKBOX.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def retro_report(logs, rows):
    """Líneas de la retrospectiva: las fricciones que cada log apuntó y lo que la caja negra repite. `logs`:
    [(lote, texto del log)]; `rows`: registros de la caja negra del mismo tramo."""
    from collections import Counter
    lines = [f"Retrospectiva de {len(logs)} lote(s): {logs[0][0][:3]}–{logs[-1][0][:3]}" if logs else
             "Retrospectiva: aún no hay logs.", ""]
    for batch, text in logs:
        body = md_section(text, FRICTIONS)
        lines.append(f"Fricciones del lote {batch}:")
        lines += [f"  {line}" for line in (body or []) if line.strip()] if body is not None else \
            ["  (sin apartado: lote anterior a la regla)"]
    lines += ["", f"Caja negra: {len(rows)} orden(es) en el tramo."]
    if not rows:
        return lines
    by_cmd = {}
    for r in rows:
        by_cmd.setdefault(r["argv"][0] if r["argv"] else "?", []).append(r)
    for cmd, rs in sorted(by_cmd.items(), key=lambda kv: -len(kv[1])):
        bad = sum(1 for r in rs if r.get("rc") not in (0, None) or r.get("exc"))
        lines.append(f"  {cmd:12} {len(rs):4d}× · {bad} fallida(s) · "
                     f"media {sum(r.get('s', 0) for r in rs) / len(rs):.1f} s")
    for key, title in (("errors", "Errores"), ("warnings", "Avisos")):
        seen = Counter(m for r in rows for m in set(r.get(key, [])))
        common = [(n, m) for m, n in seen.most_common(10) if n >= 3]
        if common:
            lines += ["", f"{title} que se repiten (en cuántas órdenes):"]
            lines += [f"  {n:3d} × {m}" for n, m in common]
    crashes = [r for r in rows if r.get("exc")]
    if crashes:
        lines += ["", "Excepciones:"] + [f"  {r['ts']} {' '.join(r['argv'])}: {r['exc']}" for r in crashes[-5:]]
    return lines


def cmd_retro(batches=MAINTENANCE_EVERY):
    logs = [(f.stem[len("summary-"):], f.read_text(encoding="utf-8"))
            for f in sorted(DIGESTS.glob("summary-*.md"))[-batches:]]
    since = logs[0][0][4:14] if logs else ""
    rows = []
    if BLACKBOX.exists():
        for line in BLACKBOX.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("ts", "")[:10] >= since:
                rows.append(r)
    print("\n".join(retro_report(logs, rows)))
    return 0


AUDIT_SIMILAR = 0.85   # frases así de parecidas (sin puntuación, con 他/她/它 iguales) se señalan como casi repetidas
SAME_SOUND = str.maketrans("她它", "他他")


def audit_report(entries, sentences, exercises):
    """Repaso de calidad del mazo (review 014: «un contador interno que cada x lotes compruebe que no haya
    redundancias y que cada cosa esté en su HSK correcto»): lo que `check` no ve porque no es un error. Frases casi
    iguales, dos tarjetas del mismo tipo con los mismos objetivos, un nivel escrito a mano para lo que ya está en la
    lista del HSK y otras formas de decirlo que suenan igual. Solo lee; cada punto lo decide el agente en el lote."""
    import difflib
    out = []
    norm = lambda x: re.sub(r"[，。？！、：；…“”‘’,.?!\s]", "", sentence_text(x)).translate(SAME_SOUND)
    texts = {x["id"]: norm(x) for x in sentences if x.get("use") != "drop"}
    refs = {x["id"]: {g.get("ref") for g in x.get("segments", []) if g.get("ref")} for x in sentences}
    by_ref = {}
    for sid in texts:
        for r in refs[sid]:
            by_ref.setdefault(r, set()).add(sid)
    seen, close = set(), []
    for sid, t in texts.items():
        rare = sorted(refs[sid], key=lambda r: len(by_ref.get(r, ())))[:2]   # dos: 他 / 她 no comparten la más rara
        for other in set().union(*(by_ref.get(r, ()) for r in rare)):
            pair = tuple(sorted((sid, other)))
            if other == sid or pair in seen:
                continue
            seen.add(pair)
            u = texts[other]
            if abs(len(t) - len(u)) <= 2 and difflib.SequenceMatcher(None, t, u).ratio() >= AUDIT_SIMILAR:
                close.append(pair)
    out.append(f"Frases casi iguales: {len(close)}")
    out += [f"  {a} · {b}" for a, b in sorted(close)]
    same = {}
    for ex in exercises:
        if ex["type"] in ("cloze", "contrast", "compose", "comprehension") or ex["id"].startswith("x.pair."):
            continue      # huecos, contrastes, construir y comprensión: cada uno con su frase, su miembro o su texto
        key = (ex["type"], tuple(sorted(ex.get("targets", []))), ex.get("sentence"),
               (ex.get("prompt") or {}).get("hanzi"), (ex.get("answer") or {}).get("hanzi"))
        same.setdefault(key, []).append(ex["id"])
    twice = [ids for ids in same.values() if len(ids) > 1]
    out.append(f"Mismo tipo y mismos objetivos: {len(twice)}")
    out += ["  " + " · ".join(ids) for ids in twice]
    levels = hsk_levels()
    hand = [e["id"] for e in entries if e.get("level") and e.get("hanzi") in levels and not e.get("sense_level")]
    out.append(f"Nivel a mano de algo que ya está en la lista del HSK: {len(hand)}")
    out += [f"  {i}" for i in hand]
    sby = {x["id"]: x for x in sentences}
    echo = [(ex["id"], sid) for ex in exercises for sid in ex.get("also", [])
            if sid in sby and (own := sby.get(ex.get("sentence")) or next((sby[t] for t in ex.get("targets", []) if t in sby), None))
            and compact(sentence_pinyin(sby[sid])) == compact(sentence_pinyin(own))]
    out.append(f"Otras formas de decirlo que suenan igual: {len(echo)}")
    out += [f"  {a} · {b}" for a, b in echo]
    return out


def cmd_audit():
    entries, sentences, exercises = load()
    for line in audit_report(entries, sentences, exercises):
        print(line)
    return 0


# ---------------------------------------------------------------- CLI

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lookup").add_argument("query", nargs="+")
    sub.add_parser("hanzi").add_argument("text")
    sub.add_parser("gaps")
    sub.add_parser("audit")
    st = sub.add_parser("stats")
    st.add_argument("--days", type=int, default=STATS_DAYS, help="periodo en días")
    st.add_argument("--no-sync", action="store_true", help="no sincronizar antes (faltarán los repasos del móvil)")
    cf = sub.add_parser("confusions", help="parejas que podrían confundirse y fallos de Anki para ordenarlas (solo lee)")
    cf.add_argument("--top", type=int, default=CONFUSIONS_TOP, help="cuántas parejas listar")
    rt = sub.add_parser("retro")
    rt.add_argument("--batches", type=int, default=MAINTENANCE_EVERY, help="cuántos lotes mirar")
    c = sub.add_parser("check")
    c.add_argument("--allow-missing-audio", action="store_true")
    a = sub.add_parser("audio")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--max-eur", type=float, default=AUDIO_MAX_EUR, help="tope de gasto estimado de esta ejecución")
    sub.add_parser("situations", help="pone al día las palabras de cada situación y dice lo que queda fuera del mazo")
    b = sub.add_parser("build")
    b.add_argument("--allow-missing-audio", action="store_true")
    u = sub.add_parser("push")
    u.add_argument("--allow-missing-audio", action="store_true")
    u.add_argument("--no-sync", action="store_true")
    u.add_argument("--phone-synced", action="store_true", help="YAGO confirmó que el móvil está sincronizado")
    u.add_argument("--prune", action="store_true", help="borrar notas del mazo cuyo ejercicio ya no existe")
    u.add_argument("--reset", action="store_true", help="fase de pruebas: todo el mazo vuelve a nuevas, sin progreso")
    u.add_argument("--force", action="store_true", help=f"con --prune, borrar aunque haya más de {PRUNE_MAX} huérfanas; con --reset, reiniciar aunque la fase de pruebas esté cerrada")
    u.add_argument("--dry-run", action="store_true", help="compila y dice qué haría la importación; no toca Anki")
    pg = sub.add_parser("progress", help="tarjetas que perdieron su programación; traslado a una tarjeta nueva")
    pg.add_argument("--transfer", nargs=2, metavar=("VIEJO", "NUEVO"), help="IDs de ejercicio: programación de VIEJO a NUEVO")
    pg.add_argument("--apply", action="store_true", help="aplicar el traslado (sin esto, solo se muestra)")
    sp = sub.add_parser("surplus", help="tarjetas que una norma deja sobrantes, con y sin repasos (solo lee)")
    sp.add_argument("--retire", action="store_true", help="quitar de 3-data/ las sobrantes que nunca se estudiaron")
    pl = sub.add_parser("plan")
    pl.add_argument("--doc", metavar="LOTE", help="escribe 1-inbox/review-<LOTE>.md")
    od = sub.add_parser("orden")
    od.add_argument("--next", type=int, default=ORDEN_NEXT, dest="next_n",
                    help="cuántas próximas palabras óptimas listar")
    sub.add_parser("notebook")
    sub.add_parser("materials")
    at = sub.add_parser("attic")
    at.add_argument("batch", nargs="?", metavar="LOTE", help="qué despiertan las entradas nuevas de este lote")
    cb = sub.add_parser("close-batch")
    cb.add_argument("batch", metavar="LOTE", help="NNN-AAAA-MM-DD-tema")
    cb.add_argument("--dry-run", action="store_true", help="mostrar lo que haría sin mover nada")
    sub.add_parser("export")
    sh = sub.add_parser("ship", help="arreglo fuera de lote: check, cuaderno, exportación y push; git a mano")
    sh.add_argument("--phone-synced", action="store_true", help="YAGO confirmó que el móvil está sincronizado")
    sh.add_argument("--no-sync", action="store_true")
    sh.add_argument("--dry-run", action="store_true", help="compila y dice qué haría la importación; no toca Anki")
    sc = sub.add_parser("scaffold")
    sc.add_argument("--write", action="store_true", help="escribir las tarjetas (sin esto, solo se listan)")
    args = p.parse_args()
    import time
    started, rc, exc = time.time(), None, None
    _RUN.clear()
    try:
        rc = run(args)
        return rc
    except Exception as e:      # se apunta y se deja subir: la caja negra no esconde nada
        exc = f"{type(e).__name__}: {e}"[:300]
        raise
    finally:
        blackbox(sys.argv[1:], rc, time.time() - started, exc)


def run(args):
    if args.cmd == "stats":
        return cmd_stats(args.days, not args.no_sync)
    if args.cmd == "retro":
        return cmd_retro(args.batches)
    if args.cmd == "confusions":
        return cmd_confusions(args.top)
    if args.cmd == "audit":
        return cmd_audit()
    if args.cmd == "hanzi":
        return cmd_hanzi(args.text)
    if args.cmd == "lookup":
        return cmd_lookup(args.query) or 0
    if args.cmd == "gaps":
        return cmd_gaps() or 0
    if args.cmd == "check":
        return cmd_check(not args.allow_missing_audio)
    if args.cmd == "audio":
        return cmd_audio(args.dry_run, args.max_eur)
    if args.cmd == "situations":
        return cmd_situations()
    if args.cmd == "push":
        return cmd_push(args.allow_missing_audio, not args.no_sync, args.prune, args.reset, args.force,
                        args.phone_synced, args.dry_run)
    if args.cmd == "progress":
        return cmd_progress(args.transfer, args.apply)
    if args.cmd == "surplus":
        return cmd_surplus(args.retire)
    if args.cmd == "plan":
        return cmd_plan(args.doc)
    if args.cmd == "orden":
        return cmd_orden(args.next_n)
    if args.cmd == "notebook":
        return cmd_notebook()
    if args.cmd == "attic":
        return cmd_attic(args.batch)
    if args.cmd == "scaffold":
        return cmd_scaffold(args.write)
    if args.cmd == "export":
        return cmd_export()
    if args.cmd == "ship":
        return cmd_ship(args.phone_synced, not args.no_sync, args.dry_run)
    if args.cmd == "close-batch":
        return cmd_close_batch(args.batch, args.dry_run)
    if args.cmd == "materials":
        return cmd_materials()
    return cmd_build(args.allow_missing_audio)


if __name__ == "__main__":
    sys.exit(main())
