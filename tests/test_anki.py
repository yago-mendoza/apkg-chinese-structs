"""Pruebas de anki.py. Ejecutar: .\\.venv\\Scripts\\python -m unittest discover -s tests"""
import datetime
import io
import json
import re
import shutil
import subprocess
import tempfile
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import anki  # noqa: E402


def plain(fields):
    """Los campos de una tarjeta sin los colores de tono ni los enlaces al cuaderno: las pruebas de contenido no
    dependen de ellos."""
    return {k: anki.strip_notebook_links(anki.strip_tone_spans(v)) if isinstance(v, str) else v for k, v in fields.items()}


class Pinyin(unittest.TestCase):
    def test_numeric_to_marked(self):
        for numeric, marked in [("ni3 hao3", "nǐ hǎo"), ("xie4 xie5", "xiè xie"), ("nv3", "nǚ"),
                                ("liu4", "liù"), ("gui4", "guì"), ("shen2 me", "shén me")]:
            self.assertEqual(anki.numeric_to_marked(numeric), marked)

    def test_tone_digits(self):
        self.assertEqual(anki.tones_to_numeric("什么", "25"), "shen2 me5")
        self.assertIsNone(anki.tones_to_numeric("什么", "2"))

    def test_syllables_and_erhua(self):
        self.assertEqual(anki.syllable_tones("你好", "nǐ hǎo"), [("ni", 3), ("hao", 3)])
        self.assertEqual(anki.syllable_tones("哪儿", "nǎr"), [("na", 3), ("r", "erhua")])
        self.assertEqual(anki.to_numeric("哪儿", "nǎr"), "nar3")
        self.assertEqual(anki.to_numeric("女儿", "nǚ'ér"), "nü3 er2")
        self.assertIsNone(anki.syllable_tones("你好", "nǐ"))

    def test_tone_traps(self):
        self.assertEqual(anki.tone_traps("什么", "shénme"), {"neutro"})
        self.assertEqual(anki.tone_traps("你好", "nǐ hǎo"), {"3+3"})
        self.assertIn("不/一", anki.tone_traps("不是", "bú shì"))
        self.assertEqual(anki.tone_traps("老师", "lǎoshī"), set())

    def test_ipa(self):
        self.assertEqual(anki.ipa("先生", "xiānsheng"), "ɕjɛn˥ ʂɤŋ")
        self.assertEqual(anki.ipa("哪儿", "nǎr"), "naɻ˧˩˧")

    def test_audio_rate(self):
        self.assertEqual(anki.audio_rate("上午"), anki.AZURE_RATE_WORD)
        self.assertEqual(anki.audio_rate("你好吗？"), anki.AZURE_RATE)


def word(iid, hanzi, pinyin, use="say", role="content", theme="saludos", kind="word"):
    return {"id": iid, "kind": kind, "hanzi": hanzi, "pinyin": pinyin, "use": use, "role": role, "theme": theme,
            "meaning": {"es": "prueba"}}


class Coverage(unittest.TestCase):
    def test_required_by_use(self):
        req = lambda it: anki.required_cards(it, {})
        self.assertEqual(req(word("w.a", "水", "shuǐ")), {"read", "listen", "produce"})
        self.assertEqual(req(word("w.b", "吗", "ma", role="function")), {"read", "listen", "produce-sentence"})
        self.assertEqual(req(word("w.c", "什么", "shénme", role="function")),
                         {"read", "listen", "produce-sentence", "tones"})
        self.assertEqual(req(word("w.d", "入口", "rùkǒu", use=["read"])), {"read"})
        # Oír una frase para decir, solo si es de clase o se decide a mano (review 011).
        self.assertEqual(req({"id": "s.a", "use": "say", "segments": []}), {"produce"})
        self.assertEqual(req({"id": "s.c", "use": "say", "segments": [], "source": {"origin": "class"}}),
                         {"listen", "produce"})
        self.assertEqual(req({"id": "s.d", "use": "say", "segments": [], "listen": True}), {"listen", "produce"})
        self.assertEqual(req({"id": "s.b", "use": "hear", "segments": []}), {"listen"})

    def test_tones_from_audio_count_as_listening(self):
        self.assertIn("listen", anki.satisfied({"type": "tones", "prompt": {"audio": True}}))
        self.assertNotIn("listen", anki.satisfied({"type": "tones", "prompt": {}}))

    def test_examples_respect_sense(self):
        at = {"id": "s.at", "use": "say", "segments": [{"text": "在", "ref": "w.zai.at"}]}
        prog = {"id": "s.prog", "use": "say", "segments": [{"text": "在", "ref": "w.zai.progressive"}]}
        sby = {"s.at": at, "s.prog": prog}
        ex = {"id": "x.read.zai.at", "type": "read", "targets": ["w.zai.at"]}
        self.assertEqual(anki.examples_for(ex, sby), ["s.at"])

    def test_scaffold_fills_what_plan_asks(self):
        entries, sentences, exercises = anki.load()
        new = word("w.test.pengyou", "朋友", "péngyou", theme="personas")
        new["accept_pinyin_mismatch"] = "prueba"
        entries = entries + [new]
        made, manual = anki.scaffold_exercises(entries, sentences, exercises, datetime.date(2026, 1, 1))
        types = sorted(ex["type"] for _, ex in made if ex["type"] != "charsound")
        self.assertEqual(types, ["listen", "produce", "read", "tones"])
        # 朋友 ya estaba: con la de prueba, 朋 y 友 salen en dos palabras y piden su tarjeta de sonido
        self.assertTrue(all(ex["prompt"]["hanzi"] in "朋友" for _, ex in made if ex["type"] == "charsound"))
        self.assertEqual(manual, [])
        listen = next(ex for _, ex in made if ex["type"] == "listen")
        self.assertEqual(listen["answer"].get("typed"), "peng2 you5")        # lo que se oye se escribe
        base = anki.baseline_exercises()
        if base:
            self.assertFalse({ex["id"] for _, ex in made} & set(base[1]))   # nunca un ID del último lote
        written = [ex | {"theme": theme} for theme, ex in made]   # al escribirlos, su tema es su archivo
        errors, _ = anki.validate(entries, sentences, exercises + written, require_audio=False)
        self.assertEqual([e for e in errors if "w.test" in e], [])


class Comments(unittest.TestCase):
    def test_informal_notes_are_flagged(self):
        for text in ["use paper to practice!", "formal / general ♡", "zǎo ← zǎoshang hǎo.", "Mi profesión"]:
            self.assertIsNotNone(anki.comment_style({"kind": "note", "text": text}), text)
        for text in ["Para practicar, pon una hoja de papel delante de la boca.", "¿Y tú?", "Mi profesión."]:
            self.assertIsNone(anki.comment_style({"kind": "note", "text": text}), text)
        self.assertIsNone(anki.comment_style({"kind": "sound", "text": "xiEnshAng"}))

    def test_repository_notes_are_clean(self):
        entries, sentences, exercises = anki.load()
        dirty = [(it["id"], c["text"]) for it in entries + sentences + exercises for c in it.get("comments", [])
                 if anki.comment_style(c)]
        self.assertEqual(dirty, [])


class Quality(unittest.TestCase):
    """Reglas de calidad deterministas (anki.quality_rules y compañía)."""

    def run_rules(self, entries=(), sentences=(), exercises=()):
        errors, warnings = [], []
        eby = {e["id"]: e for e in entries}
        sby = {s["id"]: s for s in sentences}
        anki.quality_rules(list(entries), list(sentences), list(exercises), eby, sby, errors, warnings)
        return errors, warnings

    def test_cross_level_words_in_notes_need_a_mark(self):
        levels = anki.hsk_levels()
        self.assertEqual(anki.unmarked_levels("Hablando basta 没错.", 1, set(), levels), ["没错 [HSK 4]"])
        self.assertEqual(anki.unmarked_levels("Hablando, 没错 [HSK 4].", 1, set(), levels), [])
        self.assertEqual(anki.unmarked_levels("两个人 «dos personas».", 1, {"两", "个", "人"}, levels), [])
        self.assertEqual(anki.unmarked_levels("En 迎 hay una sonrisa.", 1, set(), levels), [])   # un hanzi suelto es una pieza

    def test_entries_need_a_level(self):
        e = word("w.test.x", "伍", "wǔ")          # no está en la lista del HSK
        errors, _ = self.run_rules([e])
        self.assertTrue(any("sin nivel" in x for x in errors))
        errors, _ = self.run_rules([{**e, "level": 2, "level_reason": "prueba"}])
        self.assertFalse(any("sin nivel" in x for x in errors))

    def test_character_status_and_components(self):
        errors, _ = self.run_rules([{"id": "c.test.a", "kind": "character", "hanzi": "师", "pinyin": "shī", "use": "read"}])
        self.assertTrue(any("standalone" in x for x in errors))
        errors, _ = self.run_rules([{"id": "c.test.b", "kind": "component", "hanzi": "扌", "pinyin": "shǒu", "use": "say",
                                     "level": 1, "level_reason": "prueba"}])
        self.assertTrue(any("componente no se oye" in x for x in errors))
        mouth = {"id": "c.test.c", "kind": "component", "hanzi": "口", "pinyin": "kǒu", "use": "read"}
        errors, _ = self.run_rules([mouth])                 # 口 también es palabra (HSK 1): no puede decir que no lo es
        self.assertTrue(any("también es palabra" in x for x in errors))
        errors, _ = self.run_rules([{**mouth, "as_word": {"es": "boca"}}])
        self.assertFalse(any("también es palabra" in x for x in errors))
        self.assertIn("Suelto también es palabra: 口 kǒu «boca»", anki.status_text({**mouth, "as_word": {"es": "boca"}}))

    def test_word_listening_and_production_are_typed(self):
        e = word("w.test.y", "你", "nǐ")
        x = {"id": "x.test.listen", "type": "listen", "targets": ["w.test.y"], "answer": {"hanzi": "你"}}
        errors, _ = self.run_rules([e], exercises=[x])
        self.assertTrue(any("sin respuesta escrita" in m for m in errors))

    def test_sentences_link_every_chinese_piece(self):
        s = {"id": "s.test", "segments": [{"text": "大卫"}, {"text": "。"}]}
        errors, _ = self.run_rules(sentences=[s])
        self.assertTrue(any("no enlaza" in m for m in errors))

    def test_cloze_sentence_is_chosen_by_rule(self):
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        used = {x["sentence"] for x in exercises if x.get("type") == "cloze"}
        cands = [s["id"] for s in sentences if any(g.get("ref") == "w.le" for g in s["segments"])]
        pick = anki.cloze_sentence("w.le", cands, sby, eby, exercises)
        free = [c for c in cands if c not in used]
        if free:
            self.assertNotIn(pick, used)


class Repository(unittest.TestCase):
    def test_current_data_is_valid(self):
        errors, _ = anki.validate(*anki.load(), require_audio=True)
        self.assertEqual(errors, [])

    def test_themes_are_well_formed(self):
        for t in anki.load_themes():
            self.assertTrue({"id", "title"} <= set(t) <= {"id", "title", "keep"}, t)

    def test_characters_are_computed_and_explained(self):
        entries, _, _ = anki.load()
        chars = anki.export_characters(entries, anki.hsk_levels())
        self.assertEqual(set(chars), set(anki.deck_chars(entries)))         # cada hanzi del mazo, y nada más
        qiu = chars["球"]                                                    # 球 = 王 (significado) + 求 qiú (sonido)
        self.assertEqual(qiu["type"], "pictophonetic")
        self.assertEqual(qiu["phonetic"], {"char": "求", "pinyin": "qiú", "match": "same"})
        self.assertIn({"char": "王", "role": "meaning"}, [{k: x[k] for k in ("char", "role")} for x in qiu["parts"]])
        for ch, c in chars.items():
            # Todos tienen su porqué; el discutido no se publica, pero entonces tiene glosa y algo para recordarlo.
            if c["originDisputed"]:
                self.assertTrue((c["gloss"] or {}).get("es"), ch)
            else:
                self.assertTrue((c["origin"] or {}).get("es"), ch)
        self.assertEqual(anki.sound_match("mén", "mén"), "same")
        self.assertEqual(anki.sound_match("men", "mén"), "tone")

    def test_export_is_public_only(self):
        entries, sentences, exercises = anki.load()
        data = anki.export_dictionary(entries, sentences, exercises)
        self.assertEqual(data["schemaVersion"], anki.EXPORT_SCHEMA)
        text = json.dumps(data, ensure_ascii=False)
        self.assertNotIn('"private"', text)
        self.assertNotIn("x.", " ".join(e["id"] for e in data["entries"]))     # nada de ejercicios
        private = [c["text"] for e in entries for c in e.get("comments", []) if c.get("private", True) is not False]
        for t in private:
            self.assertNotIn(t, text)
        for e in data["entries"]:
            if e.get("audio"):
                self.assertTrue((anki.ROOT / e["audio"]).exists(), e["audio"])
        self.assertEqual(len(data["cards"]), len(exercises))
        self.assertEqual(data["cardCss"], anki.CSS.strip())
        for slot in anki.SLOTS:                                            # cada hueco tiene su color
            self.assertIn(f".slot-{slot} ", data["cardCss"])
        for c in data["cards"]:
            html = c["front"] + c["back"] + c["notes"]
            self.assertNotIn("[sound:", html)
            self.assertNotIn('class="nb"', html)                          # los enlaces al cuaderno, solo en Anki
            for path in re.findall(r'data-audio="([^"]+)"', html):
                self.assertTrue((anki.ROOT / path).exists(), path)
        # Lo que la web ya no deriva: tipo de entrada, lista del HSK, conexiones y qué entrena y enseña cada tarjeta.
        by = {e["id"]: e for e in data["entries"]}
        ids = set(by) | {s["id"] for s in data["sentences"]}
        types = {"word", "charword", "bound", "component", "expression", "structure", "pronunciation"}
        self.assertTrue(all(e["entryType"] in types for e in data["entries"]))
        self.assertEqual((by["w.laoshi"]["entryType"], by["w.wo"]["entryType"]), ("word", "charword"))
        self.assertEqual(by["st.hen-adj"]["entryType"], "structure")
        self.assertFalse(by["st.hen-adj"]["levelEstimated"])
        self.assertIsNone(by["st.hen-adj"]["onHskList"])
        self.assertTrue(by["w.laoshi"]["onHskList"])
        self.assertEqual(by["w.ben"]["connection"]["with"], ["本"])
        for c in data["cards"]:
            self.assertTrue(c["targets"] and set(c["targets"] + c["examples"]) <= ids, c["id"])

    def test_part_of_speech(self):
        w = lambda h, **k: {"id": "w.t", "kind": "word", "hanzi": h, **k}
        self.assertEqual(anki.pos_of(w("我")), "pronombre")
        self.assertEqual(anki.pos_of(w("个")), "clasificador")
        self.assertEqual(anki.pos_of(w("什么")), "interrogativo")          # la lista lo da como pronombre
        self.assertEqual(anki.pos_of(w("对", pos="adjetivo")), "adjetivo")
        self.assertEqual(anki.pos_of({"kind": "expression", "hanzi": "你好"}), "expresion")
        self.assertIsNone(anki.pos_of({"kind": "character", "hanzi": "们"}))
        e = w("对", pos="adjetivo")
        errors, warnings = [], []
        anki.grammar_rules([e], [], {"w.t": e}, {}, errors, warnings)
        self.assertTrue(any("pos_reason" in m for m in warnings))

    def test_structures(self):
        self.assertEqual(anki.pattern_tokens("{S} + 很 + {Adj}"), [("slot", "S"), ("fixed", "很"), ("slot", "Adj")])
        self.assertEqual(anki.pattern_tokens("{S} + {Adj} + 吗？")[-2:], [("fixed", "吗"), ("punct", "？")])
        words = [{"id": "w.ta", "kind": "word", "hanzi": "他", "pinyin": "tā"},
                 {"id": "w.hen", "kind": "word", "hanzi": "很", "pinyin": "hěn"},
                 {"id": "w.gao", "kind": "word", "hanzi": "高", "pinyin": "gāo"},
                 {"id": "w.pengyou", "kind": "word", "hanzi": "朋友", "pinyin": "péngyou"}]
        seg = lambda *ids: {"segments": [{"text": i, "ref": i} for i in ids]}
        good = {"id": "s.good", **seg("w.ta", "w.hen", "w.gao")}
        odd = {"id": "s.odd", **seg("w.ta", "w.hen", "w.pengyou")}
        st = {"id": "st.t", "kind": "structure", "pattern": "{S} + 很 + {Adj}", "refs": ["w.hen"],
              "meaning": {"es": "describir"}, "examples": ["s.good"]}
        errors, warnings = [], []
        anki.grammar_rules(words + [st], [good], {e["id"]: e for e in words + [st]}, {"s.good": good}, errors, warnings)
        self.assertEqual((errors, warnings), ([], []))
        errors, warnings = [], []
        bad = {**st, "examples": ["s.odd"]}
        anki.grammar_rules(words + [bad], [odd], {e["id"]: e for e in words + [bad]}, {"s.odd": odd}, errors, warnings)
        self.assertTrue(any("ocupa el hueco" in m for m in warnings))        # 朋友 no es un adjetivo
        errors, warnings = [], []
        anki.grammar_rules(words + [{**st, "refs": []}], [good], {e["id"]: e for e in words}, {"s.good": good}, errors, warnings)
        self.assertTrue(any("refs deben ser" in m for m in errors))

    def test_structure_cards_oppose_a_calque(self):
        """Una estructura se practica frente a su calco erróneo, nunca con «di una frase» (YAGO, 2026-10-01)."""
        words = [{"id": "w.ta", "kind": "word", "hanzi": "他", "pinyin": "tā"},
                 {"id": "w.hen", "kind": "word", "hanzi": "很", "pinyin": "hěn"},
                 {"id": "w.gao", "kind": "word", "hanzi": "高", "pinyin": "gāo"}]
        good = {"id": "s.good", "use": "say", "theme": "describir", "translation": {"es": "Él es alto."},
                "segments": [{"text": "他", "ref": "w.ta", "pinyin": "tā"}, {"text": "很", "ref": "w.hen", "pinyin": "hěn"},
                             {"text": "高", "ref": "w.gao", "pinyin": "gāo"}, {"text": "。"}]}
        st = {"id": "st.t", "kind": "structure", "use": "say", "theme": "estructuras", "pattern": "{S} + 很 + {Adj}",
              "refs": ["w.hen"], "meaning": {"es": "describir"}, "examples": ["s.good"]}

        def errors_for(s):
            errors, warnings = [], []
            anki.grammar_rules(words + [s], [good], {e["id"]: e for e in words + [s]}, {"s.good": good}, errors, warnings)
            return errors
        self.assertTrue(any("falta contrast" in m for m in errors_for(st)))
        same = {**st, "contrast": {"right": "s.good", "wrong": "他很高。", "why": {"es": "x"}}}
        self.assertTrue(any("igual que la frase buena" in m for m in errors_for(same)))
        ok = {**st, "contrast": {"right": "s.good", "wrong": "他是高。", "why": {"es": "Sin 是."}}}
        self.assertEqual(errors_for(ok), [])
        made, _ = anki.scaffold_exercises(words + [ok], [good], [], datetime.date(2026, 10, 1))
        cards = [ex for _, ex in made if ex["type"] == "pattern"]
        self.assertEqual(len(cards), 1)
        self.assertTrue(cards[0]["id"].startswith("x.calque."))
        self.assertEqual(cards[0]["sentence"], "s.good")
        self.assertNotIn("Di una frase", cards[0]["prompt"]["text"])
        options = [hz for hz, _ in anki.calque_options(cards[0], ok, {"s.good": good})]
        self.assertEqual(sorted(options), sorted(["他是高。", "他很高。"]))

    def test_standard_mandarin_and_soundalikes(self):
        """Nada de erhua; aviso de palabras que suenan igual sin contrastar; los parecidos al oído se contrastan
        oyendo (YAGO, 2026-10-01)."""
        nar = {"id": "w.t.nar", "kind": "word", "hanzi": "哪儿", "pinyin": "nǎr", "use": "hear"}
        self.assertTrue(anki.is_erhua(nar))
        self.assertFalse(anki.is_erhua({"hanzi": "女儿", "pinyin": "nǚ'ér"}))
        shi = {"id": "w.t.shi", "kind": "word", "hanzi": "是", "pinyin": "shì", "use": "say", "theme": "presentarse"}
        ten = {"id": "w.t.ten", "kind": "word", "hanzi": "十", "pinyin": "shí", "use": "say", "theme": "numeros"}
        sent = {"id": "s.t", "segments": [{"text": "哪儿", "ref": "w.t.nar"}]}

        def run(entries, sentences=()):
            errors, warnings = [], []
            anki.standard_rules(entries, list(sentences), {e["id"]: e for e in entries}, errors, warnings)
            return errors, warnings
        errors, _ = run([nar])
        self.assertTrue(any("erhua" in m for m in errors))
        errors, _ = run([{**nar, "use": "drop"}], [sent])
        self.assertTrue(any("descartada" in m for m in errors))
        _, warnings = run([shi, ten])
        self.assertTrue(any("suenan igual" in m for m in warnings))
        grp = {"id": "g.t", "kind": "group", "basis": "soundalike", "theme": "presentarse",
               "members": [{"ref": "w.t.shi", "cue": "ser"}, {"ref": "w.t.ten", "cue": "diez"}]}
        _, warnings = run([shi, ten, grp])
        self.assertEqual(warnings, [])
        made, _ = anki.scaffold_exercises([shi, ten, grp], [], [], datetime.date(2026, 10, 1))
        contrast = [ex for _, ex in made if ex["type"] == "contrast"]
        self.assertEqual(len(contrast), 2)
        self.assertTrue(all(ex["prompt"].get("audio") for ex in contrast))      # se oye y se elige
        self.assertTrue(anki.wants_audio(contrast[0], {"g.t": grp}))

    def test_confusable_partner_has_its_own_labelled_example(self):
        yao = {"id": "w.t.yao", "kind": "word", "hanzi": "要", "pinyin": "yào"}
        ai = {"id": "w.t.ai", "kind": "word", "hanzi": "爱", "pinyin": "ài"}
        grp = {"id": "g.t", "kind": "group", "basis": "set", "members": [{"ref": "w.t.yao"}, {"ref": "w.t.ai"}]}
        sby = {f"s.y{i}": {"id": f"s.y{i}", "use": "say", "segments": [{"text": "要", "ref": "w.t.yao"}]} for i in range(3)}
        sby["s.a"] = {"id": "s.a", "use": "say", "segments": [{"text": "爱", "ref": "w.t.ai"}]}
        eby = {e["id"]: e for e in (yao, ai, grp)}
        ex = {"id": "x.t", "type": "read", "targets": ["w.t.yao"]}
        out = anki.examples_for(ex, sby, eby)
        self.assertNotIn("s.a", out)                    # mezclada con los ejemplos parecía un ejemplo equivocado
        self.assertEqual(anki.partner_example(ex, sby, eby), (ai, "s.a"))

    def test_whole_clause_slot(self):
        words = [{"id": "w.ru", "kind": "word", "hanzi": "如果", "pinyin": "rúguǒ"},
                 {"id": "w.ni", "kind": "word", "hanzi": "你", "pinyin": "nǐ"}]
        st = {"id": "st.t", "kind": "structure", "pattern": "如果 + {Frase}", "refs": ["w.ru"], "meaning": {"es": "si"},
              "examples": ["s.t"]}
        s = {"id": "s.t", "segments": [{"text": "如果", "ref": "w.ru"}, {"text": "你", "ref": "w.ni"}]}
        errors, warnings = [], []
        anki.grammar_rules(words + [st], [s], {e["id"]: e for e in words + [st]}, {"s.t": s}, errors, warnings)
        self.assertEqual((errors, warnings), ([], []))

    def test_hanzi_connections(self):
        """La conexión es del carácter, enlaza solo con lo que ya está en el mazo, y las series fonéticas sin
        contar se avisan (YAGO, 2026-10-01)."""
        self.assertEqual(anki.phonetic_of("请"), "青")                   # datos de sources/hanzi/
        men = {"id": "w.t.men", "kind": "word", "hanzi": "门", "pinyin": "mén", "use": "say"}
        wen = {"id": "w.t.wen", "kind": "word", "hanzi": "问", "pinyin": "wèn", "use": "say"}
        women = {"id": "w.t.women", "kind": "word", "hanzi": "我们", "pinyin": "wǒmen", "use": "say"}
        mens = {"id": "c.t.men", "kind": "character", "hanzi": "们", "pinyin": "men", "use": "context", "standalone": "no"}
        entries = [men, wen, women, mens]
        chars = anki.deck_chars(entries)
        self.assertEqual(sorted(anki.sound_family("门", "men", chars)), ["们", "问"])

        def run(es):
            errors, warnings = [], []
            anki.connection_rules(es, [], {e["id"]: e for e in es}, {}, errors, warnings)
            return errors, warnings
        _, warnings = run(entries)
        self.assertTrue(any("serie fonética" in m for m in warnings))
        told = {**men, "connection": {"kind": "sound", "with": ["们", "问"], "text": "门 da el sonido a 们 y a 问."}}
        self.assertEqual(run([told, wen, women, mens]), ([], []))
        bad = {**men, "connection": {"kind": "sound", "with": ["闻"], "text": "门 da el sonido a 闻."}}
        errors, _ = run([bad, wen, women, mens])
        self.assertTrue(any("no está en el mazo" in m for m in errors))
        # 我们 hereda la conexión de su carácter 们, si la tiene; una como mucho
        home = {**mens, "connection": {"kind": "sound", "with": ["门"], "text": "门 da el sonido a 们."}}
        self.assertIs(anki.connection_for(women, [men, wen, women, home]), home["connection"])
        self.assertIsNone(anki.connection_for(wen, [men, wen, women, mens]))

    def test_scaffold_appends_to_an_empty_list(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "exercises").mkdir()
            path = Path(tmp) / "exercises" / "vacio.yaml"
            path.write_text("# Ejercicios\n\nexercises: []\n", encoding="utf-8")
            with mock.patch.object(anki, "DATA", Path(tmp)):
                anki.append_exercises("vacio", [{"id": "x.t", "type": "read"}])
            self.assertEqual([x["id"] for x in anki.load_yaml(path)["exercises"]], ["x.t"])

    def test_attic_wakes_by_rule(self):
        gou = {"id": "a.gou", "hanzi": "狗", "links": ["猫", "动物"]}
        ri = {"id": "a.ri", "hanzi": "日", "links": ["星期"]}
        color = {"id": "a.huise", "hanzi": "灰色", "links": ["颜色"]}
        w = lambda h: {"hanzi": h}
        attic = [gou, ri, color]
        self.assertEqual(anki.attic_awake(attic, [w("小猫")]), [])            # 猫 suelto no despierta con 小猫
        self.assertEqual([a["id"] for a, _ in anki.attic_awake(attic, [w("猫")])], ["a.gou"])
        self.assertEqual([a["id"] for a, _ in anki.attic_awake(attic, [w("生日")])], ["a.ri"])
        self.assertEqual([a["id"] for a, _ in anki.attic_awake(attic, [w("颜色好看")])], ["a.huise"])
        self.assertEqual(anki.attic_awake([{**gou, "snooze": "003-x"}], [w("猫")], snoozed_for="003-x"), [])

    def test_attic_rules(self):
        base = {"id": "a.t", "hanzi": "狗", "pinyin": "gǒu", "meaning": {"es": "perro"}, "theme": "cosas",
                "links": ["猫"], "reason": "prueba", "source": {"batch": "x"}, "notes": []}
        errors, warnings = [], []
        anki.attic_rules([base], [], errors, warnings)
        self.assertEqual((errors, warnings), ([], []))
        errors, warnings = [], []
        anki.attic_rules([base, {**base, "id": "a.t2"}, {**base, "id": "a.t3", "hanzi": "猫", "links": []}],
                         [{"hanzi": "狗"}], errors, warnings)
        self.assertTrue(any("dos veces" in e for e in errors))
        self.assertTrue(any("sin links" in e for e in errors))
        self.assertTrue(any("ya está en el mazo" in w for w in warnings))

    def test_bound_character_takes_the_level_of_its_word(self):
        levels = anki.hsk_levels()
        ru = {"id": "c.t.ru", "kind": "character", "hanzi": "入", "pinyin": "rù", "standalone": "rare"}
        rukou = {"id": "w.t.rukou", "kind": "word", "hanzi": "入口", "pinyin": "rùkǒu"}
        self.assertEqual(anki.level_of("c.t.ru", {"c.t.ru": ru}, {}, levels), levels["入"])
        self.assertEqual(anki.level_of("c.t.ru", {"c.t.ru": ru, "w.t.rukou": rukou}, {}, levels), levels["入口"])

    def test_examples_never_come_from_a_higher_level(self):
        entries, sentences, exercises = anki.load()
        eby, sby, levels = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}, anki.hsk_levels()
        for ex in exercises:
            card = max([lv for lv in (anki.level_of(t, eby, sby, levels) for t in ex.get("targets", [])) if lv] or [0])
            if not card:
                continue
            for sid in anki.examples_for(ex, sby, eby):
                if sid in ex.get("reveal", []):
                    continue
                self.assertLessEqual(anki.level_of(sid, eby, sby, levels) or 0, card, (ex["id"], sid))

    def test_history_cache_gives_the_same_days(self):
        entries, sentences, exercises = anki.load()
        level = lambda x: None
        full, cache = anki.deck_history(exercises, level)
        again, cache2 = anki.deck_history(exercises, level, cache)
        self.assertEqual(full, again)
        self.assertEqual(cache, cache2)

    def test_close_batch_rejects_bad_names(self):
        _, errors = anki.close_batch_plan("2-foo")
        self.assertTrue(errors)

    def test_close_batch_keeps_class_recordings_out_of_git(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            inbox, audio = Path(tmp) / "inbox", Path(tmp) / "class-audio"
            inbox.mkdir()
            (inbox / "clase.m4a").write_bytes(b"")
            with mock.patch.object(anki, "INBOX", inbox), mock.patch.object(anki, "HISTORY", inbox / "history"),                     mock.patch.object(anki, "CLASS_AUDIO", audio):
                _, errors = anki.close_batch_plan("999-2026-01-01-prueba")
                self.assertTrue(any("sin transcribir" in e for e in errors))
                (audio / "clase").mkdir(parents=True)
                (audio / "clase" / "transcript.md").write_text("x", encoding="utf-8")
                actions, _ = anki.close_batch_plan("999-2026-01-01-prueba")
            dest = [dst for _, src, dst in actions if src.name == "clase.m4a"]
            self.assertEqual(dest, [audio / "clase" / "clase.m4a"])

    def test_disputed_origins_are_not_told(self):
        entries, sentences, _ = anki.load()
        notes, _ = anki.load_hanzi_notes()
        self.assertTrue(anki.origin_disputed({"confidence": "medium"}))
        self.assertFalse(anki.origin_disputed({"confidence": "medium", "override": "comprobado"}))
        html = anki.character_lines("再见", "es", entries)
        self.assertNotIn("discutido", html)                       # el origen de 再 es discutido: no se cuenta
        self.assertIn("Para recordarlo", html)                    # su imagen para recordarlo, sí
        self.assertIn("ver", html)                                # y lo mínimo de cada carácter: 见 «ver»
        chars = anki.export_characters(entries, anki.hsk_levels())
        disputed = [c for c, n in notes.items() if anki.origin_disputed(n) and c in chars]
        self.assertTrue(disputed)
        self.assertTrue(all(chars[c]["origin"] is None and chars[c]["originDisputed"] for c in disputed))

    def test_components_say_the_real_word(self):
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        comps = [e for e in entries if e.get("kind") == "component"]
        self.assertTrue(comps and all(e.get("real_word") for e in comps))    # todos dicen la palabra de verdad
        self.assertEqual(eby["c.mu.eye"]["real_word"]["hanzi"], "眼睛")
        self.assertNotIn("boca", eby["c.kou.mouth"]["as_word"]["es"])        # 口 suelto no es «boca»: eso es 嘴
        x = next(x for x in exercises if "c.mu.eye" in x.get("targets", []))
        notes = anki.card_fields(x, eby, sby, {}, set())["notes"]
        self.assertIn("Para decirlo", notes)
        self.assertIn("眼睛", notes)
        errors, warnings = [], []
        bad = dict(eby["c.mu.eye"], real_word={"hanzi": "眼睛"})               # sin pinyin ni explicación
        errors, warnings = anki.validate([bad if e["id"] == "c.mu.eye" else e for e in entries], sentences, exercises,
                                         require_audio=False)
        self.assertTrue(any("real_word" in e for e in errors))

    def test_one_meaning_per_card(self):
        # YAGO, 2026-12-11: una tarjeta que enseña algo nuevo da una sola forma con un solo sentido (`one-meaning-per-card`).
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        picks = anki.char_sound_picks(entries)
        self.assertNotIn("便", picks)                        # pián en 便宜, biàn en 方便: suelto pediría las dos
        self.assertTrue(all(len(v["readings"]) == 1 for v in picks.values()))
        bad = {"id": "x.charsound.t", "type": "charsound", "targets": ["w.pianyi"], "prompt": {"hanzi": "便"},
               "answer": {"hanzi": "便", "pinyin": "pián / biàn", "meaning": "Sale en 便宜."}}
        errors, _ = anki.validate(entries, sentences, exercises + [bad], require_audio=False)
        self.assertTrue(any("x.charsound.t" in e and "varias lecturas" in e for e in errors))
        # La ficha de una palabra da cada carácter en la lectura con que sale, con su glosa de esa lectura.
        notes, _ = anki.load_hanzi_notes()
        self.assertEqual(anki.char_gloss(notes["便"], "pián"), notes["便"]["readings"]["pián"]["es"])
        self.assertNotIn("pián", anki.char_gloss(notes["便"], "biàn"))
        ficha = anki.word_ficha(eby["w.fangbian"], eby, sby, 9)
        self.assertNotIn("barato", ficha)
        # Un solo hanzi: ni «Otros sentidos» ni la glosa del carácter, que traerían los demás sentidos.
        x = next(x for x in exercises if x["type"] == "read" and x["targets"] == ["w.zai.at"])
        f = plain(anki.card_fields(x, eby, sby, {}, set()))
        self.assertNotIn("Otros sentidos", f["back"] + f.get("notes", ""))
        self.assertNotIn("Su carácter", anki.word_ficha(eby["w.zai.at"], eby, sby, 9))

    def test_theory_says_one_character_one_sound_with_exceptions(self):
        terms = {t["id"]: t for t in anki.load_theory()}
        self.assertIn("t.polyphones", terms)
        self.assertIn("多音字", terms["t.polyphones"]["text"]["es"])
        self.assertIn("十 shí", terms["t.polyphones"]["text"]["es"])         # 十 no es shì: va aparte, con su tono
        self.assertTrue(anki.matches_but_neutral("眼睛", "yǎnjing"))          # el neutro del habla vale
        self.assertFalse(anki.matches_but_neutral("眼睛", "yánjing"))         # un tono mal en otra sílaba, no

    def test_tone_pairs(self):
        w = lambda i, hz, py, use="say": {"id": i, "kind": "word", "use": use, "hanzi": hz, "pinyin": py}
        self.assertEqual(anki.tone_pair(w("a", "电视", "diànshì")), "4-4")
        self.assertEqual(anki.tone_pair(w("b", "谢谢", "xièxie")), "4-5")
        self.assertIsNone(anki.tone_pair(w("c", "老师好", "lǎoshī hǎo")))          # solo dos sílabas
        entries = [w("x1", "电视", "diànshì"), w("x2", "爱好", "àihào"), w("x3", "上课", "shàngkè"),
                   w("x4", "电话", "diànhuà", use="read")]                          # solo para leer: no cuenta
        picks = anki.tone_pair_picks(entries)
        self.assertEqual(len(picks), anki.TONE_PAIR_WORDS)
        self.assertNotIn("x4", picks)
        self.assertIn("tones", anki.required_cards(entries[0], {}, frozenset(picks | {"x1"})))
        self.assertEqual(len(anki.TONE_PAIRS), 20)

    def test_reading_comprehension(self):
        entries, sentences, _ = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        text = ["s.beijing-hen-re", "s.beijing-hen-da", "s.mingtian-hui-xiayu"]
        ok = {"id": "x.comprehension.t", "type": "comprehension", "targets": text, "script": "hanzi",
              "question": {"sentence": "s.beijing-xiayu-ma"}, "answer": {"meaning": "Mañana."}}
        def run(ex):
            errors, warnings = [], []
            anki.comprehension_rules(ex, eby, sby, errors, warnings)
            return errors
        self.assertEqual(run(ok), [])
        self.assertTrue(run({**ok, "targets": text[:1]}))                       # una frase sola no es un texto
        self.assertTrue(run({**ok, "targets": text + ["w.ta"]}))                 # solo frases
        self.assertTrue(run({**ok, "script": "pinyin"}))                         # nunca pinyin solo
        self.assertTrue(run({**ok, "question": {}}))
        self.assertTrue(run({**ok, "answer": {}}))
        self.assertEqual(anki.satisfied(ok), {"comprehension"})                  # no cubre la escucha de sus frases
        f = plain(anki.card_fields({**ok, "lang": "es", "prompt": {"text": "Lee."}}, eby, sby, {}, set()))
        front = f["front"]
        self.assertIn("北京很热。北京很大。明天会下雨。", front)                   # un párrafo, en hanzi
        self.assertNotIn("Běijīng", front)                                       # sin pinyin delante
        self.assertLess(front.index("passage"), front.index("<details"))         # la pregunta, plegada, después
        self.assertIn("Běijīng", f["back"])                                      # el pinyin, al girar
        both = plain(anki.card_fields({**ok, "script": "both", "lang": "es", "prompt": {"text": "Lee."}}, eby, sby, {}, set()))
        self.assertIn("Běijīng", both["front"])

    def test_markdown_anchors_like_github(self):
        self.assertEqual(anki.md_slug("✅ Entró, con matices para ahondar"), "-entró-con-matices-para-ahondar")
        self.assertEqual(anki.md_slug("Cómo vas"), "cómo-vas")
        self.assertEqual(anki.md_anchors("## A\n## A\n```\n## no\n```"), {"a", "a-1"})

    def test_review_starts_with_what_must_be_answered(self):
        log = "/2-digests/summary-003-2026-10-01-comer-dinero-y-contrastes.md"
        ok = (f"# Review\n\n{anki.SINE_QUA_NON}\n\n- ¿Es 行 háng o xíng? ([detalle](#por-verificar))\n  > \n"
              f"- ¿Entra 茶? ([log]({log}#cambios-en-el-sistema))\n  > \n\n## Por verificar\n\n- 行\n  > \n")
        self.assertEqual(anki.review_rules("004-x", ok), [])
        self.assertEqual(anki.review_rules("004-x", f"# R\n\n{anki.SINE_QUA_NON}\n\n- (nada)\n"), [])
        def errs(text):
            return " ".join(anki.review_rules("004-x", text))
        self.assertIn("primer apartado", errs("# R\n\n## Cómo vas\n\n" + anki.SINE_QUA_NON + "\n- (nada)\n"))
        self.assertIn("vacío", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\ntexto\n"))
        self.assertIn("enlace", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\n- ¿Algo?\n  > \n"))
        self.assertIn("«>»", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\n- ¿Algo? ([x](#r))\n"))
        many = "".join(f"- ¿{i}? ([x](#r))\n  > \n" for i in range(anki.SINE_QUA_NON_MAX + 1))
        self.assertIn("como mucho", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\n{many}"))
        self.assertIn("no existe", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\n- ¿A? ([x](#nada-de-esto))\n  > \n"))
        self.assertIn("no existe", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\n- ¿A? ([x]({log}#inventado))\n  > \n"))
        self.assertIn("desde la raíz", errs(f"# R\n\n{anki.SINE_QUA_NON}\n\n- ¿A? ([x](../2-digests/a.md))\n  > \n"))

    def test_state_is_current_and_every_point_has_its_source(self):
        batch = "003-2026-10-01-comer-dinero-y-contrastes"
        log = f"/2-digests/summary-{batch}.md#seguimiento"
        body = "".join(f"{s}\n\n- Algo cierto ([lote 003]({log})).\n\n" for s in anki.STATE_SECTIONS)
        good = f"{anki.STATE_HEADER}\n\n# Estado tras el lote {batch}\n\n{body}"
        self.assertEqual(anki.state_rules(batch, good), [])
        self.assertTrue(any("al día" in e for e in anki.state_rules("004-2026-10-08-otro", good)))
        self.assertTrue(any("necesita el enlace" in e for e in anki.state_rules(batch, good.replace(f" ([lote 003]({log}))", "", 1))))
        moving = good.replace(log, f"/1-inbox/review-{batch}.md", 1)
        self.assertTrue(any("se mueve" in e for e in anki.state_rules(batch, moving)))
        self.assertTrue(any("falta el apartado" in e for e in anki.state_rules(batch, good.replace("## Tu método", "## Otro"))))

    def test_close_batch_asks_for_frictions_review_and_state(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        batch = "999-2026-01-01-prueba"
        with tempfile.TemporaryDirectory() as tmp:
            inbox, digests = Path(tmp) / "inbox", Path(tmp) / "digests"
            inbox.mkdir(); digests.mkdir()
            (digests / f"summary-{batch}.md").write_text(anki.LOG_HEADER + "\n\n# Log\n", encoding="utf-8")
            (inbox / f"review-{batch}.md").write_text("# Review\n\n## Cómo vas\n", encoding="utf-8")
            with mock.patch.object(anki, "INBOX", inbox), mock.patch.object(anki, "DIGESTS", digests), \
                    mock.patch.object(anki, "STATE", digests / "state.md"):
                _, errors = anki.close_batch_plan(batch)
        text = " ".join(errors)
        self.assertIn("Fricciones del proceso", text)
        self.assertIn("Sine qua non", text)
        self.assertIn("state.md", text)

    def test_blackbox_writes_only_where_private_exists(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            box = Path(tmp) / "private" / "blackbox.jsonl"
            with mock.patch.object(anki, "BLACKBOX", box), mock.patch.dict("os.environ", {"ANKI_NO_BLACKBOX": ""}):
                anki.blackbox(["check"], 0, 1.0)
                self.assertFalse(box.exists())                 # sin private/ (CI, un fork): nada
                box.parent.mkdir()
                anki._RUN.update(errors=[], warnings=["w"])
                anki.blackbox(["check"], 0, 1.0)
                rec = json.loads(box.read_text(encoding="utf-8"))
        self.assertEqual((rec["argv"], rec["rc"], rec["warnings"]), (["check"], 0, ["w"]))

    def test_retro_reads_frictions_and_repeated_warnings(self):
        logs = [("004-2026-10-08-a", f"# L\n\n{anki.FRICTIONS}\n\n- check tardó mucho.\n\n## Otra\n"),
                ("005-2026-10-15-b", "# L\n")]
        rows = [{"ts": "2026-10-08", "argv": ["check"], "rc": 0, "s": 2, "warnings": ["tema largo"]}] * 3 + \
               [{"ts": "2026-10-09", "argv": ["push"], "rc": 1, "s": 9, "exc": "RuntimeError: x"}]
        out = "\n".join(anki.retro_report(logs, rows))
        self.assertIn("check tardó mucho", out)
        self.assertIn("sin apartado", out)
        self.assertIn("3 × tema largo", out)
        self.assertIn("1 fallida", out)
        self.assertIn("RuntimeError", out)

    def test_stats_groups_failures_by_entry(self):
        day = 86_400_000
        now = 100 * day
        exercises = [{"id": "x.a", "type": "listen", "targets": ["w.a"]}, {"id": "x.b", "type": "read", "targets": ["w.b"]}]
        eby = {"w.a": {"hanzi": "他", "pinyin": "tā", "meaning": {"es": "él"}},
               "w.b": {"hanzi": "她", "pinyin": "tā", "meaning": {"es": "ella"}}}
        infos = [{"cardId": 1, "lapses": 5, "fields": {"ExerciseID": {"value": "x.a"}}},
                 {"cardId": 2, "lapses": 0, "fields": {"ExerciseID": {"value": "x.b"}}},
                 {"cardId": 3, "lapses": 0, "fields": {"ExerciseID": {"value": "x.ajena"}}}]
        revs = {"1": [{"id": now - day, "ease": 1, "type": 1}, {"id": now - day, "ease": 1, "type": 2},
                      {"id": now - 2 * day, "ease": 0, "type": 4},           # reinicio manual: no cuenta
                      {"id": now - 90 * day, "ease": 1, "type": 1}],         # fuera del periodo
                "2": [{"id": now - day, "ease": 3, "type": 1}], "3": [{"id": now - day, "ease": 1, "type": 1}]}
        out = "\n".join(anki.stats_report(infos, revs, exercises, eby, 30, now))
        self.assertIn("3 repasos de 2 tarjeta(s)", out)
        self.assertIn("Retención (solo repasos de tarjetas ya aprendidas): 50 %", out)
        self.assertIn("67 %", out)
        self.assertIn("w.a 他 tā · él — 2/2 · Escuchar", out)
        self.assertNotIn("w.b 她", out.split("Lo que más cuesta")[1].split("Olvidadas")[0])
        self.assertIn("x.a · 5 lapsos", out)

    def test_balance_measures_load_queue_and_the_mix_ahead(self):
        day, minute = 86_400_000, 60_000
        now = 100 * day
        w = lambda i, hz: {"id": i, "kind": "word", "hanzi": hz, "pinyin": "", "meaning": {"es": ""}}
        eby = {"w.a": w("w.a", "他"), "w.b": w("w.b", "她"), "w.c": w("w.c", "大")}
        exercises = [{"id": "x.a", "type": "listen", "targets": ["w.a"]},
                     {"id": "x.b", "type": "read", "targets": ["w.b"]},
                     {"id": "x.c1", "type": "read", "targets": ["w.c"]},
                     {"id": "x.c2", "type": "read", "targets": ["w.c"]}]
        card = lambda cid, xid, t, due=0: {"cardId": cid, "type": t, "due": due,
                                           "fields": {"ExerciseID": {"value": xid}}}
        infos = [card(1, "x.a", 2), card(2, "x.b", 2), card(3, "x.c1", 0, 5), card(4, "x.c2", 0, 6)]
        revs = {"1": [{"id": now - day, "ease": 3, "type": 0, "time": 10 * minute}],          # nueva en el periodo
                "2": [{"id": now - 50 * day, "ease": 3, "type": 0, "time": minute},           # vista antes
                      {"id": now - day, "ease": 3, "type": 1, "time": 4 * minute}]}
        lines, warns = anki.balance_report(infos, revs, exercises, eby, {}, now, days=14)
        out = "\n".join(lines)
        self.assertIn("1 día(s) de estudio, 14 min por día", out)
        self.assertIn("1 nuevas y 1.0 palabras nuevas", out)          # 他 es nueva; 她 ya se había visto
        self.assertIn("Cola de nuevas de tu nivel (HSK 1): 2", out)
        self.assertIn("leer 100 %", out)
        self.assertTrue(any("leer es el 100 %" in x for x in warns))  # por encima del ≤ 25 %
        self.assertTrue(any("oír es el 0 %" in x for x in warns))     # por debajo del ≥ 33 %
        self.assertFalse(any("cola" in x.lower() for x in warns))     # 2 nuevas: menos de un día

    def test_review_balance_section(self):
        from unittest import mock
        with mock.patch.object(anki, "balance_from_anki", return_value=None):
            self.assertIn("anki.py stats", anki.balance_section()[0])          # sin Anki: lo completa el agente
        with mock.patch.object(anki, "balance_from_anki", return_value=(["Carga: 14 min"], ["Cola de 47 días"])):
            out = anki.balance_section()
        self.assertEqual(out, ["- Carga: 14 min", "", "- ⚠ Cola de 47 días", "  > "])   # cada aviso, su línea «>»

    def test_skills_and_cards_per_word(self):
        self.assertEqual(anki.skill_of({"type": "tones", "prompt": {"audio": True}}), "oír")
        self.assertEqual(anki.skill_of({"type": "tones", "prompt": {}}), "otros")
        self.assertEqual(anki.skill_of({"type": "cloze"}), "decir")
        eby = {"w.a": {"kind": "word"}, "s.a": {}}
        xs = [{"id": "x1", "type": "read", "targets": ["w.a"]}, {"id": "x2", "type": "charsound", "targets": ["w.a"]},
              {"id": "x3", "type": "listen", "targets": ["s.a"]}]
        self.assertEqual({k: [x["id"] for x in v] for k, v in anki.cards_per_item(xs, eby).items()}, {"w.a": ["x1"]})

    def test_card_cap_stops_only_what_enters_after_the_rule(self):
        entries, sentences, exercises = anki.load()
        eby = {e["id"]: e for e in entries}
        per = anki.cards_per_item(exercises, eby)
        # Una palabra en el tope o por encima solo con tarjetas anteriores a la regla, y sin justificarlo.
        wid = next(w for w, xs in per.items() if len(xs) >= anki.CARDS_PER_ITEM_MAX and not eby[w].get("accept_cards")
                   and all(str(x.get("added")) < str(anki.CARDS_CAP_SINCE) for x in xs))
        _, warnings = anki.validate(entries, sentences, exercises, require_audio=False)
        self.assertFalse(any(w.startswith(f"{wid}:") and "tope" in w for w in warnings))
        extra = dict(per[wid][0], id="x.extra", added="2026-12-01")
        _, warnings = anki.validate(entries, sentences, exercises + [extra], require_audio=False)
        self.assertTrue(any(w.startswith(f"{wid}:") and "tope" in w for w in warnings))


class Batch005(unittest.TestCase):
    """Lo que pidió YAGO en el lote 005: la pareja se rotula aparte, el hueco suena entero, el matiz lleva pinyin."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}
        cls.xby = {x["id"]: x for x in cls.exercises}

    def fields(self, xid):
        return plain(anki.card_fields(self.xby[xid], self.eby, self.sby, {}, set()))

    def test_partner_sentence_is_labelled_not_mixed_with_examples(self):
        ex = self.xby["x.read.num.shi"]                      # 十 shí, en grupo con 是 shì
        examples = anki.examples_for(ex, self.sby, self.eby)
        self.assertFalse(any(any(seg.get("ref") == "w.shi" for seg in self.sby[s]["segments"]) and
                             not any(seg.get("ref") == "w.num.shi" for seg in self.sby[s]["segments"]) for s in examples),
                         "una frase de la pareja se colaba como ejemplo")
        # Desde el 2026-12-04, 是 / 事 / 试 van en «No confundir», con una pista y sin frase: la frase de la pareja
        # queda para las series (`partner_example`, solo `set`).
        self.assertIsNone(anki.partner_example(ex, self.sby, self.eby))
        notes = self.fields("x.read.num.shi")["notes"]
        self.assertNotIn("Para no confundirlo", notes)
        box = "".join(notes.split("No confundir")[1:])   # con `card-pills`, la etiqueta de la pastilla y su panel
        self.assertTrue(any(f'class="vs-hz">{hz}</b>' in box for hz in "是事试"))
        self.assertNotIn("vs-ex", box)

    def test_a_card_contrasts_each_pair_once(self):
        notes = self.fields("x.read.num.shi")["notes"]           # 十: 是 / 十 cabe dentro de 是 / 试 / 十
        self.assertEqual(notes.count('class="vs-hz">是</b>'), 1)
        g = lambda gid, refs: {"id": gid, "members": [{"ref": r} for r in refs]}
        small, big, other = g("a", ["x", "y"]), g("b", ["x", "y", "z"]), g("c", ["x", "w"])
        self.assertEqual(anki.covered_groups_dropped([small, big, other]), [big, other])
        self.assertEqual(anki.covered_groups_dropped([small, g("d", ["y", "x"])]), [small])   # iguales: queda el primero

    def test_nuance_cards_do_not_repeat_their_answer_in_boxes(self):
        nuance = next(x for x in self.exercises if x["type"] == "nuance")
        self.assertNotIn("vs-row", anki.card_fields(nuance, self.eby, self.sby, {}, set())["notes"])

    def test_word_backs_have_no_ipa_line(self):
        self.assertNotIn('class="ipa"', self.fields("x.read.num.shi")["back"])

    def test_cue_says_only_what_separates(self):
        e = {"pinyin": "cāi", "meaning": {"es": "adivinar"}}
        self.assertTrue(anki.cue_repeats("cāi, alto y plano: adivinar", e))
        self.assertTrue(anki.cue_repeats("adivinar", e))
        self.assertFalse(anki.cue_repeats("alto y plano", e))
        self.assertFalse(anki.cue_repeats("lo que no pasó", {"pinyin": "méi", "meaning": {"es": "no (no pasó)"}}))
        self.assertFalse(anki.cue_repeats("el general", {"pinyin": "ge", "meaning": {"es": "clasificador general"}}))

    def test_one_image_per_hanzi(self):
        own = [{"kind": "mnemonic", "private": False, "text": "八 es como la entrada de una cueva."}]
        self.assertEqual(anki.memory_chars("八", own), {"八"})
        self.assertEqual(anki.memory_chars("美国", [{"kind": "mnemonic", "private": False, "text": "美: un adorno."}]), {"美"})
        self.assertEqual(anki.memory_chars("可爱", [{"kind": "mnemonic", "private": False, "text": "Suena como «kawaii»."}]), set())
        self.assertEqual(anki.memory_chars("八", [dict(own[0], private=True)]), set())
        entries, _, _ = anki.load()
        self.assertIn("Para recordarlo", anki.character_lines("八", "es", entries))
        self.assertNotIn("Para recordarlo", anki.character_lines("八", "es", entries, own_memory={"八"}))

    def test_cloze_plays_the_whole_sentence(self):
        cloze = next(x for x in self.exercises if x["type"] == "cloze" and x.get("sentence"))
        whole = anki.sentence_text(self.sby[cloze["sentence"]])
        manifest = anki.load_manifest()
        f = anki.card_fields(cloze, self.eby, self.sby, manifest, set())
        self.assertIn(manifest[whole]["file"], json.dumps(f))

    def test_nuance_answers_carry_pinyin(self):
        out = anki.annotate_pinyin("这个怎么样？ pide opinión; 你好 (nǐ hǎo) ya lo lleva.", self.eby, self.sby)
        self.assertIn("这个怎么样 (zhège zěnmeyàng)", out)
        self.assertEqual(out.count("nǐ hǎo"), 1)

    def test_sound_cards_differ_by_what_sounds(self):
        _, warnings = anki.validate(self.entries, self.sentences, self.exercises, require_audio=False)
        self.assertFalse([w for w in warnings if w.startswith(("x.pair.", "x.rule.", "x.vowels.")) and "redundante" in w])

    def test_expressions_explain_their_words(self):
        bare = {"id": "e.t", "kind": "expression", "use": "say", "hanzi": "你好", "pinyin": "nǐ hǎo", "meaning": {"es": "hola"},
                "comments": [], "theme": "saludos"}
        _, warnings = anki.validate(self.entries + [bare], self.sentences, self.exercises, require_audio=False)
        self.assertTrue(any(w.startswith("e.t ") and "Palabra a palabra" in w for w in warnings))
        self.assertFalse([w for w in warnings if "Palabra a palabra" in w and not w.startswith("e.t ")])

    def test_hard_hanzi_have_an_image_to_remember_them(self):
        notes, _ = anki.load_hanzi_notes()
        missing = [ch for ch, n in notes.items() if anki.needs_memory(n) and not n.get("memory")]
        self.assertEqual(missing, [])
        self.assertTrue(anki.needs_memory({"confidence": "medium", "origin": {"es": "x"}}))
        self.assertTrue(anki.needs_memory({"confidence": "high", "origin": {"es": "«Venir» es un préstamo."}}))
        self.assertFalse(anki.needs_memory({"confidence": "high", "origin": {"es": "Pictograma: una puerta."}}))

    def test_private_names_stop_the_close(self):
        tmp = Path(anki.ROOT / "1-inbox" / "2099-01-01_prueba-privada.md")
        try:
            tmp.write_text("una nota que nombra Fuente-Secreta-X", encoding="utf-8")
            with mock.patch.object(anki, "private_terms", lambda: ["fuente-secreta-x"]):
                _, errors = anki.close_batch_plan("999-2099-01-01-prueba")
            self.assertTrue(any("prueba-privada" in e and "fuente privada" in e for e in errors))
        finally:
            tmp.unlink()

    def test_lone_hanzi_sound_cards_grow_with_the_deck(self):
        picks = anki.char_sound_picks(self.entries)
        self.assertIn("们", picks)                          # 我们, 你们: sin palabra propia
        self.assertNotIn("学", picks)                       # 学 ya es palabra (lote 015), con sus tarjetas
        self.assertNotIn("好", picks)                       # 好 ya es palabra con su tarjeta
        self.assertTrue(all(len(v["words"]) >= anki.CHAR_SOUND_MIN_WORDS for v in picks.values()))
        new = [{"id": "w.t.a", "kind": "word", "use": "say", "hanzi": "学校", "pinyin": "xuéxiào"},
               {"id": "w.t.b", "kind": "word", "use": "say", "hanzi": "校长", "pinyin": "xiàozhǎng"}]
        self.assertIn("校", anki.char_sound_picks(self.entries + new))   # al crecer el mazo, aparece solo
        x = next(x for x in self.exercises if x["type"] == "charsound" and x["prompt"]["hanzi"] == "学")
        f = self.fields(x["id"])
        self.assertIn("Dónde sale", f["notes"])
        self.assertFalse(anki.wants_audio(x, self.eby))     # el hanzi suelto no suena: suenan sus palabras

    def test_duplicate_ids_stop_check_and_scaffold(self):
        e = dict(self.eby["w.chi"])
        errors, warnings = anki.validate(self.entries + [e], self.sentences, self.exercises, require_audio=False)
        self.assertEqual(errors, ["ID repetido: w.chi"])
        self.assertEqual(warnings, [])


@unittest.skipUnless(shutil.which("node"), "sin node: no se prueba el JavaScript de las tarjetas")
class CardJavaScript(unittest.TestCase):
    """La comparación de respuestas escritas que corre dentro de Anki."""

    def test_normalized_comparison(self):
        js = anki.INPUT_JS_BACK.replace("<script>", "").replace("</script>", "")
        js = js.replace("setTimeout(function () {", "function run() {").replace("}, 0);", "}")
        cases = [("ni3 hao3", "你好", "ni3hao3", True), ("ni3 hao3", "你好", "Nǐ hǎo", True),
                 ("ni3 hao3", "你好", "ni hao", False), ("ni3 hao3", "你好", "ni2 hao3", False),
                 ("xie4 xie5", "谢谢", "xiè xie", True), ("nv3 er2", "女儿", "nǚ'ér", True),
                 ("25", "什么", "2 5", True), ("25", "什么", "24", False), ("bu4", "不", "不", True),
                 ("hěn gāoxìng rènshi nǐ", "很高兴认识你。", "很高兴认识你！", True),
                 ("hěn gāoxìng rènshi nǐ", "很高兴认识你。", "很高兴认识他", False)]
        harness = ("var store = {}, els = {};\n"
                   "var sessionStorage = {getItem: function (k) { return k in store ? store[k] : null; }};\n"
                   "var document = {getElementById: function (id) { return els[id] || null; }};\n" + js + "\n"
                   "var out = [];\n"
                   f"{json.dumps(cases, ensure_ascii=False)}.forEach(function (c) {{\n"
                   "  store = {'acs-typed': c[2]};\n"
                   "  els = {'acs-result': {className: '', textContent: ''}, 'acs-exp-py': {textContent: c[0]},"
                   " 'acs-exp-hz': {textContent: c[1]}};\n"
                   "  run(); out.push(els['acs-result'].className === 'acs-ok');\n"
                   "});\nconsole.log(JSON.stringify(out));\n")
        result = subprocess.run(["node", "-e", harness], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [c[3] for c in cases])


if __name__ == "__main__":
    unittest.main()


class NewDuePlan(unittest.TestCase):
    """reorder_new toca lo mínimo (lote 008): cada nueva que se mueve puede pisar lo aprendido en otro dispositivo."""

    def test_already_ordered_touches_nothing(self):
        self.assertEqual(anki.new_due_plan([100, 200, 300]), {})

    def test_inserted_card_fits_in_the_gap(self):
        dues = [100, 200, 401, 300, 400]          # importada detrás de la última, va entre 200 y 300
        plan = anki.new_due_plan(dues)
        final = [plan.get(i, d) for i, d in enumerate(dues)]
        self.assertEqual(len(plan), 1)
        self.assertEqual(final, sorted(final))

    def test_new_cards_at_the_end_go_after_the_last(self):
        self.assertEqual(anki.new_due_plan([100, 200, 5, 7]), {2: 300, 3: 400})

    def test_ties_keep_the_front_of_the_queue(self):
        """Las primeras de la cola son las que se están estudiando: a igualdad, se quedan quietas ellas."""
        self.assertEqual(set(anki.new_due_plan([10, 20, 1, 2, 30])), {2, 3})

    def test_no_room_renumbers_everything_with_gaps(self):
        dues = [1, 2, 3, 4, 5, 6, 7, 8]
        order = [0, 1, 2, 7, 3, 4, 5, 6]          # la última pasa al medio y no cabe entre 3 y 4
        plan = anki.new_due_plan([dues[k] for k in order])
        final = [plan.get(i, dues[k]) for i, k in enumerate(order)]
        self.assertEqual(final, [anki.NEW_DUE_GAP * k for k in range(1, 9)])

    def test_result_is_always_in_order(self):
        import random
        rnd = random.Random(8)
        for _ in range(200):
            dues = [rnd.randrange(0, 50) for _ in range(rnd.randrange(1, 30))]
            plan = anki.new_due_plan(dues)
            final = [plan.get(i, d) for i, d in enumerate(dues)]
            self.assertEqual(final, sorted(set(final)), dues)


class Batch009(unittest.TestCase):
    """Lo que pidió YAGO en el review 008: nuevas siempre mezcladas, respuestas que se puntúan de cabeza, parejas que
    suenan juntas, recuadros sin listas ni otro nivel, reverso por importancia y el nivel de un sentido."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}
        cls.xby = {x["id"]: x for x in cls.exercises}

    def fields(self, xid):
        return plain(anki.card_fields(self.xby[xid], self.eby, self.sby, {}, set()))

    def test_new_cards_are_always_mixed(self):
        ex = lambda xid, t, target: {"id": xid, "type": t, "targets": [target]}
        cards = [ex(f"x.{t}.{i}", t, f"w.{i}") for i in range(30) for t in ("read", "listen", "produce")]
        key = lambda x: (int(x["targets"][0][2:]), anki.STAGE[x["type"]], x["id"])
        with mock.patch.dict(anki.STREAM_WEIGHT, clear=True):      # la mezcla en sí; el peso de oír, en Batch011
            order = anki.interleave_streams(cards, key, gap=6)
        pos = {xid: i for i, xid in enumerate(order)}
        self.assertEqual(sorted(order), sorted(c["id"] for c in cards))
        for start in range(12, len(order) - 9, 3):       # pasado el arranque (solo hay lecturas listas), cualquier
                                                           # tramo de 9 trae de las tres colas
            self.assertEqual(len({x.split(".")[1] for x in order[start:start + 9]}), 3, order[start:start + 9])
        for i in range(26):          # y los pasos de una palabra, en orden y separados (salvo al final, sin nada más)
            self.assertGreaterEqual(pos[f"x.listen.{i}"] - pos[f"x.read.{i}"], 6)
            self.assertGreaterEqual(pos[f"x.produce.{i}"] - pos[f"x.listen.{i}"], 6)

    def test_the_real_queue_starts_mixed(self):
        order = anki.new_card_order(self.entries, self.sentences, self.exercises)
        first = sorted(order, key=order.get)[:60]
        skills = {anki.skill_of(self.xby[x]) for x in first}
        self.assertTrue({"oír", "decir", "leer"} <= skills, skills)

    def test_answers_can_be_graded_from_memory(self):
        long = dict(next(x for x in self.exercises if x["type"] == "nuance"), id="x.nuance.long",
                    answer={"meaning": "a" * (anki.ANSWER_MAX + 1)})
        _, warnings = anki.validate(self.entries, self.sentences, self.exercises + [long], require_audio=False)
        self.assertTrue(any(w.startswith("x.nuance.long:") and "máximo" in w for w in warnings))
        self.assertFalse([w for w in warnings if "máximo" in w and not w.startswith("x.nuance.long:")])

    def test_a_pair_plays_both_and_is_checked(self):
        manifest = anki.load_manifest()
        f = anki.card_fields(self.xby["x.pair.chi-qi"], self.eby, self.sby, manifest, set())
        self.assertEqual(f["prompt_audio"].count("[sound:"), 2)          # suenan las dos
        self.assertEqual(f["back"].count("[sound:"), 2)                  # y detrás, otra vez
        self.assertIn("七", f["back"])
        self.assertIn("吃", f["back"])
        bad = dict(self.xby["x.pair.chi-qi"], id="x.pair.bad", pair=[{"hanzi": "七", "pinyin": "qī", "meaning": "siete"}])
        errors, _ = anki.validate(self.entries, self.sentences, self.exercises + [bad], require_audio=False)
        self.assertTrue(any(e.startswith("x.pair.bad:") for e in errors))
        self.assertIn("七", anki.required_audio(self.entries, self.sentences, self.exercises))

    def test_long_groups_and_higher_levels_stay_off_word_backs(self):
        notes = self.fields("x.read.shei")["notes"]                       # 谁: el grupo de nueve no se muestra
        self.assertNotIn('class="vs-hz">多少</b>', notes)
        contrast = self.fields("x.contrast.dui")["notes"]                  # en su propia tarjeta sí, entero
        self.assertIn('class="vs-hz">狗</b>', contrast)
        g = {"id": "g.t", "kind": "group", "basis": "set", "title": "t", "members": [{"ref": "w.bang"}, {"ref": "w.bangzhu"}]}
        eby = dict(self.eby, **{"g.t": g})
        levels = anki.hsk_levels()
        self.assertGreater(anki.level_of("w.bangzhu", eby, self.sby, levels), anki.level_of("w.bang", eby, self.sby, levels))
        ex = self.xby["x.read.bang"]
        notes = anki.card_fields(ex, eby, self.sby, {}, set())["notes"]
        self.assertNotIn('class="vs-hz">帮助</b>', notes)                # 帮助 es de un nivel superior a 帮

    def test_back_goes_from_most_to_least_important(self):
        with mock.patch.object(anki, "back_by_kind", lambda: False):      # el reverso de antes (`back-by-card-kind`)
            notes = self.fields("x.read.dui")["notes"]
        self.assertLess(notes.index("note--example"), notes.index("note--chars"))
        self.assertLess(notes.index("note--example"), notes.index("vs-row"))
        self.assertIn('class="ch-py">duì</span>', notes)                 # cada carácter, con su sílaba
        notes = self.fields("x.read.dui")["notes"]                        # con el interruptor: la ficha, tras el ejemplo
        self.assertLess(notes.index("note--example"), notes.index("note--ficha"))
        self.assertLess(notes.index("note--ficha"), notes.index("vs-row"))

    def test_a_sense_can_fix_its_level(self):
        levels = anki.hsk_levels()
        self.assertEqual(levels.get("王"), 4)
        self.assertEqual(anki.level_of("w.wang.surname", self.eby, self.sby, levels), 1)
        bad = dict(self.eby["w.wang.surname"], id="w.t", level_reason=None)
        errors, _ = anki.validate(self.entries + [bad], self.sentences, self.exercises, require_audio=False)
        self.assertTrue(any(e.startswith("w.t:") and "sense_level" in e for e in errors))

    def test_several_clozes_of_a_rule_are_not_redundant(self):
        _, warnings = anki.validate(self.entries, self.sentences, self.exercises, require_audio=False)
        self.assertFalse([w for w in warnings if w.startswith("x.cloze.") and "redundante" in w])
        twin = dict(self.xby["x.cloze.bu.habit"], id="x.cloze.twin")
        _, warnings = anki.validate(self.entries, self.sentences, self.exercises + [twin], require_audio=False)
        self.assertTrue(any(w.startswith("x.cloze.twin:") and "redundante" in w for w in warnings))


class Batch010(unittest.TestCase):
    """Lo que pidió YAGO en el review 009: sin teoría de pronunciación en las tarjetas, construir con palabras y
    modelos, y elegir entre opciones con letra."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}
        cls.xby = {x["id"]: x for x in cls.exercises}

    def fields(self, ex):
        return plain(anki.card_fields(ex, self.eby, self.sby, {}, set()))

    def test_no_pronunciation_theory_on_cards(self):
        for xid in ("x.pair.chi-qi", "x.dictation.wen", "x.tones.neutral-pengyou"):
            notes = self.fields(self.xby[xid])["notes"]
            self.assertNotIn("<h4>Pronunciación</h4>", notes, xid)
            for p in (e for e in self.entries if e.get("kind") == "pronunciation"):
                self.assertNotIn(p["title"], notes, xid)
        self.assertFalse([x for x in self.xby if x.startswith("x.rule.")])
        rule = dict(self.xby["x.pair.chi-qi"], id="x.rule.t", type="speak")
        errors, _ = anki.validate(self.entries, self.sentences, self.exercises + [rule], require_audio=False)
        self.assertTrue(any(e.startswith("x.rule.t:") for e in errors))
        p = next(e for e in self.entries if e.get("kind") == "pronunciation" and e.get("use") == "hear")
        self.assertEqual(anki.required_cards(dict(p, use="say"), {}), {"listen"})     # decirla no pide tarjeta de regla

    def test_compose_gives_words_and_models(self):
        ex = next(x for x in self.exercises if x["type"] == "compose")
        f = self.fields(ex)
        for w in ex["words"]:
            self.assertIn(self.eby[w]["hanzi"], f["front"])
        for sid in ex["targets"]:
            self.assertIn(self.sby[sid]["translation"]["es"], f["back"])
        self.assertEqual(anki.skill_of(ex), "decir")
        errors, warnings = anki.validate(self.entries, self.sentences, self.exercises, require_audio=False)
        self.assertFalse([e for e in errors + warnings if e.startswith("x.compose.")])
        few = dict(ex, id="x.compose.few", words=ex["words"][:2])
        loose = dict(ex, id="x.compose.loose", targets=[ex["words"][0]])
        twin = dict(ex, id="x.compose.twin", targets=[ex["targets"][0], ex["targets"][0]], prompt={"text": "otra escena"})
        errors, warnings = anki.validate(self.entries, self.sentences, self.exercises + [few, loose, twin], require_audio=False)
        self.assertTrue(any(e.startswith("x.compose.few:") for e in errors))
        self.assertTrue(any(e.startswith("x.compose.loose:") for e in errors))
        self.assertTrue(any(w.startswith("x.compose.twin:") and "mezcla" in w for w in warnings))

    def test_choices_carry_their_letter(self):
        ex = self.xby["x.situation.wanan-choice"]
        f = self.fields(ex)
        self.assertIn('<span class="opt">c)</span> 晚安！', f["front"])
        self.assertTrue(f["back"].startswith('<div class="choice-ok">c) 晚安！'))
        self.assertIn("text-align: left", anki.CSS.split(".task {")[1].split("}")[0])      # consignas a la izquierda
        bad = dict(ex, id="x.situation.bad", answer=dict(ex["answer"], choice="z"))
        errors, _ = anki.validate(self.entries, self.sentences, self.exercises + [bad], require_audio=False)
        self.assertTrue(any(e.startswith("x.situation.bad:") for e in errors))



class Batch011(unittest.TestCase):
    """Lo que pidió YAGO en el review 010: lo de clase sale antes que nada, sea del nivel que sea; y las de oír son
    retos (frases que mezclan vocabulario), no fórmulas, y salen menos a menudo."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}
        cls.xby = {x["id"]: x for x in cls.exercises}

    def test_class_comes_first_whatever_the_level(self):
        # Desde «lo cotidiano primero» (2026-12-11) lo de clase tiene su parte de las posiciones (`order-class-share`,
        # casi la mitad), sea del nivel que sea: 猜 (HSK 5, de clase) sale antes que lo de su nivel que no es de clase,
        # aunque ya no antes que todo lo básico.
        import statistics
        order = anki.new_card_order(self.entries, self.sentences, self.exercises)
        first = lambda x: (x.get("targets") or [None])[0]
        cai = min(order[x["id"]] for x in self.exercises if first(x) == "w.cai.guess")
        score = anki.order_scores(self.entries, self.sentences, self.exercises)
        mine = max(score[x["id"]] for x in self.exercises if first(x) == "w.cai.guess")
        alike = [order[x["id"]] for x in self.exercises if not anki.class_date(x, self.eby, self.sby)
                 and abs(score[x["id"]] - mine) < 0.05]                 # lo igual de útil que no es de clase
        self.assertLess(cai, statistics.median(alike))
        cards = sorted(self.exercises, key=lambda x: order[x["id"]])
        head = [bool(anki.class_date(x, self.eby, self.sby)) for x in cards[:300]]
        self.assertAlmostEqual(sum(head) / len(head), anki.class_share(), delta=0.12)   # casi la mitad
        # Y la clase más reciente, de las primeras.
        newest = max(d for d in (anki.class_date(x, self.eby, self.sby) for x in self.exercises) if d)
        self.assertLess(min(order[x["id"]] for x in self.exercises
                            if anki.class_date(x, self.eby, self.sby) == newest), 50)

    def test_a_listening_card_is_a_challenge_not_a_formula(self):
        self.assertFalse(anki.listen_challenge(self.sby["s.haode-xiexie"], self.eby))      # 好的，谢谢！
        self.assertTrue(anki.listen_challenge(self.sby["s.nin-guixing"], self.eby))        # corta, pero mezcla
        self.assertTrue(anki.listen_challenge(self.sby["s.ta-ershier-sui"], self.eby))     # 他二十二岁。
        forced = dict(self.sby["s.haode-xiexie"], listen=True, listen_reason="prueba")
        self.assertTrue(anki.listen_challenge(forced, self.eby))
        bad = dict(self.sby["s.haode-xiexie"], listen=True)
        errors, _ = anki.validate(self.entries, self.sentences + [dict(bad, id="s.t")], self.exercises, require_audio=False)
        self.assertTrue(any(e.startswith("s.t:") and "listen_reason" in e for e in errors))

    def test_listening_comes_less_often(self):
        order = anki.new_card_order(self.entries, self.sentences, self.exercises)
        first = sorted(self.exercises, key=lambda x: order[x["id"]])[:400]
        share = sum(anki.skill_of(x) == "oír" for x in first) / len(first)
        self.assertLess(share, 0.36, share)
        self.assertGreaterEqual(share, anki.SKILL_TARGETS["oír"][0])


class MetFirst(unittest.TestCase):
    """Lo ya visto, junto a lo de clase (2026-12-04, `met-first-order`): lo que ya le salió en tarjetas estudiadas, sin
    tener aún una estudiada propia, sale en la parte delantera, sin sacar a lo de clase de ella."""

    def setUp(self):
        word = lambda i, hz, lv, **kw: {"id": i, "kind": "word", "hanzi": hz, "level": lv, "use": "say", **kw}
        self.entries = [word("w.a", "甲甲", 1), word("w.seen", "乙乙", 2), word("w.ctx", "丙丙", 2),
                        word("w.plain", "丁丁", 1), word("w.other", "戊戊", 1),
                        word("w.class", "己己", 1, source={"origin": "class", "date": "2026-12-01"})]
        self.sentences = [{"id": "s.one", "use": "hear", "segments": [{"text": "甲甲", "ref": "w.a"},
                                                                      {"text": "乙乙", "ref": "w.seen"}]},
                          {"id": "s.far", "use": "hear", "segments": [{"text": "戊戊", "ref": "w.other"}]}]
        card = lambda i, t, ts, **kw: {"id": i, "type": t, "targets": ts, **kw}
        self.exercises = [card("x.read.a", "read", ["w.a"], context=["w.ctx"], reveal=["s.one"]),
                          card("x.listen.a", "listen", ["w.a"]), card("x.read.seen", "read", ["w.seen"]),
                          card("x.read.ctx", "read", ["w.ctx"]), card("x.read.plain", "read", ["w.plain"]),
                          card("x.read.class", "read", ["w.class"]), card("x.listen.one", "listen", ["s.one"]),
                          card("x.read.other", "read", ["w.other"])]
        self.pending = {x["id"] for x in self.exercises} - {"x.read.a"}

    def test_met_is_what_studied_cards_showed(self):
        met = anki.met_items(self.entries, self.sentences, self.exercises, {"x.read.a"})
        # Su contexto, la frase del reverso y las palabras de esa frase; no lo que ya tiene estudiado (w.a), ni una
        # frase que no ha visto aunque esté en el mazo (s.far y sus palabras).
        self.assertEqual(met, {"w.ctx", "s.one", "w.seen"})
        self.assertEqual(anki.met_items(self.entries, self.sentences, self.exercises, set()), set())

    def test_studied_means_answered_and_not_new_now(self):
        snap = {"cards": {"1": {"ex": "x.read.a", "type": 2, "hist": {"answers": 3}},
                          "2": {"ex": "x.read.reset", "type": 0, "hist": {"answers": 2}},     # perdió su programación
                          "3": {"ex": "x.read.never", "type": 0, "hist": {"answers": 0}},
                          "4": {"ex": "x.read.learning", "type": 1, "hist": {"answers": 1}}}}
        self.assertEqual(anki.studied_in(snap), {"x.read.a", "x.read.learning"})
        self.assertEqual(anki.studied_in(None), set())

    def order(self, met=None):
        return anki.new_card_order(self.entries, self.sentences, self.exercises, self.pending, met=met)

    def test_met_cards_come_out_with_class_and_before_the_rest(self):
        before = self.order()
        self.assertLess(before["x.read.plain"], before["x.read.seen"])      # sin lo visto: HSK 1 antes que HSK 2
        met = anki.met_items(self.entries, self.sentences, self.exercises, {"x.read.a"})
        after = self.order(met)
        self.assertEqual(after["x.read.class"], 0)                          # lo de clase sigue abriendo la cola
        # Desde «lo cotidiano primero» (2026-12-11) no hay bloque de clase delante: lo ya visto toma su parte de la
        # cola entera y se adelanta respecto de su puntuación, sin pasar necesariamente delante de todo lo demás.
        seen = ("x.read.seen", "x.read.ctx", "x.listen.one")
        for x in seen:
            self.assertLessEqual(after[x], before[x], x)
        self.assertLess(sum(after[x] for x in seen), sum(before[x] for x in seen))
        # Sin el interruptor, como antes.
        with mock.patch.object(anki, "MET_FIRST_ORDER", False):
            self.assertEqual(self.order(met), before)

    def test_met_share_leaves_class_in_front(self):
        # Muchas de clase y muchas ya vistas: lo de clase, su parte; lo ya visto, lo demás.
        entries = [dict(e) for e in self.entries]
        exercises = []
        for n in range(20):
            entries.append({"id": f"w.c{n}", "kind": "word", "hanzi": f"庚{n}", "level": 3, "use": "say",
                            "source": {"origin": "class", "date": "2026-12-01"}})
            entries.append({"id": f"w.m{n}", "kind": "word", "hanzi": f"辛{n}", "level": 1, "use": "say"})
            exercises += [{"id": f"x.read.c{n}", "type": "read", "targets": [f"w.c{n}"]},
                          {"id": f"x.read.m{n}", "type": "read", "targets": [f"w.m{n}"]}]
        met = {f"w.m{n}" for n in range(20)}
        order = anki.new_card_order(entries, self.sentences, exercises, met=met)
        first = sorted(order, key=order.get)[:20]
        share = sum(x.startswith("x.read.m") for x in first) / len(first)
        # Lo ya visto toma `MET_SHARE` de lo que no es de clase; aquí no hay nada más fuera de clase: toda esa parte.
        self.assertAlmostEqual(share, 1 - anki.class_share(), delta=0.1)
        self.assertTrue(any(x.startswith("x.read.c") for x in first[:3]))


class ToneColors(unittest.TestCase):
    """Colores por tono (YAGO, 2026-10-16): cada sílaba y su hanzi con el color de su tono, sin adelantar nunca un
    tono que la tarjeta pregunta."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}

    def test_hanzi_and_pinyin_share_the_tone(self):
        out = anki.tone_color('<span class="seg c0"><span class="py">péngyou</span><span class="hz">朋友</span></span>')
        self.assertIn('<span class="t2">péng</span><span class="t5">you</span>', out)
        self.assertIn('<span class="t2">朋</span><span class="t5">友</span>', out)
        self.assertEqual(anki.strip_tone_spans(out),
                         '<span class="seg c0"><span class="py">péngyou</span><span class="hz">朋友</span></span>')

    def test_text_pairs_and_readings(self):
        self.assertIn('<span class="t3">nǐ</span>', anki.tone_color("Se dice 你好 (nǐ hǎo)."))
        self.assertEqual(anki.tone_color("吗 más, 他 es"), "吗 más, 他 es")               # el español no es pinyin
        self.assertIn('<span class="t2">shéi</span>', anki.tone_color('<b class="vs-hz">谁</b><span class="vs-py">shéi</span>'))
        self.assertIn('<span class="t5">ge</span>', anki.tone_color('<span class="py">ge</span><span class="hz">个</span>'))

    def test_no_tone_given_away_on_the_front(self):
        bare = '<div class="hanzi">你好</div><div class="pinyin">ni hao</div>'     # la pregunta de una de tonos
        self.assertEqual(anki.tone_color(bare), bare)
        for ex in self.exercises:
            if ex["type"] not in ("tones", "read", "contrast", "listen", "dictation", "charsound"):
                continue
            front = anki.card_fields(ex, self.eby, self.sby, {}, set())["front"]
            front = re.sub(r'<div class="legend">.*?</div>', "", front)
            if re.search(r'class="t[1-5]"', front):
                self.assertRegex(front, r'class="(?:py|pinyin)"><span class="t', ex["id"])


class SplitValuesTest(unittest.TestCase):
    def test_comma_inside_braces_is_caught(self):
        """Lote 012: `{meaning: hē, beber.}` perdía «beber.» sin que nada avisara."""
        import yaml
        data = yaml.safe_load("exercises:\n  - {id: x.a, answer: {hanzi: 喝, meaning: hē, beber.}}\n")["exercises"]
        self.assertEqual(anki.split_values(data), [("x.a", "beber.")])
        word = yaml.safe_load("entries:\n  - {id: w.a, meaning: {es: Reino Unido, Inglaterra, en: UK}}\n")["entries"]
        self.assertEqual(anki.split_values(word), [("w.a", "Inglaterra")])
        ok = yaml.safe_load("exercises:\n  - {id: x.b, answer: {hanzi: 喝, meaning: 'hē, beber'}}\n")["exercises"]
        self.assertEqual(anki.split_values(ok), [])


class TimelineTest(unittest.TestCase):
    """Lote 012: una franja del día en el reverso (review 011: «mini diagramas que ayuden a entender»)."""

    def test_bars_and_target(self):
        eby = {"w.a": {"id": "w.a", "hanzi": "早上"}, "w.b": {"id": "w.b", "hanzi": "上午"}}
        g = {"id": "g.t", "timeline": [{"ref": "w.a", "from": 5, "to": 9}, {"ref": "w.b", "from": 8, "to": 12}]}
        out = anki.timeline_html(g, eby, {"w.a"})
        self.assertEqual(out.count("tl-bar"), 2)
        self.assertIn('is-target" style="left:0.0%', out)

    def test_bad_hours_are_an_error(self):
        g = {"id": "g.t", "kind": "group", "theme": "tiempo", "members": [], "timeline": [{"ref": "w.zz", "from": 9, "to": 5}]}
        errors, _ = anki.validate([g], [], [], require_audio=False)
        self.assertTrue(any("from < to" in e for e in errors))
        self.assertTrue(any("referencia rota" in e for e in errors))


class SentenceKindTest(unittest.TestCase):
    """Lote 012: cada frase es fórmula o ejemplo (clasificadas en el lote 013); check avisa de la que falte."""

    def test_kind(self):
        entries, sentences, exercises = anki.load()
        _, warnings = anki.validate(entries, sentences, exercises, require_audio=False)
        self.assertFalse(any("frase sin kind" in w for w in warnings))
        one = [{k: v for k, v in sentences[0].items() if k != "kind"}] + sentences[1:]
        errors, warnings = anki.validate(entries, one, exercises, require_audio=False)
        self.assertTrue(any("frase sin kind" in w for w in warnings))
        bad = [dict(sentences[0], kind="saludo")] + sentences[1:]
        errors, _ = anki.validate(entries, bad, exercises, require_audio=False)
        self.assertTrue(any("kind es formula" in e for e in errors))

    def test_a_classified_sentence_still_asks_for_its_cards(self):
        # Lote 013: al clasificar, las frases dejaron de exigir tarjetas, porque se reconocían por no tener kind.
        s = {"id": "s.t", "use": "say", "kind": "formula", "segments": [{"text": "好", "ref": "w.hao", "pinyin": "hǎo"}],
             "translation": {"es": "bien", "en": "good"}, "source": {"origin": "review"}}
        self.assertIn("produce", anki.required_cards(s, {}, eby={}))

    def test_only_formulas_and_useful_examples_ask_for_cards(self):
        # 2026-12-01 (`cards-for-formulas-only`): un ejemplo no exige tarjetas, salvo `useful: true` (con su motivo) y
        # la de oír decidida a mano (`listen: true`).
        s = {"id": "s.t", "use": "say", "kind": "example", "segments": [{"text": "好", "ref": "w.hao", "pinyin": "hǎo"}],
             "translation": {"es": "bien", "en": "good"}, "source": {"origin": "review"}}
        self.assertEqual(anki.required_cards(s, {}, eby={}), set())
        self.assertIn("produce", anki.required_cards(dict(s, useful=True, useful_reason="sirve sola"), {}, eby={}))
        self.assertEqual(anki.required_cards(dict(s, listen=True, listen_reason="reto"), {}, eby={}), {"listen"})
        entries, sentences, exercises = anki.load()
        bad = [dict(sentences[0], useful=True)] + sentences[1:]
        errors, _ = anki.validate(entries, bad, exercises, require_audio=False)
        self.assertTrue(any("useful_reason" in e for e in errors))

    def test_surplus_lists_example_cards_and_retire_cuts_only_their_blocks(self):
        entries, sentences, exercises = anki.load()
        extra = anki.surplus_exercises(entries, sentences, exercises)
        sby = {s["id"]: s for s in sentences}
        self.assertTrue(extra)
        spoken = {t for x in exercises if x["type"] == "produce" for t in x.get("targets", [])}
        for ex in extra:
            self.assertIn(ex["type"], anki.SURPLUS_TYPES)
            for target in ex["targets"]:
                sentence = sby[target]
                if anki.plain_example(sentence):
                    if ex["type"] == "listen":
                        self.assertIsNot(sentence.get("listen"), True)
                        self.assertNotIn((sentence.get("source") or {}).get("origin"), anki.CLASS_ORIGINS)
                    continue
                # A non-class formula already practised in production also plays its audio on the back.
                self.assertEqual(ex["type"], "listen")
                self.assertEqual(sentence["kind"], "formula")
                self.assertIn("say", anki.use_modalities(sentence))
                self.assertNotIn("listen", sentence)
                self.assertNotIn((sentence.get("source") or {}).get("origin"), anki.CLASS_ORIGINS)
                self.assertIn(target, spoken)
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "exercises").mkdir()
            text = "\n".join(["# t", "", "exercises:", "  - id: x.a", "    type: read", "    targets: [w.a]",
                              "  - id: x.b", "    type: produce", "    prompt: {text: 'b'}", "  - id: x.c",
                              "    type: read", ""])
            (tmp / "exercises" / "t.yaml").write_text(text, encoding="utf-8")
            with mock.patch.object(anki, "DATA", tmp):
                self.assertEqual(anki.remove_exercises({"x.b"}), 1)
            left = (tmp / "exercises" / "t.yaml").read_text(encoding="utf-8")
            self.assertNotIn("x.b", left)
            self.assertIn("  - id: x.a\n", left)
            self.assertIn("  - id: x.c\n", left)
        finally:
            shutil.rmtree(tmp)


class NuanceAnswer(unittest.TestCase):
    """2026-12-01 (`short-gradable-answer`): un matiz lleva delante una línea y el porqué en su panel."""

    def test_split(self):
        self.assertEqual(anki.nuance_split({"meaning": "Corta."}), ("Corta.", ""))
        long = "Primera frase corta. " + "Luego viene mucho más texto que explica el porqué. " * 5
        short, why = anki.nuance_split({"meaning": long})
        self.assertEqual(short, "Primera frase corta.")
        self.assertTrue(why.startswith("Luego"))
        self.assertEqual(anki.nuance_split({"meaning": long, "short": "La línea."}), ("La línea.", long.strip()))

    def test_the_why_goes_to_its_panel(self):
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        ex = next(x for x in exercises if x["type"] == "nuance")
        ex = dict(ex, answer=dict(ex.get("answer") or {}, short="La línea corta.",
                                  meaning="La línea corta. Y aquí el porqué entero."))
        fields = anki.card_fields(ex, eby, sby, {}, set())
        text = " ".join(v for v in fields.values() if isinstance(v, str))
        self.assertIn("Por qué", text)
        self.assertIn("aquí el porqué entero", text)


class SoundsAlikeSeen(unittest.TestCase):
    def test_alike_seen_silences_the_pair(self):
        a = {"id": "w.a", "kind": "word", "hanzi": "碗", "pinyin": "wǎn", "use": "say", "role": "content"}
        b = {"id": "w.b", "kind": "word", "hanzi": "晚", "pinyin": "wǎn", "use": "say", "role": "content"}
        for pair, n in (([a, b], 1), ([dict(a, alike_seen=["w.b"]), b], 0)):
            errors, warnings = [], []
            anki.standard_rules(pair, [], {e["id"]: e for e in pair}, errors, warnings)
            self.assertEqual(sum("suenan igual" in w for w in warnings), n)


class MineInGreen(unittest.TestCase):
    def test_marks_and_export(self):
        self.assertEqual(anki.by_mark("agent"), "")
        self.assertIn("tuya", anki.by_mark("yago"))
        self.assertEqual(anki.mnemonic_kind({"by": "yago"}), "mnemonic mine")
        self.assertIn(".note--mnemonic.note--mine", anki.CSS)
        # La suya, en verde como en la web (2026-12-02), en los dos temas; ya no en dorado.
        mine = anki.CSS[anki.CSS.index(".note--mnemonic.note--mine {"):]
        mine = mine[:mine.index(".timeline")]
        self.assertIn("rgba(47,138,78", mine)
        self.assertIn("rgba(92,194,122", mine)
        self.assertNotIn("#8a6514", mine)
        self.assertNotIn("220,182,98", mine)
        self.assertIn(".note--lesson {", anki.CSS)
        entries, _, _ = anki.load()
        mine = [c for e in entries for c in e.get("comments", [])
                if c.get("kind") == "mnemonic" and c.get("by") == "yago" and c.get("private", True) is False]
        self.assertTrue(mine and all(c.get("text_en") for c in mine))


class ClassQueues(unittest.TestCase):
    """Dos colas que se reparten las posiciones (lote 012, lo de clase reciente y atrasado; desde el 2026-12-11, solo lo
    ya visto frente a lo demás, `met-first-order`): aquí, 7 de cada 10 de la primera."""

    def test_neighbouring_classes_stay_close_and_old_ones_advance(self):
        days = [[f"d{d}.{i}" for i in range(100)] for d in range(6)]          # d0 la más antigua, d5 la más nueva
        out = anki.class_queues(list(reversed(days)), days, share=0.7)
        self.assertEqual(sorted(out), sorted(x for d in days for x in d))     # todas, una sola vez
        pos = {x: n for n, x in enumerate(out)}
        first = lambda d: min(pos[x] for x in days[d])
        self.assertEqual(first(5), 0)
        self.assertLess(first(4), 160)                 # la clase anterior, justo detrás (no al final del bloque)
        self.assertLess(first(0), 5)                   # lo más antiguo avanza desde el principio
        recent = sum(1 for x in out[:100] if x.split(".")[0] in ("d5", "d4"))
        self.assertTrue(65 <= recent <= 75, recent)    # 7 de cada 10, de la cola reciente


class NearSoundalikes(unittest.TestCase):
    """Lote 012: lo que suena parecido sin ser igual (休息 / 学习) se propone en el review para contrastarlo."""

    def test_syllables(self):
        self.assertEqual(anki.near_syllables("xiu", "xue"), "iu / ue")
        self.assertEqual(anki.near_syllables("zhen", "zheng"), "en / eng")
        self.assertEqual(anki.near_syllables("shi", "si"), "sh / s")
        self.assertIsNone(anki.near_syllables("ma", "na"))          # m / n se oye bien: no se propone

    def test_pairs_skip_what_is_already_contrasted(self):
        w = lambda i, hz, py: {"id": i, "kind": "word", "hanzi": hz, "pinyin": py, "use": "say", "meaning": {"es": "x"}}
        entries = [w("w.a", "休息", "xiūxi"), w("w.b", "学习", "xuéxí"), w("w.c", "四", "sì"), w("w.d", "十", "shí")]
        pairs = {(a["hanzi"], b["hanzi"]) for a, b, _ in anki.near_soundalikes(entries, [])}
        self.assertEqual(pairs, {("休息", "学习"), ("四", "十")})
        group = {"id": "g.x", "kind": "group", "members": [{"ref": "w.a"}, {"ref": "w.b"}]}
        pair = {"id": "x.pair.si-shi", "pair": [{"hanzi": "四"}, {"hanzi": "十"}]}
        self.assertEqual(anki.near_soundalikes(entries + [group], [pair]), [])


class ContextFirst(unittest.TestCase):
    """Lote 013: una tarjeta no sale antes que las palabras que enseña escritas (le salió el matiz de 都 con 喜欢
    sin haber visto nunca 喜欢)."""

    def test_prompt_words_are_found_and_ambiguous_ones_skipped(self):
        w = lambda i, hz: {"id": i, "kind": "word", "hanzi": hz, "use": "say"}
        find = anki.prompt_words_finder([w("w.xihuan", "喜欢"), w("w.dou", "都"), w("w.de", "得"), w("w.dei", "得"),
                                         w("w.xi", "喜")])
        ex = {"prompt": {"text": "我都喜欢 y 你说得对: ¿qué cambia?"}}
        self.assertEqual(find(ex), ["w.dou", "w.xihuan"])          # 喜欢 entero, no 喜; 得 tiene dos entradas

    def test_the_mix_waits_for_a_shown_word_in_the_same_block(self):
        cards = [{"id": "x.nuance.b", "type": "nuance", "targets": ["w.b"], "context": ["w.a"]},
                 {"id": "x.read.a", "type": "read", "targets": ["w.a"]},
                 {"id": "x.listen.c", "type": "listen", "targets": ["w.c"]}]
        needs = {c["id"]: anki.shown_context(c) for c in cards}
        order = anki.interleave_streams(cards, key=lambda c: c["id"], needs=needs)
        self.assertLess(order.index("x.read.a"), order.index("x.nuance.b"))
        listen = {"id": "x.listen.s", "type": "listen", "targets": ["s.s"], "context": ["w.a"]}
        self.assertEqual(anki.shown_context(listen), [])          # en una de oír, el contexto no se ve escrito

    def test_a_shown_word_from_a_later_block_is_brought_forward(self):
        xby = {"x.nuance.b": {"id": "x.nuance.b", "type": "nuance", "targets": ["w.b"], "context": ["w.a"]},
               "x.listen.a": {"id": "x.listen.a", "type": "listen", "targets": ["w.a"]},
               "x.read.a": {"id": "x.read.a", "type": "read", "targets": ["w.a"]}}
        needs = {x: anki.shown_context(ex) for x, ex in xby.items()}
        order = anki.context_first(["x.nuance.b", "x.listen.a", "x.read.a"], xby, needs)
        self.assertEqual(order, ["x.read.a", "x.nuance.b", "x.listen.a"])   # la de leer, la más temprana, delante


class EmptyGap(unittest.TestCase):
    """Lote 013: la trampa en que el hueco se queda vacío (大家都＿忙: no va nada)."""

    def test_an_empty_slot_renders_after_its_word_and_is_checked(self):
        s = {"id": "s.t", "segments": [{"text": "大家", "ref": "w.dajia", "pinyin": "dàjiā"},
                                       {"text": "都", "ref": "w.dou", "pinyin": "dōu"},
                                       {"text": "忙", "ref": "w.mang", "pinyin": "máng"}, {"text": "。"}]}
        html = anki.render_sentence(s, gap_after="w.dou")
        self.assertEqual(html.count("seg gap"), 1)
        self.assertLess(html.index("都"), html.index("seg gap"))
        self.assertLess(html.index("seg gap"), html.index("忙"))
        self.assertIn(">忙<", html)                                # no tapa ninguna palabra

    def test_the_real_traps_are_valid(self):
        E, S, X = anki.load()[:3]
        traps = [x for x in X if x.get("gap_after")]
        self.assertTrue(traps)
        errors, _ = anki.validate(E, S, X, require_audio=False)
        self.assertFalse([e for e in errors if any(e.startswith(t["id"]) for t in traps)])
        bad = dict(traps[0], id="x.cloze.empty.bad", gap_after="w.no-esta")
        errors, _ = anki.validate(E, S, X + [bad], require_audio=False)
        self.assertTrue(any(e.startswith("x.cloze.empty.bad:") for e in errors))


class Lot013Display(unittest.TestCase):
    """Lote 013: lo que te dicen, en un bocadillo; el chino de matices y contrastes, grande; «Uso real»."""

    @classmethod
    def setUpClass(cls):
        cls.E, cls.S, cls.X = anki.load()[:3]
        cls.eby = {e["id"]: e for e in cls.E}
        cls.sby = {s["id"]: s for s in cls.S}
        cls.xby = {x["id"]: x for x in cls.X}

    def test_said_goes_in_a_bubble_and_is_translated_on_the_back(self):
        f = anki.card_fields(self.xby["x.situation.haode"], self.eby, self.sby, {}, set())
        self.assertIn('class="said"', f["front"])
        self.assertIn("下午", re.sub(r"<[^>]+>", "", f["front"]))  # lo que te dicen, delante (sin las etiquetas de color)
        self.assertIn("…", f["front"])                              # y tu turno
        self.assertNotIn("下午", f["task"])                         # la consigna, sin chino
        self.assertIn("Nos vemos por la tarde", f["back"])          # detrás, traducido

    def test_said_is_checked(self):
        ok = self.xby["x.situation.haode"]
        no_zh = dict(ok, id="x.situation.t1", prompt=dict(ok["prompt"], said="hola"))
        no_tr = dict(ok, id="x.situation.t2", prompt={"text": "Te dicen esto.", "said": "这个苹果很好吃吗？"})
        errors, _ = anki.validate(self.E, self.S, self.X + [no_zh, no_tr], require_audio=False)
        self.assertTrue(any(e.startswith("x.situation.t1:") for e in errors))
        self.assertTrue(any(e.startswith("x.situation.t2:") for e in errors))
        fixed = dict(no_tr, id="x.situation.t3", prompt=dict(no_tr["prompt"], said_es="¿Está rica esta manzana?"))
        errors, _ = anki.validate(self.E, self.S, self.X + [fixed], require_audio=False)
        self.assertFalse([e for e in errors if e.startswith("x.situation.t3:")])

    def test_nuance_chinese_is_big_and_separated(self):
        pieces, task = anki.nuance_pieces("我都喜欢 y 我什么都喜欢: ¿qué cambia?")
        self.assertEqual((pieces, task), (["我都喜欢", "我什么都喜欢"], "¿Qué cambia?"))
        f = anki.card_fields(self.xby["x.nuance.dou-shenme-dou"], self.eby, self.sby, {}, set())
        self.assertIn('class="slash"', f["front"])
        self.assertEqual(f["task"], "¿Qué cambia?")

    def test_contrast_members_are_stacked(self):
        ex = next(x for x in self.X if x["type"] == "contrast")
        f = anki.card_fields(ex, self.eby, self.sby, {}, set())
        self.assertIn('class="stack"', f["front"])
        self.assertIn('class="slash"', f["front"])

    def test_usage_has_its_own_box(self):
        f = anki.card_fields(self.xby["x.read.jipiao"], self.eby, self.sby, {}, set())
        self.assertIn("note--usage", f["notes"])
        self.assertIn("Uso real", f["notes"])


class Lot014(unittest.TestCase):
    """Lote 014 (review 013): código de tarjeta, respuestas alternativas, audio de los matices delante, recuadros del
    reverso por importancia, diagramas (escala y eje de tiempo), una pregunta por tarjeta y contrastes separados."""

    def setUp(self):
        self.eby = {
            "w.wang": {"id": "w.wang", "kind": "word", "hanzi": "忘", "pinyin": "wàng", "meaning": {"es": "olvidar"}},
            "w.ma": {"id": "w.ma", "kind": "word", "hanzi": "妈", "pinyin": "mā", "meaning": {"es": "mamá"},
                     "comments": [{"kind": "mnemonic", "private": False, "text": "Una mujer que monta a caballo."},
                                  {"kind": "character", "private": False, "text": "女 da el sentido y 马 el sonido."}]},
            "w.ma.q": {"id": "w.ma.q", "kind": "word", "hanzi": "吗", "pinyin": "ma", "meaning": {"es": "¿…?"}},
            "w.ke": {"id": "w.ke", "kind": "word", "hanzi": "克", "pinyin": "kè", "meaning": {"es": "gramo"}},
            "w.jin": {"id": "w.jin", "kind": "word", "hanzi": "斤", "pinyin": "jīn", "meaning": {"es": "medio kilo"}},
            "st.yao-le": {"id": "st.yao-le", "kind": "structure", "pattern": "要 + {V} + 了"},
            "c.ren": {"id": "c.ren", "kind": "component", "hanzi": "亻"},
        }
        self.eby["g.ma"] = {"id": "g.ma", "kind": "group", "basis": "visual", "title": "妈 y 吗",
                            "members": [{"ref": "w.ma", "cue": "女 a la izquierda"}, {"ref": "w.ma.q", "cue": "口 a la izquierda"}]}
        self.eby["g.peso"] = {"id": "g.peso", "kind": "group", "basis": "set", "title": "Pesos",
                              "members": [{"ref": "w.ke"}, {"ref": "w.jin"}],
                              "scale": [{"ref": "w.ke", "label": "1 g"}, {"ref": "w.jin", "label": "500 g"}]}
        self.sby = {"s.a": {"id": "s.a", "use": "say", "segments": [{"text": "我忘了", "ref": "w.wang", "pinyin": "wǒ wàng le"}],
                            "translation": {"es": "Se me ha olvidado."}}}

    def test_card_code_is_short_stable_and_shown(self):
        code = anki.card_code("x.read.ma")
        self.assertEqual(code, anki.card_code("x.read.ma"))
        self.assertEqual(len(code), anki.CODE_LEN)
        self.assertTrue(set(code) <= set(anki.CODE_ALPHABET))
        meta = anki.card_meta({"id": "x.read.ma", "type": "read", "targets": ["w.ma"]}, self.eby, self.sby)
        self.assertIn(f"#{code}", meta)
        self.assertEqual(anki.code_collisions([{"id": "x.a"}, {"id": "x.b"}]), {})

    def test_typed_answer_accepts_alternatives(self):
        ex = {"id": "x.produce.wang", "type": "produce", "targets": ["w.wang"], "prompt": {"text": "olvidar"},
              "answer": {"hanzi": "忘记", "pinyin": "wàngjì", "typed": "wang4 ji4", "accept": ["wang4"]}}
        back = anki.card_fields(ex, self.eby, self.sby, {}, set())["back"]
        self.assertIn('id="acs-exp-alt" style="display:none">wang4<', back)
        bad = dict(ex, answer={"hanzi": "忘", "accept": ["wang4"]})          # accept sin typed: error
        errors, warnings = [], []
        anki.quality_rules([], [], [bad], self.eby, self.sby, errors, warnings)
        self.assertTrue(any("answer.accept" in e for e in errors))
        if shutil.which("node"):
            js = anki.INPUT_JS_BACK.replace("<script>", "").replace("</script>", "")
            js = js.replace("setTimeout(function () {", "function run() {").replace("}, 0);", "}")
            harness = ("var store = {'acs-typed': 'wàng'}, els = {'acs-result': {className: '', textContent: ''},"
                       " 'acs-exp-py': {textContent: 'wang4 ji4'}, 'acs-exp-hz': {textContent: '忘记'},"
                       " 'acs-exp-alt': {textContent: 'wang4'}};\n"
                       "var sessionStorage = {getItem: function (k) { return k in store ? store[k] : null; }};\n"
                       "var document = {getElementById: function (id) { return els[id] || null; }};\n" + js +
                       "\nrun(); console.log(els['acs-result'].className);\n")
            out = subprocess.run(["node", "-e", harness], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(out.stdout.strip(), "acs-ok", out.stderr)

    def test_nuance_pieces_sound_on_the_front_but_not_calques(self):
        ex = {"id": "x.nuance.t", "type": "nuance", "targets": ["w.ma"],
              "prompt": {"text": "我很高兴 y 我是高兴: ¿cuál falla?", "no_audio": ["我是高兴"]},
              "answer": {"meaning": "我是高兴 falla."}}
        manifest = {"我很高兴": {"file": "a.mp3"}, "我是高兴": {"file": "b.mp3"}}
        fake = lambda t, m, f: f"[sound:{m[t]['file']}]" if t in m else ""
        with mock.patch.object(anki, "sound", side_effect=fake):
            front = anki.card_fields(ex, self.eby, self.sby, manifest, set())["front"]
        self.assertIn("[sound:a.mp3]", front)
        self.assertNotIn("[sound:b.mp3]", front)
        self.assertEqual(anki.nuance_audio_pieces(ex, self.eby), ["我很高兴"])
        comp = dict(ex, prompt={"text": "亻 y 人: ¿qué cambia?"})
        self.assertEqual(anki.nuance_audio_pieces(comp, self.eby), ["人"])   # un componente no suena
        texts = anki.required_audio(list(self.eby.values()), [], [ex])
        self.assertIn("我很高兴", texts)
        self.assertNotIn("我是高兴", texts)

    def test_back_panels_order_and_look(self):
        ex = {"id": "x.read.ma", "type": "read", "targets": ["w.ma"], "prompt": {"hanzi": "妈"},
              "answer": {"hanzi": "妈", "pinyin": "mā", "meaning": "mamá"}}
        notes = anki.card_fields(ex, self.eby, self.sby, {}, set())["notes"]   # con `back-by-card-kind`: su ficha
        self.assertGreater(notes.index("note--confusable"), notes.index("note--ficha"))
        with mock.patch.object(anki, "back_by_kind", lambda: False):          # el reverso de antes
            notes = anki.card_fields(ex, self.eby, self.sby, {}, set())["notes"]
        self.assertNotIn("Mismo sonido", notes)
        self.assertIn("note--confusable", notes)                          # lo que se parece, al final
        self.assertGreater(notes.index("note--confusable"), max(notes.index("note--mnemonic"), 0))
        self.assertNotIn("<section", notes[notes.index("note--confusable"):])
        self.assertNotIn("女 da el sentido", notes)                       # con mnemotecnia, no el porqué del carácter
        lex = dict(self.eby, **{"w.ma": dict(self.eby["w.ma"], comments=[
            {"kind": "linguistic", "private": False, "text": "Se usa al llamarla."}])})
        notes = anki.strip_notebook_links(anki.card_fields(ex, lex, self.sby, {}, set())["notes"])
        self.assertIn("note--linguistic", notes)
        self.assertIn("Uso y significado · 妈", notes)
        say = {"id": "x.produce.s", "type": "produce", "sentence": "s.a", "targets": ["s.a"], "also": ["s.a"],
               "prompt": {"text": "Dilo"}, "answer": {}}
        f = anki.card_fields(say, self.eby, self.sby, {}, set())
        self.assertIn("note--alts", f["notes"])
        self.assertIn("Otras formas de decirlo", f["notes"])
        self.assertNotIn("También vale", f["back"])

    def test_own_mnemonic_hides_why_it_is_written_so(self):
        self.assertNotIn("ch-why", anki.character_lines("八", "es", own_memory={"八"}))
        self.assertNotIn("ch-formula", anki.character_lines("妈", "es", own_memory={"妈"}))

    def test_scale_and_aspect_diagrams(self):
        out = anki.scale_html(self.eby["g.peso"], self.eby, {"w.jin"})
        self.assertEqual(out.count("sc-pt"), 2)
        self.assertIn("500 g", out)
        self.assertIn('sc-pt is-target" style="left:100.0%', out)
        g = {"id": "g.t", "aspect": [{"ref": "st.yao-le", "from": -0.5, "to": 0, "label": "a punto de pasar"},
                                      {"ref": "w.ke", "from": 1, "to": 1}]}
        out = anki.aspect_html(g, self.eby, {"st.yao-le"})
        self.assertIn("要 + {V} + 了", out)
        self.assertIn("as-dot", out)                                       # from == to: un punto
        self.assertIn("ahora", out)
        tl = anki.timeline_html({"timeline": [{"ref": "w.ke", "from": 6, "to": 9}]}, self.eby)
        self.assertIn('class="tl-label"', tl)                              # su nombre debajo de la barra
        bad = [dict(self.eby["g.peso"], id="g.p2", scale=[{"ref": "w.ke"}]),
               {"id": "g.b", "kind": "group", "aspect": [{"ref": "w.zz", "from": 2, "to": 1}]}]
        errors = anki.diagram_rules(list(self.eby.values()) + bad)
        self.assertTrue(any("scale necesita" in e for e in errors))
        self.assertTrue(any("referencia rota" in e for e in errors))
        self.assertTrue(any("from <= to" in e for e in errors))

    def test_one_question_one_answer(self):
        def mk(i, hz):
            return {"id": i, "type": "produce", "targets": ["w.wang"], "prompt": {"text": "¿Cómo se dice «olvidar»?"},
                    "answer": {"hanzi": hz, "typed": "wang4"}}
        a, b = mk("x.a", "忘"), mk("x.b", "忘记")
        self.assertEqual(anki.duplicate_prompts([a, b], self.eby, self.sby), [["x.a", "x.b"]])
        self.assertEqual(anki.duplicate_prompts([a, dict(b, same_prompt_ok="motivo")], self.eby, self.sby), [])
        eby = dict(self.eby, **{"w.ma2": {"id": "w.ma2", "hanzi": "嘛", "pinyin": "ma"},
                                "g.h": {"id": "g.h", "kind": "group", "basis": "homophone",
                                        "members": [{"ref": "w.ma.q"}, {"ref": "w.ma2"}]}})
        heard = {"id": "x.contrast.h", "type": "contrast", "group": "g.h", "targets": ["w.ma.q"],
                 "prompt": {"text": "Escucha", "audio": True}}
        self.assertEqual(anki.homophone_contrasts([heard], eby), [("x.contrast.h", "吗", ["嘛"])])
        read = dict(heard, prompt={"text": "¿Cuál es ma «¿…?»?"})            # por el significado: se acierta leyendo
        self.assertEqual(anki.homophone_contrasts([read], eby), [])

    def test_contrasts_of_one_group_are_spaced(self):
        cards = [{"id": f"x.contrast.{i}", "type": "contrast", "group": "g.ma", "targets": [t]}
                 for i, t in (("a", "w.ma"), ("b", "w.ma.q"))]
        cards += [{"id": f"x.read.{n}", "type": "read", "targets": [f"w.{n}"]} for n in range(12)]
        order = anki.interleave_streams(cards, key=lambda ex: ex["id"], gap=5)
        a, b = order.index("x.contrast.a"), order.index("x.contrast.b")
        self.assertGreaterEqual(abs(a - b), 5)


class Lot015(unittest.TestCase):
    """Lote 015 (review 014): «Para entender» en las tarjetas, lo opcional entre paréntesis, los clasificadores con su
    recuadro, otras formas que suenan igual, la lectura fijada de un polífono y el repaso
    de calidad."""

    def setUp(self):
        self.eby = {
            "w.wo": {"id": "w.wo", "kind": "word", "hanzi": "我", "pinyin": "wǒ", "meaning": {"es": "yo"}},
            "w.jinnian": {"id": "w.jinnian", "kind": "word", "hanzi": "今年", "pinyin": "jīnnián", "meaning": {"es": "este año"}},
            "w.sui": {"id": "w.sui", "kind": "word", "hanzi": "岁", "pinyin": "suì", "meaning": {"es": "años"}, "pos": "clasificador",
                      "comments": [{"kind": "tip", "private": False, "text": "Al contestar la edad, sin verbo: 我二十岁."},
                                   {"kind": "mnemonic", "private": False, "text": "Una montaña sobre la noche."}]},
            "w.ershi": {"id": "w.ershi", "kind": "word", "hanzi": "二十", "pinyin": "èrshí", "meaning": {"es": "veinte"}},
            "w.ta": {"id": "w.ta", "kind": "word", "hanzi": "他", "pinyin": "tā", "meaning": {"es": "él"}},
            "w.ta.she": {"id": "w.ta.she", "kind": "word", "hanzi": "她", "pinyin": "tā", "meaning": {"es": "ella"}},
            "w.lai": {"id": "w.lai", "kind": "word", "hanzi": "来", "pinyin": "lái", "meaning": {"es": "venir"}},
            "w.dei": {"id": "w.dei", "kind": "word", "hanzi": "得", "pinyin": "děi", "tts": "dei 3", "meaning": {"es": "tener que"}},
        }
        seg = lambda t, r, p, **k: dict({"text": t, "ref": r, "pinyin": p}, **k)
        self.age = {"id": "s.age", "use": "say", "translation": {"es": "Tengo veinte años."},
                    "segments": [seg("我", "w.wo", "wǒ"), seg("今年", "w.jinnian", "jīnnián", optional=True),
                                 seg("二十", "w.ershi", "èrshí"), seg("岁", "w.sui", "suì"), {"text": "。"}]}
        self.he = {"id": "s.he", "use": "say", "translation": {"es": "Viene."}, "segments": [seg("他", "w.ta", "tā"), seg("来", "w.lai", "lái")]}
        self.she = {"id": "s.she", "use": "say", "translation": {"es": "Viene."}, "segments": [seg("她", "w.ta.she", "tā"), seg("来", "w.lai", "lái")]}
        self.sby = {s["id"]: s for s in (self.age, self.he, self.she)}

    def test_tip_goes_first_under_the_line(self):
        ex = {"id": "x.read.sui", "type": "read", "targets": ["w.sui"], "prompt": {"text": "Lee", "hanzi": "岁"},
              "answer": {"hanzi": "岁", "pinyin": "suì", "meaning": "años"}}
        notes = anki.card_fields(ex, self.eby, self.sby, {}, set())["notes"]   # con `back-by-card-kind`: su ficha
        self.assertLess(notes.index("note--ficha"), notes.index('class="pills'))
        self.assertIn('note--tip', notes)
        with mock.patch.object(anki, "back_by_kind", lambda: False):          # el reverso de antes
            notes = anki.card_fields(ex, self.eby, self.sby, {}, set())["notes"]
        self.assertIn('note--tip', notes)
        self.assertIn("Para entender", notes)
        # Con `card-pills` (2026-12-05) la línea es la fila de pastillas: el ejemplo, encima; «Para entender», la primera.
        self.assertLess(notes.index("Ejemplo"), notes.index('class="pills'))
        self.assertLess(notes.index('data-pill="understand"'), notes.index('data-pill="remember"'))
        self.assertLess(notes.index("note--tip"), notes.index("note--mnemonic"))

    def test_optional_in_brackets_spoken_whole_and_typed_either_way(self):
        self.assertEqual(anki.sentence_text(self.age), "我今年二十岁。")
        self.assertEqual(anki.sentence_shown(self.age), "我(今年)二十岁。")
        self.assertEqual(anki.sentence_core(self.age), "我二十岁。")
        anki.CLASSIFIERS.add("w.sui")
        try:
            html_ = anki.render_sentence(self.age)
        finally:
            anki.CLASSIFIERS.discard("w.sui")
        self.assertIn('class="seg c1 opt"', html_)
        self.assertRegex(html_, r'class="seg c\d cl"><span class="py">suì')
        ex = {"id": "x.produce.age", "type": "produce", "sentence": "s.age", "targets": ["s.age"],
              "prompt": {"text": "Dilo"}, "answer": {"meaning": "Tengo veinte años."}}
        back = anki.card_fields(ex, self.eby, self.sby, {}, set())["back"]
        self.assertIn("我二十岁。|wǒ èrshí suì", back)
        errors, warnings = anki.validate([dict(e, theme="saludos") for e in self.eby.values()],
                                         [dict(self.age, theme="saludos", segments=[{"text": "。", "optional": True}])], [], require_audio=False)
        self.assertTrue(any("optional va en un trozo" in e for e in errors))

    def test_alternative_that_sounds_the_same_is_flagged(self):
        ex = {"id": "x.produce.he", "type": "produce", "sentence": "s.he", "targets": ["s.he"], "also": ["s.she"],
              "skills": ["production"], "prompt": {"text": "Dilo"}, "answer": {"meaning": "Viene."}}
        themed = lambda items: [dict(i, theme="saludos") for i in items]
        _, warnings = anki.validate(themed(self.eby.values()), themed(self.sby.values()), [dict(ex, theme="saludos")], require_audio=False)
        self.assertTrue(any("suena igual que la respuesta" in w for w in warnings))
        report = anki.audit_report(list(self.eby.values()), list(self.sby.values()), [ex])
        self.assertTrue(any("s.he · s.she" in line for line in report))

    def test_fixed_reading_of_a_polyphone(self):
        s = {"id": "s.dei", "translation": {"es": "Me tengo que ir."},
             "segments": [{"text": "我", "ref": "w.wo", "pinyin": "wǒ"}, {"text": "得", "ref": "w.dei", "pinyin": "děi"},
                          {"text": "走", "pinyin": "zǒu"}]}
        pieces = anki.tts_readings("我得走", list(self.eby.values()), [s])
        self.assertEqual(pieces, [("我", None), ("得", "dei 3"), ("走", None)])
        self.assertEqual(anki.tts_signature(pieces), "得=dei 3")
        self.assertEqual(anki.tts_readings("你好", list(self.eby.values()), [s]), [])

    def test_charsound_answer_is_only_the_syllable(self):
        ex = {"id": "x.charsound.lai", "type": "charsound", "targets": ["w.lai"], "prompt": {"text": "¿Cómo suena?", "hanzi": "来"},
              "answer": {"typed": "lai2", "hanzi": "来", "pinyin": "lái", "meaning": "Sale en 来."}}
        f = anki.card_fields(ex, self.eby, self.sby, {}, set())
        self.assertNotIn("Sale en", f["back"])
        self.assertIn("Dónde sale", f["notes"])


class CloseBatchPush(unittest.TestCase):
    """Cada lote se sube a GitHub al cerrarlo (la web lo lee de allí); si la subida falla, el lote queda en local y lo dice."""

    def run_close(self, fail_push=False):
        calls = []

        def git(*args, check=True):
            calls.append(args)
            if fail_push and args[0] == "push":
                raise RuntimeError("git push: sin red")
            return ""
        with mock.patch.object(anki, "close_batch_plan", return_value=([], [])), \
                mock.patch.object(anki, "cmd_notebook"), mock.patch.object(anki, "cmd_export"), \
                mock.patch.object(anki, "write_history"), mock.patch.object(anki, "_git", git), \
                mock.patch.object(anki, "_gh", lambda *a: calls.append(("gh",) + a) or ""), mock.patch("sys.stdout"):
            rc = anki.cmd_close_batch("999-2099-01-01-prueba", dry_run=False)
        return rc, calls

    def test_close_batch_pushes_commit_and_tag(self):
        rc, calls = self.run_close()
        self.assertEqual(rc, 0)
        self.assertIn(("push", "-q", "origin", "HEAD"), calls)
        self.assertIn(("push", "-q", "origin", "lote-999"), calls)
        verbs = [c[0] for c in calls]
        self.assertLess(verbs.index("tag"), verbs.index("push"))           # se sube lo ya cerrado, con su etiqueta
        # y el mazo compilado sale como release del lote, después de subirlo
        release = next(c for c in calls if c[0] == "gh")
        self.assertEqual(release[1:4], ("release", "create", "lote-999"))
        self.assertIn(str(anki.APKG), release)
        self.assertLess(max(i for i, v in enumerate(verbs) if v == "push"), verbs.index("gh"))

    def test_the_export_points_at_the_latest_release(self):
        entries, sentences, exercises = anki.load()
        deck = anki.export_dictionary(entries, sentences, exercises)["deck"]
        self.assertEqual(deck["url"], f"https://github.com/{anki.REPO_SLUG}/releases/latest/download/chino-practico.apkg")

    def test_close_batch_reports_a_failed_push(self):
        rc, _ = self.run_close(fail_push=True)
        self.assertEqual(rc, 1)


class SiteStudyLog(unittest.TestCase):
    """Tras cada sincronización, anki.py manda el registro de estudio a la web (YAGO solo estudia en el móvil); nunca con
    AnkiConnect simulado ni con ANKI_NO_SITE."""

    def fake_site(self, tmp):
        (Path(tmp) / "scripts").mkdir()
        (Path(tmp) / "scripts" / "anki-reviews.js").write_text("", encoding="utf-8")
        return Path(tmp)

    def test_sends_with_the_real_ankiconnect(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "SITE_REPO", self.fake_site(tmp)), \
                mock.patch.dict("os.environ", {"ANKI_NO_SITE": ""}), mock.patch("shutil.which", lambda _: "node"), \
                mock.patch("subprocess.run", return_value=mock.Mock(returncode=0, stdout="", stderr="")) as run:
            line = anki.send_study_log()
        self.assertIn("enviado", line)
        self.assertEqual(run.call_args.args[0][1:], [str(anki.SITE_LOG_SCRIPT), "--push"])

    def test_never_with_a_simulated_ankiconnect_or_when_turned_off(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "SITE_REPO", self.fake_site(tmp)), \
                mock.patch("subprocess.run") as run:
            with mock.patch.object(anki, "anki_request", lambda *a, **k: None), mock.patch.dict("os.environ", {"ANKI_NO_SITE": ""}):
                self.assertIsNone(anki.send_study_log())
            with mock.patch.dict("os.environ", {"ANKI_NO_SITE": "1"}):
                self.assertIsNone(anki.send_study_log())
        run.assert_not_called()

    def test_a_failed_send_says_so(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "SITE_REPO", self.fake_site(tmp)), \
                mock.patch.dict("os.environ", {"ANKI_NO_SITE": ""}), mock.patch("shutil.which", lambda _: "node"), \
                mock.patch.object(anki, "SITE_LOG_WAIT", 0), \
                mock.patch("subprocess.run", return_value=mock.Mock(returncode=1, stdout="", stderr="Node.js v24\nError: 401 unauthorized\n")) as run:
            self.assertIn("401", anki.send_study_log())
        self.assertEqual(run.call_count, anki.SITE_LOG_TRIES)

    def test_a_busy_anki_is_tried_again(self):
        busy = mock.Mock(returncode=1, stdout="", stderr="Error: collection is busy")
        ok = mock.Mock(returncode=0, stdout="Pushed", stderr="")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "SITE_REPO", self.fake_site(tmp)), \
                mock.patch.dict("os.environ", {"ANKI_NO_SITE": ""}), mock.patch("shutil.which", lambda _: "node"), \
                mock.patch.object(anki, "SITE_LOG_WAIT", 0), mock.patch("subprocess.run", side_effect=[busy, ok]):
            self.assertIn("enviado", anki.send_study_log())


class NightFixes(unittest.TestCase):
    """Revisión del 2026-11-01: un hanzi suelto con dos lecturas, las partes opcionales de una en una, el formato de
    tts y el commit que GitHub rechazaría."""

    def test_a_bare_hanzi_keeps_the_voice_reading_when_its_entries_disagree(self):
        dei = {"id": "w.dei", "hanzi": "得", "tts": "dei 3"}
        de = {"id": "w.de.complement", "hanzi": "得"}
        self.assertEqual(anki.tts_readings("得", [dei, de], []), [])
        self.assertEqual(anki.tts_readings("得", [dei], []), [("得", "dei 3")])

    def test_each_optional_part_can_be_left_out_alone(self):
        s = {"segments": [{"text": "我", "pinyin": "wǒ"}, {"text": "是", "pinyin": "shì", "optional": True},
                          {"text": "学生", "pinyin": "xuésheng"}, {"text": "的", "pinyin": "de", "optional": True}]}
        v = anki.optional_variants(s)
        for hz in ("我学生的", "我是学生", "我学生"):
            self.assertIn(hz, v)
        self.assertNotIn("我是学生的", v)
        self.assertEqual(anki.optional_variants({"segments": [{"text": "我"}]}), [])

    def test_tts_must_be_sapi_pinyin_one_syllable_per_hanzi(self):
        entries, sentences, exercises = anki.load()
        bad = [dict(e) for e in entries if e.get("tts")][:1]
        for value in ("děi", "dei3", "dei 3 le 5"):
            bad[0]["tts"] = value
            errors, _ = anki.validate([bad[0]] + [e for e in entries if e["id"] != bad[0]["id"]], sentences, exercises)
            self.assertTrue(any("tts" in e and bad[0]["id"] in e for e in errors), value)

    def test_close_batch_stops_before_a_commit_github_would_reject(self):
        calls = []

        def git(*args, check=True):
            calls.append(args)
            return "anki.py\n" if args[:2] == ("diff", "--cached") else ""
        with mock.patch.object(anki, "close_batch_plan", return_value=([], [])), mock.patch.object(anki, "GIT_FILE_MAX", 10), \
                mock.patch.object(anki, "cmd_notebook"), mock.patch.object(anki, "cmd_export"), \
                mock.patch.object(anki, "write_history"), mock.patch.object(anki, "_git", git), mock.patch("sys.stdout"):
            rc = anki.cmd_close_batch("999-2099-01-01-prueba", dry_run=False)
        self.assertEqual(rc, 1)
        self.assertNotIn("commit", [c[0] for c in calls])



class NewCardOrderAddon(unittest.TestCase):
    """AnkiConnect ya no cambia la posición de una tarjeta (2026-11-01): push se la pasa al complemento tools/anki-order
    por un archivo y espera su respuesta; si falta o rechaza algo, lo dice en vez de dar por hecho que se movió."""

    def addon(self, tmp):
        (Path(tmp) / "__init__.py").write_text("", encoding="utf-8")
        return Path(tmp)

    def test_without_the_add_on_it_says_so(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "ORDER_ADDON", Path(tmp) / "nada"):
            with self.assertRaisesRegex(RuntimeError, "complemento"):
                anki.reposition_new_cards([(1, 10)])

    def test_the_add_on_answers_the_request(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "ORDER_ADDON", self.addon(tmp)):
            folder = Path(tmp) / "user_files"

            def addon_side():
                for _ in range(100):
                    req = folder / "request.json"
                    if req.is_file():
                        got = json.loads(req.read_text(encoding="utf-8")); req.unlink()
                        seen.append(got.get("deck"))
                        (folder / "answer.json").write_text(json.dumps({"token": got["token"], "moved": len(got["moves"]),
                                                                        "changed": len(got["moves"]), "refused": []}), encoding="utf-8")
                        return
                    import time; time.sleep(0.05)
            seen = []
            threading.Thread(target=addon_side).start()
            self.assertEqual(anki.reposition_new_cards([(1, 10), (2, 20)]), 2)
            # El complemento ya no lleva el nombre del mazo escrito: se lo dice push (YAGO lo movió el 2026-11-09).
            self.assertEqual(seen, [anki.DECK_NAME])

    def test_a_refused_card_is_an_error(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(anki, "ORDER_ADDON", self.addon(tmp)):
            folder = Path(tmp) / "user_files"

            def addon_side():
                for _ in range(100):
                    req = folder / "request.json"
                    if req.is_file():
                        got = json.loads(req.read_text(encoding="utf-8")); req.unlink()
                        (folder / "answer.json").write_text(json.dumps({"token": got["token"], "moved": 0, "changed": 0,
                                                                        "refused": [[1, "not a new card of the deck"]]}), encoding="utf-8")
                        return
                    import time; time.sleep(0.05)
            threading.Thread(target=addon_side).start()
            with self.assertRaisesRegex(RuntimeError, "rechazó"):
                anki.reposition_new_cards([(1, 10)])

    def test_a_refused_action_in_a_multi_is_not_silent(self):
        refused = [{"result": None, "error": "Use native scheduling commands for protected state."}]
        with mock.patch.object(anki, "anki_request", lambda *a, **k: refused):
            with self.assertRaisesRegex(RuntimeError, "protected state"):
                anki.anki_multi([{"action": "setSpecificValueOfCard", "params": {}}])

class Lot016(unittest.TestCase):
    """Lote 016 (review 015): en una tarjeta de contraste, cada opción con su frase (#912EZ); la carpeta de la web
    donde está ahora; varias búsquedas con una sola carga."""

    def setUp(self):
        mk = lambda i, hz, py, es, **k: dict({"id": i, "kind": "word", "hanzi": hz, "pinyin": py, "meaning": {"es": es}}, **k)
        self.eby = {
            "w.jin.weight": mk("w.jin.weight", "斤", "jīn", "medio kilo"),
            "w.jin": mk("w.jin", "进", "jìn", "entrar"),
            "c.jin.now": mk("c.jin.now", "今", "jīn", "ahora", kind="character", standalone="no"),
            "w.jintian": mk("w.jintian", "今天", "jīntiān", "hoy"),
            "w.wo": mk("w.wo", "我", "wǒ", "yo"),
            "w.yao": mk("w.yao", "要", "yào", "querer"),
            "g.jin": {"id": "g.jin", "kind": "group", "basis": "homophone", "title": "进, 今 y 斤", "explanation": "x",
                      "members": [{"ref": "w.jin", "cue": "a"}, {"ref": "c.jin.now", "cue": "b"},
                                  {"ref": "w.jin.weight", "cue": "c"}]},
        }
        seg = lambda t, r, p: {"text": t, "ref": r, "pinyin": p}
        self.sby = {
            "s.jin": {"id": "s.jin", "use": "say", "translation": {"es": "Entro."}, "segments": [seg("我", "w.wo", "wǒ"), seg("进", "w.jin", "jìn")]},
            "s.jintian": {"id": "s.jintian", "use": "say", "translation": {"es": "Hoy no."},
                          "segments": [seg("今天", "w.jintian", "jīntiān"), seg("我", "w.wo", "wǒ")]},
            "s.both": {"id": "s.both", "use": "say", "translation": {"es": "Hoy quiero un jin."},
                       "segments": [seg("今天", "w.jintian", "jīntiān"), seg("要", "w.yao", "yào"), seg("斤", "w.jin.weight", "jīn")]},
        }
        self.ex = {"id": "x.contrast.jin.weight", "type": "contrast", "group": "g.jin", "targets": ["w.jin.weight"],
                   "prompt": {"text": "¿Cuál es jīn?"}, "answer": {"hanzi": "斤", "pinyin": "jīn", "meaning": "medio kilo"}}

    def test_every_option_of_a_contrast_has_its_sentence(self):
        got = anki.member_examples(self.ex, self.sby, self.eby)
        self.assertEqual(got.get("w.jin"), "s.jin")
        # 今 no tiene frases propias: toma una de 今天, sin la respuesta dentro (s.both lleva 斤).
        self.assertEqual(got.get("c.jin.now"), "s.jintian")
        self.assertNotIn("w.jin.weight", got)
        notes = anki.card_fields(self.ex, self.eby, self.sby, {}, set())["notes"]
        self.assertIn("Entro.", notes)
        self.assertIn("Hoy no.", notes)

    def test_only_contrast_cards_get_one_sentence_per_option(self):
        read = {"id": "x.read.jin.weight", "type": "read", "targets": ["w.jin.weight"]}
        self.assertEqual(anki.member_examples(read, self.sby, self.eby), {})

    def test_site_repo_follows_the_environment(self):
        with mock.patch.dict(anki.os.environ, {"ANKI_SITE_REPO": "C:/somewhere/site"}):
            self.assertEqual(anki._site_repo(), anki.Path("C:/somewhere/site"))

    def test_lookup_takes_several_queries_with_one_load(self):
        calls = []
        real = anki.load
        with mock.patch.object(anki, "load", lambda: calls.append(1) or real()),                 mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            anki.cmd_lookup(["你好", "谢谢"])
        self.assertEqual(len(calls), 1)
        self.assertIn("===== 谢谢", out.getvalue())

    def test_the_growth_goes_batch_by_batch(self):
        # La gráfica de la web, por lotes (2026-11-11): un lote por etiqueta lote-NNN, con los ajustes desde el anterior.
        _, _, exercises = anki.load()
        tags = subprocess.run(["git", "tag", "--list", "lote-*"], cwd=anki.ROOT, capture_output=True, text=True).stdout.split()
        if not tags:
            self.skipTest("sin etiquetas lote-NNN (clon sin tags)")
        out = anki.batch_history(exercises, lambda x: 1)
        tagged = [b for b in out if b["batch"] and b["number"] is not None and f"lote-{b['number']:03d}" in tags]
        self.assertEqual(len(tagged), len(tags))
        self.assertEqual([b["number"] for b in tagged], sorted(b["number"] for b in tagged))
        total = sum(sum(b["added"].values()) - b["removed"] for b in out)
        self.assertEqual(total, len(exercises))
        # Un lote ya etiquetado se reutiliza tal cual de la exportación anterior.
        again = anki.batch_history(exercises, lambda x: 9, previous=out)
        self.assertEqual(again[0]["added"], out[0]["added"])
        # El lote que se está cerrando sale aunque no cambie nada, con su nombre.
        closing = anki.batch_history(exercises, lambda x: 1, batch="999-2099-01-01-prueba", previous=out)
        self.assertEqual(closing[-1]["batch"], "999-2099-01-01-prueba")


class Conversations(unittest.TestCase):
    """Conversaciones enteras (3-data/conversations/): el guion tal cual, una voz por persona, fuera de las tarjetas."""

    def conv(self, **kw):
        c = {"_file": "cena.yaml", "id": "cena", "title": {"es": "Cena"},
             "speakers": {"me": {"voice": "zh-CN-YunyangNeural"}, "w": {"voice": "zh-CN-XiaoxiaoNeural"}},
             "lines": [{"scene": "Pedir", "scene_en": "Ordering", "scene_zh": "点菜"},
                       {"who": "me", "hanzi": "好的！", "pinyin": "Hǎo de!", "es": "¡Vale!"},
                       {"who": "w", "hanzi": "好的！", "pinyin": "Hǎo de!", "es": "¡Vale!"},
                       {"stage": "pasa un rato"}]}
        return c | kw

    def test_same_text_two_voices_is_two_audios(self):
        self.assertEqual(anki.conversation_audio([self.conv()]),
                         {("zh-CN-YunyangNeural", "好的！"), ("zh-CN-XiaoxiaoNeural", "好的！")})

    def test_valid_conversation_passes(self):
        self.assertEqual(anki.validate_conversations([self.conv()], require_audio=False), [])

    def test_unknown_speaker_missing_voice_and_bad_id(self):
        c = self.conv(id="otra", speakers={"me": {}},
                      lines=[{"who": "x", "hanzi": "你好", "pinyin": "nǐ hǎo", "es": "hola"}])
        errors = " | ".join(anki.validate_conversations([c], require_audio=False))
        self.assertIn("nombre del archivo", errors)
        self.assertIn("no tiene `voice`", errors)
        self.assertIn("«x» no está en `speakers`", errors)

    def test_scene_needs_english_and_chinese(self):
        c = self.conv(lines=[{"scene": "Pedir", "scene_en": "点菜"}] + self.conv()["lines"][1:])
        errors = " | ".join(anki.validate_conversations([c], require_audio=False))
        self.assertIn("no tiene `scene_en`", errors)                 # con hanzi no vale de inglés
        self.assertIn("no tiene `scene_zh`", errors)

    def test_export_keeps_scenes_and_points_each_line_to_its_voice(self):
        manifest = {"zh-CN-XiaoxiaoNeural|好的！": {"file": "acs_w.mp3"}}
        with mock.patch.object(anki, "load_conv_manifest", return_value=manifest):
            out = anki.export_conversations([self.conv()])[0]
        self.assertEqual([x.get("scene") or x.get("stage") or x["who"] for x in out["lines"]], ["Pedir", "me", "w", "pasa un rato"])
        self.assertIsNone(out["lines"][1]["audio"])
        self.assertTrue(out["lines"][2]["audio"].endswith("3-data/audio/acs_w.mp3"))
        self.assertNotIn("_file", out)
        # El título de escena, en los tres idiomas, con las claves que lee la web.
        self.assertEqual(out["lines"][0], {"scene": "Pedir", "sceneEn": "Ordering", "sceneZh": "点菜"})


class NuanceLines(unittest.TestCase):
    """Review 017: la explicación de un matiz, una frase por línea, sin cortar el pinyin entre paréntesis."""

    def test_split(self):
        text = "Adjetivo: siempre 不 (bù). Verbo: 没 si no pasó (我没吃 (wǒ méi chī)); 不 si no quieres. ¿Y 别? Prohíbe."
        self.assertEqual(anki.answer_lines(text),
                         ["Adjetivo: siempre 不 (bù).", "Verbo: 没 si no pasó (我没吃 (wǒ méi chī)); 不 si no quieres.",
                          "¿Y 别?", "Prohíbe."])

    def test_html(self):
        self.assertEqual(anki.answer_lines_html("Uno. Dos <b>."), "Uno.<br>Dos &lt;b&gt;.")
        self.assertEqual(anki.answer_lines(""), [])


class OrdenIdeal(unittest.TestCase):
    """El orden ideal de estudio (secuencia de curso) cruzado con el mazo: frontera, próximas y huecos gratis.
    Lógica pura, sin depender del archivo local de private/."""

    ENTRIES = [
        {"id": "w.1", "kind": "word", "hanzi": "上", "pinyin": "shàng", "use": "say"},
        {"id": "w.2", "kind": "word", "hanzi": "不", "pinyin": "bù", "use": "say"},
        {"id": "w.3", "kind": "word", "hanzi": "要", "pinyin": "yào", "use": "say"},
        {"id": "w.4", "kind": "word", "hanzi": "还", "pinyin": "hái", "use": "hear"},
        {"id": "w.x", "kind": "word", "hanzi": "欠", "pinyin": "qiàn", "use": "drop"},  # descartada: no cuenta
    ]
    ROWS = [
        {"orden": "1", "palabra": "上", "pinyin": "shàng", "hanzi_nuevo": "", "tipo": "remate", "nivel": "HSK1", "significado": "up"},
        {"orden": "2", "palabra": "不要", "pinyin": "bùyào", "hanzi_nuevo": "", "tipo": "remate", "nivel": "HSK1", "significado": "don't"},
        {"orden": "3", "palabra": "还", "pinyin": "hái", "hanzi_nuevo": "", "tipo": "remate", "nivel": "HSK1", "significado": "still"},
        {"orden": "4", "palabra": "还", "pinyin": "huán", "hanzi_nuevo": "", "tipo": "lectura nueva", "nivel": "HSK2", "significado": "to return"},
        {"orden": "5", "palabra": "高", "pinyin": "gāo", "hanzi_nuevo": "高", "tipo": "hanzi nuevo", "nivel": "HSK1", "significado": "tall"},
    ]

    def test_known_hanzi_excludes_dropped(self):
        self.assertEqual(anki.deck_known_hanzi(self.ENTRIES), {"上", "不", "要", "还"})

    def test_readable_uncovered_generic(self):
        known = {"不", "要"}
        words = [{"palabra": "不要"}, {"palabra": "高"}, {"palabra": "不"}]
        # 高 no es legible (hanzi desconocido); 不 ya está cubierto; queda 不要.
        got = anki.readable_uncovered(known, words, lambda w: w["palabra"], lambda w: w["palabra"] == "不")
        self.assertEqual([w["palabra"] for w in got], ["不要"])

    def test_cross(self):
        with mock.patch.object(anki, "load_orden", return_value=self.ROWS):
            rows, cov, frontier, nexts, free, known = anki.orden_cross(self.ENTRIES)
        self.assertEqual(known, 4)
        self.assertTrue(cov[0])          # 上: en el mazo, pinyin cuadra
        self.assertFalse(cov[1])         # 不要: no está
        self.assertTrue(cov[2])          # 还 hái: cuadra
        self.assertFalse(cov[3])         # 还 huán: mismo hanzi, otra lectura (polífono) -> no cubierto
        self.assertFalse(cov[4])         # 高: no está
        self.assertEqual(frontier, 1)    # la primera sin cubrir es 不要
        self.assertEqual([r["palabra"] for r in nexts], ["不要", "还", "高"])
        # Huecos gratis: legibles ya y no mostrados entre próximas. 高 no es legible; el resto va en próximas.
        self.assertEqual(free, [])


class NotebookLinks(unittest.TestCase):
    """card-links-notebook: el reverso enlaza cada palabra, carácter o pieza a su ficha del cuaderno."""
    EBY = {"w.hao": {"id": "w.hao", "kind": "word", "hanzi": "好"},
           "w.nihao": {"id": "w.nihao", "kind": "expression", "hanzi": "你好"},
           "w.hui": {"id": "w.hui", "kind": "word", "hanzi": "会"},
           "w.hui.meeting": {"id": "w.hui.meeting", "kind": "word", "hanzi": "会"},
           "w.off": {"id": "w.off", "kind": "word", "hanzi": "关", "use": "drop"}}

    def test_runs_and_senses(self):
        url = anki.NOTEBOOK_URL
        # Un tramo coloreado por tono se enlaza entero, sin perder sus colores; la palabra más larga primero.
        got = anki.notebook_links('<b><span class="t3">你</span><span class="t3">好</span></b>', self.EBY)
        self.assertEqual(got, f'<b><a class="nb" href="{url}w.nihao"><span class="t3">你</span><span class="t3">好</span></a></b>')
        # El sentido de la tarjeta manda; sin pista, el primero de los datos.
        self.assertIn(f'href="{url}w.hui.meeting"', anki.notebook_links("会", self.EBY, {"会": "w.hui.meeting"}))
        self.assertIn(f'href="{url}w.hui"', anki.notebook_links("会", self.EBY))
        # Lo que ya es un enlace, un descartado o el texto sin hanzi se quedan como están.
        a = '<a href="x">好</a>'
        self.assertEqual(anki.notebook_links(a, self.EBY), a)
        self.assertEqual(anki.notebook_links("关 &amp; ok", self.EBY), "关 &amp; ok")
        self.assertEqual(anki.notebook_link("s.ni-hao", "f"), url + "f:s.ni-hao")

    def test_card_back_only(self):
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        ex = next(x for x in exercises if x["type"] == "produce" and x.get("sentence"))
        f = anki.card_fields(ex, eby, sby, {}, set())
        self.assertNotIn('class="nb"', f["front"])
        self.assertIn('class="nb"', f["back"])
        self.assertIn(anki.notebook_link(ex["sentence"], "f"), f["back"])      # la traducción, a la frase
        self.assertEqual(f["back"].count("<a "), f["back"].count("</a>"))
        self.assertIn("a.nb", anki.CSS)
        # La marca de las mnemotecnias: un solo dibujo, de máscara, con su `-webkit-` para los Anki del móvil.
        self.assertEqual(anki.CSS.count("data:image/svg+xml"), 1)
        self.assertIn("-webkit-mask-image: var(--mnemonic-mark)", anki.CSS)
        # Grande y cortada por el borde del panel (2026-12-02, visto en el móvil): el panel la corta y aísla sus capas,
        # así que queda encima de su fondo y detrás de su texto, y nunca se sale de él.
        mark = anki.mnemonic_mark_css()
        self.assertGreaterEqual(anki.MNEMONIC_MARK_WIDTH, 130)
        self.assertIn("position: relative; isolation: isolate; overflow: hidden;", mark)
        self.assertIn("z-index: -1", mark)



class OneNumberPerCard(unittest.TestCase):
    """2026-12-04 (`one-number-per-card`): una tarjeta de oír o decir lleva un solo número o una unidad natural."""

    def rules(self, sentences=(), exercises=()):
        errors = []
        anki.number_run_rules(list(sentences), list(exercises), errors)
        return errors

    @staticmethod
    def sentence(sid, text, **extra):
        return {"id": sid, "kind": "example", "segments": [{"text": c} for c in text], **extra}

    def test_a_run_is_two_or_more_bare_numbers_in_a_row(self):
        self.assertEqual(len(anki.number_run("五十三，二十二，七十二，九十九，十八，四十一。")), 6)
        self.assertEqual(anki.number_run("九点五十五分，十点零五分，下午五点零八分。"),
                         ["九点五十五分", "十点零五分", "下午五点零八分"])
        self.assertEqual(len(anki.number_run("幺三八，零二幺五，六九四三。")), 3)
        for one in ("四十一。", "二零零八年。", "下午五点零八分。", "一斤苹果八块五。", "二零二六年十月八号，星期四。",
                    "我十八岁，你呢？", "这个多少钱？十五块。有点贵，可以便宜一点吗？好吧，十二块。", "", None):
            self.assertEqual(anki.number_run(one), [], one)

    def test_check_errors_on_a_run_unless_accepted_with_a_reason(self):
        drill = self.sentence("s.t-drill", "一百零五，三百二十，九百九十九。")
        self.assertTrue(any("3 números seguidos" in e for e in self.rules([drill])))
        self.assertEqual(self.rules([dict(drill, accept_number_run="un teléfono")]), [])
        self.assertTrue(any("necesita su motivo" in e for e in self.rules([dict(drill, accept_number_run=" ")])))
        self.assertEqual(self.rules([self.sentence("s.t-one", "六百零八。")]), [])
        answer = {"id": "x.t", "type": "speak", "answer": {"hanzi": "三点五，零点八"}}
        self.assertTrue(any(e.startswith("x.t:") for e in self.rules(exercises=[answer])))
        self.assertEqual(self.rules(exercises=[{"id": "x.u", "type": "speak", "answer": {"hanzi": "三点五"}}]), [])

    def test_the_deck_has_no_run_and_the_old_drills_hold_one_number(self):
        entries, sentences, exercises = anki.load()
        self.assertEqual(self.rules(sentences, exercises), [])
        errors, _ = anki.validate(entries, sentences, exercises, require_audio=False)
        self.assertFalse(any("números seguidos" in e for e in errors))
        sby = {s["id"]: s for s in sentences}
        accepted = {s["id"] for s in sentences if s.get("accept_number_run")}
        self.assertEqual(accepted, {"s.count-1-10", "s.drill-phone"})
        # Los dictados de cifras conservan su ID (el progreso) y ahora llevan un solo número.
        kept = [x for x in exercises if x["id"].startswith(("x.drill.", "x.listen.drill-")) or x["id"] == "x.cloze.dian.decimal"]
        self.assertGreaterEqual(len(kept), 14)
        for x in kept:
            if x.get("sentence") in accepted or x["id"] == "x.drill.date":
                continue
            text = "".join(seg["text"] for seg in sby[x["sentence"]]["segments"])
            self.assertNotRegex(text, "[，、]", x["id"])


class OneTurnPerCard(unittest.TestCase):
    """2026-12-04 (`one-turn-per-card`): una frase es el turno de una sola persona; un diálogo se parte."""

    @staticmethod
    def sentence(sid, text, es="", **extra):
        return {"id": sid, "kind": "example", "segments": [{"text": c} for c in text],
                "translation": {"es": es, "en": ""}, **extra}

    def rules(self, *sentences):
        errors = []
        anki.turn_rules(list(sentences), errors)
        return errors

    def test_a_dialogue_is_caught_by_speakers_dashes_or_a_question_with_more(self):
        qa = self.sentence("s.t-qa", "你一个人去，还是跟朋友一起去？我跟朋友一起去。")
        self.assertTrue(any("pregunta seguida" in e for e in self.rules(qa)))
        dashes = self.sentence("s.t-d", "谢谢！不客气。", "—¡Gracias! —De nada.")
        self.assertTrue(any("raya por turno" in e for e in self.rules(dashes)))
        spk = self.sentence("s.t-s", "我饿了。我也饿了。", speakers=["A", "B"])
        self.assertTrue(any("speakers" in e for e in self.rules(spk)))
        # Una persona: una pregunta sola, dos oraciones suyas o una pregunta con más texto aceptada con motivo.
        self.assertEqual(self.rules(self.sentence("s.t-1", "你一个人去，还是跟朋友一起去？", "¿Vas solo o con amigos?")), [])
        self.assertEqual(self.rules(self.sentence("s.t-2", "我先付钱。可以扫码吗？", "Primero pago. ¿Puedo pagar con el código?")), [])
        self.assertEqual(self.rules(self.sentence("s.t-3", "你说什么？再说一遍。", accept_one_speaker="lo dice la misma persona")), [])
        self.assertTrue(any("necesita su motivo" in e for e in self.rules(dict(qa, accept_one_speaker=""))))
        self.assertEqual(self.rules(self.sentence("s.t-4", "他说：“你好。”", "Dijo: «hola»; —un inciso— y nada más.")), [])

    def test_the_deck_has_no_dialogue_and_the_old_dialogue_cards_hold_one_turn(self):
        entries, sentences, exercises = anki.load()
        self.assertEqual(self.rules(*sentences), [])
        self.assertFalse(any(s.get("speakers") for s in sentences))
        self.assertFalse(hasattr(anki, "dialogue_turns"))
        sby = {s["id"]: s for s in sentences}
        # Los que se estudiaron conservan su ID (el progreso) y ahora preguntan un solo turno.
        for xid in ("x.listen.dlg-yi-ge-ren-qu", "x.listen.dlg-zhao-ren", "x.listen.ni-cai-ta-duo-da-le",
                    "x.listen.ni-jiao-shenme-wo-jiao-dawei"):
            ex = next(x for x in exercises if x["id"] == xid)
            s = sby[ex["sentence"]]
            self.assertIsNone(anki.turn_problem(s), xid)
            self.assertIn("listen", anki.required_cards(s, {}, eby={e["id"]: e for e in entries}), xid)
        self.assertEqual(anki.sentence_text(sby["s.ni-yi-ge-ren-qu-haishi-gen-pengyou"]), "你一个人去，还是跟朋友一起去？")
        self.assertEqual(anki.sentence_text(sby["s.wo-gen-pengyou-yiqi-qu"]), "我跟朋友一起去。")


class PinyinInPanels(unittest.TestCase):
    """2026-12-04 (`pinyin-in-panels`, `useful-say`, `series-panels`): todo hanzi de un panel lleva su pinyin; un
    ejemplo útil se practica para decir; una serie larga no sale en ningún reverso."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}

    def pin(self, text, **kw):
        return anki.annotate_pinyin(text, self.eby, self.sby, **kw)

    def test_a_spanish_word_after_a_hanzi_is_not_its_pinyin(self):
        out = self.pin("约 es quedar; 约 está aquí.")
        self.assertIn("约 (yuē) es quedar", out)
        self.assertEqual(out.count("(yuē)"), 1)          # una vez por trozo: lo repetido ya se leyó

    def test_pinyin_already_there_is_not_repeated(self):
        self.assertEqual(self.pin("吗 ma va al final."), "吗 ma va al final.")
        self.assertEqual(self.pin("得 děi es deber."), "得 děi es deber.")
        self.assertEqual(self.pin("你好 (nǐ hǎo) ya."), "你好 (nǐ hǎo) ya.")

    def test_words_of_the_deck_read_as_words_and_the_card_fixes_polyphones(self):
        self.assertIn("约朋友吃饭 (yuē péngyou chīfàn)", self.pin("约朋友吃饭 es quedar para comer."))
        self.assertIn("我得走了 (wǒ děi zǒu le)", self.pin("我得走了", prefer={"得": "děi"}))
        self.assertEqual(self.pin("上 «antes» + 午", known="上午"), "上 «antes» + 午")
        self.assertEqual(self.pin("氵 es agua."), "氵 es agua.")     # un radical suelto se queda como está

    def test_every_panel_of_a_card_carries_pinyin(self):
        ex = next(x for x in self.exercises if x["id"] == "x.read.yue")
        eby = dict(self.eby)
        eby["w.yue"] = dict(eby["w.yue"], comments=[{"by": "agent", "kind": "usage", "private": False,
                                                     "text": "约 es quedar: 约朋友吃饭 «quedar para comer»."}])
        notes = anki.card_fields(ex, eby, self.sby, anki.load_manifest(), set())["notes"]
        plain = re.sub(r"<[^>]+>", "", notes)
        self.assertIn("约朋友吃饭 (yuē péngyou chīfàn)", plain)

    def test_a_useful_example_is_said_unless_someone_else_says_it(self):
        s = {"id": "s.t", "kind": "example", "useful": True, "useful_reason": "sirve", "use": "hear"}
        self.assertTrue(anki.useful_hear_only(s))
        self.assertFalse(anki.useful_hear_only(dict(s, use="say")))
        self.assertFalse(anki.useful_hear_only(dict(s, use_reason="lo dice el camarero")))
        self.assertFalse([x["id"] for x in self.sentences if anki.useful_hear_only(x)])

    def test_a_long_series_is_split_or_kept_for_the_notebook(self):
        g = {"id": "g.t", "kind": "group", "basis": "set", "members": [{"ref": f"w.{i}"} for i in range(5)]}
        self.assertEqual(anki.oversized_sets([g]), [g])
        self.assertEqual(anki.oversized_sets([dict(g, accept_long="la lista entera, para el cuaderno")]), [])
        self.assertEqual(anki.oversized_sets([dict(g, members=g["members"][:4])]), [])
        self.assertEqual(anki.oversized_sets(self.entries), [])


class NoLineDiagrams(unittest.TestCase):
    """`no-line-diagrams` (2026-11-30, aplicado el 2026-12-04): ningún reverso dibuja la franja del día, la escala ni el
    eje de tiempo de un grupo; los datos se quedan en los grupos."""

    def test_no_card_draws_a_line_diagram(self):
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        refs = set().union(*(anki.diagram_refs(g) | {m["ref"] for m in g.get("members", [])}
                             for g in entries if g.get("kind") == "group" and anki.diagram_refs(g)))
        self.assertTrue(refs)                                   # los datos siguen ahí
        manifest, seen = anki.load_manifest(), 0
        for ex in exercises:
            if refs & set(ex.get("targets") or []):
                seen += 1
                f = anki.card_fields(ex, eby, sby, manifest, set())
                for html in f.values():
                    if isinstance(html, str):
                        for cls in ('class="timeline"', 'class="scale"', 'class="aspect"', "tl-row", "sc-pt", "as-row"):
                            self.assertNotIn(cls, html, ex["id"])
        self.assertGreater(seen, 20)


class SandhiSpelling(unittest.TestCase):
    """2026-12-04: 不 y 一 se escriben con el tono que se dice (不对 búduì, 一下 yíxià, 一起 yìqǐ), como el resto del
    mazo; `check` da error si no (`sandhi_rules`)."""

    def test_slips(self):
        slip = lambda *pieces: [(c, said) for c, _, said in anki.sandhi_slips(list(pieces))]
        self.assertEqual(slip(("不对", "bù duì")), [("不", "bú")])
        self.assertEqual(slip(("不", "bù"), ("太", "tài"), ("好", "hǎo")), [("不", "bú")])
        self.assertEqual(slip(("不", "bú"), ("冷", "lěng")), [("不", "bù")])        # bú solo delante de cuarto tono
        self.assertEqual(slip(("一下", "yīxià")), [("一", "yí")])
        self.assertEqual(slip(("一", "yì"), ("份", "fèn")), [("一", "yí")])
        self.assertEqual(slip(("一起", "yīqǐ")), [("一", "yì")])
        for ok in [("不是", "bú shì"), ("对不起", "duìbuqǐ"), ("一九八七", "yī jiǔ bā qī"), ("第一", "dì yī"),
                   ("十一", "shíyī"), ("一月", "yīyuè"), ("猜一猜", "cāi yi cāi"), ("一个", "yí ge"), ("不好", "bù hǎo"),
                   ("一二三", "yī èr sān")]:
            self.assertEqual(slip(ok), [], ok)

    def test_the_deck_writes_the_spoken_tone(self):
        entries, sentences, exercises = anki.load()
        errors = []
        anki.sandhi_rules(entries, sentences, exercises, errors)
        self.assertEqual(errors, [])
        bad = [dict(s, segments=[dict(g, pinyin="bù", sandhi=None) if g.get("text") == "不" else g
                                 for g in s["segments"]]) for s in sentences if s["id"] == "s.zhege-bu-dui"]
        anki.sandhi_rules([], bad, [], errors)
        self.assertEqual(len(errors), 1)


class NoConfundir(unittest.TestCase):
    """2026-12-04 (`no-confundir-panel`): un solo recuadro «No confundir» al final del reverso, con hasta cuatro filas
    (marca, hanzi, pinyin, pista y código), de los grupos de la palabra, de sus caracteres y de sus matices; nada por
    encima del nivel de la tarjeta; ninguno en las tarjetas de contraste ni de matiz."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, cls.exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}
        cls.xby = {x["id"]: x for x in cls.exercises}

    def notes(self, xid):
        with mock.patch.object(anki, "load_lapses", return_value={"entries": {}, "exercises": {}}):
            return anki.card_fields(self.xby[xid], self.eby, self.sby, {}, set())["notes"]

    def rows(self, xid, lapses=None):
        x = self.xby[xid]
        lv = max([v for v in (anki.level_of(t, self.eby, self.sby, anki.hsk_levels()) for t in x["targets"]) if v]
                 or [0]) or None
        return anki.no_confundir_rows(x, self.eby, self.sby, self.exercises, card_lv=lv,
                                      lapses=lapses or {"entries": {}, "exercises": {}})

    def test_one_box_with_tagged_rows(self):
        notes = anki.strip_notebook_links(anki.strip_tone_spans(self.notes("x.dictation.mang")))   # 忙: 忘, por 亡
        self.assertEqual(notes.count('class="note note--confusable"'), 1)
        box = notes.split('class="note note--confusable"')[1]
        self.assertIn("No confundir", box)
        self.assertIn('class="vs-hz">忘</b>', box)
        self.assertIn("🧩", box)
        self.assertNotIn("vs-ex", box)                                     # una pista, sin frase

    def test_the_characters_of_a_word_bring_their_look_alikes(self):
        self.assertIn("c.wu.noon", [r["ref"] for r in self.rows("x.read.niurou")])   # 牛肉: 牛 / 午

    def test_never_above_the_card_level(self):
        self.assertNotIn("w.dajia", [r["ref"] for r in self.rows("x.read.dou")])     # 大家 es HSK 2; 都, 1
        self.assertIn("w.dou", [r["ref"] for r in self.rows("x.read.dajia")])

    def test_rows_are_few_and_each_says_what_separates(self):
        sample = [x for x in self.exercises if x["type"] in ("read", "listen", "produce")][::7]
        for x in sample:
            rows = self.rows(x["id"])
            self.assertLessEqual(len(rows), anki.NC_ROWS_MAX, x["id"])
            self.assertTrue(all(r["cue"] for r in rows), x["id"])

    def test_contrast_and_nuance_cards_have_no_box(self):
        for t in ("contrast", "nuance"):
            x = next(x for x in self.exercises if x["type"] == t)
            self.assertNotIn("No confundir", self.notes(x["id"]))

    def test_what_fails_most_goes_first(self):
        refs = [r["ref"] for r in self.rows("x.read.dou")]
        self.assertGreater(len(refs), 1)
        last = refs[-1]
        first = [r["ref"] for r in self.rows("x.read.dou", {"entries": {last: 9}, "exercises": {}})][0]
        self.assertEqual(first, last)

    def test_series_partners_are_not_repeated(self):
        notes = self.notes("x.dictation.num.shi")                          # 十: 是 / 事 / 试, una vez
        self.assertEqual(anki.strip_notebook_links(anki.strip_tone_spans(notes)).count('class="vs-hz">是</b>'), 1)

    def test_candidates_skip_grouped_and_dismissed_pairs(self):
        mang = {"id": "w.t.mang", "kind": "word", "hanzi": "忙", "pinyin": "máng", "use": "say", "meaning": {"es": "ocupado"}}
        wang = {"id": "w.t.wang", "kind": "word", "hanzi": "忘", "pinyin": "wàng", "use": "say", "meaning": {"es": "olvidar"}}
        with mock.patch.dict(anki.LOADED, {"exercises": []}):
            got = anki.confusion_candidates([mang, wang], lapses={"entries": {}})
            self.assertEqual([(a["id"], b["id"]) for _, a, b, _ in got], [("w.t.mang", "w.t.wang")])
            self.assertEqual(anki.confusion_candidates([dict(mang, alike_seen=["w.t.wang"]), wang], lapses={}), [])
            grp = {"id": "g.t", "kind": "group", "basis": "phonetic",
                   "members": [{"ref": "w.t.mang", "cue": "a"}, {"ref": "w.t.wang", "cue": "b"}]}
            self.assertEqual(anki.confusion_candidates([mang, wang, grp], lapses={}), [])


class ConversationsApart(unittest.TestCase):
    """Norma `conversations-apart`: las conversaciones no cuentan como estudiado; `gaps` lista lo que dicen y el mazo
    no tiene, para que un lote lo lleve a una entrada o al desván."""

    def test_lists_only_what_the_deck_and_attic_lack(self):
        convs = [{"id": "bar", "speakers": {"a": {"zh": "小李", "voice": "v"}},
                  "lines": [{"who": "a", "hanzi": "小李，有生啤吗？"}, {"scene": "x"}, {"who": "a", "hanzi": "我要啤酒。"}]}]
        entries = [{"id": "w.you", "hanzi": "有"}, {"id": "w.ma", "hanzi": "吗"}, {"id": "w.wo", "hanzi": "我"},
                   {"id": "w.yao", "hanzi": "要"}]
        attic = [{"id": "a.pijiu", "hanzi": "啤酒"}]
        with mock.patch.object(anki, "hsk_levels", return_value={"生啤": 6}):
            got = anki.conversation_words_outside(convs, entries, attic)
        self.assertEqual([w for w, _, _ in got], ["生啤"])
        self.assertEqual(got[0][1], ["bar"])
        self.assertEqual(got[0][2], "小李，有生啤吗？")


class Situations(unittest.TestCase):
    """Las situaciones del modo Responder y la voz española de la escucha de fondo."""

    def test_spoken_es_drops_reading_notes(self):
        self.assertEqual(anki.spoken_es("adiós (informal, del inglés bye-bye)"), "adiós")
        self.assertEqual(anki.spoken_es("bienvenido; dar la bienvenida"), "bienvenido, dar la bienvenida")
        self.assertEqual(anki.spoken_es("¿Has venido solo/a?"), "¿Has venido solo?")
        self.assertEqual(anki.spoken_es("Un 斤 son quinientos gramos."), "Un jin son quinientos gramos.")

    def test_segment_does_not_split_an_unknown_word_into_deck_pieces(self):
        known = {"我", "要", "面", "条", "面条", "牛肉"}
        self.assertEqual(anki.segment_known("我要面条。", known), ["我", "要", "面条"])
        self.assertEqual(anki.segment_known("牛肉汤", known), ["牛肉", "汤"])

    def test_words_and_outside(self):
        lex = {"我": "w.wo", "要": "w.yao", "三": "w.san", "十": "w.shi"}
        known = set(lex) | {"面条"}
        s = {"line": {"hanzi": "你要三十个？"}, "answers": [{"hanzi": "我要面条。"}]}
        ids, outside = anki.situation_words(s, lex, known | {"你", "个"})
        self.assertEqual(ids, ["w.yao", "w.san", "w.shi", "w.wo"])
        self.assertEqual(outside, ["你", "个", "面条"])

    def test_every_situation_has_its_words_and_answers(self):
        entries, _, _ = anki.load()
        errors, _ = anki.validate_situations(anki.load_situations(), entries, require_audio=False)
        self.assertEqual(errors, [])
