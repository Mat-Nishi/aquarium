from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pytest

from aquarium.brain import random_genomes
from aquarium.config import load_species, load_world_config
from aquarium.evolution import Breeding, Trials, next_generation, score, select
from aquarium.simulation import FISH_BRAIN, simulate

WORLD = load_world_config()
MINNOW = load_species()["minnow"]


def food_chaser():
    hidden_weights = np.zeros((FISH_BRAIN.hidden, FISH_BRAIN.inputs))
    hidden_weights[0, :5] = [-2, -1, 0, 1, 2]  # food seen from left to right
    output_weights = np.zeros((FISH_BRAIN.outputs, FISH_BRAIN.hidden))
    output_weights[0, 0] = 3  # turn
    hidden_biases = np.zeros(FISH_BRAIN.hidden)
    output_biases = np.zeros(FISH_BRAIN.outputs)
    return np.concatenate(
        [hidden_weights.ravel(), hidden_biases, output_weights.ravel(), output_biases]
    )


def test_simulation_is_reproducible():
    genomes = random_genomes(FISH_BRAIN, (2, 5), np.random.default_rng(0))

    first = simulate(genomes, MINNOW, WORLD, 100, np.random.default_rng(1))
    second = simulate(genomes, MINNOW, WORLD, 100, np.random.default_rng(1))

    assert first.meals.shape == (2, 5)
    np.testing.assert_array_equal(first.meals, second.meals)
    np.testing.assert_array_equal(first.survival, second.survival)


def test_survival_is_the_fraction_of_time_alive():
    genomes = np.zeros((1, 1, FISH_BRAIN.genome_size))

    brief = simulate(genomes, MINNOW, WORLD, 10, np.random.default_rng(0))

    assert brief.survival == pytest.approx(1)


def test_food_chasers_score_higher_than_random_fish():
    population = random_genomes(FISH_BRAIN, (20,), np.random.default_rng(0))
    population[::2] = food_chaser()

    fitness = score(
        population, MINNOW, WORLD, Trials(repeats=4, steps=600), np.random.default_rng(1)
    )

    assert fitness.shape == (20,)
    assert fitness[::2].min() > np.median(fitness[1::2])
    assert fitness[::2].mean() > 2 * fitness[1::2].mean()


def test_parallel_scoring_matches_serial_scoring():
    population = random_genomes(FISH_BRAIN, (40,), np.random.default_rng(0))
    trials = Trials(repeats=2, steps=50, tanks_per_batch=3)

    serial = score(population, MINNOW, WORLD, trials, np.random.default_rng(1))
    with ProcessPoolExecutor(2) as executor:
        parallel = score(population, MINNOW, WORLD, trials, np.random.default_rng(1), executor)

    np.testing.assert_array_equal(serial, parallel)


def test_population_must_fill_every_tank():
    population = np.zeros((15, FISH_BRAIN.genome_size))

    with pytest.raises(ValueError, match="15 fish"):
        score(population, MINNOW, WORLD, Trials(), np.random.default_rng(0))


def test_elites_survive_unchanged():
    rng = np.random.default_rng(0)
    population = rng.normal(size=(20, 6))
    fitness = rng.permutation(20).astype(float)

    children = next_generation(population, fitness, Breeding(elites=3), rng)

    assert children.shape == population.shape
    best_first = population[np.argsort(-fitness)]
    np.testing.assert_array_equal(children[:3], best_first[:3])


def test_children_are_slightly_changed_copies_of_one_parent():
    population = np.arange(20.0)[:, None] * np.full(500, 100.0)
    breeding = Breeding(elites=0, mutation_size=0.1)

    children = next_generation(population, np.arange(20.0), breeding, np.random.default_rng(0))

    parents = population[np.round(children[:, 0] / 100).astype(int)]
    assert (children - parents).std() == pytest.approx(0.1, rel=0.05)


def test_selection_favours_fit_parents_but_gives_others_a_chance():
    fitness = np.arange(100.0)

    chosen = select(fitness, 10_000, Breeding(tournament_size=5), np.random.default_rng(0))

    assert (chosen >= 80).mean() == pytest.approx(1 - 0.8**5, abs=0.02)
    assert (chosen < 50).any()
