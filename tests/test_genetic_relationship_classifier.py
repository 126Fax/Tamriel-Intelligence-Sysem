import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from bottom_up.genetic_relationship_classifier import (
    FEATURE_NAMES,
    LABELS,
    TEST_EXAMPLES,
    TRAINING_EXAMPLES,
    GeneticRelationshipClassifier,
    evaluate,
    extract_features,
    main,
    rule_based_predict,
)
from bottom_up.genetic_candidate_pipeline import classify_discovered_candidates
from bottom_up.relationship_phrase_discovery import analyse_pages


class GeneticRelationshipClassifierTests(unittest.TestCase):
    def make_classifier(self, **overrides):
        settings = {
            "population_size": 12,
            "generations": 8,
            "seed": 17,
        }
        settings.update(overrides)
        return GeneticRelationshipClassifier(**settings)

    def test_population_initialisation_creates_numeric_chromosomes(self):
        classifier = self.make_classifier(population_size=5)

        population = classifier.initialize_population()

        self.assertEqual(len(population), 5)
        self.assertTrue(all(len(chromosome) == len(LABELS) * len(FEATURE_NAMES)
                            for chromosome in population))
        self.assertTrue(all(
            -1.0 <= weight <= 1.0
            for chromosome in population
            for weight in chromosome
        ))

    def test_fitness_measures_correct_classifications(self):
        classifier = self.make_classifier()
        chromosome = [0.0] * (len(LABELS) * len(FEATURE_NAMES))
        province_feature = FEATURE_NAMES.index("province_word")
        chromosome[province_feature] = 1.0

        fitness = classifier.fitness(
            chromosome, [("Skyrim is a province of Tamriel.", "province")]
        )

        self.assertEqual(fitness, 1.0)

    def test_selection_picks_the_best_in_a_full_population_tournament(self):
        classifier = self.make_classifier(tournament_size=4)
        population = [[float(index)] for index in range(4)]

        selected = classifier.select_parent(population, [0.1, 0.4, 0.7, 1.0])

        self.assertEqual(selected, population[3])

    def test_crossover_inherits_each_weight_from_a_parent(self):
        classifier = self.make_classifier()
        first = [0.0] * (len(LABELS) * len(FEATURE_NAMES))
        second = [1.0] * len(first)

        child = classifier.crossover(first, second)

        self.assertTrue(all(weight in (0.0, 1.0) for weight in child))
        self.assertIn(0.0, child)
        self.assertIn(1.0, child)

    def test_mutation_adjusts_weights_without_exceeding_limits(self):
        classifier = self.make_classifier(mutation_rate=1.0)
        chromosome = [0.0] * (len(LABELS) * len(FEATURE_NAMES))

        mutated = classifier.mutate(chromosome)

        self.assertNotEqual(mutated, chromosome)
        self.assertTrue(all(-2.0 <= weight <= 2.0 for weight in mutated))

    def test_evolution_keeps_best_fitness_and_returns_a_chromosome(self):
        classifier = self.make_classifier(generations=10)

        best = classifier.fit(TRAINING_EXAMPLES)

        self.assertEqual(len(classifier.fitness_history), 10)
        self.assertEqual(len(best), len(LABELS) * len(FEATURE_NAMES))
        self.assertGreaterEqual(classifier.fitness_history[-1],
                                classifier.fitness_history[0])
        self.assertEqual(classifier.fitness(best, TRAINING_EXAMPLES),
                         classifier.best_fitness)
        for result in classifier.generation_history:
            self.assertLessEqual(result["worst_fitness"], result["average_fitness"])
            self.assertLessEqual(result["average_fitness"], result["best_fitness"])
            self.assertEqual(len(result["best_chromosome"]), len(best))

    def test_classifier_predicts_held_out_examples_and_reports_confusion(self):
        classifier = self.make_classifier(
            population_size=40, generations=50, seed=7
        )
        classifier.fit(TRAINING_EXAMPLES)

        result = evaluate(classifier.predict, TEST_EXAMPLES)
        scores = classifier.class_scores(TEST_EXAMPLES[0][0])

        self.assertEqual(result["accuracy"], 1.0)
        self.assertEqual(tuple(scores), LABELS)
        self.assertEqual(classifier.predict(TEST_EXAMPLES[0][0]),
                         max(LABELS, key=scores.__getitem__))
        self.assertEqual(
            sum(sum(row.values()) for row in result["confusion_matrix"].values()),
            len(TEST_EXAMPLES),
        )
        self.assertIn(rule_based_predict(TEST_EXAMPLES[0][0]), LABELS)

    def test_visualization_prints_progress_and_scores_manual_sentence(self):
        output = StringIO()
        with patch("builtins.input", return_value="Dragons live in Skyrim."):
            with redirect_stdout(output):
                main([
                    "--visualize",
                    "--seed", "7",
                    "--population-size", "4",
                    "--generations", "2",
                ])

        report = output.getvalue()
        self.assertIn("Generation  1/2", report)
        self.assertIn("best=", report)
        self.assertIn("average=", report)
        self.assertIn("worst=", report)
        self.assertIn("Best fitness by generation", report)
        self.assertIn("Final evolved chromosome", report)
        self.assertIn("Predicted relationship: lives in", report)
        for label in LABELS:
            self.assertIn(f"{label:<12}", report)

    def test_seed_reproduces_the_same_evolved_chromosome(self):
        first = self.make_classifier(seed=23).fit(TRAINING_EXAMPLES)
        second = self.make_classifier(seed=23).fit(TRAINING_EXAMPLES)

        self.assertEqual(first, second)

    def test_training_and_test_sentences_do_not_overlap(self):
        training_sentences = {sentence for sentence, _ in TRAINING_EXAMPLES}
        test_sentences = {sentence for sentence, _ in TEST_EXAMPLES}

        self.assertFalse(training_sentences & test_sentences)

    def test_ga_classifies_bottom_up_candidates_and_preserves_source_evidence(self):
        discovery = analyse_pages(
            [
                {
                    "namespace": "0",
                    "title": "Skyrim",
                    "text": "Skyrim is a province of the Empire.",
                },
                {
                    "namespace": "0",
                    "title": "Dragons",
                    "text": "Dragons live in Skyrim.",
                },
                {
                    "namespace": "0",
                    "title": "College",
                    "text": "The College is located in Winterhold.",
                },
            ],
            sample_size=3,
        )

        result = classify_discovered_candidates(discovery)
        examples_by_sentence = {
            example["sentence"]: (candidate, example)
            for candidate in result["candidates"]
            for example in candidate["examples"]
        }

        for sentence, expected_label in (
            ("Skyrim is a province of the Empire.", "province"),
            ("Dragons live in Skyrim.", "lives in"),
            ("The College is located in Winterhold.", "located in"),
        ):
            candidate, example = examples_by_sentence[sentence]
            self.assertEqual(example["ga_prediction"], expected_label)
            self.assertEqual(max(example["ga_scores"], key=example["ga_scores"].get),
                             expected_label)
            self.assertIn(candidate["phrase"], sentence.casefold())
            self.assertIn("page", example)
            self.assertIn("subject", example)
            self.assertIn("object", example)

        self.assertIn("known_relationships", result["candidates"][0])
        self.assertNotIn("ga_prediction", discovery["candidates"][0]["examples"][0])

    def test_invalid_or_missing_input_is_reported(self):
        classifier = self.make_classifier()

        with self.assertRaises(ValueError):
            extract_features("")
        with self.assertRaises(ValueError):
            extract_features(None)
        with self.assertRaises(ValueError):
            classifier.fit([])
        with self.assertRaises(ValueError):
            classifier.fit(None)
        with self.assertRaises(ValueError):
            classifier.fit([("A page.", "unknown")])
        with self.assertRaises(ValueError):
            self.make_classifier(population_size=1)
        with self.assertRaises(RuntimeError):
            classifier.predict("Dragons live in Skyrim.")


if __name__ == "__main__":
    unittest.main()
