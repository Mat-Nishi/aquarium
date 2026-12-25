import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pytest

from aquarium.brain import random_genomes
from aquarium.coevolution import (
    CoevolutionRun,
    Ecosystem,
    coevolve,
    score_ecosystem,
    simulate_ecosystem,
)
from aquarium.config import load_ecosystem_rules, load_species, load_world_config
from aquarium.simulation import FISH_BRAIN

WORLD = load_world_config()
SPECIES = load_species()
RULES = load_ecosystem_rules()
SMALL = Ecosystem(
    counts={"minnow": 4, "barracuda": 1, "catfish": 2},
    populations={"minnow": 8, "barracuda": 2, "catfish": 4},
    repeats=2,
    steps=40,
    tanks_per_batch=3,
)


def populations(seed=0):
    rng = np.random.default_rng(seed)
    return {
        name: random_genomes(FISH_BRAIN, (size,), rng) for name, size in SMALL.populations.items()
    }


def test_populations_must_fill_the_same_number_of_tanks():
    assert SMALL.tank_count() == 4
    with pytest.raises(ValueError, match="same number of tanks"):
        Ecosystem(populations={"minnow": 200, "barracuda": 30, "catfish": 60}).tank_count()


def test_ecosystem_simulation_is_reproducible():
    genomes = {
        name: random_genomes(FISH_BRAIN, (3, count), np.random.default_rng(1))
        for name, count in SMALL.counts.items()
    }

    first = simulate_ecosystem(genomes, SPECIES, WORLD, RULES, 30, np.random.default_rng(2))
    second = simulate_ecosystem(genomes, SPECIES, WORLD, RULES, 30, np.random.default_rng(2))

    for name, count in SMALL.counts.items():
        assert first[name].meals.shape == (3, count)
        np.testing.assert_array_equal(first[name].meals, second[name].meals)
        np.testing.assert_array_equal(first[name].survival, second[name].survival)


def test_parallel_scoring_matches_serial_scoring():
    serial = score_ecosystem(populations(), SPECIES, WORLD, RULES, SMALL, np.random.default_rng(3))
    with ProcessPoolExecutor(2) as executor:
        parallel = score_ecosystem(
            populations(), SPECIES, WORLD, RULES, SMALL, np.random.default_rng(3), executor
        )

    for name, size in SMALL.populations.items():
        assert serial[name].shape == (size,)
        np.testing.assert_array_equal(serial[name], parallel[name])


def test_coevolution_saves_every_species(tmp_path):
    run = CoevolutionRun(generations=2, checkpoint_every=1, ecosystem=SMALL)

    coevolve(run, SPECIES, WORLD, RULES, tmp_path / "run")

    with open(tmp_path / "run" / "history.csv") as history:
        rows = list(csv.DictReader(history))
    assert len(rows) == 3
    assert {"minnow_mean", "barracuda_best", "catfish_mean"} <= rows[0].keys()
    saved = np.load(tmp_path / "run" / "generation_0002.npz")
    assert saved["barracuda_population"].shape == (2, FISH_BRAIN.genome_size)
    assert saved["catfish_fitness"].shape == (4,)


def test_survival_counts_more_for_species_with_a_survival_weight():
    plain = replace(SMALL, meal_weights={}, survival_weights={})
    weighted = replace(SMALL, meal_weights={}, survival_weights={"minnow": 5.0})

    before = score_ecosystem(populations(), SPECIES, WORLD, RULES, plain, np.random.default_rng(4))
    after = score_ecosystem(
        populations(), SPECIES, WORLD, RULES, weighted, np.random.default_rng(4)
    )

    assert (after["minnow"] > before["minnow"]).all()
    np.testing.assert_array_equal(after["catfish"], before["catfish"])


def test_species_without_meal_weight_are_scored_on_survival_alone():
    survival_only = replace(SMALL, meal_weights={"minnow": 0.0}, survival_weights={})

    fitness = score_ecosystem(
        populations(), SPECIES, WORLD, RULES, survival_only, np.random.default_rng(5)
    )

    assert fitness["minnow"].min() >= 0
    assert fitness["minnow"].max() <= 1


def test_minnows_and_catfish_are_scored_on_survival_by_default():
    ecosystem = Ecosystem()

    for name in ("minnow", "catfish"):
        assert ecosystem.meal_weights[name] == 0
        assert ecosystem.survival_weights[name] > 0
    assert "barracuda" not in ecosystem.meal_weights
