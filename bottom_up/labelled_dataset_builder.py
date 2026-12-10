"""Build a small, provenance-rich GA dataset from the pinned UESP sample."""

import argparse
import hashlib
import json
import random
import re
import time
from collections import Counter, defaultdict
from itertools import islice
from pathlib import Path
from urllib.parse import quote

from bottom_up.relationship_phrase_discovery import (
    DEFAULT_MAX_PAGES_READ,
    DEFAULT_DUMP_PATH,
    DUMP_DATE,
    _candidate_pairs,
    _is_content_namespace,
    _plain_sentences,
    _read_dump_metadata,
)
from src.ingestion.xml_reader import inter_page_data


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "samples"
DEFAULT_REPORT_PATH = (
    PROJECT_ROOT
    / "docs"
    / "reports"
    / f"uesp-ga-labelled-dataset-{DUMP_DATE}.md"
)

MAX_EXAMPLES_PER_LABEL = 16
MIN_INDEPENDENT_GROUPS_PER_LABEL = 2
MAX_REVIEW_EXAMPLES_PER_LABEL = 10
LICENSE_ATTRIBUTION = (
    "Content derived from the Unofficial Elder Scrolls Pages (UESP), "
    "https://en.uesp.net/wiki/, sourced from its XML dump. UESP wiki text is "
    "identified as CC BY-SA 2.5, subject to UESP notices and policies. "
    "This project is not affiliated with or endorsed by UESP."
)
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/2.5/"

LABEL_PHRASES = {
    "naming": {
        "named",
        "known as",
        "also known as",
        "called",
        "also called",
        "is called",
        "woman named",
        "is known as",
        "are known as",
        "sometimes called",
    },
    "navigation": {
        "leads to the zone",
        "leads to",
        "leads out of dungeon to",
        "leads outside to",
        "leads to the third zone",
        "leading back to",
    },
    "appearance": {
        "also appears in",
        "appears in",
        "also appeared in",
        "appears in this location in",
        "appeared in",
    },
    "lives_in": {
        "lives in",
        "live in",
        "who lives in",
        "commoner who lives in",
    },
    "located_in": {
        "can be found in",
        "located in",
        "is located in",
        "is found in",
    },
    "leadership_rule": {
        "led by",
        "was ruled by",
        "ruled by",
        "was led by",
        "who were led by",
        "and is ruled by",
        "army led by",
    },
    "membership": {"including"},
    "containment": {"contains", "containing"},
    "province": {"is a province of", "is a province in"},
    "other": {
        "are native to",
        "was born in",
        "born in",
        "became",
        "to become",
        "had become",
        "and become",
        "who became",
        "and became",
        "became known as",
        "become",
        "you have become",
        "became the new",
        "is the capital of",
        "was founded in",
        "made of",
    },
}

LABEL_DESCRIPTIONS = {
    "naming": "An entity is named, called, or known by another name.",
    "navigation": "A door, route, or other entity leads to a destination.",
    "appearance": "An entity appears in a game or setting.",
    "lives_in": "A character or group lives in a place.",
    "located_in": "An entity is located, found, or can be found in a place.",
    "leadership_rule": "A group or territory is led or ruled by another entity.",
    "membership": "A collection or group includes a member or item.",
    "containment": "A container or structure contains another entity.",
    "province": "A place is explicitly described as a province of or in a region.",
    "other": "A real relationship sentence outside the selected target labels.",
}

ENTITY_STOP_WORDS = {
    "a", "after", "all", "an", "and", "any", "as", "at", "before", "by",
    "each", "from", "he", "here", "her", "him", "his", "i", "if", "in",
    "it", "me", "my", "no", "one", "once", "our", "she", "some", "taking",
    "that", "the", "their", "them", "there", "these", "they", "this",
    "those", "to", "we", "when", "where", "which", "who", "you",
}
ENTITY_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'’\-]*")
PROVINCE_SENTENCE_RE = re.compile(
    r"\b(?P<verb>is\s+a\s+province\s+(?:of|in))\b", re.IGNORECASE
)
PROPER_SPAN_RE = re.compile(r"[A-Z][A-Za-z0-9'’\-]*(?:\s+[A-Z][A-Za-z0-9'’\-]*){0,3}")
GAME_TITLE_RE = re.compile(
    r"\b(?:ESO|Online|Battlespire|Arena|Daggerfall|Morrowind|Oblivion|"
    r"Skyrim|Redguard|Shadowkey|Stormhold|Legends|Blades)\b",
    re.IGNORECASE,
)
TABLE_OR_TECHNICAL_RE = re.compile(
    r"\b(?:map marker|editor name|boss-level|file directory|filename|"
    r"opened remotely|at location [A-Z]|chance soul gem)\b",
    re.IGNORECASE,
)
TABLE_ROW_START_RE = re.compile(
    r"^\s*\d+\s+(?:Ayleid Casks|Chest|Rough Chest|Iron Gate|Rock Wall)\b",
    re.IGNORECASE,
)


def _label_for_phrase(phrase):
    matches = [
        label for label, phrases in LABEL_PHRASES.items()
        if phrase.casefold() in phrases
    ]
    if len(matches) > 1:
        raise ValueError(f"Phrase {phrase!r} maps to multiple labels: {matches}.")
    return matches[0] if matches else None


def _normalize_pair(subject, obj):
    return subject.strip().casefold(), obj.strip().casefold()


def _entity_issue(label, subject, phrase, obj, sentence, page_title):
    for role, value in (("subject", subject), ("object", obj)):
        words = ENTITY_WORD_RE.findall(value)
        if not words or len(words) > 4:
            return f"{role} span is empty or too long"
        if len(words) == 1 and len(words[0]) == 1:
            return f"{role} span is a single-letter map or table marker"
        if words[0].casefold() in ENTITY_STOP_WORDS:
            return f"{role} span begins with a pronoun, article, or sentence word"
        if value.casefold() in ENTITY_STOP_WORDS:
            return f"{role} span is not a likely entity"
        if value.casefold() in {"st", "jr", "sr"}:
            return f"{role} span is an incomplete name abbreviation"
    if _normalize_pair(subject, obj)[0] == _normalize_pair(subject, obj)[1]:
        return "subject and object are identical"
    sentence_folded = sentence.casefold()
    phrase_start = sentence_folded.find(phrase.casefold())
    subject_start = sentence_folded.rfind(subject.casefold(), 0, phrase_start)
    object_start = sentence_folded.find(
        obj.casefold(), phrase_start + len(phrase)
    )
    if subject_start < 0 or object_start < 0:
        return "subject or object span could not be located around the phrase"
    prefix = sentence[:subject_start].rstrip()
    if re.search(r"\b(?:of|from|by|among|between|near|in)\s*$", prefix, re.I):
        return "subject span may be only the end of a longer noun phrase"
    if re.search(r"\b(?:in|around|circa)\s*,", sentence, re.I):
        return "sentence contains a missing date or template value"
    if re.search(r"\bof\s+(?:the|a|an)\s*$", prefix, re.I):
        return "subject span may omit the head of a compound name"
    if re.search(r",\s+(?:a|an|the)\s*$", prefix, re.I):
        return "subject span may be a descriptor of an earlier entity"
    if "who " in phrase.casefold():
        before_subject = sentence[:subject_start]
        if re.search(
            r"\b[A-Z][A-Za-z0-9'’\-]*(?:\s+[A-Z][A-Za-z0-9'’\-]*){0,3}"
            r"\s+(?:is|was)\s+(?:a|an|the)\s+$",
            before_subject,
        ):
            return "relative-clause subject may refer to an earlier named entity"
    subject_to_phrase = sentence[subject_start + len(subject):phrase_start]
    if len(subject_to_phrase) > 60 or re.search(r"[,;:]", subject_to_phrase):
        return "subject is separated from the phrase by a clause boundary"

    object_end = object_start + len(obj)
    following = sentence[object_end:]
    next_word = re.match(r"\s+([A-Za-z][A-Za-z0-9'’\-]*)", following)
    if next_word:
        word = next_word.group(1)
        if word[0].isupper() or word.casefold() in {
            "building", "cave", "city", "closet", "district", "estate",
            "family", "forest", "group", "hall", "halls", "house", "island",
            "location", "mine", "mountains", "part", "region", "section",
            "system", "temple", "tower", "training", "tribe", "valley",
            "cities",
        }:
            return "object span may be incomplete"
        if word.casefold() in {"of", "to"} and re.match(
            r"\s+[A-Z]", following[next_word.end():]
        ):
            return "object span may be incomplete"
        if re.match(r"\s+\d+\b", following[next_word.end():]):
            return "object span may be incomplete"
    if re.match(r"\s*[-–—]\s*[A-Z]", following):
        return "object span may be one part of a compound destination"
    if phrase.casefold() in LABEL_PHRASES["appearance"] and not GAME_TITLE_RE.search(
        sentence
    ):
        return "appearance is not clearly linked to a game or setting"
    if re.match(r"\s*\d+[:.)]?\s+", sentence):
        return "sentence starts with a numbered table or list item rather than prose"
    if TABLE_OR_TECHNICAL_RE.search(sentence):
        return "sentence contains map-table or technical-page markers"
    if TABLE_ROW_START_RE.search(sentence):
        return "sentence is a map-table item record rather than prose"
    if sentence.count('"') % 2:
        return "sentence contains an unmatched quotation mark"
    if re.search(r"\bat [a-z]\b", sentence) or re.match(
        r"\s*at\s+[A-Z]\s*:", sentence, re.I
    ):
        return "sentence contains a map-table coordinate"
    if re.search(r"\bthe s of\b", sentence, re.IGNORECASE):
        return "sentence contains a visible template or markup gap"
    if re.search(r"\b(?:faq|mod|resource|script|programming)\b", page_title, re.I):
        return "source page title suggests technical or FAQ content"
    return None


def _make_record(page, sentence, label, subject, phrase, obj):
    title = page.get("title") or ""
    page_id = page.get("page_id") or ""
    source_url = (
        "https://en.uesp.net/wiki/"
        + quote(title.replace(" ", "_"), safe=":/()'")
    )
    stable_content = "\0".join(
        (DUMP_DATE, str(page_id), title, sentence, label, subject, phrase, obj)
    )
    example_id = hashlib.sha256(stable_content.encode("utf-8")).hexdigest()[:16]
    return {
        "example_id": example_id,
        "sentence": sentence,
        "label": label,
        "subject": subject,
        "relationship_phrase": phrase,
        "object": obj,
        "source_page": title,
        "source_page_id": page_id,
        "source_page_url": source_url,
        "source_dump": DEFAULT_DUMP_PATH.name,
        "source_dump_date": DUMP_DATE,
        "source_namespace": page.get("namespace"),
        "evidence": (
            f"The extracted phrase {phrase!r} occurs between the recorded "
            f"subject {subject!r} and object {obj!r} spans in this sentence."
        ),
        "label_method": "exact phrase rule plus subject/object heuristic",
        "label_status": "provisional_rule_screened",
        "source_attribution": LICENSE_ATTRIBUTION,
        "source_license": "CC BY-SA 2.5 (subject to UESP notices and policies)",
        "source_license_url": LICENSE_URL,
    }


def _province_candidate(sentence):
    """Return a conservative province tuple when the sentence structure is clear."""
    match = PROVINCE_SENTENCE_RE.search(sentence)
    if not match:
        return None

    subject_match = PROPER_SPAN_RE.search(sentence[:match.start()])
    if subject_match is None:
        return None

    object_match = PROPER_SPAN_RE.search(sentence[match.end():])
    if object_match is None:
        return None

    subject = subject_match.group().strip()
    obj = object_match.group().strip()
    phrase = re.sub(r"\s+", " ", match.group("verb").casefold())
    return subject, phrase, obj


def collect_candidates(sample_size=5000, max_pages_read=DEFAULT_MAX_PAGES_READ):
    if not isinstance(sample_size, int) or sample_size < 1:
        raise ValueError("sample_size must be a positive integer.")
    if not isinstance(max_pages_read, int) or max_pages_read < 1:
        raise ValueError("max_pages_read must be a positive integer.")

    metadata = _read_dump_metadata(DEFAULT_DUMP_PATH)
    content_namespaces = {
        item["id"] for item in metadata["content_namespaces"]
    }
    candidates = []
    review_examples = []
    raw_counts = Counter()
    rejected_counts = Counter()
    pages_read = content_pages = 0

    for page in islice(inter_page_data(DEFAULT_DUMP_PATH), max_pages_read):
        pages_read += 1
        try:
            namespace_id = int(page.get("namespace", "-1"))
        except (TypeError, ValueError):
            continue
        if namespace_id not in content_namespaces or not _is_content_namespace(
            namespace_id
        ):
            continue
        content_pages += 1
        text = page.get("text") or ""
        if not text.lstrip().casefold().startswith("#redirect"):
            for sentence in _plain_sentences(text):
                sentence_pairs = []
                for phrase, subject, obj in _candidate_pairs(sentence):
                    label = _label_for_phrase(phrase)
                    if label is None:
                        continue
                    raw_counts[label] += 1
                    sentence_pairs.append((label, subject, phrase, obj))

                province = _province_candidate(sentence)
                if province is not None:
                    subject, phrase, obj = province
                    raw_counts["province"] += 1
                    sentence_pairs.append(("province", subject, phrase, obj))

                if len(sentence_pairs) > 1:
                    for label, subject, phrase, obj in sentence_pairs:
                        rejected_counts[(label, "multiple relation candidates in one sentence")] += 1
                        if sum(
                            item["label"] == label for item in review_examples
                        ) < MAX_REVIEW_EXAMPLES_PER_LABEL:
                            review_examples.append({
                                **_make_record(
                                    page, sentence, label, subject, phrase, obj
                                ),
                                "review_status": "manual_review",
                                "review_reason": (
                                    "More than one candidate relation was found in "
                                    "this sentence; the intended label or pair needs review."
                                ),
                            })
                    continue
                if not sentence_pairs:
                    continue

                label, subject, phrase, obj = sentence_pairs[0]
                if label == "navigation" and len(subject) == 1:
                    door_subject = re.search(
                        rf"\b(?:\d+\s+)?door\s+\(at\s+{re.escape(subject)}\)",
                        sentence,
                        re.IGNORECASE,
                    )
                    if door_subject:
                        subject = door_subject.group()
                issue = _entity_issue(
                    label, subject, phrase, obj, sentence, page.get("title") or ""
                )
                if issue:
                    rejected_counts[(label, issue)] += 1
                    if sum(
                        item["label"] == label for item in review_examples
                    ) < MAX_REVIEW_EXAMPLES_PER_LABEL:
                        review_examples.append({
                            **_make_record(
                                page, sentence, label, subject, phrase, obj
                            ),
                            "review_status": "manual_review",
                            "review_reason": issue,
                        })
                    continue

                candidates.append(
                    _make_record(page, sentence, label, subject, phrase, obj)
                )

        if content_pages >= sample_size:
            break

    if not candidates:
        raise ValueError("No provisional candidates found in the bounded sample.")

    candidates = _deduplicate_candidates(candidates)
    return {
        "metadata": metadata,
        "sample_size": sample_size,
        "max_pages_read": max_pages_read,
        "pages_read": pages_read,
        "content_pages": content_pages,
        "raw_counts": dict(raw_counts),
        "rejected_counts": dict(rejected_counts),
        "candidates": candidates,
        "manual_review": review_examples,
    }


def _deduplicate_candidates(candidates):
    unique = {}
    for item in candidates:
        key = (
            item["label"],
            item["sentence"].casefold(),
            *_normalize_pair(item["subject"], item["object"]),
        )
        unique.setdefault(key, item)
    return list(unique.values())


def _sentence_template(record):
    sentence = record["sentence"]
    for field, marker in (
        ("subject", " SUBJECT "),
        ("object", " OBJECT "),
    ):
        sentence = re.sub(
            re.escape(record[field]),
            marker,
            sentence,
            count=1,
            flags=re.IGNORECASE,
        )
    return re.sub(r"\s+", " ", sentence.casefold()).strip()


def _find_components(records):
    parents = list(range(len(records)))

    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(first, second):
        first_root = find(first)
        second_root = find(second)
        if first_root != second_root:
            parents[second_root] = first_root

    first_for_key = {}
    for index, record in enumerate(records):
        keys = (
            ("pair", *_normalize_pair(record["subject"], record["object"])),
            ("template", _sentence_template(record)),
            ("sentence", record["sentence"].casefold()),
        )
        for key in keys:
            if key in first_for_key:
                union(index, first_for_key[key])
            else:
                first_for_key[key] = index

    groups = defaultdict(list)
    for index, record in enumerate(records):
        groups[find(index)].append(record)
    return list(groups.values())


def _stable_key(seed, values):
    joined = "\0".join([str(seed), *sorted(values)])
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def select_and_split(candidates, seed=7, max_per_class=MAX_EXAMPLES_PER_LABEL):
    if not isinstance(seed, int):
        raise ValueError("seed must be an integer.")
    if not isinstance(max_per_class, int) or max_per_class < 1:
        raise ValueError("max_per_class must be a positive integer.")

    components = _find_components(candidates)
    component_for_example = {
        item["example_id"]: group_index
        for group_index, group in enumerate(components)
        for item in group
    }
    component_signatures = {
        group_index: [
            item["example_id"] for item in group
        ]
        for group_index, group in enumerate(components)
    }

    selected = []
    selected_components_by_label = defaultdict(set)
    labels = sorted(LABEL_DESCRIPTIONS)
    for label in labels:
        label_candidates = [
            item for item in candidates if item["label"] == label
        ]
        label_groups = {
            component_for_example[item["example_id"]]
            for item in label_candidates
        }
        if len(label_groups) < MIN_INDEPENDENT_GROUPS_PER_LABEL:
            continue
        label_candidates.sort(
            key=lambda item: _stable_key(
                seed,
                [
                    item["example_id"],
                    item["sentence"],
                    item["subject"],
                    item["object"],
                ],
            )
        )
        for item in label_candidates:
            group_index = component_for_example[item["example_id"]]
            if group_index in selected_components_by_label[label]:
                continue
            selected.append(item)
            selected_components_by_label[label].add(group_index)
            if len(selected_components_by_label[label]) >= max_per_class:
                break

    selected_component_groups = defaultdict(list)
    for item in selected:
        group_index = component_for_example[item["example_id"]]
        selected_component_groups[group_index].append(item)

    ordered_group_ids = sorted(
        selected_component_groups,
        key=lambda group_index: _stable_key(
            seed, component_signatures[group_index]
        ),
    )
    split_by_group = {
        group_index: ("test" if rank % 5 == 0 else "train")
        for rank, group_index in enumerate(ordered_group_ids)
    }

    for label in labels:
        label_groups = [
            group_index
            for group_index, group in selected_component_groups.items()
            if any(item["label"] == label for item in group)
        ]
        if len(label_groups) < 2:
            continue
        if not any(split_by_group[group] == "test" for group in label_groups):
            chosen = min(
                label_groups,
                key=lambda group: _stable_key(seed, component_signatures[group]),
            )
            split_by_group[chosen] = "test"
        if not any(split_by_group[group] == "train" for group in label_groups):
            chosen = max(
                label_groups,
                key=lambda group: _stable_key(seed, component_signatures[group]),
            )
            split_by_group[chosen] = "train"

    splits = {"train": [], "test": []}
    for item in selected:
        group_index = component_for_example[item["example_id"]]
        splits[split_by_group[group_index]].append({
            **item,
            "split": split_by_group[group_index],
            "split_seed": seed,
            "split_group_id": _stable_key(
                seed, component_signatures[group_index]
            )[:16],
        })
    for split in splits.values():
        split.sort(key=lambda item: (item["label"], item["example_id"]))

    return splits


def _class_counts(records):
    counts = Counter(item["label"] for item in records)
    return {label: counts.get(label, 0) for label in LABEL_DESCRIPTIONS}


def _write_jsonl(path, records):
    path.write_text(
        "".join(
            json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
            for record in records
        ),
        encoding="utf-8",
    )


def _build_report(result, splits, elapsed_seconds, seed, max_per_class):
    training = splits["train"]
    testing = splits["test"]
    all_selected = training + testing
    train_counts = _class_counts(training)
    test_counts = _class_counts(testing)
    total_counts = _class_counts(all_selected)
    review_counts = Counter(item["label"] for item in result["manual_review"])
    split_groups_by_label = defaultdict(set)
    split_names_by_label = defaultdict(set)
    for item in all_selected:
        split_groups_by_label[item["label"]].add(item["split_group_id"])
        split_names_by_label[item["label"]].add(item["split"])
    sparse_split_labels = [
        label for label in LABEL_DESCRIPTIONS
        if total_counts[label] and (
            len(split_groups_by_label[label]) < 2
            or split_names_by_label[label] != {"train", "test"}
        )
    ]
    sparse_count_labels = [
        label for label in LABEL_DESCRIPTIONS
        if 0 < total_counts[label] < 10
    ]
    rejected = Counter()
    for (label, reason), count in result["rejected_counts"].items():
        rejected[label] += count

    lines = [
        "# GA Labelled Dataset from UESP (29 November 2026)",
        "",
        "## Source and collection",
        "",
        f"- **Dump:** `{result['metadata']['filename']}`",
        f"- **Path:** `{result['metadata']['path']}`",
        f"- **Snapshot date:** {DUMP_DATE}",
        f"- **Sample:** {result['content_pages']:,} content pages; "
        f"{result['pages_read']:,} XML records read; cap "
        f"{result['max_pages_read']:,}",
        f"- **Run time:** {elapsed_seconds:.2f} seconds",
        f"- **Selection seed:** {seed}",
        f"- **Maximum per label:** {max_per_class}",
        "",
        "The builder reuses the bounded sample, wiki-markup cleanup, and "
        "subject/object candidate extraction from the first-stage phrase "
        "discovery tool. It uses exact phrase rules for the provisional labels "
        "and never edits the XML, extraction pipeline, database, or GA.",
        "",
        f"**Dataset size:** {len(all_selected)} provisional examples "
        f"({len(training)} training and {len(testing)} test).",
        "",
        "## Class distribution",
        "",
        "| Label | Total | Training | Test |",
        "| --- | ---: | ---: | ---: |",
    ]
    for label in LABEL_DESCRIPTIONS:
        lines.append(
            f"| `{label}` | {total_counts[label]} | {train_counts[label]} "
            f"| {test_counts[label]} |"
        )

    lines.extend([
        "",
        "Counts are based only on the examples selected after phrase and "
        "subject/object screening. A missing class has zero selected examples; "
        "the report does not fill a class with invented or weakly supported data.",
        "",
        "## Labels and criteria",
        "",
        "| Label | Meaning in this dataset |",
        "| --- | --- |",
    ])
    for label, description in LABEL_DESCRIPTIONS.items():
        lines.append(f"| `{label}` | {description} |")
    lines.extend([
        "",
        "Positive labels require a listed phrase rule plus non-empty, "
        "capitalization-derived subject and object spans. The `other` class "
        "contains real sentences with selected non-target cues (for example "
        "native-to or status-change wording), not examples made up for contrast. "
        "These labels are provisional and are not directly compatible with the "
        "current GA's four-label schema.",
        "",
        "## Examples by class",
        "",
    ])
    for label in LABEL_DESCRIPTIONS:
        examples = [
            item for item in all_selected if item["label"] == label
        ][:2]
        lines.append(f"### `{label}`")
        lines.append("")
        if not examples:
            lines.append("No examples met the selection criteria in this sample.")
            lines.append("")
            continue
        for item in examples:
            lines.append(
                f"- “{item['sentence']}” — "
                f"`{item['subject']} --{item['relationship_phrase']}--> "
                f"{item['object']}`; page: `{item['source_page']}`."
            )
        lines.append("")

    lines.extend([
        "## Training/test split and leakage controls",
        "",
        f"The builder selects at most {max_per_class} examples per label. "
        "Before splitting, it connects examples that share a case-folded "
        "subject/object pair, an identical sentence, or the same normalized "
        "sentence template after replacing subject and object with placeholders. "
        "A connected group stays entirely in one split. Groups are assigned "
        "deterministically with the recorded seed; the split is approximately "
        "80/20, not guaranteed to be exactly stratified. When a label has at "
        "least two independent selected groups, the builder ensures that it has "
        "at least one group in both splits.",
        "",
        "The test set is not used by this builder to evolve the GA, select "
        "features, or tune weights. It is held out for future evaluation. A "
        "label with fewer than two independent groups cannot have meaningful "
        "training and test coverage; review the reported counts before use.",
        "",
    ])
    if sparse_split_labels:
        lines.extend([
            "Labels without both training and test coverage because they lack "
            "enough independent groups: "
            + ", ".join(f"`{label}`" for label in sparse_split_labels)
            + ".",
            "",
        ])
    if sparse_count_labels:
        lines.extend([
            "Low-count classes (fewer than 10 selected examples; use only as "
            "exploratory evidence): "
            + ", ".join(
                f"`{label}` ({total_counts[label]})"
                for label in sparse_count_labels
            )
            + ". The threshold is a caution flag, not a statistical guarantee.",
            "",
        ])
    lines.extend([
        "## Provenance and attribution",
        "",
        "Each JSONL record preserves the source sentence and includes the "
        "dump filename/date, source page title and page ID, source page URL, "
        "namespace, subject, phrase, object, extraction evidence, label method, "
        "split seed, and example ID. The sentence text is reproduced from the "
        "dump without rewriting; the derived label and extracted spans are "
        "project annotations.",
        "",
        f"> {LICENSE_ATTRIBUTION}",
        "",
        f"Licence reference: [CC BY-SA 2.5]({LICENSE_URL}). Review "
        "`ATTRIBUTION.md` and UESP's content-specific notices and policies "
        "before redistributing. This attribution does not claim that underlying "
        "game text or other third-party material has the same licence.",
        "",
        "## Uncertain and rejected examples",
        "",
        f"The builder retained {len(result['manual_review'])} uncertain examples "
        "in `uesp_ga_manual_review_2026-11-29.jsonl`; they are not in either "
        "training or test. This review file is capped at 100 representative "
        "records. Ambiguous multi-relation sentences, invalid entity spans, "
        "map/table language, and technical/FAQ pages are flagged with reasons.",
        "",
        "| Label | Rejected candidate observations | Review examples saved |",
        "| --- | ---: | ---: |",
    ])
    for label in LABEL_DESCRIPTIONS:
        lines.append(
            f"| `{label}` | {rejected[label]} | {review_counts[label]} |"
        )

    province_total = total_counts["province"]
    if province_total == 0:
        lines.extend([
            "",
            "No province example met the strict subject/phrase/object rules in "
            "this sample. The first-stage report's province-related snippets "
            "include incidental uses and ambiguous extracted subjects; this "
            "class should remain untrained until examples are manually verified "
            "or a larger sample yields clear evidence.",
        ])
    if total_counts["other"] == 0:
        lines.extend([
            "",
            "No `other` examples met the selected non-target phrase rules. A "
            "balanced classifier dataset cannot be built without manually "
            "selecting genuine negative examples.",
        ])
    lines.extend([
        "",
        "## Limitations and review before GA integration",
        "",
        "The sample is bounded and follows dump order, so it is not "
        "representative of the whole wiki. Automatic phrase matching and "
        "capitalization heuristics can still return a wrong subject or object; "
        "the labels are provisional, not verified by UESP. The manual-review "
        "file includes flagged candidates, but accepted rows should also be "
        "spot-checked against their source pages before integrating them into "
        "the GA. Classes with low or zero counts need more evidence.",
        "",
        "The current GA labels are `province`, `lives in`, `located in`, and "
        "`other`; this dataset additionally proposes `naming`, `navigation`, "
        "`appearance`, `leadership_rule`, `membership`, and `containment`. Do "
        "not pass it to the current classifier until label compatibility and "
        "training examples are deliberately addressed. The existing GA, "
        "full-dump pipeline, database, and `knowledge_base.json` were not "
        "modified.",
        "",
        "Source-family evidence: "
        "`docs/reports/uesp-relationship-families-2026-11-29.md`.",
        "",
    ])
    return "\n".join(lines)


def build_dataset(
    sample_size=5000,
    max_pages_read=DEFAULT_MAX_PAGES_READ,
    seed=7,
    max_per_class=MAX_EXAMPLES_PER_LABEL,
):
    result = collect_candidates(sample_size, max_pages_read)
    splits = select_and_split(result["candidates"], seed, max_per_class)
    selected_ids = {
        item["example_id"]
        for records in splits.values()
        for item in records
    }
    already_reviewed = {
        item["example_id"] for item in result["manual_review"]
    }
    for candidate in result["candidates"]:
        if (
            candidate["label"] == "province"
            and candidate["example_id"] not in selected_ids
            and candidate["example_id"] not in already_reviewed
            and sum(
                item["label"] == "province" for item in result["manual_review"]
            ) < MAX_REVIEW_EXAMPLES_PER_LABEL
        ):
            result["manual_review"].append({
                **candidate,
                "review_status": "manual_review",
                "review_reason": (
                    "Too few independent province examples for a leakage-safe "
                    "training/test split."
                ),
            })
    return result, splits


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build a small, provenance-rich GA dataset from the dated UESP dump."
    )
    parser.add_argument("--sample-size", type=int, default=5000)
    parser.add_argument(
        "--max-pages-read", type=int, default=DEFAULT_MAX_PAGES_READ
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=MAX_EXAMPLES_PER_LABEL,
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    args = parser.parse_args(argv)

    started = time.perf_counter()
    result, splits = build_dataset(
        sample_size=args.sample_size,
        max_pages_read=args.max_pages_read,
        seed=args.seed,
        max_per_class=args.max_per_class,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    train_path = args.output_dir / f"uesp_ga_training_{DUMP_DATE}.jsonl"
    test_path = args.output_dir / f"uesp_ga_test_{DUMP_DATE}.jsonl"
    review_path = args.output_dir / f"uesp_ga_manual_review_{DUMP_DATE}.jsonl"
    _write_jsonl(train_path, splits["train"])
    _write_jsonl(test_path, splits["test"])
    _write_jsonl(review_path, result["manual_review"])

    elapsed = time.perf_counter() - started
    report = _build_report(
        result, splits, elapsed, args.seed, args.max_per_class
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(report, encoding="utf-8")

    print(
        f"Sample: {result['content_pages']:,} content pages from "
        f"{result['pages_read']:,} XML records"
    )
    print(
        f"Selected: {len(splits['train']) + len(splits['test'])} "
        f"({len(splits['train'])} train, {len(splits['test'])} test); "
        f"manual review: {len(result['manual_review'])}"
    )
    print(f"Class counts: {_class_counts(splits['train'] + splits['test'])}")
    print(f"Runtime: {elapsed:.2f} seconds")
    print(f"Report: {args.report.resolve()}")
    print(f"Training: {train_path.resolve()}")
    print(f"Test: {test_path.resolve()}")
    print(f"Manual review: {review_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
