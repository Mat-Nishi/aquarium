import csv
import json
from collections.abc import Callable
from concurrent.futures import Executor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from time import perf_counter

import numpy as np

from aquarium.brain import random_genomes
from aquarium.config import Species, WorldConfig
from aquarium.evolution import Breeding, Trials, next_generation, score
from aquarium.simulation import FISH_BRAIN


@dataclass(frozen=True)
class Run:
    species: str = "minnow"
    population: int = 200
    generations: int = 200
    checkpoint_every: int = 10
    seed: int = 0
    trials: Trials = field(default_factory=Trials)
    breeding: Breeding = field(default_factory=Breeding)


@dataclass(frozen=True)
class Generation:
    number: int
    mean: float
    best: float
    seconds: float


def train(
    run: Run,
    species: Species,
    world: WorldConfig,
    folder: Path,
    executor: Executor | None = None,
    report: Callable[[Generation], None] = lambda _: None,
) -> None:
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "run.json").write_text(json.dumps(asdict(run), indent=2) + "\n")

    rng = np.random.default_rng(run.seed)
    population = random_genomes(FISH_BRAIN, (run.population,), rng)

    with open(folder / "history.csv", "w", newline="") as history:
        writer = csv.writer(history)
        writer.writerow(["generation", "mean", "best", "seconds"])
        for number in range(run.generations + 1):
            start = perf_counter()
            fitness = score(population, species, world, run.trials, rng, executor)
            generation = Generation(number, fitness.mean(), fitness.max(), perf_counter() - start)
            writer.writerow(
                [
                    number,
                    *(
                        round(value, 3)
                        for value in (generation.mean, generation.best, generation.seconds)
                    ),
                ]
            )
            history.flush()
            report(generation)

            if number % run.checkpoint_every == 0 or number == run.generations:
                np.savez(
                    folder / f"generation_{number:04d}.npz", population=population, fitness=fitness
                )
            if number < run.generations:
                population = next_generation(population, fitness, run.breeding, rng)
