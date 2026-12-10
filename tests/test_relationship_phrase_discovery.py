import bz2
from pathlib import Path
import tempfile
import unittest

from bottom_up.relationship_phrase_discovery import (
    DUMP_FILENAME,
    analyse_dump,
    analyse_pages,
    build_report,
    _candidate_pairs,
    _plain_sentences,
)


class RelationshipPhraseDiscoveryTests(unittest.TestCase):
    def test_counts_phrase_examples_pairs_and_existing_overlap(self):
        pages = [
            {
                "namespace": "0",
                "title": "Skyrim",
                "text": "'''Skyrim''' is a province of the [[Empire]].",
            },
            {
                "namespace": "0",
                "title": "Morrowind",
                "text": "'''Morrowind''' is a province of [[Tamriel]].",
            },
            {
                "namespace": "0",
                "title": "Dragons",
                "text": "Dragons live in [[Skyrim]].",
            },
            {
                "namespace": "0",
                "title": "College",
                "text": "The College is located in [[Winterhold]].",
            },
        ]

        result = analyse_pages(pages, sample_size=4)
        by_phrase = {item["phrase"]: item for item in result["candidates"]}

        province = by_phrase["is a province of"]
        self.assertEqual(province["frequency"], 2)
        self.assertEqual(province["distinct_pairs"], 2)
        self.assertEqual(province["known_relationships"], ["province"])
        self.assertEqual(len(province["examples"]), 2)
        self.assertEqual(by_phrase["live in"]["known_relationships"], ["lives in"])
        self.assertEqual(by_phrase["is located in"]["known_relationships"], ["located in"])

    def test_sample_selects_content_namespaces_within_the_xml_page_cap(self):
        pages = [
            {
                "namespace": "1",
                "title": "Talk:Skyrim",
                "text": "Talk namespace is excluded.",
            },
            {
                "namespace": "110",
                "title": "Morrowind:Skyrim",
                "text": "Skyrim is a province of the Empire.",
            },
            {
                "namespace": "0",
                "title": "Skyrim",
                "text": "Morrowind is a province of Tamriel.",
            },
        ]

        result = analyse_pages(pages, sample_size=1, max_pages_read=2)

        self.assertEqual(result["pages_read"], 2)
        self.assertEqual(result["content_pages_scanned"], 1)
        self.assertEqual(result["candidate_occurrences"], 1)
        self.assertTrue(result["sample_target_reached"])
        self.assertEqual(result["namespace_counts"], {110: 1})

    def test_sample_does_not_consume_xml_pages_after_hard_cap(self):
        def page_stream():
            yield {"namespace": "1", "title": "Talk:One", "text": ""}
            yield {"namespace": "2", "title": "User:One", "text": ""}
            raise AssertionError("analysis read beyond the configured page cap")

        result = analyse_pages(page_stream(), sample_size=2, max_pages_read=2)

        self.assertEqual(result["pages_read"], 2)
        self.assertEqual(result["content_pages_scanned"], 0)
        self.assertFalse(result["sample_target_reached"])

    def test_sample_stops_reading_when_content_target_is_reached(self):
        def page_stream():
            yield {"namespace": "0", "title": "One", "text": ""}
            raise AssertionError("analysis read past the content sample target")

        result = analyse_pages(page_stream(), sample_size=1, max_pages_read=10)

        self.assertEqual(result["pages_read"], 1)
        self.assertTrue(result["sample_target_reached"])

    def test_invalid_sample_size_is_rejected(self):
        with self.assertRaises(ValueError):
            analyse_pages([], sample_size=0)

    def test_candidate_filter_drops_non_relation_phrases_but_keeps_new_verbs(self):
        list_mention = (
            "The following plants can be found near the entrance: "
            "16 Clouded Funnel Cap plants, 48 Fly Amanita plants."
        )

        self.assertNotIn(
            "plants",
            {phrase for phrase, _, _ in _candidate_pairs(list_mention)},
        )
        self.assertIn(
            ("was born in", "Tiber Septim", "Atmora"),
            list(_candidate_pairs("Tiber Septim was born in Atmora.")),
        )
        self.assertEqual(
            list(_candidate_pairs("EDID EditorID zstring Record Editor ID.")),
            [],
        )

    def test_wiki_table_markup_is_removed_before_sentence_mining(self):
        sentences = list(_plain_sentences(
            "The ruins are located in Skyrim.\n"
            "{| class=\"wikitable\"\n"
            "| C SubRecord Name Type/Size Info + EDID EditorID zstring\n"
            "|}\n"
        ))

        self.assertEqual(sentences, ["The ruins are located in Skyrim."])

    def test_dump_analysis_records_exact_dump_metadata_and_reads_a_sample(self):
        namespace = "http://www.mediawiki.org/xml/export-0.10/"
        xml = f"""<?xml version="1.0"?>
<mediawiki xmlns="{namespace}" version="0.10">
  <siteinfo><sitename>UESPWiki</sitename><generator>MediaWiki 1.31.16</generator>
    <namespaces>
      <namespace key="0" />
      <namespace key="100">Tamold</namespace>
      <namespace key="101">Tamold talk</namespace>
      <namespace key="102">Arena</namespace>
      <namespace key="103">Arena talk</namespace>
    </namespaces>
  </siteinfo>
  <page><title>Skyrim</title><ns>0</ns><id>1</id>
    <revision><id>1</id><text>Skyrim is a province of the Empire.</text></revision>
  </page>
  <page><title>Talk:Skyrim</title><ns>1</ns><id>2</id>
    <revision><id>2</id><text>Talk page text.</text></revision>
  </page>
</mediawiki>
"""
        with tempfile.TemporaryDirectory() as temporary_directory:
            dump_path = Path(temporary_directory) / DUMP_FILENAME
            with bz2.open(dump_path, "wb") as dump_file:
                dump_file.write(xml.encode("utf-8"))
            older_dump = dump_path.parent / "uespwiki-2026-10-11-current.xml.bz2"
            older_dump.write_bytes(b"older dump is not read")
            original_bytes = dump_path.read_bytes()

            result = analyse_dump(dump_path, sample_size=1)

            self.assertEqual(result["metadata"]["filename"], DUMP_FILENAME)
            self.assertEqual(result["metadata"]["snapshot_date"], "2026-11-29")
            self.assertEqual(result["metadata"]["site_name"], "UESPWiki")
            self.assertEqual(result["metadata"]["export_version"], "0.10")
            self.assertEqual(
                result["metadata"]["other_dump_files"],
                [older_dump.name],
            )
            self.assertTrue(result["metadata"]["older_11_october_dump_found"])
            self.assertEqual(result["pages_read"], 1)
            self.assertEqual(result["content_pages_scanned"], 1)
            self.assertEqual(
                result["metadata"]["content_namespaces"],
                [
                    {"id": 0, "name": "Main"},
                    {"id": 100, "name": "Tamold"},
                    {"id": 102, "name": "Arena"},
                ],
            )
            self.assertEqual(dump_path.read_bytes(), original_bytes)
            report = build_report(result, elapsed_seconds=0.25)
            self.assertIn(DUMP_FILENAME, report)
            self.assertIn(
                "**11 October dump in `data/raw`:** found (not selected)",
                report,
            )
            self.assertIn("Existing relationship candidates for comparison", report)
            self.assertIn(
                "- **province:** 1 phrase observations across 1 candidate phrases.",
                report,
            )

    def test_analysis_rejects_non_november_dump_filename(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            older_dump = Path(temporary_directory) / "uespwiki-2026-10-11-current.xml.bz2"
            older_dump.write_bytes(b"not used")

            with self.assertRaisesRegex(ValueError, "Expected the 29 November dump"):
                analyse_dump(older_dump, sample_size=1)


if __name__ == "__main__":
    unittest.main()
