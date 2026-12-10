# Bottom-up AI – Lore Discovery System

This guide documents the Python reference implementation and its analysis
utilities. The primary Rust pipeline and setup instructions are in the
[Rust implementation guide](../rust-version/README.md).

## Purpose

The Bottom-Up AI examines UESP wiki data, identifies recurring structures,
and proposes knowledge supported by source evidence. A discovered pattern is
a candidate for further analysis; it is not automatically a verified lore fact.

## Current components

- **Full-dump pipeline:** imports MediaWiki XML into SQLite and analyses pages,
  wiki links, templates and candidate facts.
- **Sentence-pattern discovery:** identifies shared structures and variable
  values.
- **Province reference audit:** compares extracted province candidates with a
  separate catalogue of Tamriel's nine traditional provinces.
- **Evidence retention:** each candidate stores its source page, original
  evidence, extraction method and confidence.

## Nine-province catalogue

The reference file is `data/reference/provinces.json`:

1. Skyrim
2. Morrowind
3. Cyrodiil
4. Hammerfell
5. High Rock
6. Valenwood
7. Elsweyr
8. Black Marsh
9. Summerset Isles

The catalogue is a checklist for discovery, not a claim that the extractor
has independently found all nine. The audit reports which names have
evidence-backed candidates, which are still missing, and which candidates
fall outside the expected list. This also helps flag errors such as a region
being incorrectly labelled as a province.

## Province extraction

The full-dump extractor now checks for explicit phrasings such as
`Skyrim is one of the nine provinces of Tamriel`. It uses the reference list
to target candidate names, but only emits a candidate when the source sentence
contains a matching province/Tamriel context. Evidence is retained.

Inspect current discovery coverage with:\n\n```bash\npython -m bottom_up.province_catalog\n```\n\nThe report separates discovered provinces, missing names and unexpected candidates.\n\nAfter changing extraction rules, rerun the analysis stage for the imported
dump so existing pages are re-analysed:

```bash
python -m bottom_up.run_full_pipeline --skip-import
```

## Sentence-pattern discovery

The implementation is in `pattern_discovery.py`. It uses longest-common-
subsequence alignment, allowing multi-word values such as `High Rock` and
variables at the beginning, middle or end of sentences.

## Genetic relationship-classification demo

`genetic_relationship_classifier.py` is a small, separate experiment that
classifies a sentence as `province`, `lives in`, `located in`, or `other`. It
does not replace or change the full-dump extraction pipeline.

A genetic algorithm (GA) is a search method inspired by natural selection. It
starts with a population of candidate answers, keeps better candidates, and
combines and changes them over several generations. In this example:

1. A sentence is converted into simple yes/no features, such as whether it
   contains `province`, `lives in`, or `located in`.
2. A chromosome is a list of numerical weights. Each relationship label has
   one weight per feature, plus a bias weight.
3. Fitness is the fraction of labelled training sentences the weights classify
   correctly.
4. Tournament selection chooses stronger chromosomes as parents. Crossover
   takes each child's weight from one of its two parents. Mutation randomly
   adjusts some weights.
5. The algorithm repeats this process and keeps the best chromosome found.

Run the training and held-out evaluation from the repository root:

```bash
python -m bottom_up.genetic_relationship_classifier
```

The random seed defaults to `7`; choose another seed or tune the run size with
these options:

```bash
python -m bottom_up.genetic_relationship_classifier --seed 23 --population-size 60 --generations 80
```

Add `--visualize` to see best, average and worst fitness and the best
chromosome's feature weights at every generation. The command also prints a
text fitness chart, shows the final evolved chromosome, and prompts for a
sentence to classify with scores for all four labels:

```bash
python -m bottom_up.genetic_relationship_classifier --visualize --seed 7
```

Run the focused automated tests with:

```bash
python -m unittest tests.test_genetic_relationship_classifier -v
```

The command reports the best training fitness, the evolved weights, and
held-out accuracy and confusion matrices for both the GA and a simple
keyword-rule baseline. In each confusion matrix, rows are the correct labels
and columns are the predicted labels; values on the diagonal are correct
predictions.

The examples are a small, hand-labelled demonstration, not a sample that
represents the entire UESP dump. The test sentences are kept separate from
training and are used only for the final evaluation. The feature list is
hand-designed, so the GA learns weights for these signals; it does not learn
language or discover new relationships by itself. Results on this tiny test
set do not establish production accuracy. Possible next steps are collecting
more independently labelled examples, adding carefully chosen features, and
evaluating across several train/test splits.

### Combined bottom-up and GA prototype

`genetic_candidate_pipeline.py` connects the phrase miner to the classifier:
it mines sentence examples with their candidate phrase, subject, object, and
source page, then attaches a GA prediction and raw class scores to each
example. Run it against the default bounded UESP sample with:

```bash
python -m bottom_up.genetic_candidate_pipeline --sample-size 5000
```

The GA still trains only on its small hand-labelled examples; the mined
candidates are inputs to classify, not new training labels. Predictions are
experimental and do not alter the full-dump pipeline, database, or knowledge
base. The underlying feature set is narrow, so review predictions against
their retained source evidence before using them.

### Manual exploratory tests

The following are manually conducted exploratory tests using sentences
entered through the interactive CLI. They are not part of the fixed
held-out test set and are not formal evaluation results.

| Input sentence | Predicted class | Expected class | Result |
| --- | --- | --- | --- |
| She lives in Whiterun. | lives in | lives in | Correct |
| He was born in Solitude. | province | other / unknown relationship | Incorrect |
| The ruins are located in Skyrim. | located in | located in | Correct |
| The sword is made of steel. | province | other | Incorrect |

Observed raw classification scores:

| Input sentence | province | lives in | located in | other |
| --- | ---: | ---: | ---: | ---: |
| She lives in Whiterun. | +0.745 | +2.595 | -0.098 | +0.377 |
| He was born in Solitude. | +0.922 | +0.595 | -0.147 | +0.855 |
| The ruins are located in Skyrim. | +0.272 | +0.516 | +1.255 | +0.363 |
| The sword is made of steel. | +0.922 | +0.595 | -0.147 | +0.855 |

These are raw weighted scores, not probabilities or measures of semantic
understanding. The predicted class is whichever class has the highest score.

### Why two different sentences receive identical scores

The feature extractor in `genetic_relationship_classifier.py` only checks
for these case-insensitive patterns: `province`/`provinces`, `lives in`,
`located in`, `native to`, `capital of`, and `founded in`. It adds a `bias`
feature that is always `1`. It does not record arbitrary words, names, or
word order beyond those patterns.

Neither “He was born in Solitude.” nor “The sword is made of steel.” contains
any of the six patterns. Both therefore produce the same feature vector, in
the feature order `(province_word, lives_in_phrase, located_in_phrase,
native_to_phrase, capital_of_phrase, founded_in_phrase, bias)`:

```text
(0, 0, 0, 0, 0, 0, 1)
```

Words such as `born`, `made of`, `Solitude`, and `steel` are not represented
by current features. The single word `in` does not activate a feature either;
it only matters as part of the specific `lives in` or `located in` patterns.
Since both vectors contain only the bias, each class score is just its learned
bias weight. For the supplied scores, `province` has the highest bias score
(+0.922), so both sentences are classified as `province`. This shows that the
current feature design is too limited to distinguish these examples. No
classifier behavior or weights have been changed as part of recording this
observation.

### Current testing stage

The classifier is currently being tried on manually entered sentence
snippets, before any application to actual Tamriel wiki data. These are three
different stages:

- **Exploratory manual testing:** a person chooses an input and inspects the
  prediction and scores. It helps reveal surprising behavior, but these
  examples are not a controlled or representative accuracy measurement.
- **Formal held-out evaluation:** the CLI evaluates the fixed `TEST_EXAMPLES`
  separately from `TRAINING_EXAMPLES` and reports accuracy and a confusion
  matrix. This is a repeatable check on a small, hand-labelled set, not the
  manual tests above and not evidence of accuracy across the wiki.
- **Applying it to real wiki data:** this has not been done by this
  classifier. It would require preparing and labelling representative wiki
  sentence snippets, keeping training and evaluation data separate, and
  measuring results on that data. The current interactive demo does not load
  pages from the full-dump pipeline.

For a viva walkthrough: first the program makes random weight sets; next it
scores them against labelled training sentences; then it selects the
stronger sets, crosses their weights and mutates a few; after several
generations it keeps the best set and tests it on sentences it never trained
on. The baseline uses fixed keyword rules, so its score shows how the evolved
weights compare with a simple non-evolving approach.

## Candidate relationship phrase discovery

The read-only `relationship_phrase_discovery.py` experiment mines possible
subject–phrase–object patterns from the dated UESP export. Run it from the
repository root:

```bash
python -m bottom_up.relationship_phrase_discovery --sample-size 5000 --max-pages-read 50000
```

It is pinned to
`data/raw/uespwiki-2026-11-29-current.xml.bz2` rather than the configurable
general dump selector. The default sample is 5,000 content pages, with a hard
cap of 50,000 XML page records. It includes the main namespace and custom
article namespaces, excludes paired talk and infrastructure namespaces, and
reports the actual namespace distribution. The older 11 October dump is not
selected; the report records whether any other XML dump was present.

The report is written to
`docs/reports/uesp-relationship-phrases-2026-11-29.md`. Its ranking is based
on observed phrase frequency, not confidence. Capitalization and simple
verb-like cues only suggest possible entities and relationships; candidate
phrases and examples need human review. The analysis does not modify the XML,
full-dump pipeline, GA classifier, database, or knowledge base.

The default 5,000-content-page sample read 8,327 XML page records in 22.15
seconds. It produced 29,832 candidate observations across 22,667 phrase
variants. See the generated report for the actual candidate counts, examples,
existing-relationship comparisons, and sampling limitations.

## Candidate relationship family analysis

The second-stage `relationship_family_analysis.py` groups a reviewed shortlist
of phrases from the same bounded 29 November sample. Run it from the repository
root:

```bash
python -m bottom_up.relationship_family_analysis --sample-size 5000 --max-pages-read 50000
```

It reports family observation counts, case-insensitively deduplicated
subject/object pairs, and examples retained by the first-stage extractor.
Families are curated from example evidence; frequency is not confidence, and
unreviewed phrases are left ungrouped. The GA and extraction pipeline are not
modified. See `docs/reports/uesp-relationship-families-2026-11-29.md`.

## Provisional labelled GA dataset

Build a provenance-rich, bounded dataset from the same dump sample:

```bash
python -m bottom_up.labelled_dataset_builder --sample-size 5000 --max-pages-read 50000 --seed 7
```

The command writes separate train/test JSONL files and a manual-review queue
under `data/samples/`, plus
`docs/reports/uesp-ga-labelled-dataset-2026-11-29.md`. Labels are provisional
exact-phrase annotations; check each source page before using the data to train
the GA. Grouped splitting keeps repeated pairs and normalized sentence
templates together. The family-specific labels intentionally extend beyond
the current GA's four labels, so the dataset is not directly consumable by the
current classifier.

The UESP-derived sentences retain source page/dump attribution and are marked
CC BY-SA 2.5 in the records. Review `ATTRIBUTION.md` and UESP's content-specific
notices before redistributing.

## Full UESP workflow

Keep the original UESP XML dump under `data/raw/` (not committed to Git).
Run:

```bash
python -m bottom_up.run_full_pipeline
```

If the dump is already imported:

```bash
python -m bottom_up.run_full_pipeline --skip-import
```

## Tests

Run all automated tests from the repository root:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```
