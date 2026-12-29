import unittest
import anki


class RegisterOrder(unittest.TestCase):
    def test_pacing_and_coverage(self):
        keys = list(range(100))
        cards = [{"id": i, "targets": [i]} for i in keys]
        entries = {i: {"hanzi": "公司" if i >= 85 else "天"} for i in keys}
        order = anki.register_order(keys, cards, entries, {}, .15)
        self.assertEqual(sorted(order), keys)
        self.assertEqual(sum(i >= 85 for i in order[:40]), 6)
        self.assertEqual(anki.register_order(keys, cards, entries, {}, 0), keys)

    def test_repeated_target_and_sentence(self):
        keys = list(range(60))
        cards = [{"id": i, "targets": [0 if i == 1 else i]} for i in keys]
        order = anki.register_order(keys, cards, {0: {"hanzi": "联系"}},
                                    {50: {"segments": [{"ref": 0}]}}, .15)
        self.assertGreaterEqual(order.index(1) - order.index(0), anki.STAGE_GAP)
        self.assertLess(order.index(50), 20)
        self.assertEqual(sorted(order), keys)
