import csv
import json
from collections.abc import Callable, Iterable
from concurrent.futures import Executor
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from time import perf_counter

import numpy as np

from aquarium.brain import forward, random_genomes
from aquarium.config import EcosystemRules, Species, WorldConfig
from aquarium.ecosystem import random_spawn, random_tank, sense_ecosystem, step_ecosystem
from aquarium.evolution import Breeding, next_generation
from aquarium.simulation import FISH_BRAIN, Outcome

Genomes = dict[str, np.ndarray]


@dataclass(frozen=True)
class Ecosystem:
    counts: dict[str, int] = field(
        default_factory=lambda: {"minnow": 10, "barracuda": 3, "catfish": 3}
    )
    populations: dict[str, int] = field(
        default_factory=lambda: {"minnow": 200, "barracuda": 60, "catfish": 60}
    )
    meal_weights: dict[str, float] = field(default_factory=lambda: {"minnow": 0.0, "catfish": 0.0})
    survival_weights: dict[str, float] = field(
        default_factory=lambda: {"minnow": 5.0, "catfish": 5.0}
    )
    repeats: int = 8
    steps: int = 1500
    tanks_per_batch: int = 20

    def tank_count(self) -> int:
        sizes = {
            name: self.repeats * self.populations[name] / count
            for name, count in self.counts.items()
        }
        if len(set(sizes.values())) != 1 or not float(next(iter(sizes.values()))).is_integer():
            raise ValueError(f"populations do not fill the same number of tanks: {sizes}")
        return int(next(iter(sizes.values())))


@dataclass(frozen=True)
class CoevolutionRun:
    generations: int = 200
    checkpoint_every: int = 10
    seed: int = 0
    ecosystem: Ecosystem = field(default_factory=Ecosystem)
    breeding: Breeding = field(default_factory=Breeding)


def simulate_ecosystem(
    genomes: Genomes,
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    steps: int,
    rng: np.random.Generator,
) -> dict[str, Outcome]:
    first = next(iter(genomes.values()))
    tanks = first.shape[:-2]
    counts = {name: group.shape[-2] for name, group in genomes.items()}
    tank = random_tank(tanks, counts, species, world, rules, rng)
    prey = [body.eats for body in species.values() if body.eats in counts]
    meals = {name: np.zeros((*tanks, count)) for name, count in counts.items()}
    steps_alive = {name: np.zeros((*tanks, count)) for name, count in counts.items()}

    for _ in range(steps):
        senses = sense_ecosystem(tank, species, world)
        actions = {name: forward(FISH_BRAIN, genomes[name], senses[name]) for name in counts}
        spawn = random_spawn(tanks, world, rules, rng)
        rolls = {name: rng.random((*tanks, counts[name])) for name in prey}
        tank, eaten = step_ecosystem(tank, actions, spawn, rolls, species, world, rules)
        for name in counts:
            meals[name] += eaten[name]
            steps_alive[name] += tank.fish[name].alive

    return {name: Outcome(meals[name], steps_alive[name] / steps) for name in counts}


def score_ecosystem(
    populations: Genomes,
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    ecosystem: Ecosystem,
    rng: np.random.Generator,
    executor: Executor | None = None,
) -> dict[str, np.ndarray]:
    tanks = ecosystem.tank_count()
    seats = {
        name: np.concatenate(
            [rng.permutation(len(populations[name])) for _ in range(ecosystem.repeats)]
        ).reshape(tanks, count)
        for name, count in ecosystem.counts.items()
    }
    batches = np.array_split(np.arange(tanks), -(-tanks // ecosystem.tanks_per_batch))
    seeds = rng.spawn(len(batches))
    run = executor.map if executor else map
    outcomes: Iterable[dict[str, Outcome]] = run(
        simulate_ecosystem,
        [{name: populations[name][seats[name][batch]] for name in seats} for batch in batches],
        [species] * len(batches),
        [world] * len(batches),
        [rules] * len(batches),
        [ecosystem.steps] * len(batches),
        seeds,
    )

    fitness = {name: np.zeros(len(group)) for name, group in populations.items()}
    for batch, outcome in zip(batches, outcomes, strict=True):
        for name, result in outcome.items():
            meals = ecosystem.meal_weights.get(name, 1.0) * result.meals
            survival = ecosystem.survival_weights.get(name, 1.0) * result.survival
            np.add.at(fitness[name], seats[name][batch], meals + survival)
    return {name: total / ecosystem.repeats for name, total in fitness.items()}


def coevolve(
    run: CoevolutionRun,
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    folder: Path,
    executor: Executor | None = None,
    report: Callable[[int, dict[str, np.ndarray], float], None] = lambda *_: None,
) -> None:
    names = list(run.ecosystem.counts)
    run.ecosystem.tank_count()
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "run.json").write_text(json.dumps(asdict(run), indent=2) + "\n")

    rng = np.random.default_rng(run.seed)
    populations = {
        name: random_genomes(FISH_BRAIN, (run.ecosystem.populations[name],), rng) for name in names
    }
    breeding = {
        name: replace(run.breeding, elites=max(2, run.ecosystem.populations[name] // 20))
        for name in names
    }

    with open(folder / "history.csv", "w", newline="") as history:
        writer = csv.writer(history)
        writer.writerow(
            [
                "generation",
                *(f"{name}_{stat}" for name in names for stat in ("mean", "best")),
                "seconds",
            ]
        )
        for number in range(run.generations + 1):
            start = perf_counter()
            fitness = score_ecosystem(
                populations, species, world, rules, run.ecosystem, rng, executor
            )
            seconds = perf_counter() - start
            stats = [round(float(f(fitness[name])), 3) for name in names for f in (np.mean, np.max)]
            writer.writerow([number, *stats, round(seconds, 2)])
            history.flush()
            report(number, fitness, seconds)

            if number % run.checkpoint_every == 0 or number == run.generations:
                np.savez(
                    folder / f"generation_{number:04d}.npz",
                    **{f"{name}_population": populations[name] for name in names},
                    **{f"{name}_fitness": fitness[name] for name in names},
                )
            if number < run.generations:
                populations = {
                    name: next_generation(populations[name], fitness[name], breeding[name], rng)
                    for name in names
                }
