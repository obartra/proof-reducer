import unittest

from stage1.profiles import result_warning


class ResultWarningTest(unittest.TestCase):
    def test_excludes_helpers_even_when_callers_are_removed(self):
        mapping = {"commands": [
            dict(id=1, kind="theorem", anchors=["Answer"]),
            dict(id=2, kind="lemma", anchors=["Helper"]),
            dict(id=3, kind="def", anchors=["Data"]),
            dict(id=4, kind="theorem", anchors=["Kept"]),
            dict(id=5, kind="lemma", anchors=["Other", "Other"])]}
        edges = [dict(producer=2, consumer=1), dict(producer=1, consumer=1)]
        info = result_warning(mapping, {1, 2, 3, 5}, edges, "extract")
        self.assertEqual(info["unused_theorem_count"], 2)
        self.assertEqual(info["unused_theorems"], ["Answer", "Other"])
        self.assertEqual(info["result_warning"], "Extract would remove 2 theorems with no recorded callers. "
                         "These may be results in their own right. Add them as targets if you want to keep them.")
        self.assertFalse(result_warning(mapping, {2, 3}, edges, "extract"))
        self.assertFalse(result_warning(mapping, {1}, edges, "cleanup"))
        self.assertFalse(result_warning(mapping, {1}, [dict(producer=1, consumer=None)], "extract"))
