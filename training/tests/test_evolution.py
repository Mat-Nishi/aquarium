import numpy as np
import pytest

from aquarium.brain import random_genomes
from aquarium.config import load_species, load_world_config
from aquarium.evolution import Trials, score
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


def test_population_must_fill_every_tank():
    population = np.zeros((15, FISH_BRAIN.genome_size))

    with pytest.raises(ValueError, match="15 fish"):
        score(population, MINNOW, WORLD, Trials(), np.random.default_rng(0))
