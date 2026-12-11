"""Pruebas de las lecciones (3-data/lessons.yaml): carga y validación, lo que se calcula al exportar, el panel «Lección»
del reverso y el enlace de las mnemotecnias al museo. Con datos pequeños hechos aquí: no leen el mazo."""
import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import anki  # noqa: E402


def word(wid, hz, py, es, **kw):
    return {"id": wid, "kind": "word", "hanzi": hz, "pinyin": py, "meaning": {"es": es, "en": es}, "use": "say", **kw}


def sentence(sid, *segs, es="", use="say"):
    return {"id": sid, "use": use, "segments": [{"text": t, "ref": r, "pinyin": p} for t, r, p in segs],
            "translation": {"es": es, "en": es}}


ENTRIES = [
    word("w.ta", "他", "tā", "él"), word("w.hen", "很", "hěn", "muy"), word("w.gao", "高", "gāo", "alto"),
    word("w.shi", "是", "shì", "ser", comments=[{"kind": "mnemonic", "by": "agent", "aim": "shape", "private": False,
                                             "text": "Un sol sobre lo recto."}]),
    word("w.ma.horse", "马", "mǎ", "caballo", comments=[{"kind": "mnemonic", "by": "yago", "aim": "meaning",
                                                       "private": False, "text": "El año del caballo.",
                                                       "original": "año del caballo"}]),
    word("w.mao", "猫", "māo", "gato"),
    {"id": "st.hen-adj", "kind": "structure", "pattern": "{S} + 很 + {Adj}", "refs": ["w.hen"],
     "examples": ["s.ta-hen-gao"], "meaning": {"es": "Describir.", "en": "Describing."}, "use": "say"},
]
SENTENCES = [
    sentence("s.ta-hen-gao", ("他", "w.ta", "tā"), ("很", "w.hen", "hěn"), ("高", "w.gao", "gāo"), ("。", None, None),
             es="Él es alto."),
    sentence("s.ta-shi-mao", ("他", "w.ta", "tā"), ("是", "w.shi", "shì"), ("猫", "w.mao", "māo"), ("。", None, None),
             es="Es un gato."),
]
EXERCISES = [
    {"id": "x.calque.hen-adj", "type": "pattern", "targets": ["st.hen-adj"], "sentence": "s.ta-hen-gao"},
    {"id": "x.nuance.hen", "type": "nuance", "targets": ["w.hen"]},
    {"id": "x.read.hen", "type": "read", "targets": ["w.hen"], "prompt": {"hanzi": "很"},
     "answer": {"hanzi": "很", "pinyin": "hěn", "meaning": "muy"}},
    {"id": "x.read.mao", "type": "read", "targets": ["w.mao"], "prompt": {"hanzi": "猫"},
     "answer": {"hanzi": "猫", "pinyin": "māo", "meaning": "gato"}},
    {"id": "x.read.shi", "type": "read", "targets": ["w.shi"], "prompt": {"hanzi": "是"},
     "answer": {"hanzi": "是", "pinyin": "shì", "meaning": "ser"}},
    {"id": "x.read.ma.horse", "type": "read", "targets": ["w.ma.horse"], "prompt": {"hanzi": "马"},
     "answer": {"hanzi": "马", "pinyin": "mǎ", "meaning": "caballo"}},
]


def bi(es, en):
    return {"es": es, "en": en}


LESSONS = {
    "units": [{"id": "u.basic", "title": bi("La frase básica", "The basic sentence"),
               "one_line": bi("Ser y describir.", "Being and describing."),
               "intro": bi("Lo primero.", "First things."),
               "sections": [{"id": "u.basic.be", "title": bi("Describir", "Describing"),
                             "one_line": bi("Con 很.", "With 很.")}]}],
    "lessons": [
        {"id": "l.adjective-is-verb", "unit": "u.basic", "section": "u.basic.be", "order": 1,
         "title": bi("El adjetivo hace de verbo", "The adjective works as a verb"),
         "one_line": bi("Un adjetivo ya dice «ser así».", "An adjective already says \"to be so\"."),
         "body": bi(["En 他很高 no hay verbo."], ["In 他很高 there is no verb."]),
         "key": ["w.hen"], "examples": ["s.ta-hen-gao"], "entries": ["w.gao"], "structures": ["st.hen-adj"]},
        {"id": "l.shi", "unit": "u.basic", "section": "u.basic.be", "order": 2,
         "title": bi("是 une nombres", "是 links nouns"), "one_line": bi("Entre nombres.", "Between nouns."),
         "body": bi(["是 iguala dos cosas."], ["是 equates two things."]),
         "key": ["w.shi"], "examples": ["s.ta-shi-mao"]},
    ],
    "gaps": [],
}


class LessonsCase(unittest.TestCase):
    def setUp(self):
        self.data = copy.deepcopy(LESSONS)
        patches = [mock.patch.object(anki, "load_lessons", side_effect=lambda: copy.deepcopy(self.data)),
                   mock.patch.object(anki, "load_theory", return_value=[]),
                   mock.patch.object(anki, "hsk_levels", return_value={"他": 1, "很": 1, "高": 1, "是": 1, "猫": 1})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        anki._LESSON_CACHE.clear()
        self.addCleanup(anki._LESSON_CACHE.clear)

    def validate(self):
        return anki.validate_lessons(self.data, ENTRIES, SENTENCES, EXERCISES)


class Validation(LessonsCase):
    def test_clean_data_has_no_errors(self):
        errors, warnings = self.validate()
        self.assertEqual(errors, [])
        # l.shi no tiene tarjeta especial: aviso de `lesson-practice`, no error.
        self.assertTrue(any("l.shi" in w and "lesson-practice" in w for w in warnings))

    def test_unknown_ids_and_repeated_position_are_errors(self):
        self.data["lessons"][1]["examples"] = ["s.no-existe"]
        self.data["lessons"][1]["order"] = 1
        errors, _ = self.validate()
        self.assertTrue(any("s.no-existe" in e for e in errors))
        self.assertTrue(any("posición 1" in e for e in errors))

    def test_missing_english_is_an_error(self):
        self.data["lessons"][0]["body"]["en"] = []
        errors, _ = self.validate()
        self.assertTrue(any("l.adjective-is-verb body" in e and "`en`" in e for e in errors))

    def test_needs_two_examples_or_entries(self):
        self.data["lessons"][1]["examples"] = []
        errors, _ = self.validate()
        self.assertTrue(any("l.shi" in e and "dos ejemplos" in e for e in errors))

    def test_style_rules_are_warnings(self):
        self.data["lessons"][1]["body"]["es"] = ["是 une dos cosas — siempre."]
        self.data["lessons"][1]["one_line"]["es"] = "Me llamo Ana."
        errors, warnings = self.validate()
        self.assertEqual(errors, [])
        self.assertTrue(any("raya" in w for w in warnings))
        self.assertTrue(any("nombre como si fuera" in w for w in warnings))

    def test_balance_lesson_without_section_and_lonely_section(self):
        del self.data["lessons"][1]["section"]
        _, warnings = self.validate()
        self.assertTrue(any("sin apartado" in w for w in warnings))
        self.assertTrue(any("una sola lección" in w for w in warnings))


class Export(LessonsCase):
    def test_level_order_concept_cards_and_index(self):
        block, index = anki.export_lessons(ENTRIES, SENTENCES, EXERCISES)
        self.assertEqual([u["id"] for u in block["units"]], ["u.basic"])
        self.assertEqual(block["units"][0]["sections"][0]["lessons"], ["l.adjective-is-verb", "l.shi"])
        les = {r["id"]: r for r in block["lessons"]}
        first = les["l.adjective-is-verb"]
        self.assertEqual((first["level"], first["order"], first["levelEstimated"]), (1, 1, False))
        self.assertIn("很", first["levelWhy"])
        # Las especiales, en su orden: calco, luego matiz.
        self.assertEqual(first["conceptCards"], ["x.calque.hen-adj", "x.nuance.hen"])
        self.assertEqual(les["l.shi"]["conceptCards"], [])
        self.assertEqual(index["x.calque.hen-adj"], ["l.adjective-is-verb"])
        self.assertEqual(index["s.ta-hen-gao"], ["l.adjective-is-verb"])
        self.assertEqual(index["w.shi"], ["l.shi"])
        self.assertNotIn("x.read.hen", index)          # solo las especiales van al índice como tarjetas

    def test_level_override_and_book_order(self):
        self.data["lessons"][0]["level_override"] = 2
        self.data["lessons"][0]["level_reason"] = "Se entiende mejor tras 是"
        block, _ = anki.export_lessons(ENTRIES, SENTENCES, EXERCISES)
        self.assertEqual([r["id"] for r in block["lessons"]], ["l.shi", "l.adjective-is-verb"])
        self.assertTrue(block["lessons"][1]["levelEstimated"])


def v2(les):
    """La lección `les` reescrita en v2 (2026-12-11): pregunta, modelo, partes y trampa, sin `body`."""
    les = dict(les)
    del les["body"]
    les.update({
        "question": bi("¿Por qué 他很高 no lleva verbo?", "Why does 他很高 have no verb?"),
        "model": bi(["Un adjetivo ya dice «ser así»."], ["An adjective already says \"to be so\"."]),
        "parts": [{"head": bi("很 + adjetivo", "很 + adjective"), "text": bi(["很 apenas pesa."], ["很 barely weighs."]),
                   "show": ["s.ta-hen-gao", "w.hen"]},
                  {"head": bi("El adjetivo solo", "The bare adjective"), "text": bi(["Solo, compara."], ["Alone, it compares."]),
                   "show": ["w.gao"]}],
        "trap": bi(["是 delante del adjetivo sobra."], ["是 before the adjective is one word too many."]),
        "more": bi("Lo mismo pasa con los verbos de estado.", "The same goes for state verbs.")})
    return les


class LessonsV2(LessonsCase):
    def setUp(self):
        super().setUp()
        self.data["lessons"][0] = v2(self.data["lessons"][0])

    def v2_errors(self):
        errors, warnings = self.validate()
        return [e for e in errors if "l.adjective-is-verb" in e], [w for w in warnings if "l.adjective-is-verb" in w]

    def test_clean_v2_lesson_has_no_errors(self):
        errors, warnings = self.v2_errors()
        self.assertEqual(errors, [])
        self.assertFalse(any("trap" in w or "líneas" in w for w in warnings))

    def test_v2_does_not_take_a_body(self):
        self.data["lessons"][0]["body"] = bi(["Prosa."], ["Prose."])
        errors, _ = self.v2_errors()
        self.assertTrue(any("no lleva `body`" in e for e in errors))

    def test_parts_between_two_and_six(self):
        les = self.data["lessons"][0]
        les["parts"] = les["parts"][:1]
        self.assertTrue(any("de 2 a 6 partes" in e for e in self.v2_errors()[0]))
        les["parts"] = [copy.deepcopy(les["parts"][0]) for _ in range(7)]
        self.assertTrue(any("de 2 a 6 partes" in e for e in self.v2_errors()[0]))

    def test_every_text_needs_both_languages(self):
        les = self.data["lessons"][0]
        les["question"]["en"] = ""
        les["model"]["es"] = []
        del les["parts"][1]["head"]["en"]
        les["parts"][0]["text"]["en"] = []
        errors, _ = self.v2_errors()
        for where in ("question", "model", "parts[2] head", "parts[1] text"):
            self.assertTrue(any(f"l.adjective-is-verb {where}" in e and "falta el texto" in e for e in errors), where)

    def test_part_needs_head_text_and_show(self):
        self.data["lessons"][0]["parts"][1]["show"] = []
        self.assertTrue(any("falta `show`" in e for e in self.v2_errors()[0]))

    def test_show_ids_exist_and_are_in_the_lesson(self):
        les = self.data["lessons"][0]
        les["parts"][0]["show"] = ["s.no-existe", "s.ta-shi-mao", "w.no-existe", "w.mao"]
        errors, _ = self.v2_errors()
        self.assertTrue(any("la frase s.no-existe no existe" in e for e in errors))
        self.assertTrue(any("s.ta-shi-mao no está en `examples`" in e for e in errors))
        self.assertTrue(any("la entrada w.no-existe no existe" in e for e in errors))
        self.assertTrue(any("w.mao no está en `key` ni en `entries`" in e for e in errors))

    def test_key_entry_counts_as_in_the_lesson(self):
        self.assertIn("w.hen", self.data["lessons"][0]["key"])
        self.assertNotIn("w.hen", self.data["lessons"][0]["entries"])
        self.assertEqual(self.v2_errors()[0], [])

    def test_missing_trap_is_only_a_warning(self):
        del self.data["lessons"][0]["trap"]
        errors, warnings = self.v2_errors()
        self.assertEqual(errors, [])
        self.assertTrue(any("sin `trap`" in w for w in warnings))

    def test_too_many_lines_and_style_are_warnings(self):
        les = self.data["lessons"][0]
        les["model"] = bi(["a", "b", "c", "d"], ["a", "b", "c", "d"])
        les["trap"]["es"] = ["Va así → siempre."]
        errors, warnings = self.v2_errors()
        self.assertEqual(errors, [])
        self.assertTrue(any("model (es): 4 líneas" in w for w in warnings))
        self.assertTrue(any("flecha" in w for w in warnings))

    def test_export_carries_v2_fields_and_no_body(self):
        block, index = anki.export_lessons(ENTRIES, SENTENCES, EXERCISES)
        les = {r["id"]: r for r in block["lessons"]}
        new, old = les["l.adjective-is-verb"], les["l.shi"]
        self.assertEqual(new["question"]["es"], "¿Por qué 他很高 no lleva verbo?")
        self.assertEqual(new["model"]["en"], ["An adjective already says \"to be so\"."])
        self.assertEqual(new["parts"][0], {"head": bi("很 + adjetivo", "很 + adjective"),
                                           "text": bi(["很 apenas pesa."], ["很 barely weighs."]),
                                           "show": ["s.ta-hen-gao", "w.hen"]})
        self.assertEqual(new["trap"]["es"], ["是 delante del adjetivo sobra."])
        self.assertEqual(new["more"]["en"], "The same goes for state verbs.")
        self.assertEqual(new["body"], {})
        # Lo demás sigue igual: lo calculado, la relación con las tarjetas y el índice.
        self.assertEqual(new["conceptCards"], ["x.calque.hen-adj", "x.nuance.hen"])
        self.assertEqual(index["s.ta-hen-gao"], ["l.adjective-is-verb"])
        # Una lección aún en prosa: su cuerpo, sin campos v2.
        self.assertEqual(old["body"]["es"], ["是 iguala dos cosas."])
        for field in ("question", "model", "parts", "trap", "more"):
            self.assertNotIn(field, old)

    def test_export_without_trap_or_more_gives_null(self):
        del self.data["lessons"][0]["trap"]
        del self.data["lessons"][0]["more"]
        block, _ = anki.export_lessons(ENTRIES, SENTENCES, EXERCISES)
        new = next(r for r in block["lessons"] if r["id"] == "l.adjective-is-verb")
        self.assertIsNone(new["trap"])
        self.assertIsNone(new["more"])

    def test_panel_line_is_the_question(self):
        eby, sby = {e["id"]: e for e in ENTRIES}, {s["id"]: s for s in SENTENCES}
        ex = next(x for x in EXERCISES if x["id"] == "x.read.hen")
        panel = anki.lesson_panel(ex, eby, sby)
        self.assertIn("¿Por qué 他很高 no lleva verbo?", panel)
        self.assertNotIn("Un adjetivo ya dice", panel)
        self.assertIn("Why does 他很高 have no verb?", anki.lesson_panel(ex, eby, sby, "en"))

    def test_panel_line_without_question_is_the_one_line(self):
        self.data["lessons"][0] = copy.deepcopy(LESSONS["lessons"][0])
        eby, sby = {e["id"]: e for e in ENTRIES}, {s["id"]: s for s in SENTENCES}
        ex = next(x for x in EXERCISES if x["id"] == "x.read.hen")
        self.assertIn("Un adjetivo ya dice «ser así».", anki.lesson_panel(ex, eby, sby))


class Provenance(unittest.TestCase):
    def test_comment_without_by_or_aim_is_an_error(self):
        entries = copy.deepcopy(ENTRIES)
        del entries[3]["comments"][0]["by"]
        del entries[4]["comments"][0]["aim"]
        errors, _ = anki.comment_provenance_problems(entries)
        self.assertTrue(any("w.shi" in e and "`by`" in e for e in errors))
        self.assertTrue(any("w.ma.horse" in e and "`aim`" in e for e in errors))


class Panels(LessonsCase):
    """Los paneles de lección y de mnemotecnia. Con `back-by-card-kind` (2026-12-11) la tarjeta de una palabra ya no
    lleva la lección ni las mnemotecnias sueltas (lleva su ficha): estas pruebas miran los paneles con el interruptor
    apagado, salvo `by_kind=True`."""

    def fields(self, xid, by_kind=False):
        eby, sby = {e["id"]: e for e in ENTRIES}, {s["id"]: s for s in SENTENCES}
        ex = next(x for x in EXERCISES if x["id"] == xid)
        with mock.patch.object(anki, "back_by_kind", lambda: by_kind):
            notes = anki.card_fields(ex, eby, sby, {}, set())["notes"]
        return anki.strip_notebook_links(anki.strip_tone_spans(notes))

    def test_by_card_kind_the_lesson_goes_to_lesson_cards_not_word_cards(self):
        self.assertNotIn("pill--lesson", self.fields("x.read.hen", by_kind=True))
        self.assertIn("note--ficha", self.fields("x.read.hen", by_kind=True))
        self.assertIn("leccion=l.adjective-is-verb", self.fields("x.calque.hen-adj", by_kind=True))

    def test_by_card_kind_the_ficha_keeps_the_mnemonic_aim_and_author(self):
        shape, meaning = self.fields("x.read.shi", by_kind=True), self.fields("x.read.ma.horse", by_kind=True)
        self.assertNotIn("note--mnemonic", shape)
        self.assertIn("Para recordar la forma", shape)
        self.assertIn(anki.MUSEUM_URL + "%E6%98%AF", shape)
        self.assertIn("Para recordar el significado", meaning)
        self.assertIn("fc-mnem--mine", meaning)
        self.assertIn('<span class="by by--yago">tuya</span>', meaning)

    def test_card_with_a_lesson_gets_one_panel_with_its_link(self):
        # Con `card-pills` (2026-12-05), la lección es una pastilla que enlaza a la web, con su título en la etiqueta.
        notes = self.fields("x.read.hen")
        self.assertEqual(notes.count("pill--lesson"), 1)
        self.assertIn("El adjetivo hace de verbo", notes)
        self.assertIn(anki.LESSON_URL + "l.adjective-is-verb", notes)

    def test_card_without_a_lesson_has_no_panel(self):
        notes = self.fields("x.read.mao")
        self.assertNotIn("note--lesson", notes)
        self.assertNotIn("pill--lesson", notes)

    def test_structure_beats_key(self):
        # El calco comparte estructura con la primera y nada con la segunda: la primera.
        self.assertIn("leccion=l.adjective-is-verb", self.fields("x.calque.hen-adj"))

    def test_sounds_unit_never_takes_the_panel(self):
        # 2026-12-04: la unidad de los sonidos no sale en el reverso; gana la siguiente lección que case.
        self.data["units"].insert(0, {"id": "u.sounds", "title": bi("Sonidos", "Sounds"), "one_line": bi("Tonos.", "Tones."),
                                      "intro": bi("El oído.", "The ear."),
                                      "sections": [{"id": "u.sounds.syllable", "title": bi("La sílaba", "The syllable"),
                                                    "one_line": bi("Su tono.", "Its tone.")}]})
        self.data["lessons"].append({"id": "l.tone-of-hen", "unit": "u.sounds", "section": "u.sounds.syllable",
                                     "order": 1, "title": bi("El tono de 很", "The tone of 很"),
                                     "one_line": bi("Baja y sube.", "Dips and rises."), "body": bi(["很."], ["很."]),
                                     "key": ["w.hen"], "cards": ["x.read.hen"], "examples": ["s.ta-hen-gao"]})
        self.assertIn("leccion=l.adjective-is-verb", self.fields("x.read.hen"))
        self.assertNotIn("l.tone-of-hen", self.fields("x.read.hen"))

    def test_panel_shows_only_the_lesson_title_and_idea(self):
        # Nada personal: el panel no lleva más que el título, la idea y el enlace (ni ids internos, ni el cuerpo).
        notes = self.fields("x.read.hen")
        panel = notes.split("pill--lesson")[1].split("</a>")[0]
        self.assertNotIn("w.hen", panel)
        self.assertNotIn("En 他很高 no hay verbo", panel)
        self.assertNotIn("<a ", panel)

    def test_mnemonic_links_to_the_museum(self):
        notes = self.fields("x.read.shi")
        self.assertIn('class="note note--mnemonic"', notes)
        self.assertIn(anki.MUSEUM_URL + "%E6%98%AF", notes)     # 是, codificado
        self.assertIn("Ver en el museo", notes)
        self.assertIn("<h4><a ", notes.split("note--mnemonic")[1][:40])

    def test_mnemonic_title_says_its_aim_and_who_wrote_it(self):
        shape, meaning = self.fields("x.read.shi"), self.fields("x.read.ma.horse")
        self.assertIn("Para recordar la forma · 是", shape)
        self.assertNotIn("del agente", shape)                   # lo del agente va sin marca (2026-12-01)
        self.assertNotIn("by--agent", shape)
        self.assertIn("Para recordar el significado · 马", meaning)
        self.assertIn('<span class="by by--yago">tuya</span>', meaning)
        self.assertIn('class="note note--mnemonic note--mine"', meaning)   # la suya, en su panel verde hondo

    def test_no_museum_link_without_mnemonic(self):
        # Desde la revisión general (2026-12-01) todo carácter tiene su imagen: se le quita a 猫 para la prueba.
        chars, parts = anki.load_hanzi_notes()
        bare = dict(chars, 猫={k: v for k, v in chars["猫"].items() if k not in ("memory", "memory_by", "memory_aim")})
        with mock.patch.object(anki, "load_hanzi_notes", return_value=(bare, parts)):
            self.assertNotIn("Ver en el museo", self.fields("x.read.mao"))


if __name__ == "__main__":
    unittest.main()
