"""Pruebas de la red que guarda el progreso en `push`: la foto antes y después, la comparación, la restauración, la
revisión del .apkg antes de importar y la simulación. Todo contra una colección falsa: nunca se habla con Anki."""
import copy
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import anki  # noqa: E402

TODAY = 400
DAY_MS = 86_400_000


def card(cid, ex, type_=0, due=0, ivl=0, factor=0, reps=0, lapses=0, revlog=(), model=None, deck=None):
    return {"cardId": cid, "note": cid, "ord": 0, "type": type_, "queue": type_ if type_ != 3 else 1, "due": due,
            "interval": ivl, "factor": factor, "reps": reps, "lapses": lapses, "left": 0, "mod": 1,
            "deckName": deck or anki.deck_name(1, "saludos"), "modelName": model or anki.MODEL_SELF_NAME,
            "fields": {"ExerciseID": {"value": ex}}, "revlog": list(revlog)}


def answer(day, ivl, ease=3, kind=1):
    return {"id": day * DAY_MS, "ease": ease, "ivl": ivl, "lastIvl": 0, "factor": 2500, "time": 4000, "type": kind}


class FakeCollection:
    """Las llamadas de AnkiConnect que usa la red, sobre un diccionario de tarjetas. `damage` simula lo que la
    importación le hace a la colección. Registra cada acción que escribe."""

    def __init__(self, cards, damage=None):
        self.cards = {c["cardId"]: copy.deepcopy(c) for c in cards}
        self.damage = damage
        self.writes = []
        self.models = {anki.MODEL_TYPED_NAME: (list(anki.FIELDS), ["Tarjeta"]),
                       anki.MODEL_SELF_NAME: (list(anki.FIELDS), ["Tarjeta"])}

    def __call__(self, action, timeout=120, **p):
        if action == "findCards":
            q = p["query"]
            if q.startswith("is:review"):
                d = int(q.rsplit("=", 1)[1])
                return [i for i, c in self.cards.items() if c["type"] == 2 and c["due"] - TODAY == d]
            if q.startswith("(note:"):
                return []
            return sorted(self.cards)
        if action == "cardsInfo":
            return [{k: v for k, v in self.cards[i].items() if k != "revlog"} if i in self.cards else {}
                    for i in p["cards"]]
        if action == "getReviewsOfCards":
            return {str(i): self.cards[i]["revlog"] for i in p["cards"] if i in self.cards}
        if action == "modelNames":
            return list(self.models)
        if action == "modelFieldNames":
            return self.models[p["modelName"]][0]
        if action == "modelTemplates":
            return {t: {} for t in self.models[p["modelName"]][1]}
        self.writes.append((action, p))
        if action == "importPackage" and self.damage:
            self.damage(self.cards)
        elif action == "setDueDate":
            for i in p["cards"]:
                c = self.cards[i]
                c.update(type=2, queue=2, due=TODAY + int(p["days"]), interval=max(1, int(p["days"])))
                c["revlog"].append({"id": 10**13, "ease": 0, "ivl": c["interval"], "type": 4})
        elif action == "setSpecificValueOfCard":
            names = {"ivl": "interval", "factor": "factor", "reps": "reps", "lapses": "lapses"}
            for k, v in zip(p["keys"], p["newValues"]):
                self.cards[p["card"]][names[k]] = v
            return [True]
        elif action == "sync" and self.damage == "fail-sync":
            raise RuntimeError("sin red")
        return None


def snap(fake):
    with mock.patch.object(anki, "anki_request", fake):
        return anki.progress_snapshot()


class Snapshot(unittest.TestCase):
    def test_history_knows_a_logged_forget(self):
        h = anki.history_facts([answer(10, 3), {"id": 11 * DAY_MS, "ease": 0, "ivl": 0, "type": 4}])
        self.assertEqual((h["answers"], h["forgotten"]), (1, True))
        h = anki.history_facts([answer(10, 3)])
        self.assertEqual((h["answers"], h["forgotten"]), (1, False))

    def test_snapshot_reads_today_and_states(self):
        s = snap(FakeCollection([card(1, "x.a", 2, due=TODAY + 5, ivl=12, reps=3, revlog=[answer(390, 12)]),
                                 card(2, "x.b")]))
        self.assertEqual(s["today"], TODAY)
        self.assertEqual(s["cards"]["1"]["interval"], 12)
        self.assertEqual(s["cards"]["1"]["hist"]["answers"], 1)
        self.assertEqual(s["cards"]["2"]["type"], 0)

    def test_unlogged_resets_are_new_cards_with_answers_and_no_forget(self):
        s = snap(FakeCollection([card(1, "x.lost", 0, revlog=[answer(390, -600, kind=0)]),
                                 card(2, "x.forgot", 0, revlog=[answer(390, 3), {"id": 391 * DAY_MS, "ease": 0,
                                                                                  "ivl": 0, "type": 4}]),
                                 card(3, "x.fresh")]))
        self.assertEqual([c["ex"] for c in anki.unlogged_resets(s)], ["x.lost"])


class Compare(unittest.TestCase):
    def setUp(self):
        self.before = snap(FakeCollection([
            card(1, "x.review", 2, due=TODAY + 7, ivl=20, factor=2500, reps=4, revlog=[answer(380, 20)]),
            card(2, "x.learning", 1, due=1_800_000_000, ivl=0, reps=1, revlog=[answer(399, -600, kind=0)]),
            card(3, "x.new"),
            card(4, "x.new-with-history", 0, revlog=[answer(300, -600, kind=0)]),
            card(5, "x.moved", 2, due=TODAY + 2, ivl=6, reps=2)]))

    def after(self, change):
        cards = copy.deepcopy(self.before["cards"])
        change(cards)
        return {"cards": cards}

    def test_nothing_changed_is_no_regression(self):
        self.assertEqual(anki.progress_regressions(self.before, self.after(lambda c: None)), [])

    def test_new_cards_may_move_and_studied_cards_may_change_deck(self):
        def change(c):
            c["3"]["due"] = 999
            c["4"]["due"] = 1234                 # perdió su programación hace tiempo: su historial sigue en el registro
            c["5"]["deck"] = "otro subdeck"
        self.assertEqual(anki.progress_regressions(self.before, self.after(change)), [])

    def test_reset_changed_and_missing_are_caught(self):
        def change(c):
            c["1"].update(type=0, queue=0, due=77, interval=0)
            c["5"]["interval"] = 1
            del c["2"]
        found = {r["ex"]: r["what"] for r in anki.progress_regressions(self.before, self.after(change))}
        self.assertEqual(found, {"x.review": "reset", "x.moved": "changed", "x.learning": "missing"})

    def test_a_real_review_in_between_is_not_a_regression(self):
        def change(c):
            c["1"].update(interval=45, due=TODAY + 45, reps=5)
        self.assertEqual(anki.progress_regressions(self.before, self.after(change)), [])


class Restore(unittest.TestCase):
    def test_review_card_gets_its_date_interval_ease_and_counts(self):
        b = card(1, "x", 2, due=TODAY + 7, ivl=20, factor=2500, reps=4, lapses=1)
        b["interval"] = 20
        actions, why = anki.restore_actions(b, 1, TODAY)
        self.assertIsNone(why)
        self.assertEqual(actions[0], {"action": "setDueDate", "params": {"cards": [1], "days": "7"}})
        self.assertEqual(actions[1]["params"]["keys"], ["ivl", "reps", "lapses", "factor"])
        self.assertEqual(actions[1]["params"]["newValues"], [20, 4, 1, 2500])
        self.assertTrue(actions[1]["params"]["warning_check"])

    def test_overdue_comes_back_today_and_fsrs_ease_is_left_alone(self):
        b = card(1, "x", 2, due=TODAY - 3, ivl=8, factor=0, reps=2)
        actions, _ = anki.restore_actions(b, 1, TODAY)
        self.assertEqual(actions[0]["params"]["days"], "0")
        self.assertNotIn("factor", actions[1]["params"]["keys"])

    def test_learning_steps_and_unknown_day_cannot_be_restored(self):
        self.assertIsNone(anki.restore_actions(card(1, "x", 1, reps=1), 1, TODAY)[0])
        self.assertIsNone(anki.restore_actions(card(1, "x", 2, due=TODAY, ivl=3), 1, None)[0])

    def test_restore_puts_the_card_back(self):
        fake = FakeCollection([card(1, "x.review", 2, due=TODAY + 7, ivl=20, factor=2500, reps=4,
                                    revlog=[answer(380, 20)])])
        before = snap(fake)
        fake.cards[1].update(type=0, queue=0, due=5, interval=0, reps=0)
        after = snap(fake)
        regs = anki.progress_regressions(before, after)
        with mock.patch.object(anki, "anki_request", fake):
            done, impossible = anki.restore_progress(regs, before["today"])
        self.assertEqual((len(done), impossible), (1, []))
        self.assertEqual(anki.progress_regressions(before, snap(fake)), [])


class Preflight(unittest.TestCase):
    def build(self, ids, guid_of=None, fields=None, typed=()):
        import genanki
        fields = fields or anki.FIELDS
        models = {k: genanki.Model(mid, name, fields=[{"name": f} for f in fields],
                                   templates=[{"name": "Tarjeta", "qfmt": "{{Front}}", "afmt": "{{Back}}"}])
                  for k, mid, name in (("typed", anki.MODEL_TYPED_ID, anki.MODEL_TYPED_NAME),
                                       ("self", anki.MODEL_SELF_ID, anki.MODEL_SELF_NAME))}
        deck = genanki.Deck(1, "d")
        for ex in ids:
            guid = (guid_of or (lambda e: genanki.guid_for(anki.GUID_NAMESPACE, e)))(ex)
            deck.add_note(genanki.Note(model=models["typed" if ex in typed else "self"],
                                       fields=[ex] + ["x"] * (len(fields) - 1), guid=guid))
        tmp = tempfile.mkdtemp()
        path = Path(tmp) / "t.apkg"
        genanki.Package(deck).write_to_file(path)
        return anki.apkg_contents(path)

    def existing(self):
        return {n: {"fields": list(anki.FIELDS), "templates": ["Tarjeta"]}
                for n in (anki.MODEL_TYPED_NAME, anki.MODEL_SELF_NAME)}

    def test_stable_guids_and_same_note_types_pass(self):
        models, notes = self.build(["x.a", "x.b"])
        self.assertEqual(notes["x.a"]["model"], anki.MODEL_SELF_NAME)
        before = snap(FakeCollection([card(1, "x.a", 2, due=TODAY, ivl=3, reps=1)]))
        self.assertEqual(anki.import_preflight(models, notes, self.existing(), before), ([], []))

    def test_a_guid_not_derived_from_the_id_stops(self):
        models, notes = self.build(["x.a"], guid_of=lambda e: "otro" + e)
        stops, _ = anki.import_preflight(models, notes, self.existing(), {"cards": {}})
        self.assertTrue(stops and "GUID" in stops[0])

    def test_a_changed_note_type_stops(self):
        models, notes = self.build(["x.a"], fields=anki.FIELDS + ["Nuevo"])
        stops, _ = anki.import_preflight(models, notes, self.existing(), {"cards": {}})
        self.assertTrue(any("esquema" in s for s in stops))

    def test_model_switch_and_studied_orphans_warn(self):
        models, notes = self.build(["x.a"], typed={"x.a"})
        before = snap(FakeCollection([card(1, "x.a", 2, due=TODAY, ivl=3, reps=1),
                                      card(2, "x.renamed", 2, due=TODAY, ivl=5, reps=2)]))
        stops, warns = anki.import_preflight(models, notes, self.existing(), before)
        self.assertEqual(stops, [])
        self.assertTrue(any("cambian de tipo" in w for w in warns))
        self.assertTrue(any("x.renamed" in w for w in warns))


class PushGuard(unittest.TestCase):
    """`push` entero contra la colección falsa, sin compilar ni escribir copias."""

    def run_push(self, fake, extra=(), **kw):
        patches = [mock.patch.object(anki, "anki_request", fake), mock.patch.object(anki, "cmd_build", lambda *a: 0),
                   mock.patch.object(anki, "anki_ready", lambda: True),
                   mock.patch.object(anki, "anki_running", lambda: True),
                   mock.patch.object(anki, "apkg_contents", lambda p: ({}, {})),
                   mock.patch.object(anki, "backup_collection", lambda *a: Path("copia")),
                   mock.patch.object(anki, "latest_anki_backup", lambda: None),
                   mock.patch.object(anki, "save_snapshot", lambda *a: Path("foto.json")),
                   mock.patch.object(anki, "load", lambda: ([], [], [])),
                   mock.patch.object(anki, "sync_templates", lambda: None),
                   mock.patch.object(anki, "reorder_new", lambda f: 0),
                   mock.patch.object(anki, "orphans", lambda *a: None),
                   mock.patch.object(anki, "place_by_theme", lambda e: (0, [])),
                   mock.patch.object(anki, "ensure_limits", lambda: "ok"),
                   mock.patch.object(anki, "send_study_log", lambda: None)] + list(extra)
        for p in patches:
            p.start()
        try:
            with redirect_stdout(io.StringIO()) as out:
                rc = anki.cmd_push(False, True, phone_synced=True, **kw)
        finally:
            for p in patches:
                p.stop()
        return rc, out.getvalue()

    def studied(self):
        return [card(1, "x.review", 2, due=TODAY + 7, ivl=20, factor=2500, reps=4, revlog=[answer(380, 20)]),
                card(2, "x.new")]

    def test_new_cards_are_ordered_with_what_studied_cards_showed(self):
        # `met-first-order`: push saca lo ya visto de su propia foto (x.review está estudiada y enseña w.seen en su
        # contexto), y con --reset nada está estudiado.
        data = ([{"id": "w.a", "kind": "word", "hanzi": "甲甲", "level": 1, "use": "say"},
                 {"id": "w.seen", "kind": "word", "hanzi": "乙乙", "level": 2, "use": "say"}], [],
                [{"id": "x.review", "type": "read", "targets": ["w.a"], "context": ["w.seen"]},
                 {"id": "x.new", "type": "read", "targets": ["w.seen"]}])
        for reset, want in ((False, {"w.seen"}), (True, set())):
            got = []
            extra = [mock.patch.object(anki, "load", lambda: data),
                     mock.patch.object(anki, "reset_progress", lambda: 0),
                     mock.patch.object(anki, "reorder_new", lambda f: len(f({"x.new"}))),
                     mock.patch.object(anki, "new_card_order", lambda *a, met=None: got.append(met) or {"x.new": 0})]
            rc, out = self.run_push(FakeCollection(self.studied()), extra, reset=reset, force=True)
            self.assertEqual(got, [want], out)
            self.assertIn("Orden de nuevas: 1 tarjeta(s) recolocada(s)", out)

    def test_clean_import_syncs(self):
        fake = FakeCollection(self.studied())
        rc, out = self.run_push(fake)
        self.assertEqual(rc, 0, out)
        self.assertIn("Progreso conservado", out)
        self.assertEqual([a for a, _ in fake.writes], ["sync", "importPackage", "guiDeckBrowser", "sync"])

    def test_a_reset_review_card_is_restored_before_syncing(self):
        def damage(cards):
            cards[1].update(type=0, queue=0, due=3, interval=0, reps=0, lapses=0)
        fake = FakeCollection(self.studied(), damage)
        rc, out = self.run_push(fake)
        self.assertEqual(rc, 0, out)
        self.assertIn("Restauradas", out)
        c = fake.cards[1]
        self.assertEqual((c["type"], c["due"], c["interval"], c["reps"], c["factor"]), (2, TODAY + 7, 20, 4, 2500))
        actions = [a for a, _ in fake.writes]
        self.assertLess(actions.index("setDueDate"), len(actions) - 1 - actions[::-1].index("sync"))

    def test_an_unrestorable_loss_stops_without_syncing(self):
        cards = self.studied() + [card(3, "x.learning", 1, due=1_800_000_000, reps=1,
                                       revlog=[answer(399, -600, kind=0)])]
        def damage(c):
            c[3].update(type=0, queue=0, due=4, reps=0)
        fake = FakeCollection(cards, damage)
        rc, out = self.run_push(fake)
        self.assertEqual(rc, 1)
        self.assertIn("NO se sincroniza", out)
        actions = [a for a, _ in fake.writes]
        self.assertEqual(actions.count("sync"), 1)           # solo la de antes de importar
        self.assertNotIn("guiDeckBrowser", actions)

    def test_preflight_stop_imports_nothing(self):
        fake = FakeCollection(self.studied())
        with mock.patch.object(anki, "import_preflight", lambda *a: (["un paro"], [])):
            rc, out = self.run_push(fake)
        self.assertEqual(rc, 1)
        self.assertNotIn("importPackage", [a for a, _ in fake.writes])

    def test_dry_run_writes_nothing_and_needs_no_phone_confirmation(self):
        fake = FakeCollection(self.studied())
        with mock.patch.object(anki, "anki_request", fake), mock.patch.object(anki, "cmd_build", lambda *a: 0), \
                mock.patch.object(anki, "anki_ready", lambda: True), \
                mock.patch.object(anki, "apkg_contents", lambda p: ({}, {"x.review": {"guid": "g", "model": None}})), \
                mock.patch.object(anki, "import_preflight", lambda *a: ([], [])), \
                mock.patch.object(anki, "save_snapshot", lambda *a: Path("foto.json")), \
                redirect_stdout(io.StringIO()) as out:
            rc = anki.cmd_push(False, True, dry_run=True)
        self.assertEqual(rc, 0, out.getvalue())
        self.assertEqual(fake.writes, [])
        self.assertIn("Simulación", out.getvalue())


if __name__ == "__main__":
    unittest.main()
