from dataclasses import dataclass

import numpy as np

from aquarium.config import Species, WorldConfig
from aquarium.simulation import simulate


@dataclass(frozen=True)
class Trials:
    fish_per_tank: int = 10
    repeats: int = 8
    steps: int = 1500


def score(
    population: np.ndarray,
    species: Species,
    world: WorldConfig,
    trials: Trials,
    rng: np.random.Generator,
) -> np.ndarray:
    count = len(population)
    if count % trials.fish_per_tank:
        raise ValueError(f"{count} fish do not fill tanks of {trials.fish_per_tank}")

    shuffled = np.stack([rng.permutation(count) for _ in range(trials.repeats)])
    tanks = shuffled.reshape(-1, trials.fish_per_tank)
    outcome = simulate(population[tanks], species, world, trials.steps, rng)

    fitness = np.zeros(count)
    np.add.at(fitness, tanks, outcome.meals + outcome.survival)
    return fitness / trials.repeats
