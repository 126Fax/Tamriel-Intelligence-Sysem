"""Prototype that classifies bottom-up relationship candidates with the GA."""

import argparse
import xml.etree.ElementTree as ET

from bottom_up.genetic_relationship_classifier import (
    LABELS,
    TRAINING_EXAMPLES,
    GeneticRelationshipClassifier,
)
from bottom_up.relationship_phrase_discovery import (
    DEFAULT_MAX_PAGES_READ,
    analyse_dump,
)


def classify_discovered_candidates(discovery_result, classifier=None):
    """Attach GA predictions to mined examples without discarding evidence."""
    if not isinstance(discovery_result, dict):
        raise ValueError("discovery_result must be a relationship discovery result.")
    candidates = discovery_result.get("candidates")
    if not isinstance(candidates, list):
        raise ValueError("discovery_result must contain a candidate list.")

    classifier = classifier or GeneticRelationshipClassifier()
    classifier.fit(TRAINING_EXAMPLES)

    result = dict(discovery_result)
    result["ga_training_examples"] = len(TRAINING_EXAMPLES)
    result["ga_labels"] = list(LABELS)
    result["candidates"] = []
    for candidate in candidates:
        if not isinstance(candidate, dict) or not isinstance(
            candidate.get("examples"), list
        ):
            raise ValueError("each discovered candidate must contain an examples list.")

        classified_candidate = dict(candidate)
        classified_candidate["examples"] = []
        for example in candidate["examples"]:
            if not isinstance(example, dict) or not isinstance(
                example.get("sentence"), str
            ):
                raise ValueError("each candidate example must contain a sentence.")
            scores = classifier.class_scores(example["sentence"])
            classified_candidate["examples"].append({
                **example,
                "ga_prediction": max(LABELS, key=scores.__getitem__),
                "ga_scores": scores,
            })
        result["candidates"].append(classified_candidate)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Mine bottom-up relationship candidates, then classify their "
            "example sentences with the genetic-algorithm demo."
        )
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
        help=f"hard cap on XML page records read (default: {DEFAULT_MAX_PAGES_READ})",
    )
    args = parser.parse_args(argv)
    if args.sample_size < 1:
        parser.error("--sample-size must be at least 1.")
    if args.max_pages_read < 1:
        parser.error("--max-pages-read must be at least 1.")

    try:
        discovery = analyse_dump(
            sample_size=args.sample_size,
            max_pages_read=args.max_pages_read,
        )
        result = classify_discovered_candidates(discovery)
    except (OSError, ValueError, ET.ParseError) as error:
        parser.error(str(error))

    print(
        f"Analyzed {result['content_pages_scanned']:,} content pages; "
        f"found {result['candidate_occurrences']:,} candidate observations "
        f"across {result['unique_candidate_phrases']:,} phrases."
    )
    print(
        f"GA trained on {result['ga_training_examples']} hand-labelled examples; "
        "predictions are experimental."
    )
    for candidate in result["candidates"][:20]:
        print(
            f"\n{candidate['phrase']} "
            f"({candidate['frequency']} occurrences; "
            f"known overlap: {', '.join(candidate['known_relationships']) or 'none'})"
        )
        for example in candidate["examples"]:
            print(
                f"  {example['ga_prediction']}: "
                f"{example['subject']} --{candidate['phrase']}--> {example['object']}"
            )
            print(f"    {example['sentence']} (page: {example['page']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
