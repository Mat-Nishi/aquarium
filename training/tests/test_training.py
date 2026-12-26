import csv
import json

import numpy as np
import pytest

from aquarium.baselines import food_chaser
from aquarium.config import load_species, load_world_config
from aquarium.evaluation import champions, compare, latest_checkpoint
from aquarium.evolution import Trials
from aquarium.simulation import FISH_BRAIN
from aquarium.training import Run, train

WORLD = load_world_config()
MINNOW = load_species()["minnow"]
SMALL_RUN = Run(
    population=20, generations=4, checkpoint_every=2, trials=Trials(repeats=1, steps=50)
)


def test_training_saves_settings_history_and_checkpoints(tmp_path):
    folder = tmp_path / "run"
    reported = []

    train(SMALL_RUN, MINNOW, WORLD, folder, report=reported.append)

    assert json.loads((folder / "run.json").read_text())["population"] == 20
    with open(folder / "history.csv") as history:
        rows = list(csv.DictReader(history))
    assert [int(row["generation"]) for row in rows] == [0, 1, 2, 3, 4]
    assert [generation.number for generation in reported] == [0, 1, 2, 3, 4]
    assert [path.name for path in sorted(folder.glob("*.npz"))] == [
        "generation_0000.npz",
        "generation_0002.npz",
        "generation_0004.npz",
    ]
    assert latest_checkpoint(folder).name == "generation_0004.npz"


def test_training_never_overwrites_a_run(tmp_path):
    train(SMALL_RUN, MINNOW, WORLD, tmp_path / "run")

    with pytest.raises(FileExistsError):
        train(SMALL_RUN, MINNOW, WORLD, tmp_path / "run")


def test_champions_are_the_fittest_fish(tmp_path):
    population = np.arange(5.0)[:, None] * np.ones(3)
    np.savez(tmp_path / "generation_0000.npz", population=population, fitness=[3, 9, 1, 7, 5])

    best = champions(tmp_path / "generation_0000.npz", 2)

    np.testing.assert_array_equal(best[:, 0], [1, 3])


def test_teams_share_the_same_tanks():
    results = compare(
        np.broadcast_to(food_chaser(), (10, FISH_BRAIN.genome_size)), MINNOW, WORLD, 10, 300, seed=3
    )

    assert results["evolved"] == results["food chaser"]
    assert results["food chaser"].meals > results["random"].meals
