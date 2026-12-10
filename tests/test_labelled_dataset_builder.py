import unittest

from bottom_up.labelled_dataset_builder import (
    _entity_issue,
    _label_for_phrase,
    _province_candidate,
    select_and_split,
)


def example(example_id, sentence, subject, phrase, obj, label="lives_in"):
    return {
        "example_id": example_id,
        "sentence": sentence,
        "subject": subject,
        "relationship_phrase": phrase,
        "object": obj,
        "label": label,
    }


class LabelledDatasetBuilderTests(unittest.TestCase):
    def test_exact_phrases_map_to_one_label_and_unknowns_are_ignored(self):
        self.assertEqual(_label_for_phrase("also known as"), "naming")
        self.assertEqual(_label_for_phrase("can be found in"), "located_in")
        self.assertIsNone(_label_for_phrase("see leads to"))
        self.assertEqual(_label_for_phrase("opened remotely at"), None)

    def test_uncertain_entity_spans_are_flagged(self):
        issue = _entity_issue(
            "naming",
            "My",
            "name is",
            "Master Combova",
            '"My name is Master Combova," said the fellow.',
            "Lore:Story",
        )

        self.assertIn("pronoun", issue)

    def test_incomplete_entity_spans_are_flagged_for_review(self):
        subject_issue = _entity_issue(
            "other",
            "Nine",
            "had become",
            "Empire's",
            "The Knights of the Nine had become the Empire's most knightly order.",
            "Lore:Knights",
        )
        object_issue = _entity_issue(
            "naming",
            "Akatosh Chantry",
            "also called",
            "Council",
            "Akatosh Chantry (also called the Council of Elders).",
            "Lore:Akatosh Chantry",
        )

        self.assertIn("subject span may", subject_issue)
        self.assertIn("incomplete", object_issue)

    def test_descriptor_and_numbered_table_candidates_need_review(self):
        descriptor_issue = _entity_issue(
            "located_in",
            "Nord",
            "located in",
            "Telvanni Canton",
            "Ennbjof, a Nord located in the Telvanni Canton in Vivec.",
            "Morrowind:Tukushapal",
        )
        table_issue = _entity_issue(
            "containment",
            "Chest",
            "contains",
            "Fort Redman Key",
            "1 Chest (contains Fort Redman Key) at k",
            "Oblivion:Fort Redman",
        )
        door_issue = _entity_issue(
            "navigation",
            "1 door (at D)",
            "leads to the zone",
            "Miscarcand",
            "1 door (at D) leads to the zone Miscarcand",
            "Oblivion:Miscarcand (place)",
        )
        missing_date_issue = _entity_issue(
            "naming",
            "Telvanni Arch-Mage",
            "named",
            "Frathen Drothan",
            "In , a rogue Telvanni Arch-Mage named Frathen Drothan assembled an army.",
            "Lore:People M",
        )
        map_coordinate_issue = _entity_issue(
            "containment",
            "Barrel",
            "containing",
            "Poisoned Apples",
            "At E: 1 Barrel containing 10 Poisoned Apples",
            "Oblivion:Fort Farragut",
        )

        self.assertIn("descriptor", descriptor_issue)
        self.assertIn("numbered", table_issue)
        self.assertIn("numbered", door_issue)
        self.assertIn("missing date", missing_date_issue)
        self.assertIn("map-table coordinate", map_coordinate_issue)

    def test_province_pattern_extracts_real_subject_phrase_and_object(self):
        sentence = (
            "Cyrodiil is a province in south-central Tamriel that is home "
            "to many people."
        )

        self.assertEqual(
            _province_candidate(sentence),
            ("Cyrodiil", "is a province in", "Tamriel"),
        )

    def test_split_is_reproducible_and_keeps_linked_examples_together(self):
        candidates = [
            example(
                "one",
                "Nerevarine lives in Balmora.",
                "Nerevarine",
                "lives in",
                "Balmora",
            ),
            example(
                "two",
                "The Nerevarine lives in the city of Balmora.",
                "Nerevarine",
                "lives in",
                "Balmora",
            ),
            example(
                "three",
                "Count lives in County Hall.",
                "Count",
                "lives in",
                "County Hall",
            ),
            example(
                "four",
                "Wolves live in the Jerall Mountains.",
                "Wolves",
                "live in",
                "Jerall Mountains",
            ),
        ]

        first = select_and_split(candidates, seed=7, max_per_class=10)
        second = select_and_split(candidates, seed=7, max_per_class=10)
        self.assertEqual(first, second)

        split_for_group = {}
        for split_name, records in first.items():
            for record in records:
                previous_split = split_for_group.setdefault(
                    record["split_group_id"], split_name
                )
                self.assertEqual(previous_split, split_name)

        linked_records = [
            item
            for records in first.values()
            for item in records
            if item["example_id"] in {"one", "two"}
        ]
        self.assertEqual(len(linked_records), 1)


if __name__ == "__main__":
    unittest.main()
