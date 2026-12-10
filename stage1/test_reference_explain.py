"""Counterfactual source policies keep cone anchors and referrer dependencies."""

import tempfile
import unittest
from pathlib import Path

from .reference_explain import explain, relaxation, expanded_policy_commands


def edge(producer, consumer, kind="term_or_other"):
    return {
        "producer": producer,
        "consumer": consumer,
        "kind": kind,
        "strippable": False,
    }


class ExplainMechanics(unittest.TestCase):
    def test_zero_constant_policy_referrers_are_included_and_keep_their_callers(self):
        mapping = dict(edits=[], records=[dict(key=['instance'])], commands=[
            dict(id=1, cone_keys=[], records=[], bucket='deletable'),
            dict(id=2, cone_keys=[], records=[], bucket='syntax_attribute_scoped_initialize'),
            dict(id=3, cone_keys=[['proof']], records=[], bucket='deletable'),
            dict(id=4, cone_keys=[], records=[0], bucket='instance', aliases=['M'], start=1, end=9)])
        expanded, eligible = expanded_policy_commands(mapping, {1})
        self.assertEqual(eligible, {2, 4})
        self.assertEqual([e['module'] for e in expanded], ['M'])
        commands = {c['id']: c for c in mapping['commands']}
        classes, added = relaxation('syntax_attribute_scoped_initialize', {1}, eligible,
            commands, [edge(1, 2)], set())
        self.assertEqual(added, {2})
        self.assertEqual(classes, {1: 'A', 2: 'A'})
        classes, _ = relaxation('syntax_attribute_scoped_initialize', {1}, eligible,
            commands, [edge(1, 2), edge(2, 3)], set())
        self.assertEqual(classes, {1: 'C', 2: 'C'})

    def test_relaxed_syntax_referrer_with_a_cone_caller_still_anchors_c(self):
        commands = {
            2: {"bucket": "syntax_attribute_scoped_initialize", "cone_keys": []}
        }
        edges = [edge(1, 2), edge(2, 3)]
        classes, added = relaxation(
            "syntax_attribute_scoped_initialize", {1}, {2}, commands, edges, set()
        )
        self.assertEqual(added, {2})
        self.assertEqual(classes, {1: "C", 2: "C"})

    def test_relaxed_unreferenced_syntax_family_can_unlock_c(self):
        commands = {
            2: {"bucket": "syntax_attribute_scoped_initialize", "cone_keys": []}
        }
        classes, _ = relaxation(
            "syntax_attribute_scoped_initialize",
            {1},
            {2},
            commands,
            [edge(1, 2)],
            set(),
        )
        self.assertEqual(classes, {1: "A", 2: "A"})

    def test_relaxing_one_of_two_independent_policies_does_not_unlock_c(self):
        commands = {
            2: {"bucket": "syntax_attribute_scoped_initialize", "cone_keys": []},
            3: {"bucket": "instance", "cone_keys": []},
        }
        edges = [edge(1, 2), edge(1, 3)]
        for rule in ("syntax_attribute_scoped_initialize", "instance"):
            self.assertEqual(
                relaxation(rule, {1}, {2, 3}, commands, edges, set())[0][1], "C"
            )

    def test_a_cone_owning_referrer_never_becomes_eligible(self):
        commands = {2: {"bucket": "instance", "cone_keys": [["targetHelper"]]}}
        classes, added = relaxation("instance", {1}, {2}, commands, [edge(1, 2)], set())
        self.assertFalse(added)
        self.assertEqual(classes[1], "C")

    def test_unmapped_policy_matches_the_source_mapping_bucket(self):
        commands = {2: {"bucket": "unmapped", "cone_keys": []}}
        classes, added = relaxation(
            "unmapped_command", {1}, {2}, commands, [edge(1, 2)], set()
        )
        self.assertEqual(added, {2})
        self.assertEqual(classes, {1: "A", 2: "A"})

    def test_withdrawn_a_is_held_fixed_when_another_policy_is_relaxed(self):
        commands = {
            2: {"bucket": "deletable", "cone_keys": []},
            3: {"bucket": "instance", "cone_keys": []},
        }
        edges = [edge(1, 2), edge(1, 3)]
        classes, _ = relaxation(
            "instance", {1}, {3}, commands, edges, set(), retained_a={2}
        )
        self.assertEqual(classes[1], "C")
        classes, added = relaxation(
            "withdrawn_class_A", {1}, {3}, commands, edges, set(), retained_a={2}
        )
        self.assertEqual(added, {2})
        self.assertEqual(classes[1], "C")
        classes, _ = relaxation(
            "withdrawn_class_A",
            {1},
            set(),
            commands,
            [edge(1, 2)],
            set(),
            retained_a={2},
        )
        self.assertEqual(classes, {1: "A", 2: "A"})

    def test_successful_hint_relaxation_changes_only_authorized_b_hint_edges(self):
        edges = [
            edge(1, 2),
            {**edge(2, 3), "strippable": True},
            {**edge(4, 5), "strippable": True},
            edge(6, 7),
        ]
        classes, _ = relaxation(
            "proof_hint_retention",
            {1, 2, 4, 6},
            set(),
            {},
            edges,
            set(),
            hint_only={2, 6},
        )
        self.assertEqual(classes, {1: "A", 2: "A", 4: "B", 6: "C"})

    def test_lexical_relaxation_keeps_real_and_generation_dependencies(self):
        edges = [
            edge(1, 2, "unresolved_lexical_reference"),
            edge(1, 3),
            edge(4, None, "other:observed_generated_realization"),
        ]
        classes, _ = relaxation(
            "unresolved_lexical_backstop", {1, 4}, set(), {}, edges, set()
        )
        self.assertEqual(classes, {1: "C", 4: "C"})
        classes, _ = relaxation(
            "unmapped_source_position", {1, 4}, set(), {}, edges, set()
        )
        self.assertEqual(classes[4], "C")
        classes, _ = relaxation(
            "generated_helper_guard", {1, 4}, set(), {}, edges, set()
        )
        self.assertEqual(classes[4], "A")

    def test_existing_evidence_and_input_trees_are_never_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            baseline = root / "baseline"
            baseline.mkdir()
            refs, accepted = root / "refs", root / "accepted"
            with self.assertRaises(ValueError):
                explain("test", baseline, refs, accepted, baseline / "unsafe")
            out = root / "out"
            out.mkdir()
            record = out / "receipt.json"
            record.write_text("keep evidence")
            with self.assertRaisesRegex(ValueError, "existing evidence"):
                explain("test", baseline, refs, accepted, out)
            self.assertEqual(record.read_text(), "keep evidence")


if __name__ == "__main__":
    unittest.main()
