"""Pruebas de las pastillas del reverso (`card-pills`), los huecos de traducir (`translate-slots`) y el orden por
fuentes (`source-order`), 2026-12-05. Ejecutar: .\\.venv\\Scripts\\python -m unittest tests.test_backs_and_order"""
import re
import sys
import unittest
from pathlib import Path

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
               "w.c": {"source": {"origin": "inbox"}}, "w.d": {}}
        rank = lambda t: anki.source_rank({"targets": [t]}, eby, {})
        self.assertLess(rank("w.b"), rank("w.a"))
        self.assertEqual(rank("w.b"), rank("w.c"))
        self.assertEqual(rank("w.d"), rank("w.c"))   # sin origen: con sus notas


if __name__ == "__main__":
    unittest.main()
