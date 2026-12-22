from dataclasses import dataclass
from pathlib import Path

import numpy as np

from aquarium.baselines import food_chaser
from aquarium.brain import random_genomes
from aquarium.config import Species, WorldConfig
from aquarium.simulation import FISH_BRAIN, Outcome, simulate


@dataclass(frozen=True)
class Result:
    meals: float
    meals_error: float
    survival: float


def latest_checkpoint(folder: Path) -> Path:
    checkpoints = sorted(folder.glob("generation_*.npz"))
    if not checkpoints:
        raise FileNotFoundError(f"no checkpoints in {folder}")
    return checkpoints[-1]


def champions(checkpoint: Path, count: int) -> np.ndarray:
    saved = np.load(checkpoint)
    return saved["population"][np.argsort(-saved["fitness"])[:count]]


def compare(
    evolved: np.ndarray,
    species: Species,
    world: WorldConfig,
    tanks: int,
    steps: int,
    seed: int,
) -> dict[str, Result]:
    size = (tanks, len(evolved))
    teams = {
        "random": random_genomes(FISH_BRAIN, size, np.random.default_rng(seed + 1)),
        "food chaser": np.broadcast_to(food_chaser(), (*size, FISH_BRAIN.genome_size)),
        "evolved": np.broadcast_to(evolved, (*size, FISH_BRAIN.genome_size)),
    }
    return {
        name: summarise(simulate(team, species, world, steps, np.random.default_rng(seed)))
        for name, team in teams.items()
    }


def summarise(outcome: Outcome) -> Result:
    per_tank = outcome.meals.mean(axis=-1)
    return Result(
        meals=float(per_tank.mean()),
        meals_error=float(per_tank.std(ddof=1) / np.sqrt(len(per_tank))),
        survival=float(outcome.survival.mean()),
    )
