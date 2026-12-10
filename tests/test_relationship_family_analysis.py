import unittest

from bottom_up.relationship_family_analysis import (
    build_report,
    group_candidates,
)


def candidate(phrase, frequency, pairs, examples=()):
    return {
        "phrase": phrase,
        "frequency": frequency,
        "distinct_pairs": len(pairs),
        "pairs": pairs,
        "examples": list(examples),
    }


class RelationshipFamilyAnalysisTests(unittest.TestCase):
    def test_grouping_deduplicates_pairs_and_keeps_phrase_observations(self):
        candidates = [
            candidate("lives in", 2, [("Nerevarine", "Balmora")]),
            candidate(
                "who lives in",
                1,
                [("nerevarine", "balmora"), ("Abelle", "Propylon Chamber")],
            ),
            candidate("leads to", 3, [("Door C", "Fort Ash")]),
            candidate("unreviewed phrase", 8, [("A", "B")]),
        ]

        families = group_candidates(candidates)
        location = next(
            family for family in families
            if family["name"] == "Residence and physical location"
        )
        navigation = next(
            family for family in families
            if family["name"] == "Navigation and destination"
        )

        self.assertEqual(location["occurrences"], 3)
        self.assertEqual(location["distinct_pairs"], 2)
        self.assertEqual(len(location["phrases"]), 2)
        self.assertEqual(navigation["occurrences"], 3)
        self.assertEqual(navigation["distinct_pairs"], 1)
        self.assertEqual(
            sum(family["occurrences"] for family in families),
            6,
        )

    def test_build_report_explains_unassigned_observations_and_ranking(self):
        families = group_candidates([
            candidate("lives in", 2, [("Nerevarine", "Balmora")]),
            candidate("unreviewed phrase", 5, [("A", "B")]),
        ])
        result = {
            "metadata": {
                "filename": "uespwiki-2026-11-29-current.xml.bz2",
                "snapshot_date": "2026-11-29",
                "path": "/tmp/uespwiki-2026-11-29-current.xml.bz2",
            },
            "pages_read": 10,
            "content_pages_scanned": 5,
            "max_pages_read": 50,
            "candidate_occurrences": 7,
            "unique_candidate_phrases": 2,
        }

        report = build_report(result, families, elapsed_seconds=1.25)

        self.assertIn("Family definitions were chosen after reviewing", report)
        self.assertIn("2 observations across 1 phrase variants", report)
        self.assertIn("remaining 5 observations across 1 phrases", report)
        self.assertIn("frequency does not measure relationship correctness", report)


if __name__ == "__main__":
    unittest.main()
