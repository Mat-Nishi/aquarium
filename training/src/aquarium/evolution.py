from collections.abc import Iterable
from concurrent.futures import Executor
from dataclasses import dataclass

import numpy as np

from aquarium.config import Species, WorldConfig
from aquarium.simulation import Outcome, simulate


@dataclass(frozen=True)
class Trials:
    fish_per_tank: int = 10
    repeats: int = 8
    steps: int = 1500
    tanks_per_batch: int = 20


@dataclass(frozen=True)
class Breeding:
    elites: int = 10
    tournament_size: int = 5
    mutation_size: float = 0.1


def score(
    population: np.ndarray,
    species: Species,
    world: WorldConfig,
    trials: Trials,
    rng: np.random.Generator,
    executor: Executor | None = None,
) -> np.ndarray:
    count = len(population)
    if count % trials.fish_per_tank:
        raise ValueError(f"{count} fish do not fill tanks of {trials.fish_per_tank}")

    shuffled = np.stack([rng.permutation(count) for _ in range(trials.repeats)])
    tanks = shuffled.reshape(-1, trials.fish_per_tank)
    batches = np.array_split(tanks, -(-len(tanks) // trials.tanks_per_batch))
    seeds = rng.spawn(len(batches))
    run = executor.map if executor else map
    outcomes: Iterable[Outcome] = run(
        simulate,
        [population[batch] for batch in batches],
        [species] * len(batches),
        [world] * len(batches),
        [trials.steps] * len(batches),
        seeds,
    )

    fitness = np.zeros(count)
    for batch, outcome in zip(batches, outcomes, strict=True):
        np.add.at(fitness, batch, outcome.meals + outcome.survival)
    return fitness / trials.repeats


def next_generation(
    population: np.ndarray, fitness: np.ndarray, breeding: Breeding, rng: np.random.Generator
) -> np.ndarray:
    elites = population[np.argsort(-fitness)[: breeding.elites]]
    parents = population[select(fitness, len(population) - breeding.elites, breeding, rng)]
    children = parents + rng.normal(scale=breeding.mutation_size, size=parents.shape)
    return np.concatenate([elites, children])


def select(
    fitness: np.ndarray, count: int, breeding: Breeding, rng: np.random.Generator
) -> np.ndarray:
    contenders = rng.integers(len(fitness), size=(count, breeding.tournament_size))
    winners = fitness[contenders].argmax(axis=1)
    return contenders[np.arange(count), winners]
