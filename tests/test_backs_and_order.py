"""Pruebas de las pastillas del reverso (`card-pills`), los huecos de traducir (`translate-slots`) y el orden por
fuentes (`source-order`), 2026-12-05; del orden por puntuación (`everyday-first`) y del reverso según la clase de
tarjeta (`back-by-card-kind`), 2026-12-11. Ejecutar: .\\.venv\\Scripts\\python -m unittest tests.test_backs_and_order"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import anki  # noqa: E402

HELP = anki.HELP_RANK


class Pills(unittest.TestCase):
    def notes(self):
        return [
            (1, 0, "<h4>Ejemplo</h4>你好。", "example"),
            (HELP, 1, "<h4>Uso real</h4>Se dice a quien ves por primera vez.", None),
            (HELP, 2, "<h4>Para entender</h4>好 es «bien».", None),
            (HELP, 3, "<h4>Para recordar</h4>Una mujer con su niño.", "mnemonic"),
            (HELP, 4, "<h4>Para decirlo</h4>你好！", None),
        ]

    def test_answer_real_use_and_say_stay_open(self):
        html = anki.notes_html(self.notes(), {"id": "x.read.nihao"})
        shown = html.split('<span class="pill-slot"')[0]
        for title in ("Ejemplo", "Uso real", "Para decirlo"):
            self.assertIn(f"<h4>{title}</h4>", shown)
        for title in ("Para entender", "Para recordar"):
            self.assertNotIn(f"<h4>{title}</h4>", shown)

    def test_help_goes_into_pills_that_open_in_place(self):
        html = anki.pill_row_in(anki.notes_html(self.notes(), {"id": "x.read.nihao"}))
        self.assertIn('data-pill="understand"', html)
        self.assertIn('data-pill="remember"', html)
        self.assertIn("pill-panel", html)
        self.assertNotIn("<script", html)
        # cada casilla con su etiqueta: el id y el for casan
        ids = set(re.findall(r'<input[^>]+id="(pill-[^"]+)"', html))
        fors = set(re.findall(r'<label[^>]+for="(pill-[^"]+)"', html))
        self.assertTrue(ids)
        self.assertEqual(ids, fors)

    def test_without_a_card_everything_stays_open(self):
        html = anki.notes_html(self.notes())
        self.assertNotIn("pill", html)
        self.assertIn("<h4>Para entender</h4>", html)


class TranslateSlots(unittest.TestCase):
    sent = {"segments": [{"text": "都", "pinyin": "dōu"}, {"text": "对", "pinyin": "duì"},
                         {"text": "了", "pinyin": "le"}, {"text": "！"}]}

    def test_one_slot_per_word_and_punctuation_fixed(self):
        html = anki.slots_html(self.sent, "x.produce.dou-dui-le")
        self.assertEqual(html.count('class="slot-box"'), 3)
        self.assertIn('<span class="slot-punct">！</span>', html)
        self.assertIn("dōu", html)
        self.assertNotIn("<script", html)

    def test_slot_ids_are_unique_per_card(self):
        a = set(re.findall(r'id="(slot-[^"]+)"', anki.slots_html(self.sent, "x.produce.a")))
        b = set(re.findall(r'id="(slot-[^"]+)"', anki.slots_html(self.sent, "x.produce.b")))
        self.assertEqual(len(a), 3)
        self.assertFalse(a & b)


class GlossAndTiles(unittest.TestCase):
    def test_quotes_become_sunken_boxes_and_colon_turns_into_brackets(self):
        out = anki.gloss_marks("Vale: «de acuerdo». 我还好 «voy tirando».")
        self.assertEqual(out, 'Vale (<span class="gloss">de acuerdo</span>). 我还好 <span class="gloss">voy tirando</span>.')

    def test_hanzi_runs_tile_only_in_explaining_panels(self):
        a = '<a class="nb" href="u1">我</a><a class="nb" href="u2">很好</a>'
        tip = f'<section class="note note--tip"><h4>Para entender {a}</h4><div class="note-body">Dice {a}。</div></section>'
        ex = f'<section class="note note--example"><h4>Ejemplo</h4><div class="note-body">{a}</div></section>'
        out = anki.hz_runs(tip + ex)
        self.assertEqual(out.count('class="hz-run"'), 1)              # uno solo: el tramo entero, en el cuerpo
        self.assertIn("<h4>Para entender " + a + "</h4>", out)        # el título, sin ficha
        self.assertTrue(out.endswith(ex))                             # el ejemplo, intacto


class SourceOrder(unittest.TestCase):
    def test_own_notes_before_what_the_agent_added(self):
        eby = {"w.a": {"source": {"origin": "gaps"}}, "w.b": {"source": {"origin": "review"}},
               "w.c": {"source": {"origin": "inbox"}}, "w.d": {}, "w.e": {"source": {"origin": "class"}},
               "w.f": {"source": {"origin": "inbox", "with_class": "2026-12-01"}}}
        kind = lambda t: anki.source_kind(eby[t])
        self.assertEqual([kind(t) for t in ("w.a", "w.b", "w.c", "w.d", "w.e", "w.f")],
                         ["agent", "own-notes", "own-notes", "own-notes", "class", "class"])
        src = lambda t: anki.item_source(t, eby, {})
        self.assertGreater(src("w.e"), src("w.b"))
        self.assertGreater(src("w.b"), src("w.a"))
        self.assertEqual(src("w.d"), src("w.c"))      # sin origen: con sus notas

    def test_old_class_weighs_a_little_less(self):
        eby = {"w.new": {"source": {"origin": "class", "date": "2026-12-10"}},
               "w.old": {"source": {"origin": "class", "date": "2026-09-01"}}}
        new, old = (anki.item_source(t, eby, {}, "2026-12-10") for t in ("w.new", "w.old"))
        self.assertGreater(new, old)
        self.assertGreater(old, anki.item_source("w.x", {"w.x": {"source": {"origin": "inbox"}}}, {}))


def word(wid, hz, py, theme, origin, date="2026-12-01", use=("say",)):
    return {"id": wid, "kind": "word", "hanzi": hz, "pinyin": py, "theme": theme, "use": list(use),
            "meaning": {"es": wid}, "source": {"origin": origin, "date": date}}


def read(wid):
    return {"id": f"x.read.{wid}", "type": "read", "targets": [wid]}


class EverydayFirst(unittest.TestCase):
    """«Lo cotidiano primero» (`everyday-first`): con los pesos de settings/pipeline.json y la frecuencia congelada de
    sources/wordfreq/. 堂姐 (prima por parte de padre, HSK 3, de clase) es rara; 早饭 y 睡觉 (HSK 1), de cada día."""

    def setUp(self):
        self.entries = [word("w.tangjie", "堂姐", "tángjiě", "familia", "class"),
                        word("w.zaofan", "早饭", "zǎofàn", "comida", "gaps"),
                        word("w.shuijiao", "睡觉", "shuìjiào", "verbos", "inbox"),
                        word("w.jintian", "今天", "jīntiān", "tiempo", "class"),
                        word("w.shui", "水", "shuǐ", "comida", "class"),
                        # La misma palabra rara, sin ser de clase: «igual de rara».
                        word("w.tangjie-agent", "堂姐", "tángjiě", "familia", "gaps"),
                        # Y lo demás corriente que no es de clase, que en el mazo es mucho más que lo de clase.
                        word("w.chi", "吃", "chī", "comida", "inbox"), word("w.he", "喝", "hē", "comida", "inbox"),
                        word("w.mai", "买", "mǎi", "compras", "inbox"), word("w.kan", "看", "kàn", "verbos", "inbox")]
        self.exercises = [read(e["id"]) for e in self.entries]

    def scores(self):
        out = anki.order_scores(self.entries, [], self.exercises)
        return {x[len("x.read."):]: v for x, v in out.items()}

    def test_rare_class_word_after_the_everyday_basics(self):
        sc = self.scores()
        self.assertLess(sc["w.tangjie"], sc["w.zaofan"])
        self.assertLess(sc["w.tangjie"], sc["w.shuijiao"])
        order = anki.new_card_order(self.entries, [], self.exercises)
        self.assertGreater(order["x.read.w.tangjie"], order["x.read.w.zaofan"])
        self.assertGreater(order["x.read.w.tangjie"], order["x.read.w.shuijiao"])

    def test_odd_class_word_after_common_class_but_before_equally_odd_outside(self):
        sc = self.scores()
        self.assertLess(sc["w.tangjie"], sc["w.jintian"])
        self.assertLess(sc["w.tangjie"], sc["w.shui"])
        self.assertGreater(sc["w.tangjie"], sc["w.tangjie-agent"])
        order = anki.new_card_order(self.entries, [], self.exercises)
        self.assertLess(order["x.read.w.tangjie"], order["x.read.w.tangjie-agent"])

    def test_common_class_before_equally_common_outside(self):
        entries = [word("w.a", "今天", "jīntiān", "tiempo", "class"), word("w.b", "今天", "jīntiān", "tiempo", "gaps")]
        order = anki.new_card_order(entries, [], [read("w.a"), read("w.b")])
        self.assertLess(order["x.read.w.a"], order["x.read.w.b"])

    def test_class_still_generally_first_in_the_deck(self):
        entries, sentences, exercises = anki.load()
        eby, sby = {e["id"]: e for e in entries}, {s["id"]: s for s in sentences}
        order = anki.new_card_order(entries, sentences, exercises)
        xby = {x["id"]: x for x in exercises}

        def is_class(x):
            t = (xby[x].get("targets") or [None])[0]
            return anki.source_kind(eby.get(t) or sby.get(t) or {}) == "class"

        ranked = sorted(order, key=order.get)
        head = sum(map(is_class, ranked[:300])) / 300
        overall = sum(map(is_class, ranked)) / len(ranked)
        self.assertAlmostEqual(head, anki.class_share(), delta=0.12)   # casi la mitad (`order-class-share`)
        self.assertGreater(head, overall)

    def test_weights_come_from_the_settings_file(self):
        self.assertEqual(anki.order_weights()["source"], anki.setting("order-weight-source"))
        with mock.patch.dict(anki._ORDER_DATA, {"settings": {"order-weight-source": 9.0}}):
            self.assertEqual(anki.order_weights()["source"], 9.0)
            sc = self.scores()
        self.assertGreater(sc["w.tangjie"], sc["w.zaofan"])       # con todo el peso en la fuente, clase delante

    def test_switch_off_goes_back_to_source_and_level(self):
        off = dict(anki.order_weights(), on=False)
        with mock.patch.object(anki, "order_weights", lambda: off):
            sc = self.scores()
        self.assertGreater(sc["w.tangjie"], sc["w.zaofan"])

    def test_everyday_basics_and_functions_come_first_outside_class(self):
        # Lo básico de cada día (`basics`, `core_words` en settings/everyday.json) delante de lo demás que no es de
        # clase, aunque wordfreq o la lista del HSK lo pongan bajo.
        entries = [word("w.zaofan", "早饭", "zǎofàn", "comida", "gaps"),
                   word("w.jingli", "经理", "jīnglǐ", "trabajo", "inbox"),
                   word("w.touteng", "头疼", "tóuténg", "estados", "inbox")]
        entries[2]["source"]["batch"] = "023-2026-12-11-lo-basico-de-cada-dia"
        sc = anki.order_scores(entries, [], [read(e["id"]) for e in entries])
        self.assertGreater(sc["x.read.w.zaofan"], sc["x.read.w.jingli"])
        self.assertGreater(sc["x.read.w.touteng"], sc["x.read.w.jingli"])

    def test_check_warns_of_a_rare_word_before_lower_level_basics(self):
        order = {"x.read.w.tangjie": 0, "x.read.w.zaofan": 1, "x.read.w.shuijiao": 2}
        warnings = anki.everyday_order_warnings(self.entries, [], self.exercises, order)
        self.assertEqual(len(warnings), 1)
        self.assertIn("堂姐", warnings[0])
        self.assertIn("早饭", warnings[0])
        fine = {"x.read.w.zaofan": 0, "x.read.w.shuijiao": 1, "x.read.w.tangjie": 2}
        self.assertEqual(anki.everyday_order_warnings(self.entries, [], self.exercises, fine), [])


class BackByCardKind(unittest.TestCase):
    """El reverso según la clase de tarjeta (`back-by-card-kind`), con los datos del repositorio."""

    @classmethod
    def setUpClass(cls):
        cls.entries, cls.sentences, exercises = anki.load()
        cls.eby = {e["id"]: e for e in cls.entries}
        cls.sby = {s["id"]: s for s in cls.sentences}
        cls.xby = {x["id"]: x for x in exercises}

    def notes(self, xid):
        return anki.card_fields(self.xby[xid], self.eby, self.sby, {}, set())["notes"]

    def kind(self, xid):
        return anki.back_kind(self.xby[xid], self.eby, self.sby)

    def test_three_kinds(self):
        self.assertEqual(self.kind("x.calque.hen-adj"), "lesson")
        self.assertEqual(self.kind("x.produce.wo-hen-hao-ni-ne"), "sentence")
        self.assertEqual(self.kind("x.cloze.bu.habit"), "sentence")
        self.assertEqual(self.kind("x.read.shili"), "word")
        self.assertEqual(self.kind("x.contrast.dui"), "word")

    def test_lesson_card_only_links_its_lesson(self):
        notes = self.notes("x.calque.hen-adj")
        self.assertIn("pill--lesson", notes)
        self.assertNotIn('data-pill="', notes)
        for panel in ("note--mnemonic", "note--chars", "note--ficha"):
            self.assertNotIn(panel, notes)

    def test_sentence_card_has_no_word_mnemonics(self):
        for xid in ("x.produce.wo-hen-hao-ni-ne", "x.cloze.bu.habit"):
            notes = self.notes(xid)
            for panel in ("note--mnemonic", "note--chars", "note--ficha", "Para recordar"):
                self.assertNotIn(panel, notes, xid)

    def test_word_card_has_its_ficha(self):
        notes = self.notes("x.read.shili")
        self.assertIn("note--ficha", notes)
        ficha = re.search(r'<section class="note note--ficha">.*?</section>', notes, re.S).group(0)
        text = re.sub(r"<[^>]+>", " ", anki.strip_notebook_links(anki.strip_tone_spans(ficha)))
        self.assertIn("vista", text)                                       # qué significa
        self.assertIn("mirar", text)                                       # 视
        self.assertIn("fuerza", text)                                      # 力
        self.assertIn("Para recordar", text)                               # su mnemotecnia
        partner = re.search(r"También\s+(\S+)", text).group(1)
        self.assertTrue(set(partner) & set("视力") and partner != "视力", partner)
        self.assertIn("Ver la ficha", text)
        for panel in ("pill--lesson", "note--chars", "Conexión"):
            self.assertNotIn(panel, notes)

    def test_word_partner_never_above_the_card_level(self):
        e = self.eby[self.xby["x.read.shili"]["targets"][0]]
        levels = anki.hsk_levels()
        other = anki.ficha_partner(e, self.eby, self.sby, 1)
        if other:
            self.assertLessEqual(anki.level_of(other["id"], self.eby, self.sby, levels) or 99, 1)

    def test_switch_off_keeps_the_old_back(self):
        with mock.patch.object(anki, "back_by_kind", lambda: False):
            notes = self.notes("x.read.shili")
        self.assertNotIn("note--ficha", notes)


if __name__ == "__main__":
    unittest.main()
