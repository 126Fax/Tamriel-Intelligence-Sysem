"""A small genetic-algorithm demo for classifying relationship sentences."""

import argparse
import math
import random
import re


LABELS = ("province", "lives in", "located in", "other")
FEATURE_NAMES = (
    "province_word",
    "lives_in_phrase",
    "located_in_phrase",
    "native_to_phrase",
    "capital_of_phrase",
    "founded_in_phrase",
    "bias",
)
FEATURE_PATTERNS = (
    re.compile(r"\bprovinces?\b", re.IGNORECASE),
    re.compile(r"\blives?\s+in\b", re.IGNORECASE),
    re.compile(r"\blocated\s+in\b", re.IGNORECASE),
    re.compile(r"\bnative\s+to\b", re.IGNORECASE),
    re.compile(r"\bcapital\s+of\b", re.IGNORECASE),
    re.compile(r"\bfounded\s+in\b", re.IGNORECASE),
)

# These hand-labelled examples are deliberately separate: the GA only sees
# TRAINING_EXAMPLES when it calculates fitness.
TRAINING_EXAMPLES = (
    ("Skyrim is a province of the Empire.", "province"),
    ("Morrowind is one of the provinces of Tamriel.", "province"),
    ("The province of Cyrodiil is part of Tamriel.", "province"),
    ("Dragons live in Skyrim.", "lives in"),
    ("Frost trolls live in the mountains.", "lives in"),
    ("The Nords live in Skyrim.", "lives in"),
    ("The College is located in Winterhold.", "located in"),
    ("Bravil is located in Nibenay Valley.", "located in"),
    ("The shrine is located in the forest.", "located in"),
    ("Khajiit are native to Elsweyr.", "other"),
    ("White-Gold Tower is the capital of Cyrodiil.", "other"),
    ("The settlement was founded in the First Era.", "other"),
)

TEST_EXAMPLES = (
    ("High Rock is a province of Tamriel.", "province"),
    ("Black Marsh is among the provinces of the Empire.", "province"),
    ("Wolves live in the Jerall Mountains.", "lives in"),
    ("Vampires live in caves near the city.", "lives in"),
    ("Vivec City is located in Vvardenfell.", "located in"),
    ("The Shrine of Azura is located in the hills.", "located in"),
    ("Bosmer are native to Valenwood.", "other"),
    ("Solitude was founded in the First Era.", "other"),
)

_CLASS_INDEX = {label: index for index, label in enumerate(LABELS)}
_FEATURE_COUNT = len(FEATURE_NAMES)
_CHROMOSOME_LENGTH = len(LABELS) * _FEATURE_COUNT


def _validate_examples(examples):
    if examples is None:
        raise ValueError("examples must not be missing.")

    try:
        validated = list(examples)
    except TypeError as error:
        raise ValueError("examples must be an iterable of (sentence, label) pairs.") from error

    if not validated:
        raise ValueError("examples must contain at least one labelled sentence.")

    for example in validated:
        if not isinstance(example, (tuple, list)) or len(example) != 2:
            raise ValueError("each example must be a (sentence, label) pair.")
        sentence, label = example
        if not isinstance(sentence, str) or not sentence.strip():
            raise ValueError("each example must contain a non-empty sentence.")
        if not isinstance(label, str) or label not in _CLASS_INDEX:
            raise ValueError(f"unknown relationship label: {label!r}")

    return validated


def extract_features(sentence):
    """Convert a sentence into simple, explainable binary keyword features."""
    if not isinstance(sentence, str) or not sentence.strip():
        raise ValueError("sentence must be a non-empty string.")

    features = [
        float(bool(pattern.search(sentence)))
        for pattern in FEATURE_PATTERNS
    ]
    features.append(1.0)
    return tuple(features)


class GeneticRelationshipClassifier:
    """Learn multiclass feature weights using selection, crossover and mutation."""

    def __init__(
        self,
        population_size=40,
        generations=50,
        mutation_rate=0.1,
        seed=7,
        elite_count=2,
        tournament_size=3,
    ):
        if not isinstance(population_size, int) or population_size < 2:
            raise ValueError("population_size must be an integer of at least 2.")
        if not isinstance(generations, int) or generations < 1:
            raise ValueError("generations must be a positive integer.")
        if not isinstance(mutation_rate, (int, float)) or not 0 <= mutation_rate <= 1:
            raise ValueError("mutation_rate must be between 0 and 1.")
        if not isinstance(elite_count, int) or not 1 <= elite_count < population_size:
            raise ValueError("elite_count must be between 1 and population_size - 1.")
        if not isinstance(tournament_size, int) or not 1 <= tournament_size <= population_size:
            raise ValueError("tournament_size must be between 1 and population_size.")

        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = float(mutation_rate)
        self.elite_count = elite_count
        self.tournament_size = tournament_size
        self.random = random.Random(seed)
        self.population = []
        self.best_chromosome = None
        self.best_fitness = None
        self.fitness_history = []
        self.generation_history = []

    def initialize_population(self):
        """Create random chromosomes; each gene is one label-feature weight."""
        return [
            [self.random.uniform(-1.0, 1.0) for _ in range(_CHROMOSOME_LENGTH)]
            for _ in range(self.population_size)
        ]

    @staticmethod
    def _validate_chromosome(chromosome):
        if not isinstance(chromosome, (tuple, list)) or len(chromosome) != _CHROMOSOME_LENGTH:
            raise ValueError(
                f"chromosome must contain exactly {_CHROMOSOME_LENGTH} numeric weights."
            )
        if any(
            not isinstance(weight, (int, float)) or not math.isfinite(weight)
            for weight in chromosome
        ):
            raise ValueError("chromosome weights must be finite numbers.")
        return list(chromosome)

    @staticmethod
    def _scores_for_features(features, chromosome):
        scores = {}
        for class_index in range(len(LABELS)):
            start = class_index * _FEATURE_COUNT
            weights = chromosome[start : start + _FEATURE_COUNT]
            scores[LABELS[class_index]] = sum(
                weight * feature for weight, feature in zip(weights, features)
            )
        return scores

    @classmethod
    def _predict_features(cls, features, chromosome):
        scores = cls._scores_for_features(features, chromosome)
        return max(LABELS, key=scores.__getitem__)

    def fitness(self, chromosome, examples):
        """Return the proportion of labelled examples classified correctly."""
        chromosome = self._validate_chromosome(chromosome)
        examples = _validate_examples(examples)
        correct = sum(
            self._predict_features(extract_features(sentence), chromosome) == label
            for sentence, label in examples
        )
        return correct / len(examples)

    def select_parent(self, population, fitnesses):
        """Choose the fittest candidate from a randomly sampled tournament."""
        if len(population) != len(fitnesses) or not population:
            raise ValueError("population and fitnesses must have the same non-zero length.")
        contestants = self.random.sample(
            range(len(population)), min(self.tournament_size, len(population))
        )
        winner = max(contestants, key=fitnesses.__getitem__)
        return population[winner]

    def crossover(self, first_parent, second_parent):
        """Make one child by choosing each weight from either parent."""
        first_parent = self._validate_chromosome(first_parent)
        second_parent = self._validate_chromosome(second_parent)
        return [
            self.random.choice((first, second))
            for first, second in zip(first_parent, second_parent)
        ]

    def mutate(self, chromosome):
        """Return a chromosome with selected weights randomly adjusted."""
        child = self._validate_chromosome(chromosome)
        for index in range(len(child)):
            if self.random.random() < self.mutation_rate:
                child[index] = max(
                    -2.0,
                    min(2.0, child[index] + self.random.uniform(-0.5, 0.5)),
                )
        return child

    def fit(self, examples, progress_callback=None):
        """Evolve a population and retain its best training chromosome."""
        examples = _validate_examples(examples)
        self.population = self.initialize_population()
        self.best_chromosome = None
        self.best_fitness = -1.0
        self.fitness_history = []
        self.generation_history = []

        for generation in range(self.generations):
            scores = [self.fitness(candidate, examples) for candidate in self.population]
            best_index = scores.index(max(scores))
            generation_best = scores[best_index]
            generation_chromosome = list(self.population[best_index])
            self.fitness_history.append(generation_best)
            generation_result = {
                "generation": generation + 1,
                "best_fitness": generation_best,
                "average_fitness": sum(scores) / len(scores),
                "worst_fitness": min(scores),
                "best_chromosome": generation_chromosome,
            }
            self.generation_history.append(generation_result)
            if progress_callback is not None:
                progress_callback(generation_result)

            if generation_best > self.best_fitness:
                self.best_fitness = generation_best
                self.best_chromosome = generation_chromosome

            if generation == self.generations - 1:
                break

            ranked_indices = sorted(
                range(len(scores)), key=scores.__getitem__, reverse=True
            )
            next_population = [
                list(self.population[index])
                for index in ranked_indices[: self.elite_count]
            ]
            while len(next_population) < self.population_size:
                first_parent = self.select_parent(self.population, scores)
                second_parent = self.select_parent(self.population, scores)
                child = self.crossover(first_parent, second_parent)
                next_population.append(self.mutate(child))
            self.population = next_population

        return list(self.best_chromosome)

    def predict(self, sentence):
        """Classify one sentence after fit() has been called."""
        scores = self.class_scores(sentence)
        return max(LABELS, key=scores.__getitem__)

    def class_scores(self, sentence):
        """Return the evolved raw score for every class for one sentence."""
        if self.best_chromosome is None:
            raise RuntimeError("classifier has not been trained; call fit() first.")
        features = extract_features(sentence)
        return self._scores_for_features(features, self.best_chromosome)


def rule_based_predict(sentence):
    """A transparent, non-evolving baseline using the same input features."""
    features = extract_features(sentence)
    rules = (
        (0, "province"),
        (1, "lives in"),
        (2, "located in"),
    )
    for feature_index, label in rules:
        if features[feature_index]:
            return label
    return "other"


def evaluate(predictor, examples):
    """Return accuracy and an actual-row/predicted-column confusion matrix."""
    examples = _validate_examples(examples)
    matrix = {
        actual: {predicted: 0 for predicted in LABELS}
        for actual in LABELS
    }
    correct = 0
    for sentence, actual in examples:
        predicted = predictor(sentence)
        if predicted not in _CLASS_INDEX:
            raise ValueError(f"predictor returned unknown label: {predicted!r}")
        matrix[actual][predicted] += 1
        correct += predicted == actual
    return {"accuracy": correct / len(examples), "confusion_matrix": matrix}


def _print_evaluation(name, result):
    print(f"\n{name} held-out accuracy: {result['accuracy']:.1%}")
    print("Confusion matrix (rows: actual, columns: predicted):")
    print(" " * 13 + " ".join(f"{label:>12}" for label in LABELS))
    for actual in LABELS:
        counts = " ".join(
            f"{result['confusion_matrix'][actual][predicted]:>12}"
            for predicted in LABELS
        )
        print(f"{actual:>12}  {counts}")


def _print_chromosome(chromosome, indent="  "):
    for class_index, label in enumerate(LABELS):
        start = class_index * _FEATURE_COUNT
        weights = chromosome[start : start + _FEATURE_COUNT]
        formatted_weights = ", ".join(
            f"{name}={weight:+.2f}"
            for name, weight in zip(FEATURE_NAMES, weights)
        )
        print(f"{indent}{label}: {formatted_weights}")


def _print_generation_progress(result, total_generations):
    print(
        f"Generation {result['generation']:>2}/{total_generations}: "
        f"best={result['best_fitness']:.1%}, "
        f"average={result['average_fitness']:.1%}, "
        f"worst={result['worst_fitness']:.1%}"
    )
    print("  Best chromosome feature weights:")
    _print_chromosome(result["best_chromosome"], indent="    ")


def _print_fitness_chart(generation_history):
    print("\nBest fitness by generation (each # is about 3.3%):")
    for result in generation_history:
        bar = "#" * round(result["best_fitness"] * 30)
        print(
            f"  {result['generation']:>2}: {bar:<30} "
            f"{result['best_fitness']:.1%}"
        )


def _classify_manual_sentence(classifier):
    try:
        sentence = input("\nEnter a sentence to classify: ")
    except EOFError:
        print("\nNo input received; interactive classification skipped.")
        return
    if not sentence.strip():
        print("No sentence entered; interactive classification skipped.")
        return

    scores = classifier.class_scores(sentence)
    prediction = max(LABELS, key=scores.__getitem__)
    print(f"Predicted relationship: {prediction}")
    print("Classification scores:")
    for label in LABELS:
        print(f"  {label:<12} {scores[label]:+.3f}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Train and test a small genetic relationship classifier."
    )
    parser.add_argument("--seed", type=int, default=7, help="random seed (default: 7)")
    parser.add_argument(
        "--population-size", type=int, default=40, help="candidate solutions per generation"
    )
    parser.add_argument(
        "--generations", type=int, default=50, help="number of evolution rounds"
    )
    parser.add_argument(
        "--visualize",
        action="store_true",
        help="print generation statistics and classify a sentence interactively",
    )
    args = parser.parse_args(argv)

    if {sentence for sentence, _ in TRAINING_EXAMPLES} & {
        sentence for sentence, _ in TEST_EXAMPLES
    }:
        parser.error("training and test sentences must be separate.")

    try:
        classifier = GeneticRelationshipClassifier(
            population_size=args.population_size,
            generations=args.generations,
            seed=args.seed,
        )
        progress_callback = None
        if args.visualize:
            print("Genetic algorithm evolution:")

            def progress_callback(result):
                _print_generation_progress(result, args.generations)

        classifier.fit(TRAINING_EXAMPLES, progress_callback=progress_callback)
    except ValueError as error:
        parser.error(str(error))

    print(
        f"Hand-labelled examples: {len(TRAINING_EXAMPLES)} training, "
        f"{len(TEST_EXAMPLES)} held-out test"
    )
    print(f"Random seed: {args.seed}")
    print(
        "Best training fitness: "
        f"{classifier.best_fitness:.1%} "
        f"(generation 1: {classifier.fitness_history[0]:.1%}, "
        f"generation {args.generations}: {classifier.fitness_history[-1]:.1%})"
    )
    if args.visualize:
        _print_fitness_chart(classifier.generation_history)
        print("\nFinal evolved chromosome (best training candidate):")
    else:
        print("\nEvolved feature weights by label:")
    _print_chromosome(classifier.best_chromosome)

    _print_evaluation(
        "Rule-based baseline", evaluate(rule_based_predict, TEST_EXAMPLES)
    )
    _print_evaluation(
        "Genetic algorithm", evaluate(classifier.predict, TEST_EXAMPLES)
    )
    if args.visualize:
        _classify_manual_sentence(classifier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
