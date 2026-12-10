"""Mine candidate relationship phrases from a bounded UESP dump sample."""

import argparse
import bz2
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET

import mwparserfromhell

from src.ingestion.xml_reader import NAMESPACE, inter_page_data


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DUMP_DATE = "2026-11-29"
DUMP_FILENAME = f"uespwiki-{DUMP_DATE}-current.xml.bz2"
DEFAULT_DUMP_PATH = PROJECT_ROOT / "data" / "raw" / DUMP_FILENAME
DEFAULT_REPORT_PATH = (
    PROJECT_ROOT
    / "docs"
    / "reports"
    / "uesp-relationship-phrases-2026-11-29.md"
)

ENTITY_WORD = r"[A-Z][A-Za-z0-9'’\-]*"
ENTITY_SPAN_RE = re.compile(rf"\b{ENTITY_WORD}(?:\s+{ENTITY_WORD}){{0,2}}\b")
WORD_RE = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
ARTICLE_WORDS = {"a", "an", "the"}
COMMON_WORDS = {
    "a", "about", "after", "all", "an", "and", "are", "as", "at", "be",
    "been", "before", "being", "but", "by", "during", "each", "for", "from",
    "had", "has", "have", "here", "if", "in", "is", "it", "more", "most",
    "of", "on", "or", "only", "over", "some", "than", "that", "the", "then",
    "there", "these", "this", "those", "to", "under", "up", "was", "we",
    "were", "when", "where", "which", "while", "with", "you",
}
NOISE_STARTS = (
    "see also",
    "references",
    "external links",
    "contents",
    "navigation",
    "category:",
)
KNOWN_RELATIONSHIPS = {
    "province": re.compile(r"\bprovinces?\b", re.IGNORECASE),
    "lives in": re.compile(r"\blives?\s+in\b", re.IGNORECASE),
    "located in": re.compile(r"\blocated\s+in\b", re.IGNORECASE),
}
MAX_RELATION_WORDS = 6
MAX_EXAMPLES_PER_PHRASE = 2
MAX_EXAMPLE_CHARACTERS = 160
MAX_REPORTED_CANDIDATES = 20
DEFAULT_MAX_PAGES_READ = 50000
NON_CONTENT_NAMESPACE_NAMES = {
    "gadget", "gadget definition", "module", "timedtext",
}
NON_ENTITY_WORDS = {
    "and", "but", "each", "he", "here", "i", "if", "it", "one", "or",
    "she", "that", "the", "these", "they", "this", "those", "two", "we",
    "what", "when", "where", "which", "who", "you", "there", "first",
    "second", "several", "following",
}
RELATION_VERBS = {
    "am", "are", "became", "become", "been", "being", "belong", "belongs",
    "born", "built", "called", "came", "created", "contains", "contain",
    "containing", "does", "founded", "found", "had", "has", "have",
    "included", "including", "include",
    "includes", "is", "led", "leads", "left", "live", "lives", "located",
    "made", "named", "occur", "occurred", "appears", "appeared", "ruled",
    "served", "was", "were", "known",
}
NON_RELATION_VERBS = {"asked", "said", "told"}


def _is_content_namespace(namespace_id, namespace_name=""):
    """Keep the main and custom article namespaces, excluding system pages."""
    if namespace_id == 0:
        return True
    return (
        namespace_id >= 100
        and namespace_id % 2 == 0
        and namespace_name.casefold() not in NON_CONTENT_NAMESPACE_NAMES
    )


def _read_dump_metadata(dump_path):
    dump_path = Path(dump_path)
    if dump_path.name != DUMP_FILENAME:
        raise ValueError(
            f"Expected the 29 November dump {DUMP_FILENAME}, got {dump_path.name}."
        )
    if not dump_path.is_file():
        raise FileNotFoundError(f"UESP dump not found: {dump_path}")

    stat = dump_path.stat()
    other_dump_files = sorted(
        path.name
        for path in dump_path.parent.glob("*.xml.bz2")
        if path.name != dump_path.name
    )
    xml_metadata = {}
    with bz2.open(dump_path, "rb") as dump_file:
        for event, element in ET.iterparse(dump_file, events=("start", "end")):
            if event == "start" and element.tag == f"{NAMESPACE}mediawiki":
                xml_metadata["export_version"] = element.get("version", "unknown")
            elif event == "end" and element.tag == f"{NAMESPACE}siteinfo":
                xml_metadata["site_name"] = element.findtext(f"{NAMESPACE}sitename")
                xml_metadata["generator"] = element.findtext(f"{NAMESPACE}generator")
                namespaces = element.find(f"{NAMESPACE}namespaces")
                xml_metadata["content_namespaces"] = []
                if namespaces is not None:
                    for namespace in namespaces.findall(f"{NAMESPACE}namespace"):
                        namespace_id = int(namespace.get("key", "-1"))
                        namespace_name = namespace.text or "Main"
                        if _is_content_namespace(namespace_id, namespace_name):
                            xml_metadata["content_namespaces"].append({
                                "id": namespace_id,
                                "name": namespace_name,
                            })
                break

    if "site_name" not in xml_metadata:
        raise ValueError(f"Could not read MediaWiki site metadata from {dump_path}.")

    return {
        "filename": dump_path.name,
        "path": str(dump_path.resolve()),
        "snapshot_date": DUMP_DATE,
        "compressed_size_bytes": stat.st_size,
        "modified_utc": datetime.fromtimestamp(
            stat.st_mtime, timezone.utc
        ).isoformat(),
        "other_dump_files": other_dump_files,
        "older_11_october_dump_found": any(
            "2026-10-11" in name for name in other_dump_files
        ),
        **xml_metadata,
    }


def _plain_sentences(wikitext):
    table_depth = 0
    prose_lines = []
    for line in wikitext.splitlines():
        table_depth += line.count("{|")
        if table_depth == 0:
            prose_lines.append(line)
        table_depth = max(0, table_depth - line.count("|}"))

    wikicode = mwparserfromhell.parse("\n".join(prose_lines))
    for tag in wikicode.filter_tags():
        if str(tag.tag).strip().casefold() in {
            "ref", "references", "gallery", "nowiki", "script", "style",
        }:
            wikicode.remove(tag)

    plain_text = wikicode.strip_code(normalize=True, collapse=True)
    for sentence in SENTENCE_SPLIT_RE.split(plain_text):
        sentence = re.sub(r"\s+", " ", sentence).strip(" \t\r\n-")
        lower_sentence = sentence.casefold()
        if not 20 <= len(sentence) <= 350:
            continue
        if lower_sentence.startswith(NOISE_STARTS):
            continue
        if any(marker in sentence for marker in ("{{", "}}", "{|", "|}", "|")):
            continue
        if re.search(r"\b\d+\s*px\b", sentence, re.IGNORECASE):
            continue
        yield sentence


def _entity_name(value):
    words = value.split()
    while words and words[0].casefold() in ARTICLE_WORDS:
        words.pop(0)
    return " ".join(words)


def _candidate_pairs(sentence):
    entity_spans = list(ENTITY_SPAN_RE.finditer(sentence))
    for first, second in zip(entity_spans, entity_spans[1:]):
        subject = _entity_name(first.group())
        obj = _entity_name(second.group())
        if (
            not subject
            or not obj
            or subject.casefold() == obj.casefold()
            or subject.casefold() in NON_ENTITY_WORDS
            or obj.casefold() in NON_ENTITY_WORDS
        ):
            continue

        relation_words = WORD_RE.findall(sentence[first.end() : second.start()])
        while relation_words and relation_words[0].casefold() in ARTICLE_WORDS:
            relation_words.pop(0)
        while relation_words and relation_words[-1].casefold() in ARTICLE_WORDS:
            relation_words.pop()
        if not relation_words or len(relation_words) > MAX_RELATION_WORDS:
            continue
        if not any(word.casefold() not in COMMON_WORDS for word in relation_words):
            continue
        has_listed_verb = any(
            word.casefold() in RELATION_VERBS
            and word.casefold() not in NON_RELATION_VERBS
            for word in relation_words
        )
        has_verb_suffix = len(relation_words) > 1 and any(
            word.casefold() not in NON_RELATION_VERBS
            and word.casefold().endswith(("ed", "ing"))
            for word in relation_words
        )
        if not (
            has_listed_verb
            or has_verb_suffix
        ):
            continue

        phrase = " ".join(word.casefold() for word in relation_words)
        yield phrase, subject, obj


def analyse_pages(
    pages,
    sample_size=5000,
    max_pages_read=DEFAULT_MAX_PAGES_READ,
    content_namespace_ids=None,
):
    """Analyze a bounded sample of content pages from the XML stream."""
    if not isinstance(sample_size, int) or sample_size < 1:
        raise ValueError("sample_size must be a positive integer.")
    if not isinstance(max_pages_read, int) or max_pages_read < 1:
        raise ValueError("max_pages_read must be a positive integer.")

    candidates = defaultdict(
        lambda: {"frequency": 0, "pairs": set(), "examples": []}
    )
    pages_read = 0
    content_pages_scanned = 0
    sentences_scanned = 0
    namespace_counts = Counter()

    for page in islice(pages, max_pages_read):
        pages_read += 1
        try:
            namespace_id = int(page.get("namespace", "-1"))
        except (TypeError, ValueError):
            continue
        is_content_page = (
            namespace_id in content_namespace_ids
            if content_namespace_ids is not None
            else _is_content_namespace(namespace_id)
        )
        if not is_content_page:
            continue

        content_pages_scanned += 1
        namespace_counts[namespace_id] += 1
        wikitext = page.get("text") or ""
        if not wikitext.lstrip().casefold().startswith("#redirect"):
            for sentence in _plain_sentences(wikitext):
                sentences_scanned += 1
                for phrase, subject, obj in _candidate_pairs(sentence):
                    candidate = candidates[phrase]
                    candidate["frequency"] += 1
                    candidate["pairs"].add((subject, obj))
                    example = {
                        "sentence": sentence,
                        "page": page.get("title", ""),
                        "subject": subject,
                        "object": obj,
                    }
                    if (
                        len(candidate["examples"]) < MAX_EXAMPLES_PER_PHRASE
                        and example not in candidate["examples"]
                    ):
                        candidate["examples"].append(example)
        if content_pages_scanned >= sample_size:
            break

    ranked_candidates = sorted(
        (
            {
                "phrase": phrase,
                "frequency": details["frequency"],
                "distinct_pairs": len(details["pairs"]),
                "pairs": sorted(details["pairs"]),
                "examples": details["examples"],
                "known_relationships": [
                    label for label, pattern in KNOWN_RELATIONSHIPS.items()
                    if pattern.search(phrase)
                ],
            }
            for phrase, details in candidates.items()
        ),
        key=lambda item: (-item["frequency"], item["phrase"]),
    )

    return {
        "sample_size_requested": sample_size,
        "max_pages_read": max_pages_read,
        "pages_read": pages_read,
        "content_pages_scanned": content_pages_scanned,
        "namespace_counts": dict(namespace_counts),
        "sample_target_reached": content_pages_scanned >= sample_size,
        "sentences_scanned": sentences_scanned,
        "candidate_occurrences": sum(
            candidate["frequency"] for candidate in ranked_candidates
        ),
        "unique_candidate_phrases": len(ranked_candidates),
        "candidates": ranked_candidates,
    }


def analyse_dump(
    dump_path=DEFAULT_DUMP_PATH,
    sample_size=5000,
    max_pages_read=DEFAULT_MAX_PAGES_READ,
):
    metadata = _read_dump_metadata(dump_path)
    content_namespace_ids = {
        namespace["id"] for namespace in metadata["content_namespaces"]
    }
    result = analyse_pages(
        inter_page_data(dump_path),
        sample_size,
        max_pages_read=max_pages_read,
        content_namespace_ids=content_namespace_ids,
    )
    return {"metadata": metadata, **result}


def _format_candidate_examples(candidate):
    descriptions = []
    for example in candidate["examples"]:
        sentence = example["sentence"].replace("|", r"\|")
        if len(sentence) > MAX_EXAMPLE_CHARACTERS:
            sentence = sentence[: MAX_EXAMPLE_CHARACTERS - 3].rstrip() + "..."
        pair = f"{example['subject']} → {example['object']}"
        descriptions.append(
            f"“{sentence}” (page: {example['page']}; possible pair: {pair})"
        )
    return "<br>".join(descriptions) if descriptions else "None retained"


def build_report(result, elapsed_seconds):
    metadata = result["metadata"]
    size_mib = metadata["compressed_size_bytes"] / (1024 * 1024)
    content_namespaces = ", ".join(
        f"{namespace['id']} ({namespace['name']})"
        for namespace in metadata["content_namespaces"]
    )
    namespace_names = {
        namespace["id"]: namespace["name"]
        for namespace in metadata["content_namespaces"]
    }
    sample_namespaces = ", ".join(
        f"{namespace_id} ({namespace_names[namespace_id]}): {count:,}"
        for namespace_id, count in sorted(
            result["namespace_counts"].items()
        )
    ) or "None"
    sample_status = (
        "target reached"
        if result["sample_target_reached"]
        else "target not reached before the page-read cap or end of file"
    )
    lines = [
        "# Candidate Relationship Phrase Discovery",
        "",
        "## Dump and sample metadata",
        "",
        f"- **Snapshot date:** {metadata['snapshot_date']} "
        "(identified by the dated filename)",
        f"- **Filename:** `{metadata['filename']}`",
        f"- **Path:** `{metadata['path']}`",
        f"- **Compressed size:** {metadata['compressed_size_bytes']:,} bytes "
        f"({size_mib:.2f} MiB)",
        f"- **Filesystem modified time (UTC):** `{metadata['modified_utc']}`",
        f"- **Other XML dumps in `data/raw`:** "
        f"{', '.join(metadata['other_dump_files']) or 'none found'}",
        f"- **11 October dump in `data/raw`:** "
        f"{'found (not selected)' if metadata['older_11_october_dump_found'] else 'not found'}",
        f"- **XML export:** MediaWiki {metadata['export_version']}; "
        f"{metadata['site_name']}; {metadata['generator']}",
        f"- **Sample target:** {result['sample_size_requested']:,} content pages; "
        f"{sample_status}",
        f"- **Bound:** at most {result['max_pages_read']:,} XML page records; "
        f"read {result['pages_read']:,}; analyzed "
        f"{result['content_pages_scanned']:,} content pages",
        f"- **Content namespaces:** {content_namespaces}",
        f"- **Sample namespace distribution:** {sample_namespaces}",
        f"- **Runtime:** {elapsed_seconds:.2f} seconds",
        "",
        "The analyzer pins this exact 29 November dump. It does not use the "
        "general local dump selector, and it stops after the requested sample.",
        "The XML and existing database/knowledge files are read-only inputs.",
        "",
        "## Method and ranking",
        "",
        "Content pages are namespace 0 plus custom even-numbered namespaces "
        "starting at 100, excluding known system namespaces. Their paired "
        "odd-numbered talk namespaces and standard infrastructure namespaces "
        "are excluded. Wiki markup is "
        "stripped; reference/navigation tags, short sentences, and wiki "
        "tables are filtered. A candidate is up to six non-trivial words "
        "between adjacent capitalized entity-like spans and must contain a "
        "listed or suffix-matched verb-like cue. Subject and object are "
        "possible entities inferred from capitalization, not verified "
        "entities. These simple filters can still admit noise or miss valid "
        "phrasing.",
        "",
        f"Scanned {result['sentences_scanned']:,} retained sentences and found "
        f"{result['candidate_occurrences']:,} subject-phrase-object observations "
        f"across {result['unique_candidate_phrases']:,} distinct phrases.",
        "Rank is ordinal by observed frequency (ties are alphabetical). "
        "Frequency and distinct subject/object pairs are descriptive counts, "
        "not confidence scores and not proof that a phrase expresses a valid "
        "relationship. Only the top "
        f"{min(MAX_REPORTED_CANDIDATES, len(result['candidates']))} candidates "
        "are listed below.",
        "",
        "## Candidate phrases",
        "",
        "| Rank | Candidate phrase | Frequency | Distinct pairs | Existing relationship overlap | Examples and possible pairs |",
        "| ---: | --- | ---: | ---: | --- | --- |",
    ]

    for rank, candidate in enumerate(
        result["candidates"][:MAX_REPORTED_CANDIDATES], start=1
    ):
        overlap = ", ".join(candidate["known_relationships"]) or "None detected"
        examples = _format_candidate_examples(candidate)
        lines.append(
            f"| {rank} | `{candidate['phrase']}` | {candidate['frequency']} "
            f"| {candidate['distinct_pairs']} | {overlap} | {examples} |"
        )

    lines.extend([
        "",
        "## Existing relationship candidates for comparison",
        "",
        "These entries matched the current classifier's phrase cues in the "
        "candidate phrase. They are comparisons only, not validated facts.",
        "",
        "| Existing label | Candidate phrase | Frequency | Example |",
        "| --- | --- | ---: | --- |",
    ])
    overlap_totals = []
    for label in KNOWN_RELATIONSHIPS:
        matches = [
            item for item in result["candidates"]
            if label in item["known_relationships"]
        ]
        total = sum(item["frequency"] for item in matches)
        for candidate in matches[:3]:
            example_text = _format_candidate_examples(candidate)
            lines.append(
                f"| {label} | `{candidate['phrase']}` | "
                f"{candidate['frequency']} | {example_text} |"
            )
        overlap_totals.append(
            f"- **{label}:** {total:,} phrase observations across "
            f"{len(matches):,} candidate phrases."
        )

    lines.extend(["", *overlap_totals])

    lines.extend([
        "",
        "## Limitations",
        "",
        "This is a heuristic phrase-discovery report, not a relationship "
        "extractor. Capitalization can mistake sentence-initial words for "
        "entities, and the sample is the first requested content pages in "
        "dump order, bounded by the maximum XML records read. Frequent text "
        "may still be boilerplate or prose rather than a relationship. "
        "Examples require human review before use as training data or "
        "classifier features. The full-dump extractor, GA classifier, "
        "database, and knowledge base were not changed.",
        "",
        "Source: UESPWiki XML export. See the repository's `ATTRIBUTION.md` "
        "and `NOTICE` for source attribution and usage notes.",
        "",
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Discover candidate relationship phrases in a bounded UESP sample."
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=5000,
        help="number of content pages to analyze (default: 5000)",
    )
    parser.add_argument(
        "--max-pages-read",
        type=int,
        default=DEFAULT_MAX_PAGES_READ,
        help=(
            "hard cap on XML page records read (default: "
            f"{DEFAULT_MAX_PAGES_READ})"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Markdown report path",
    )
    args = parser.parse_args(argv)
    if args.sample_size < 1:
        parser.error("--sample-size must be at least 1.")
    if args.max_pages_read < 1:
        parser.error("--max-pages-read must be at least 1.")

    started = time.perf_counter()
    try:
        result = analyse_dump(
            DEFAULT_DUMP_PATH,
            args.sample_size,
            max_pages_read=args.max_pages_read,
        )
        report = build_report(result, time.perf_counter() - started)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError, ET.ParseError) as error:
        parser.error(str(error))

    print(f"Dump: {result['metadata']['path']}")
    print(
        f"XML pages read: {result['pages_read']:,}; "
        f"content pages analyzed: "
        f"{result['content_pages_scanned']:,}; "
        f"candidate observations: {result['candidate_occurrences']:,}; "
        f"unique phrases: {result['unique_candidate_phrases']:,}"
    )
    print(f"Runtime: {time.perf_counter() - started:.2f} seconds")
    print(f"Report: {args.output.resolve()}")
    for rank, candidate in enumerate(
        result["candidates"][:10], start=1
    ):
        print(
            f"{rank:>2}. {candidate['phrase']} "
            f"({candidate['frequency']} occurrences; "
            f"{candidate['distinct_pairs']} distinct pairs)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
