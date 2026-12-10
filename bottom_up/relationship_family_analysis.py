"""Group bounded UESP phrase-discovery results into reviewed families."""

import argparse
from pathlib import Path
import time

from bottom_up.relationship_phrase_discovery import (
    DEFAULT_MAX_PAGES_READ,
    DUMP_DATE,
    analyse_dump,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT_PATH = (
    PROJECT_ROOT
    / "docs"
    / "reports"
    / f"uesp-relationship-families-{DUMP_DATE}.md"
)

FAMILY_DEFINITIONS = (
    {
        "name": "Navigation and destination",
        "status": "Promising candidate; manually verify",
        "phrases": (
            "leads to the zone",
            "leads to",
            "leads out of dungeon to",
            "leads outside to",
            "leads to the third zone",
            "see leads to",
            "leading back to",
        ),
        "contains": (),
        "reason": (
            "The examples connect doors, gates, or named areas to destinations. "
            "This is a navigation edge, not the same relation as being located in a place."
        ),
        "limitation": (
            "Entity spans can be map letters such as C or D, and the sample also "
            "contains causal uses of 'leads to' that were not included."
        ),
    },
    {
        "name": "Residence and physical location",
        "status": "Promising candidate; manually verify",
        "phrases": (
            "can be found in",
            "located in",
            "is located in",
            "lives in",
            "who lives in",
            "commoner who lives in",
            "is found in",
        ),
        "contains": (),
        "reason": (
            "Examples describe characters living in or being found in places, "
            "and buildings or sites situated in regions."
        ),
        "limitation": (
            "The phrase can omit a subject or include modifiers; 'found in' alone "
            "was excluded because examples mix people with filenames and technical text."
        ),
    },
    {
        "name": "Appearance in a game or setting",
        "status": "Promising candidate; manually verify",
        "phrases": (
            "also appears in",
            "appears in",
            "also appeared in",
            "appears in this location in",
            "appeared in",
        ),
        "contains": (),
        "reason": (
            "Examples explicitly say that places or groups appear in ESO or Online, "
            "which can describe a cross-game appearance."
        ),
        "limitation": (
            "The extractor also finds ordinary appearances in a location or story; "
            "those are not necessarily game-presence facts."
        ),
    },
    {
        "name": "Names and aliases",
        "status": "Promising candidate; manually verify",
        "phrases": (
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
        ),
        "contains": (),
        "reason": (
            "Examples include explicit aliases (Arena / The Elder Scrolls Chapter One) "
            "and entities described as being called or named something."
        ),
        "limitation": (
            "Some examples are descriptions or ritual names rather than stable aliases, "
            "and the heuristic subject/object spans are not always the intended entities."
        ),
    },
    {
        "name": "Map labels and map coordinates",
        "status": "Uncertain / domain-specific",
        "phrases": ("on map is named",),
        "contains": (),
        "reason": (
            "Both retained examples describe a map marker being given a display name."
        ),
        "limitation": (
            "The extracted subject is a map symbol such as M, so this is not yet a "
            "general entity relationship."
        ),
    },
    {
        "name": "Province-related descriptions",
        "status": "Uncertain / noisy",
        "phrases": (),
        "contains": ("province",),
        "reason": (
            "A small group of snippets genuinely describes provinces, including "
            "Cyrodiil as a province in Tamriel."
        ),
        "limitation": (
            "Other examples are incidental uses such as 'taking advantage of the "
            "province's weakened state'; the broad word match does not establish a "
            "province-of relation."
        ),
    },
    {
        "name": "Membership and containment",
        "status": "Uncertain / mixed",
        "phrases": ("including", "contains", "containing"),
        "contains": (),
        "reason": (
            "Examples show list membership (Speakers including Bellamont) and "
            "containment (a chest contains an item)."
        ),
        "limitation": (
            "The directions differ and some snippets are technical documentation, "
            "so these may need separate relation labels."
        ),
    },
    {
        "name": "Leadership and rule",
        "status": "Promising candidate; manually verify",
        "phrases": (
            "led by",
            "was ruled by",
            "ruled by",
            "was led by",
            "who were led by",
            "and is ruled by",
            "army led by",
        ),
        "contains": (),
        "reason": (
            "Examples connect groups or houses to named leaders, such as House Hlaalu "
            "being ruled by Grandmaster Vedam Dren."
        ),
        "limitation": (
            "Passive constructions and long sentences can cause the heuristic to "
            "choose the wrong subject span."
        ),
    },
    {
        "name": "Status and title changes",
        "status": "Uncertain / mixed",
        "phrases": (
            "became",
            "to become",
            "you become",
            "had become",
            "and become",
            "who became",
            "and became",
            "became known as",
            "become",
            "you have become",
            "became the new",
        ),
        "contains": (),
        "reason": (
            "Some examples describe people or groups gaining a title or changing "
            "identity, such as Verano becoming Grandmaster."
        ),
        "limitation": (
            "Other examples are game instructions, transformations, or narrative "
            "events; 'become' is too broad to be one relationship without context."
        ),
    },
    {
        "name": "Origin and birthplace",
        "status": "Uncertain / low evidence",
        "phrases": ("are native to", "was born in"),
        "contains": (),
        "reason": (
            "Examples include Magma Scamps being native to the Deadlands and Tiber "
            "Septim being born in Atmora."
        ),
        "limitation": (
            "Only a few observations were found. One 'born in' example describes a "
            "movement rather than a person, so the two phrases may not be equivalent."
        ),
    },
    {
        "name": "Map-table state and placement noise",
        "status": "Uncertain / likely formatting noise",
        "phrases": (
            "variety locked at location",
            "is at location",
            "are at locations",
            "non respawning at location",
            "opened remotely at",
            "chance of appearing at location",
        ),
        "contains": (),
        "reason": (
            "Examples are map-table records such as an Iron Gate opened remotely at F "
            "or a monster variety locked at map location B."
        ),
        "limitation": (
            "These are often game mechanics or table fields, and extracted pairs "
            "such as Dibella to W do not represent ordinary semantic relations."
        ),
    },
    {
        "name": "Quoted 'name is' statements",
        "status": "Uncertain / invalid subject extraction",
        "phrases": ("name is",),
        "contains": (),
        "reason": (
            "The retained examples are quoted first-person introductions, not "
            "subject-to-name facts in the form extracted."
        ),
        "limitation": (
            "The example pair starts with 'My', showing that capitalization-based "
            "entity identification is insufficient here."
        ),
    },
    {
        "name": "Ambiguous 'found in' phrases",
        "status": "Uncertain / mixed",
        "phrases": ("found in",),
        "contains": (),
        "reason": (
            "One example places Ordinators in a dungeon wing, while another says a "
            "file contains a dungeon-block filename."
        ),
        "limitation": (
            "The same wording covers physical location and technical-file inclusion; "
            "it was excluded from the more reliable location family."
        ),
    },
)


def group_candidates(candidates):
    """Aggregate reviewed phrases, assigning each phrase to at most one family."""
    assigned = {}
    for family in FAMILY_DEFINITIONS:
        for candidate in candidates:
            phrase = candidate["phrase"]
            if phrase not in family["phrases"] and not any(
                marker in phrase for marker in family["contains"]
            ):
                continue
            if phrase in assigned:
                raise ValueError(
                    f"Phrase {phrase!r} matches more than one relationship family."
                )
            assigned[phrase] = family["name"]

    families = []
    for definition in FAMILY_DEFINITIONS:
        members = sorted(
            (
                candidate for candidate in candidates
                if assigned.get(candidate["phrase"]) == definition["name"]
            ),
            key=lambda candidate: (-candidate["frequency"], candidate["phrase"]),
        )
        if not members:
            continue

        pairs = {
            (subject.strip().casefold(), obj.strip().casefold())
            for candidate in members
            for subject, obj in candidate["pairs"]
        }
        examples = []
        seen_examples = set()
        for candidate in members:
            for example in candidate["examples"]:
                key = (
                    example["sentence"],
                    example["subject"].casefold(),
                    example["object"].casefold(),
                )
                if key in seen_examples:
                    continue
                seen_examples.add(key)
                examples.append({
                    **example,
                    "phrase": candidate["phrase"],
                })
                if len(examples) == 3:
                    break
            if len(examples) == 3:
                break

        families.append({
            **definition,
            "phrases": members,
            "occurrences": sum(item["frequency"] for item in members),
            "distinct_pairs": len(pairs),
            "examples": examples,
        })

    return sorted(
        families,
        key=lambda family: (-family["occurrences"], family["name"]),
    )


def _format_example(example):
    sentence = example["sentence"].replace("|", r"\|")
    if len(sentence) > 200:
        sentence = sentence[:197].rstrip() + "..."
    return (
        f"- “{sentence}” — possible pair: "
        f"`{example['subject']} → {example['object']}`; "
        f"phrase: `{example['phrase']}`; page: `{example['page']}`"
    )


def build_report(result, families, elapsed_seconds):
    assigned_occurrences = sum(item["occurrences"] for item in families)
    assigned_phrases = sum(len(item["phrases"]) for item in families)
    unassigned_occurrences = result["candidate_occurrences"] - assigned_occurrences
    unassigned_phrases = result["unique_candidate_phrases"] - assigned_phrases

    lines = [
        "# Candidate Relationship Families (29 November 2026)",
        "",
        "## Source and sample",
        "",
        f"- **Dump:** `{result['metadata']['filename']}`",
        f"- **Snapshot date:** {result['metadata']['snapshot_date']}",
        f"- **Path:** `{result['metadata']['path']}`",
        f"- **Pages read:** {result['pages_read']:,} XML records",
        f"- **Content pages analyzed:** {result['content_pages_scanned']:,}",
        f"- **Record cap:** {result['max_pages_read']:,}",
        f"- **Candidate observations:** {result['candidate_occurrences']:,}",
        f"- **Distinct candidate phrases:** {result['unique_candidate_phrases']:,}",
        f"- **Analysis runtime:** {elapsed_seconds:.2f} seconds",
        "",
        "This second-stage report re-runs the same bounded sample and candidate "
        "extractor as the first-stage report. It groups only phrase patterns "
        "listed below; it does not change or retrain the classifier.",
        "",
        "## Grouping and counting",
        "",
        "Family definitions were chosen after reviewing first-stage report "
        "examples and representative snippets for the matching phrases. Not "
        "every occurrence was manually checked; uncertain families are marked. "
        "A phrase is assigned to "
        "at most one family. Occurrences are the sum of those phrase frequencies; "
        "because each emitted subject–phrase–object observation has one exact "
        "phrase, it is not counted twice within this mapping. Distinct subject/object "
        "pairs are unioned within each family, case-insensitively, so a pair found "
        "with multiple phrase variants counts once for that family. Pair counts "
        "may overlap between different families and must not be added together.",
        "",
        "Families are ranked by observed occurrence count, not confidence. The "
        "status labels are qualitative judgments from examples, not measured "
        "probabilities. The listed family set is a reviewed shortlist, not a "
        "classification of all 22,667 phrases.",
        "",
        "## Ranked family summary",
        "",
        "| Rank | Family | Observations | Distinct pairs | Phrase variants | Evidence status |",
        "| ---: | --- | ---: | ---: | ---: | --- |",
    ]

    for rank, family in enumerate(families, start=1):
        lines.append(
            f"| {rank} | {family['name']} | {family['occurrences']:,} "
            f"| {family['distinct_pairs']:,} | {len(family['phrases']):,} "
            f"| {family['status']} |"
        )

    lines.extend([
        "",
        f"Reviewed families cover {assigned_occurrences:,} observations across "
        f"{assigned_phrases:,} phrase variants. The remaining "
        f"{unassigned_occurrences:,} observations across {unassigned_phrases:,} "
        "phrases are intentionally ungrouped rather than guessed.",
    ])

    for status_heading, status_prefix in (
        ("Better-supported candidates (not formally validated)", "Promising"),
        ("Uncertain, noisy, or low-evidence candidates", "Uncertain"),
    ):
        selected = [
            family for family in families
            if family["status"].startswith(status_prefix)
        ]
        if not selected:
            continue
        lines.extend(["", f"## {status_heading}", ""])
        for family in selected:
            lines.extend([
                f"### {family['name']}",
                "",
                f"**Evidence status:** {family['status']}.",
                "",
                f"**Why grouped:** {family['reason']}",
                "",
                f"**Limitations:** {family['limitation']}",
                "",
                f"**Family totals:** {family['occurrences']:,} observations "
                f"across {family['distinct_pairs']:,} distinct subject/object "
                "pairs (pairs case-folded and deduplicated within this family).",
                "",
                "**Included candidate phrases** (each phrase frequency and "
                "within-phrase distinct pairs):",
                "",
            ])
            for candidate in family["phrases"]:
                lines.append(
                    f"- `{candidate['phrase']}` — {candidate['frequency']:,} "
                    f"observations; {candidate['distinct_pairs']:,} distinct pairs"
                )
            lines.extend(["", "**Actual examples from the sample:**", ""])
            lines.extend(
                _format_example(example) for example in family["examples"]
            )
            lines.append("")

    lines.extend([
        "## Existing GA and pipeline context",
        "",
        "The current GA labels are `province`, `lives in`, `located in`, and "
        "`other`. Its phrase features include province, lives-in, located-in, "
        "native-to, capital-of, and founded-in cues. The full bottom-up pipeline "
        "also uses explicit sentence patterns for `province`, `lives in`, and "
        "`located in`. This is context only; none of those components were "
        "changed.",
        "",
        "## Suggested next GA investigation",
        "",
        "Do not add classes or change the GA from frequency counts alone. For a "
        "small, manually labelled follow-up set, investigate `can be found in` "
        "as a location feature, `appears in` as a separate cross-game feature, "
        "and `known as` / `also known as` as a possible alias feature. Keep "
        "`leads to` as a distinct navigation relation rather than merging it "
        "with location. Use held-out examples for each proposed feature and "
        "retain an `other` class. These are candidates for testing, not validated "
        "new classes.",
        "",
        "## Limitations",
        "",
        "The sample is bounded and follows dump order; it is not a random or "
        "representative sample of all UESP content. Subject/object spans come "
        "from capitalization heuristics, not entity linking. Several examples "
        "show wrong or incomplete spans, boilerplate, game tables, or technical "
        "text. A phrase can have multiple meanings, and frequency does not "
        "measure relationship correctness. Human review and separately labelled "
        "training and held-out examples are needed before any GA change.",
        "",
        "The dump, full-dump extractor, GA classifier, database, and "
        "`knowledge_base.json` were not modified.",
        "",
        "See the first-stage evidence in "
        "`docs/reports/uesp-relationship-phrases-2026-11-29.md`.",
        "",
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Group candidate UESP relationship phrases into evidence-based families."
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
        help="hard cap on XML page records read (default: 50000)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Markdown report path",
    )
    args = parser.parse_args(argv)

    started = time.perf_counter()
    result = analyse_dump(
        sample_size=args.sample_size,
        max_pages_read=args.max_pages_read,
    )
    families = group_candidates(result["candidates"])
    report = build_report(result, families, time.perf_counter() - started)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")

    print(f"Dump: {result['metadata']['path']}")
    print(
        f"Content pages: {result['content_pages_scanned']:,}; "
        f"candidate observations: {result['candidate_occurrences']:,}"
    )
    print(f"Runtime: {time.perf_counter() - started:.2f} seconds")
    print(f"Report: {args.output.resolve()}")
    for rank, family in enumerate(families, start=1):
        print(
            f"{rank:>2}. {family['name']} — {family['occurrences']:,} "
            f"observations; {family['distinct_pairs']:,} distinct pairs"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
