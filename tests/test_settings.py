"""Pruebas de settings/pipeline.json: el archivo del repositorio está bien formado y coincide con docs/norms.md, y
`validate_settings` caza lo que lo rompería."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import anki  # noqa: E402


class Settings(unittest.TestCase):
    def setUp(self):
        self.data = anki.load_settings()

    def test_repository_file_is_clean_and_mirrors_norms(self):
        self.assertTrue(self.data["settings"])
        self.assertEqual(anki.validate_settings(), ([], []))

    def test_every_setting_has_a_sentence_for_each_value(self):
        for s in self.data["settings"]:
            keys = ({"true", "false"} if s["type"] == "toggle" else
                    {o["value"] for o in s["options"]} if s["type"] == "choice" else {"*"})
            self.assertTrue(keys <= set(s["promptFragment"]), s["id"])

    def test_groups_follow_the_flow(self):
        order = {g["id"]: g["order"] for g in self.data["groups"]}
        seen = [order[s["group"]] for s in self.data["settings"]]
        self.assertEqual(seen, sorted(seen))

    def test_bad_value_and_missing_sentence_are_errors(self):
        data = copy.deepcopy(self.data)
        choice = next(s for s in data["settings"] if s["type"] == "choice")
        choice["value"] = "no-such-option"
        toggle = next(s for s in data["settings"] if s["type"] == "toggle")
        del toggle["promptFragment"]["false"]
        errors, _ = anki.validate_settings(data, norms_text="")
        self.assertTrue(any(choice["id"] in e and "opciones" in e for e in errors))
        self.assertTrue(any(toggle["id"] in e and "promptFragment" in e for e in errors))

    def test_norms_mismatch_is_a_warning(self):
        _, warnings = anki.validate_settings(self.data, norms_text="| `not-a-setting` | x |\n")
        self.assertTrue(any("not-a-setting" in w for w in warnings))
        self.assertTrue(any("no tiene su fila" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
