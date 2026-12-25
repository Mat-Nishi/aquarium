import numpy as np

from aquarium.brain import random_genomes
from aquarium.config import load_ecosystem_rules, load_species, load_world_config
from aquarium.ecosystem_evaluation import ecosystem_champions, observe, swap_tests
from aquarium.simulation import FISH_BRAIN

WORLD = load_world_config()
SPECIES = load_species()
RULES = load_ecosystem_rules()
COUNTS = {"minnow": 4, "barracuda": 1, "catfish": 2}


def teams(seed=0):
    rng = np.random.default_rng(seed)
    return {name: random_genomes(FISH_BRAIN, (count,), rng) for name, count in COUNTS.items()}


def test_champions_are_the_fittest_of_each_species(tmp_path):
    populations = {name: np.arange(6.0)[:, None] * np.ones(3) for name in COUNTS}
    fitness = {name: np.array([0, 5, 1, 4, 2, 3.0]) for name in COUNTS}
    np.savez(
        tmp_path / "generation_0000.npz",
        **{f"{n}_population": p for n, p in populations.items()},
        **{f"{n}_fitness": f for n, f in fitness.items()},
    )

    best = ecosystem_champions(tmp_path / "generation_0000.npz", COUNTS)

    np.testing.assert_array_equal(best["minnow"][:, 0], [1, 3, 5, 4])
    np.testing.assert_array_equal(best["barracuda"][:, 0], [1])


def test_observation_reports_every_species():
    report = observe(teams(), SPECIES, WORLD, RULES, tanks=3, steps=40, seed=1)

    assert set(report.meals) == set(COUNTS)
    assert all(0 <= value <= 1 for value in report.survival.values())
    assert report.neighbours >= 0
    assert 0 <= report.fallen_food <= RULES.pellets.count


def test_swap_tests_replace_one_species_at_a_time():
    reports = swap_tests(teams(), SPECIES, WORLD, RULES, tanks=2, steps=20, seed=1)

    assert list(reports) == [
        "all evolved",
        "all random",
        "random minnow",
        "random barracuda",
        "random catfish",
    ]
